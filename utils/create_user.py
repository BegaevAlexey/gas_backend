
# create_user.py
import sys
from getpass import getpass
from sqlalchemy.orm import Session

from database import engine, SessionLocal
from schemas import User, PrivateData
from utils.password import hash_password  # тот же hash_password, что в бэкенде

class UserData:
    def __init__(self, mail: str, pwd: str, name: str, surname: str, phone: str, address: str, status: str):
        self.mail = mail
        self.pwd = pwd
        self.name = name
        self.surname = surname
        self.phone = phone
        self.address = address
        self.status = status

def generate_user_data() -> UserData:
    try:
        print("=== Регистрация нового сотрудника ===")
        mail = input("Почта (будет логином): ").strip()
        if not mail:
            raise ValueError("Почта не может быть пустой")

        password = getpass("Пароль (не будет отображаться при вводе): ")
        if len(password) < 8:
            raise ValueError("Пароль должен быть не менее 8 символов")

        status = input("Статус (operator / executor): ").strip().lower()
        if status not in ("operator", "executor"):
            raise ValueError("Статус должен быть operator или executor")

        name = input("Имя: ").strip()
        surname = input("Фамилия: ").strip()
        phone = input("Телефон: ").strip()
        address = input("Адрес: ").strip()

        user_data = UserData(mail=mail, pwd=password, name=name, surname=surname, phone=phone, address=address, status=status)
        return user_data

    except Exception as e:
        print(f"\n❌ Ошибка при генерации: {e}")
    sys.exit(1)

def create_user_db(user_data: UserData) -> None:
    db: Session = SessionLocal()
    try:
        # Проверка на существование пользователя
        existing = db.query(User).filter(User.mail == user_data.mail).first()
        if existing:
            print(f"Ошибка: пользователь с почтой {user_data.mail} уже существует.")
            return

        # Хэшируем пароль
        password_hash = hash_password(user_data.pwd)

        # Создаём пользователя (uuid сгенерируется в БД)
        new_user = User(
            mail=user_data.mail,
            password_hash=password_hash,
            status=user_data.status
        )
        db.add(new_user)
        db.flush()  # чтобы получить new_user.id

        # Добавляем персональные данные
        private = PrivateData(
            user_id=new_user.id,
            name=user_data.name,
            surname=user_data.surname,
            phone=user_data.phone,
            address=user_data.address
        )
        db.add(private)

        db.commit()
        db.refresh(new_user)

        print("\n✅ Пользователь успешно создан!")
        print(f"ID: {new_user.id}")
        print(f"UUID: {new_user.uuid}")
        print(f"Почта: {user_data.mail}")
        print("Теперь сотруднику можно выдать почту и пароль для входа.")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Ошибка при регистрации: {e}")
        sys.exit(1)
    finally:
        db.close()

def create_user():
    db: Session = SessionLocal()
    try:
        user_data = generate_user_data()
        create_user_db(user_data)

    except Exception as e:
        db.rollback()
        print(f"\n❌ Ошибка при регистрации: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    create_user()