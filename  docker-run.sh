#!/bin/bash

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Запуск FastAPI сервера в Docker контейнере${NC}"

# Проверка наличия docker и docker-compose
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker не установлен. Установите Docker сначала.${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${YELLOW}⚠️  docker-compose не найден, пробуем использовать docker compose${NC}"
    DOCKER_COMPOSE="docker compose"
else
    DOCKER_COMPOSE="docker-compose"
fi

# Проверка наличия файла requirements.txt
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}❌ Файл requirements.txt не найден!${NC}"
    exit 1
fi

# Проверка наличия директории с кодом
if [ ! -d "app" ]; then
    echo -e "${RED}❌ Директория app не найдена!${NC}"
    exit 1
fi

if [ ! -f "app/main.py" ]; then
    echo -e "${RED}❌ Файл app/main.py не найден!${NC}"
    exit 1
fi

# Остановка и удаление старого контейнера при необходимости
if docker ps -a --format '{{.Names}}' | grep -q "fastapi-server"; then
    echo -e "${YELLOW}🔄 Остановка старого контейнера...${NC}"
    docker stop fastapi-server 2>/dev/null
    docker rm fastapi-server 2>/dev/null
fi

# Сборка образа
echo -e "${GREEN}📦 Сборка Docker образа...${NC}"
$DOCKER_COMPOSE build

# Запуск контейнера
echo -e "${GREEN}▶️  Запуск контейнера...${NC}"
$DOCKER_COMPOSE up -d

# Проверка статуса
sleep 2
if docker ps --format '{{.Names}}' | grep -q "fastapi-server"; then
    echo -e "${GREEN}✅ Контейнер успешно запущен!${NC}"
    echo -e "${GREEN}📍 Сервер доступен по адресу: http://localhost:8080${NC}"
    echo -e "${YELLOW}📋 Логи контейнера:${NC}"
    docker logs fastapi-server --tail 10
else
    echo -e "${RED}❌ Ошибка запуска контейнера!${NC}"
    echo -e "${YELLOW}📋 Логи ошибки:${NC}"
    $DOCKER_COMPOSE logs
    exit 1
fi

# Информация о работе с контейнером
echo -e "\n${GREEN}📌 Полезные команды:${NC}"
echo -e "  ${YELLOW}Просмотр логов:${NC} docker logs -f fastapi-server"
echo -e "  ${YELLOW}Остановка:${NC} docker stop fastapi-server"
echo -e "  ${YELLOW}Перезапуск:${NC} docker restart fastapi-server"
echo -e "  ${YELLOW}Вход в контейнер:${NC} docker exec -it fastapi-server /bin/bash"
echo -e "  ${YELLOW}Пересборка:${NC} $DOCKER_COMPOSE up -d --build"