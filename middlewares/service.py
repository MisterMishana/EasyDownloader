from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from services import DownloadService, ContentService, FeedbackService, SurveyService


class ServiceMiddleware(BaseMiddleware):
    """Middleware для инъекции сервисов в хендлеры."""
    
    def __init__(self):
        self.download_service = DownloadService()
        self.content_service = ContentService()
        self.feedback_service = FeedbackService()
        self.survey_service = SurveyService()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        data["download_service"] = self.download_service
        data["content_service"] = self.content_service
        data["feedback_service"] = self.feedback_service
        data["survey_service"] = self.survey_service
        return await handler(event, data)
