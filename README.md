## О приложении

Данное преложение представляет из себя сервер для
проекта "Газ Сервис".

### Сборка приложения

Если нужно удалить старый контейнер:
```shell
docker-compose down -v
```
Сборка нового
```shell
git clone ...
cd gas_backend
docker-compose up -d
```

### Для обновления зависиомостей

Это необходимо, если поменялся requirements.txt
```shell
docker-compose build --no-cache
docker-compose up -d
```

### Запуск контейнера

```shell
docker start fastapi-server
```

### Проверка работы сервера
```shell
curl http://localhost:8080
```