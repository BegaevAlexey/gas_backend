import requests
import json

# Конфигурация
BASE_URL = "http://localhost:8000"
API_ENDPOINT = "/api/order/update/operator/11"
TEST_UUID = "808d542f-f3ac-4da5-b119-d053816c35e3"  # Замените на реальный UUID
TEST_ORDER_STATUS = 1

def test_api():
    """Простой тест API"""

    url = f"{BASE_URL}{API_ENDPOINT}"
    payload = {
        "uuid": TEST_UUID,

        "creator_name": "Иван",
        "creator_surname": "Петров",
        "customer_name": "Alexey",
        "customer_address": "Lenina, 35",
        "customer_phone": "89291046750",

        "agent_name": "Ivan",
        "executor_id": 4,

        "type_work_id": 3,
        "order_status_id": TEST_ORDER_STATUS,

        "price": 12000.0,
        "costs": 8500.0,
    }
    headers = {"Content-Type": "application/json"}

    print(f"📤 Запрос к: {url}")
    print(f"📤 Данные: {json.dumps(payload, indent=2)}")
    print("-" * 50)

    try:
        response = requests.post(url, json=payload, headers=headers)

        print(f"📥 Статус: {response.status_code}")
        print(f"📥 Ответ:")

        try:
            data = response.json()
            print(json.dumps(data, indent=2, ensure_ascii=False))

            if response.status_code == 200:
                print(f"\n✅ Успешно!")
            else:
                print(f"\n❌ Ошибка: {data.get('detail', 'Неизвестная ошибка')}")

        except:
            print(response.text)

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    test_api()