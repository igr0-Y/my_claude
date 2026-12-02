from database.database import engine, SessionLocal, Base
from database.models import User, Chat, Message
from core.claude_api import send_message
from settings import MODEL_CHAT

Base.metadata.create_all(bind=engine)
db = SessionLocal()

def get_or_create_user(db):

    user = db.query(User).first()

    if user is None:
        user = User(username="Igor", hashed_password="123", system_prompt="Я Игорь")
        db.add(user)
        db.commit()
        db.refresh(user)

    return user

def create_chat(db, user_id, title="Тестовый чат", model_type="chat"):
    chat = Chat(user_id=user_id, title=title, model_type=model_type)
    db.add(chat)
    db.commit()
    db.refresh(chat)

    return chat

def save_message(db, chat_id, role, content):
    message = Message(chat_id=chat_id, role=role, content=content)
    db.add(message)
    db.commit()
    db.refresh(message)

    return message

def get_history_for_claude(db, chat_id, system_prompt=None):

    history = db.query(Message).filter(Message.chat_id == chat_id).order_by(Message.created_at).all()

    messages = []

    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    for msg in history:
        messages.append({"role": msg.role, "content": msg.content})

    return messages

if __name__ == "__main__":
    user = get_or_create_user(db)
    chat = create_chat(db, user.id)
    while True:
        request = input("Я: ")
        if request == "exit":
            break
        save_message(db, chat.id, "user", request)
        response = send_message(MODEL_CHAT, get_history_for_claude(db, chat.id, system_prompt=user.system_prompt))
        save_message(db, chat.id, "assistant", response)
        print("Claude:", response)