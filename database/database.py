import os

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

# Абсолютный путь к базе данных
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "easydownloader.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"


engine = create_async_engine(DATABASE_URL, echo=False)


async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def init_db() -> None:
    # Импортируем модели здесь, чтобы избежать кругового импорта
    from database.models import UserModel, ContentModel, FeedbackModel, SurveyModel  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
