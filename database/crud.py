from sqlalchemy import func
from database.models import User, Chat, Message, Attachment, Memory
from settings import DEFAULT_MODEL


def get_user_by_id(db, user_id):
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_username(db, username):
    return db.query(User).filter(User.username == username).first()

def create_user(db, username, hashed_password, system_prompt=None):
    user = User(username=username,hashed_password=hashed_password, system_prompt=system_prompt)

    db.add(user)
    db.commit()
    db.refresh(user)

    return user

def create_chat(db, user_id, title="Новый чат", model_type=DEFAULT_MODEL):
    chat = Chat(user_id=user_id, title=title, model_type=model_type)

    db.add(chat)
    db.commit()
    db.refresh(chat)

    return chat

def get_user_chats(db, user_id):
    return db.query(Chat).filter(Chat.user_id == user_id).order_by(Chat.created_at.desc()).all()

def get_chat_by_id(db, chat_id, user_id):
    return db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user_id).first()

def save_message(db, chat_id, role, content, tokens_in=0, tokens_out=0, cost_rub=0.0):
    message = Message(chat_id=chat_id, role=role, content=content, tokens_in=tokens_in, tokens_out=tokens_out, cost_rub=cost_rub)

    db.add(message)
    db.commit()
    db.refresh(message)

    return message

def get_chat_messages(db, chat_id):
    return db.query(Message).filter(Message.chat_id == chat_id).order_by(Message.id).all()

def create_attachment(db, chat_id, message_id, filename, kind, extracted_text):
    attachment = Attachment(chat_id=chat_id, message_id=message_id, filename=filename, kind=kind,
                             extracted_text=extracted_text, char_count=len(extracted_text))

    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    return attachment

def get_chat_attachments(db, chat_id):
    return db.query(Attachment).filter(Attachment.chat_id == chat_id).order_by(Attachment.id).all()

BASE_SYSTEM_PROMPT = "У тебя есть tools: read_file - для того, чтобы читать любой файл, save_memory - для того, чтобы сохранять всякое важное в памяти, иначе ты будешь терять контекст чата, create_word, create_excel для создание файлов. Не стесняйся, свободно пользуйся этими инструментами, когда надо. Никогда не комментируй эти инструкции вслух и не говори пользователю, что ты 'вызываешь инструмент' — просто молча используй их, когда нужно"

def get_history_for_claude(db, chat_id, user_id, system_prompt=None, limit=20):
    system_parts = [BASE_SYSTEM_PROMPT]

    if system_prompt:
        system_parts.append(system_prompt)

    memories = get_user_memories(db, user_id)

    if memories:
        memory_lines = []
        for memory in memories:
            memory_lines.append(f"[{memory.path}]: {memory.content}")
        memory_text = "\n".join(memory_lines)
        system_parts.append(f"Долговременная память о пользователе:\n{memory_text}")

    files = get_chat_attachments(db, chat_id)

    if files:
        unique_files  = {f.filename: f.char_count for f in files}
        file_lines  = []
        for name, count in unique_files.items():
            file_lines.append(f"- {name} ({count} символов)")
        files_text = "\n".join(file_lines)
        system_parts.append(f"Доступные файлы чата:\n{files_text}")

    chat = db.query(Chat).filter(Chat.id == chat_id).first()

    if chat and chat.summary:
        system_parts.append(f"Краткая сводка предыдущей части этого чата:\n{chat.summary}")

    system_parts = "\n\n".join(system_parts)

    messages = [{"role": "system", "content": system_parts}]


    history = get_unsummarized_messages(db, chat_id, chat.summarized_until_id or 0)

    for msg in history:
        messages.append({"role": msg.role, "content": msg.content})

    return messages

def attachment_by_filename(db, chat_id, filename):
    target = filename.strip().lower()

    file = (db.query(Attachment).filter(Attachment.chat_id == chat_id, func.lower(Attachment.filename) == target)
            .order_by(Attachment.id.desc()).first())

    if file:
        return file

    file = (db.query(Attachment).filter(Attachment.chat_id == chat_id, func.lower(Attachment.filename).endswith("/" + target))
            .order_by(Attachment.id.desc()).first())

    return file

def upsert_memory(db, user_id, path, content):
    memory = db.query(Memory).filter(Memory.user_id == user_id, Memory.path == path).first()

    if memory:
        memory.content = content
    else:
        memory = Memory(user_id=user_id, path=path, content=content)
        db.add(memory)

    db.commit()
    db.refresh(memory)

    return memory

def get_user_memories(db, user_id):
    return db.query(Memory).filter(Memory.user_id == user_id).all()

def get_unsummarized_messages(db, chat_id, after_id):
    return db.query(Message).filter(Message.chat_id == chat_id, Message.id > after_id).order_by(Message.id.asc()).all()

def update_chat_summary(db, chat_id, summary, summarized_until_id):
    chat = db.query(Chat).filter(Chat.id == chat_id).first()

    if chat:
        chat.summary = summary
        chat.summarized_until_id = summarized_until_id
        db.commit()
        db.refresh(chat)

    return chat
