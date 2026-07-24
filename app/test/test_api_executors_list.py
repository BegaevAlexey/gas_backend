import requests
import json

# Конфигурация
BASE_URL = "http://localhost:8000"
API_ENDPOINT = "/api/executor/list"
TEST_UUID = "808d542f-f3ac-4da5-b119-d053816c35e3"  # Замените на реальный UUID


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
                print(f"\n✅ Успешно! Получено исполнителей: {len(data.get('executors', []))}")
            else:
                print(f"\n❌ Ошибка: {data.get('detail', 'Неизвестная ошибка')}")

        except:
            print(response.text)

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    test_api()