import json
import os.path
from typing import List, Any

from app.utils.create_user import create_user_db, UserData

def parse_users_from_json_object(json_obj: Any) -> List[UserData]:
    """
    Принимает уже распарсенный JSON-объект (dict), а не путь к файлу.
    Ожидает структуру: {"users": [...]}, где каждый элемент имеет поля:
    email, password, name, surname, phone, address, status.

    Возвращает список объектов UserData.

    :param json_obj: dict (результат json.load/json.loads)
    :return: List[UserData]
    """
    if not isinstance(json_obj, dict):
        raise ValueError("Входной объект должен быть словарем (JSON-объектом).")

    users_data = json_obj.get("users")
    if not isinstance(users_data, list):
        raise ValueError('В JSON должен присутствовать ключ "users" со значением-списком.')

    result: List[UserData] = []

    for idx, user_raw in enumerate(users_data):
        if not isinstance(user_raw, dict):
            raise ValueError(f"Элемент списка users под индексом {idx} должен быть объектом.")

        # Получаем поля, делаем базовую валидацию на наличие
        required_fields = ["email", "password", "name", "surname", "phone", "address", "status"]
        for field in required_fields:
            if field not in user_raw:
                raise ValueError(f'Отсутствует обязательное поле "{field}" в элементе списка users (индекс {idx}).')

        mail = str(user_raw["email"]).strip()
        pwd = str(user_raw["password"]).strip()
        name = str(user_raw["name"]).strip()
        surname = str(user_raw["surname"]).strip()
        phone = str(user_raw["phone"]).strip()
        address = str(user_raw["address"]).strip()
        status = str(user_raw["status"]).strip().lower()

        # Дополнительная проверка статуса (operator / executor)
        if status not in ("operator", "executor"):
            raise ValueError(
                f'Недопустимое значение статуса "{status}" в элементе списка users (индекс {idx}). '
                f'Допустимы только "operator" или "executor".'
            )

        result.append(UserData(
            mail=mail,
            pwd=pwd,
            name=name,
            surname=surname,
            phone=phone,
            address=address,
            status=status
        ))

    return result

def create_test_users(file_path: str) -> None:

    if not os.path.exists(file_path):
        print(f'[ERROR] Path "{file_path}" is not existed!')
        return

    if not os.path.isfile(file_path):
        print(f'[ERROR] Path "{file_path}" is not file!')
        return

    with open(file_path, "r", encoding="utf-8") as f:
        json_data = json.load(f)

    users_list = parse_users_from_json_object(json_data)

    for u in users_list:
        print(f"Создаём пользователя: {u.mail}, статус: {u.status}")
        create_user_db(u)

if __name__ == '__main__':

    JSON_PATH: str = "test/users.json"
    create_test_users(JSON_PATH)