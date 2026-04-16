from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from database.repositories.feedback_repository import FeedbackRepository

logger = logging.getLogger(__name__)


class FeedbackService:
    """Сервис для работы с отзывами."""

    @staticmethod
    async def has_completed_feedback(user_id: int, session: AsyncSession) -> bool:
        """Проверяет, оставлял ли пользователь отзыв."""
        try:
            return await FeedbackRepository.exists_by_user_id(session, user_id)
        except Exception as e:
            logger.error(f"Error checking feedback status: {e}")
            return False

    @staticmethod
    async def save_feedback(
        user_id: int,
        session: AsyncSession,
        feedback_text: str,
    ) -> bool:
        """Сохраняет отзыв в БД."""
        try:
            await FeedbackRepository.create(session, user_id, feedback_text)
            await session.commit()
            return True
        except Exception as e:
            logger.error(f"Error saving feedback: {e}")
            return False
