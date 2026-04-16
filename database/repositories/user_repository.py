from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from database.models.user_model import UserModel


class UserRepository:
    @classmethod
    async def create_or_get(
        cls, session: AsyncSession, telegram_id: int, username: str | None = None, first_name: str | None = None
    ) -> UserModel:
        existing = await cls.get_by_telegram_id(session, telegram_id)
        if existing:
            return existing

        user = UserModel(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
        )
        session.add(user)
        await session.flush()
        await session.refresh(user)
        return user

    @classmethod
    async def get_by_telegram_id(cls, session: AsyncSession, telegram_id: int) -> Optional[UserModel]:
        result = await session.execute(
            select(UserModel).where(UserModel.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()
