"""Gerenciamento de engine e sessões SQLAlchemy."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe base para todos os modelos ORM."""


_engine = None
_session_factory = None


def get_engine():
    """Cria ou retorna a engine SQLAlchemy configurada."""
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.normalized_database_url
        connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
        _engine = create_engine(db_url, pool_pre_ping=True, connect_args=connect_args)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Cria ou retorna a fábrica de sessões."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)
    return _session_factory


def reset_db_cache() -> None:
    """Limpa engine e factory em cache (usado em testes)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """Dependência FastAPI que fornece uma sessão de banco por requisição."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
