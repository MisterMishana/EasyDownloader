from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, Update
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from database.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class UserMiddleware(BaseMiddleware):
    """
    Middleware для автоматической регистрации пользователя.
    Добавляет 'user_id' (DB key) и 'user' (UserModel) в контекст хендлера.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        session: AsyncSession = data.get("session")
        if session is None:
            logger.warning("UserMiddleware: session is None, skipping")
            return await handler(event, data)

        # Извлекаем пользователя из события
        user = None
        
        # aiogram 3.x может передавать Update или напрямую Message/CallbackQuery
        if isinstance(event, Update):
            # Извлекаем из Update
            if event.message:
                user = event.message.from_user
            elif event.callback_query:
                user = event.callback_query.from_user
            elif event.edited_message:
                user = event.edited_message.from_user
        elif isinstance(event, (Message, CallbackQuery)):
            user = event.from_user
        elif hasattr(event, 'from_user'):
            user = event.from_user

        if user is None or user.id is None:
            event_type = type(event).__name__
            logger.warning(f"UserMiddleware: user is None, event type: {event_type}")
            return await handler(event, data)

        # Регистрируем или получаем существующего пользователя
        try:
            db_user = await UserRepository.create_or_get(
                session, user.id, user.username, user.first_name
            )
            data["db_user_id"] = db_user.id
            data["user"] = db_user
            logger.debug(f"User registered: id={db_user.id}, telegram_id={user.id}")
        except Exception as e:
            logger.error(f"UserMiddleware error: {e}", exc_info=True)

        return await handler(event, data)
