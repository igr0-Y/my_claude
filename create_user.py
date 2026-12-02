from database.database import SessionLocal
from database.crud import create_user, get_user_by_username
from core.auth import hash_password

db = SessionLocal()

users_to_create = [  # (username, password, system_prompt)

]

for username, password, system_prompt in users_to_create:
    if not get_user_by_username(db, username):
        create_user(db, username=username, hashed_password=hash_password(password), system_prompt=system_prompt)
        print(f"Пользователь {username} создан!")
    else:
        print(f"Пользователь {username} уже существует!")

db.close()