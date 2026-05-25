from collections.abc import Generator

from sqlmodel import Session, create_engine

from app.core.config import get_settings


settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    pool_pre_ping=settings.db_pool_pre_ping,
)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
