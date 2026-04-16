from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database.models.feedback_model import FeedbackModel


class FeedbackRepository:
    @classmethod
    async def create(cls, session: AsyncSession, user_id: int, feedback: str) -> FeedbackModel:
        feedback_model = FeedbackModel(
            user_id=user_id,
            feedback=feedback,
        )
        session.add(feedback_model)
        await session.flush()
        await session.refresh(feedback_model)
        return feedback_model

    @classmethod
    async def exists_by_user_id(cls, session: AsyncSession, user_id: int) -> bool:
        result = await session.execute(
            select(func.count(FeedbackModel.id)).where(FeedbackModel.user_id == user_id)
        )
        return result.scalar() > 0
