from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

USER_NAME: str = 'admin'
PASSWORD: str = 'bRE>!bE1XLb#V369'
DB_NAME: str = 'gas_si'

# Параметры подключения к PostgreSQL (можно вынести в .env файл)
#DATABASE_URL = os.getenv("DATABASE_URL", f"postgresql://{USER_NAME}:{PASSWORD}@postgres_db:5432/{DB_NAME}")
# для отладки
DATABASE_URL = os.getenv("DATABASE_URL", f"postgresql://{USER_NAME}:{PASSWORD}@localhost:5432/{DB_NAME}")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()