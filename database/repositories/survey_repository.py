from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database.models.survey_model import SurveyModel


class SurveyRepository:
    @classmethod
    async def create(
        cls, session: AsyncSession, user_id: int,
        q1: str, q2: str, q3: str, q4: str, q5: str, q6: str | None = None
    ) -> SurveyModel:
        survey = SurveyModel(
            user_id=user_id,
            q1=q1,
            q2=q2,
            q3=q3,
            q4=q4,
            q5=q5,
            q6=q6,
        )
        session.add(survey)
        await session.flush()
        await session.refresh(survey)
        return survey

    @classmethod
    async def exists_by_user_id(cls, session: AsyncSession, user_id: int) -> bool:
        result = await session.execute(
            select(func.count(SurveyModel.id)).where(SurveyModel.user_id == user_id)
        )
        return result.scalar() > 0
