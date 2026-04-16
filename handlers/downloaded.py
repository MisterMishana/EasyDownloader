from aiogram import Router, types, F, Bot
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from services import ContentService

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(F.data == "menu_downloaded")
async def cmd_downloaded(
    callback: types.CallbackQuery,
    session: AsyncSession,
    content_service: ContentService,
    db_user_id: int,
):
    _, _, _, keyboard = await content_service.get_downloads_page(
        session, user_id=db_user_id, page=1,
    )

    if keyboard is None:
        await callback.message.answer("Вы ещё ничего не скачивали.")
        await callback.answer()
        return

    await callback.message.answer("📁 Ваши загрузки:", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("downloaded_page:"))
async def cb_pagination(
    callback: types.CallbackQuery,
    session: AsyncSession,
    content_service: ContentService,
    db_user_id: int,
):
    page = int(callback.data.split(":")[1])

    _, _, _, keyboard = await content_service.get_downloads_page(
        session, user_id=db_user_id, page=page,
    )

    await callback.message.edit_reply_markup(reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("file:"))
async def cb_send_video(
    callback: types.CallbackQuery,
    session: AsyncSession,
    content_service: ContentService,
    bot: Bot,
):
    content_id = callback.data.split(":", maxsplit=1)[1]

    content = await content_service.get_video_by_id(session, content_id=int(content_id))
    if content is None:
        await callback.answer("⚠️ Запись не найдена", show_alert=True)
        return

    success, error_or_caption = await content_service.send_video_by_file_id(
        bot=bot,
        chat_id=callback.message.chat.id,
        file_id=content.file_id,
        content=content,
    )

    if success:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer("✅ Файл отправлен!")
        logger.info(f"File {content.file_id} sent from history to user {callback.from_user.id}")
    else:
        # Файл недоступен — отправляем только описание + предупреждение + ссылку
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(
            f"{error_or_caption}\n\n"
            f"⚠️ <b>Файл больше не хранится на серверах Telegram.</b>\n"
            f"Скачайте видео заново по ссылке, чтобы получить файл:\n\n"
            f"🔗 {content.url}"
        )
        await callback.answer()
        logger.info(f"File {content.file_id} unavailable for user {callback.from_user.id}")
