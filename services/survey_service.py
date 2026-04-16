from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from database.repositories.survey_repository import SurveyRepository

logger = logging.getLogger(__name__)


class SurveyService:
    """Сервис для работы с опросами."""

    @staticmethod
    async def has_completed_survey(user_id: int, session: AsyncSession) -> bool:
        """Проверяет, проходил ли пользователь опрос."""
        try:
            return await SurveyRepository.exists_by_user_id(session, user_id)
        except Exception as e:
            logger.error(f"Error checking survey status: {e}")
            return False

    @staticmethod
    async def save_survey(
        user_id: int,
        session: AsyncSession,
        q1: str,
        q2: str,
        q3: str,
        q4: str,
        q5: str,
        q6: str | None = None,
    ) -> bool:
        """Сохраняет результаты опроса в БД."""
        try:
            await SurveyRepository.create(session, user_id, q1, q2, q3, q4, q5, q6)
            await session.commit()
            return True
        except Exception as e:
            logger.error(f"Error saving survey: {e}")
            return False
