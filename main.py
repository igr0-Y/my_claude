from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form
from fastapi.responses import StreamingResponse
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database.database import engine, Base, get_db
from database.models import User, Chat, Message, Memory
from database.crud import (get_user_by_id, get_user_by_username, create_user, create_chat, get_user_chats,
                           get_chat_by_id, save_message, get_chat_messages, get_history_for_claude)
from core.auth import verify_password, create_access_token, get_current_user
from schemas import ChatCreate, ChatOut, MessageCreate, MessageOut, LoginRequest, TokenOut
from core.claude_api import send_message_stream
from settings import AVAILABLE_MODELS
import io
import zipfile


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

    files_blocks = []
    allowed_exts = ('.py', '.txt', '.md', '.json', '.html', '.css', '.js', '.sql', '.yaml', '.yml', '.toml')
    skip_dirs = {'.git', '.venv', 'venv', '__pycache__', 'node_modules', '.idea', '.vscode', '__MACOSX'}

    files_blocks = []
    for f in files:
        if not f.filename:
            continue
        if f.filename.lower().endswith('.zip'):
            try:
                with zipfile.ZipFile(io.BytesIO(f.file.read())) as zf:
                    for name in zf.namelist():
                        parts = name.replace('\\', '/').split('/')
                        if name.endswith('/') or parts[-1].startswith('._') or any(p in skip_dirs for p in parts):
                            continue
                        if name.lower().endswith(allowed_exts):
                            text = zf.read(name).decode('utf-8', errors='ignore')
                            ext = name.rsplit('.', 1)[-1]
                            files_blocks.append(f"**📦 `{name}`**\n```{ext}\n{text}\n```")
            except zipfile.BadZipFile:
                raise HTTPException(status_code=400, detail=f"Битый архив: {f.filename}")
        else:
            text = f.file.read().decode("utf-8", errors="ignore").replace("\x00", "")
            ext = f.filename.rsplit(".", 1)[-1] if "." in f.filename else ""
            files_blocks.append(f"**📎 Файл: `{f.filename}`**\n```{ext}\n{text}\n```")

    if files_blocks:
        files_part = "\n\n".join(files_blocks)
        content = f"{files_part}\n\n{content}".strip()

    if not content:
        raise HTTPException(status_code=400, detail="Пустое сообщение")

    content = content.replace("\x00", "")
    save_message(db, chat_id=chat_id, role="user", content=content)

    chosen_model = model or chat.model_type
    real_model = AVAILABLE_MODELS.get(chosen_model, chosen_model)

    history = get_history_for_claude(db, chat_id=chat_id, system_prompt=current_user.system_prompt)

    def stream_generator():
        collected_chunks = []
        stats = {}
        for chunk in send_message_stream(real_model, history, stats):
            collected_chunks.append(chunk)
            yield chunk

        full_reply = "".join(collected_chunks)
        save_message(db, chat_id=chat_id, role="assistant", content=full_reply,
                     tokens_in=stats.get("prompt_tokens", 0), tokens_out=stats.get("completion_tokens", 0), cost_rub=stats.get("cost_rub", 0.0))

    return StreamingResponse(stream_generator(), media_type="text/plain")

@app.get("/")
def get_index():
    return FileResponse("index.html")
