import requests
import json

# Конфигурация
BASE_URL = "http://localhost:8000"
API_ENDPOINT = "/api/order/list/executor"
TEST_UUID = "a0b53cd2-613d-44ca-b2d8-836ab2834cbc"  # Замените на реальный UUID


def test_api():
    """Простой тест API"""

    url = f"{BASE_URL}{API_ENDPOINT}"
    payload = {"uuid": TEST_UUID}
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
                print(f"\n✅ Успешно! Получено заявок: {len(data.get('orders', []))}")
            else:
                print(f"\n❌ Ошибка: {data.get('detail', 'Неизвестная ошибка')}")

        except:
            print(response.text)

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    test_api()