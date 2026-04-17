from __future__ import annotations
from pathlib import Path
from typing import Optional, Tuple, List
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from config import settings
from database.repositories.content_repository import ContentRepository
from database.models.content_model import ContentModel

logger = logging.getLogger(__name__)


class ContentService:
    """Сервис для управления контентом и историей скачиваний."""

  
    @staticmethod
    async def create(session: AsyncSession, **kwargs):
        item = ContentModel(**kwargs)
        session.add(item)
        await session.commit()  
        await session.refresh(item) 
        return item
    @staticmethod
    async def get_video_by_id(session: AsyncSession, content_id: int) -> Optional[ContentModel]:
        """Получение записи по ID."""
        try:
            return await ContentRepository.get_by_id(session, content_id)
        except Exception as e:
            logger.error(f"Error getting video by id: {e}")
            return None

    @staticmethod
    async def get_video_by_file_id(session: AsyncSession, file_id: str) -> Optional[ContentModel]:
        """Получение записи по file_id."""
        try:
            return await ContentRepository.get_by_file_id(session, file_id)
        except Exception as e:
            logger.error(f"Error getting video by file_id: {e}")
            return None

    @staticmethod
    async def get_downloads_page(
        session: AsyncSession,
        user_id: int,
        page: int = 1,
        per_page: int = 7,
    ) -> Tuple[List[ContentModel], int, int, Optional[InlineKeyboardMarkup]]:
        """
        Получение страницы истории скачиваний.
        Возвращает: (items, total, page, keyboard)
        """
        try:
            items, total = await ContentRepository.list_by_user_id(
                session, user_id, page=page, per_page=per_page
            )

            if not items:
                return [], total, page, None

            keyboard = _build_history_keyboard(items, page, total, per_page)
            return items, total, page, keyboard
        except Exception as e:
            logger.error(f"Error getting downloads page: {e}")
            return [], 0, page, None

    @staticmethod
    async def get_video_by_file_id(
        session: AsyncSession,
        file_id: str,
    ) -> Optional[ContentModel]:
        """Получение записи о видео по file_id."""
        try:
            return await ContentRepository.get_file(session, file_id)
        except Exception as e:
            logger.error(f"Error getting video by file_id: {e}")
            return None

    @staticmethod
    async def send_video_by_file_id(
        bot: Bot,
        chat_id: int,
        file_id: str,
        content: ContentModel,
    ) -> Tuple[bool, str]:
        """
        Отправка видео по file_id из БД.
        Возвращает: (success, error_text)
        """
        # Формируем caption заранее
        quality_str = f" ({content.quality}p)" if content.quality else ""
        size_str = _format_filesize(content.file_size)
        date_str = content.created_at.strftime("%d.%m.%Y %H:%M") if content.created_at else "??"

        url = content.url
        if "youtube.com" in url or "youtu.be" in url:
            source = "YouTube"
        elif "vk.com" in url or "vk.ru" in url:
            source = "VK Video"
        else:
            source = "Видеохостинг"

        caption = (
            f"📹 {content.name}\n"
            f"📦 {content.format.upper()}{quality_str} • {size_str}\n"
            f"🌐 {source} • {date_str}"
        )

        # Проверяем, доступен ли файл
        try:
            await bot.get_file(file_id)
        except Exception:
            return False, caption

        # Файл доступен — отправляем
        try:
            await bot.send_document(
                chat_id=chat_id,
                document=file_id,
                caption=caption,
            )
            return True, ""
        except Exception as e:
            logger.error(f"Error sending video by file_id: {e}")
            return False, caption


def _build_history_keyboard(
    items: List[ContentModel],
    page: int,
    total: int,
    per_page: int,
) -> InlineKeyboardMarkup:
    """Построение клавиатуры истории скачиваний."""
    buttons = []

    # Кнопки для каждого файла — дата в начале
    for item in items:
        # Форматируем дату
        date_str = item.created_at.strftime("%d.%m.%Y") if item.created_at else "??"

        # Обрезаем название до 35 символов
        display_name = item.name[:35] + "..." if len(item.name) > 35 else item.name

        # Формируем подпись: дата + формат + качество
        fmt = item.format.upper()
        quality_str = f" ({item.quality}p)" if item.quality else ""
        size_str = _format_filesize(item.file_size)

        label = f"📅 {date_str} — {display_name}"
        subtext = f"{fmt}{quality_str} • {size_str}"
        full_label = f"{label} | {subtext}"

        buttons.append([
            InlineKeyboardButton(
                text=full_label,
                callback_data=f"file:{item.id}",
            )
        ])

    # Пагинация
    total_pages = (total + per_page - 1) // per_page
    nav_buttons = []

    if page > 1:
        nav_buttons.append(
            InlineKeyboardButton(text="⬅️", callback_data=f"downloaded_page:{page - 1}")
        )

    nav_buttons.append(
        InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="noop")
    )

    if page < total_pages:
        nav_buttons.append(
            InlineKeyboardButton(text="➡️", callback_data=f"downloaded_page:{page + 1}")
        )

    if nav_buttons:
        buttons.append(nav_buttons)

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _format_filesize(size_bytes: int | None) -> str:
    """Форматирование размера файла в читаемый вид."""
    if size_bytes is None:
        return "??"
    mb = size_bytes / (1024 * 1024)
    if mb >= 1024:
        return f"{mb / 1024:.1f} ГБ"
    return f"{mb:.0f} МБ"
