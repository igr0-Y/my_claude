from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form
from fastapi.responses import StreamingResponse
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database.database import engine, Base, get_db, SessionLocal
from database.models import User, Chat, Message, Memory, Attachment
from database.crud import (get_user_by_id, get_user_by_username, create_user, create_chat, get_user_chats, get_chat_by_id, save_message,
                           get_chat_messages, get_history_for_claude, create_attachment, get_unsummarized_messages, update_chat_summary)
from core.auth import verify_password, create_access_token, get_current_user
from schemas import ChatCreate, ChatOut, MessageCreate, MessageOut, LoginRequest, TokenOut
from core.claude_api import send_message_stream, summarize_messages
from settings import AVAILABLE_MODELS
import io
import os
import zipfile
from core.tools_schemas import TOOLS
from core.tools import execute_tool
from core.media_parser import compress_image_to_base64, parse_pptx, parse_docx, parse_pdf


def maybe_summarize_chat(db, chat_id):
    WINDOW_SIZE = 10
    TRIGGER_COUNT = 16

    chat = db.query(Chat).filter(Chat.id == chat_id).first()

    if not chat:
        return

    messages = get_unsummarized_messages(db, chat_id, chat.summarized_until_id or 0)
    if len(messages) < TRIGGER_COUNT:
        return

    to_compress = messages[:-WINDOW_SIZE]

    compress_messages = []
    for message in to_compress:
        compress_messages.append({"role": message.role, "content": message.content})

    summary_model = AVAILABLE_MODELS.get("haiku") or next(iter(AVAILABLE_MODELS.values()))

    new_summary = summarize_messages(summary_model, chat.summary, compress_messages)

    if new_summary:
        last_id_message = to_compress[-1].id
        update_chat_summary(db, chat_id, new_summary, last_id_message)

Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.post("/login", response_model=TokenOut, summary="🔑 Вход")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_username(db, body.username)

    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный логин или пароль")

    token = create_access_token(user.id)

    return {"access_token": token, "token_type": "bearer"}

