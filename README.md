## О приложении

Данное преложение представляет из себя сервер для
проекта "Газ Сервис".

### Сборка приложения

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

### Проверка работы сервера
```shell
curl http://localhost:8080
```