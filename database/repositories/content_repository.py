from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from database.models.content_model import ContentModel


class ContentRepository:
    @classmethod
    async def get_by_id(cls, session: AsyncSession, content_id: int) -> Optional[ContentModel]:
        """Получение записи по ID."""
        result = await session.execute(
            select(ContentModel).where(ContentModel.id == content_id)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_file_id_and_user_id(
        cls, session: AsyncSession, file_id: str, user_id: int
    ) -> Optional[ContentModel]:
        result = await session.execute(
            select(ContentModel).where(
                ContentModel.file_id == file_id,
                ContentModel.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def create(
        cls,
        session: AsyncSession,
        file_id: str,
        name: str,
        user_id: int,
        format: str,
        quality: str | None,
        url: str,
        file_size: int,
    ) -> ContentModel:
        content = ContentModel(
            file_id=file_id,
            name=name,
            user_id=user_id,
            format=format,
            quality=quality,
            url=url,
            file_size=file_size,
        )
        session.add(content)
        await session.flush()
        await session.refresh(content)
        return content

    @classmethod
    async def list_by_user_id(
        cls,
        session: AsyncSession,
        user_id: int,
        page: int = 1,
        per_page: int = 7,
    ) -> tuple[list[ContentModel], int]:
        offset = (page - 1) * per_page

        count_result = await session.execute(
            select(func.count(ContentModel.id)).where(ContentModel.user_id == user_id)
        )
        total = count_result.scalar() or 0

        result = await session.execute(
            select(ContentModel)
            .where(ContentModel.user_id == user_id)
            .order_by(ContentModel.created_at.desc())
            .offset(offset)
            .limit(per_page)
        )
        items = list(result.scalars().all())
        return items, total

    @classmethod
    async def count_by_user_id(cls, session: AsyncSession, user_id: int) -> int:
        result = await session.execute(
            select(func.count(ContentModel.id)).where(ContentModel.user_id == user_id)
        )
        return result.scalar() or 0

    @classmethod
    async def get_file(cls, session: AsyncSession, file_id: str) -> Optional[ContentModel]:
        result = await session.execute(
            select(ContentModel).where(ContentModel.file_id == file_id)
        )
        return result.scalar_one_or_none()
