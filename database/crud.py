from database.models import User, Chat, Message, Attachment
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

def get_history_for_claude(db, chat_id, system_prompt=None, limit=20):

    history = (db.query(Message).filter(Message.chat_id == chat_id)
               .order_by(Message.id.desc()).limit(limit).all())

    history.reverse()

    messages = []

    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    for msg in history:
        messages.append({"role": msg.role, "content": msg.content})

    if not history:
        return messages

    last_msg = history[-1]
    last_attachments = get_chat_attachments(db, chat_id)

    selected = {}

    question = last_msg.content.lower()
    for att in last_attachments:
        short_name = att.filename.replace("\\", "/").split("/")[-1].lower()
        if "." in short_name:
            stem = short_name.rsplit(".", 1)[0]
        else:
            stem = short_name

        if att.message_id == last_msg.id or short_name in question or (len(stem) >= 3 and stem in question):
            selected[att.filename] = att

    if selected:
        extra_blocks = []
        for att in selected.values():
            extra_blocks.append(f"--- Файл: {att.filename} ---\n{att.extracted_text}")
        messages[-1]["content"] += "\n\n" + "\n\n".join(extra_blocks)

    return messages


