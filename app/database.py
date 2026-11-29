"""Conexão com o banco de dados (SQLAlchemy)."""
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

# check_same_thread=False: o FastAPI pode atender a requisição em outra thread.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Classe base de todos os modelos (tabelas)."""


def get_db() -> Iterator[Session]:
    """Dependência do FastAPI: abre uma sessão por requisição e sempre a fecha."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