@app.post("/create-chat", response_model=ChatOut, summary="➕ Создание нового чата")
def create_new_chat(body: ChatCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return create_chat(db, user_id=current_user.id, title=body.title, model_type=body.model)

@app.get("/chats", response_model=list[ChatOut], summary="📚 Все чаты")
def all_chats(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return get_user_chats(db, user_id=current_user.id)

@app.get("/chats/{chat_id}/messages", response_model=list[MessageOut], summary="📖 История чата")
def history_chat(chat_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    chat = get_chat_by_id(db, chat_id=chat_id, user_id=current_user.id)

    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")

    return get_chat_messages(db, chat_id=chat_id)

@app.get("/files/{filename}", summary="📥 Скачать файл")
def download_file(filename: str):
    safe_name = os.path.basename(filename)
    file_path = os.path.join("generated_files", safe_name)
    if not os.path.exists(file_path):
        raise HTTPException(404, detail="Файл не найден")
    return FileResponse(path=file_path, filename=safe_name)

@app.post("/chats/{chat_id}/messages", summary="📨 Отправка сообщений и файлов")
def send_chat_message(
    chat_id: int,
    content: str = Form(""),
    model: str | None = Form(None),
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    chat = get_chat_by_id(db, chat_id=chat_id, user_id=current_user.id)
    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")

    parsed_files = []
    markers = []
    current_images = []
    allowed_exts = ('.py', '.txt', '.md', '.json', '.html', '.css', '.js', '.sql', '.yaml', '.yml', '.toml')
    skip_dirs = {'.git', '.venv', 'venv', '__pycache__', 'node_modules', '.idea', '.vscode', '__MACOSX'}

    for f in files:
        if not f.filename:
            continue
        raw_bytes = f.file.read()
        fname = f.filename.lower()
        if len(raw_bytes) > 20 * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"Файл {f.filename} больше 20 МБ")
        if fname.endswith('.zip'):
            try:
                with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                    zip_names = []
                    for name in zf.namelist():
                        parts = name.replace('\\', '/').split('/')
                        if name.endswith('/') or parts[-1].startswith('._') or any(p in skip_dirs for p in parts):
                            continue
                        if name.lower().endswith(allowed_exts):
                            text = zf.read(name).decode('utf-8', errors='ignore').replace('\x00', '')
                            parsed_files.append({"filename": name, "kind": "zip", "text": text})
                            zip_names.append(name)
                    if zip_names:
                        markers.append(f"📦 Архив {f.filename} ({len(zip_names)} файлов: {', '.join(zip_names)})")
                    else:
                        raise HTTPException(status_code=400, detail=f"В архиве {f.filename} нет поддерживаемых файлов")
            except zipfile.BadZipFile:
                raise HTTPException(status_code=400, detail=f"Битый архив: {f.filename}")

        elif fname.endswith(('.png', '.jpg', '.jpeg', '.webp')):
            raw_bytes = compress_image_to_base64(raw_bytes)

            if raw_bytes:
                current_images.append(raw_bytes)
                markers.append(f"🖼️ {f.filename}")

        elif fname.endswith('.pptx'):
            slide_text, slide_imgs = parse_pptx(raw_bytes)

            if slide_imgs or slide_text:
                current_images.extend(slide_imgs)
                markers.append(f"📊 {f.filename} (картинок: {len(slide_imgs)})")

                parsed_files.append({"filename": f.filename, "kind": "pptx", "text": slide_text.replace("\x00", "")})

        elif fname.endswith('.docx'):
            doc_text = parse_docx(raw_bytes).replace("\x00", "")

            if doc_text:
                parsed_files.append({"filename": f.filename, "kind": "docx", "text": doc_text })
                markers.append(f"📄 {f.filename}")

        elif fname.endswith('.pdf'):
            pdf_text = parse_pdf(raw_bytes).replace("\x00", "")

            if pdf_text:
                parsed_files.append({"filename": f.filename, "kind": "pdf", "text": pdf_text})
                markers.append(f"📄 {f.filename}")

        else:
            text = raw_bytes.decode("utf-8", errors="ignore").replace("\x00", "")
            parsed_files.append({"filename": f.filename, "kind": "file", "text": text})
            markers.append(f"📎 {f.filename}")

    if markers:
        markers_text = "\n".join(markers)
        content = f"{markers_text }\n\n{content}".strip()

    if not content:
        raise HTTPException(status_code=400, detail="Пустое сообщение")

    user_msg = save_message(db, chat_id=chat_id, role="user", content=content)

    for item in parsed_files:
        create_attachment(db, chat_id=chat_id, message_id=user_msg.id, filename=item["filename"], kind=item["kind"],
                          extracted_text=item["text"])

    chosen_model = model or chat.model_type
    real_model = AVAILABLE_MODELS.get(chosen_model, chosen_model)

    history = get_history_for_claude(db, chat_id=chat_id, user_id=current_user.id, system_prompt=current_user.system_prompt)

    if current_images:
        last_text = history[-1]["content"]
        content_blocks = [{"type": "text", "text": last_text}]
        for img_b64 in current_images:
            content_blocks.append({"type": "image_url", "image_url": {"url": img_b64}})
        history[-1]["content"] = content_blocks


    def stream_generator():
        with SessionLocal() as stream_db:
            def run_tool(name, args):
                return execute_tool(name, args, stream_db, chat_id, current_user.id)
            collected_chunks = []
            stats = {}
            for chunk in send_message_stream(real_model, history, stats, tools=TOOLS, tool_executor=run_tool):
                collected_chunks.append(chunk)
                yield chunk

            full_reply = "".join(collected_chunks)
            save_message(stream_db, chat_id=chat_id, role="assistant", content=full_reply, tokens_in=stats.get("prompt_tokens", 0),
                         tokens_out=stats.get("completion_tokens", 0), cost_rub=stats.get("cost_rub", 0.0))
            maybe_summarize_chat(stream_db, chat_id=chat_id)

    return StreamingResponse(stream_generator(), media_type="text/plain")

@app.get("/")
def get_index():
    return FileResponse("index.html")
