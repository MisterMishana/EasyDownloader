import logging
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest

logger = logging.getLogger(__name__)


async def safe_edit_text(message: Message, text: str, reply_markup=None, parse_mode: str = "HTML"):
    """Безопасное редактирование сообщения — игнорирует 'message is not modified'."""
    try:
        await message.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            logger.debug(f"Ignoring 'message not modified' error for message {message.message_id}")
        else:
            raise
