from aiogram import Router, types, F, Bot
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from services.content_service import ContentService
from datetime import datetime
import logging

from states import DownloadStates
from services import DownloadService
from services.download_service import (
    MAX_STD_API_BYTES,
    MAX_LOCAL_API_BYTES,
)
from keyboards import MenuKeyboard
from utils.safe_edit import safe_edit_text

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(F.data == "menu_download")
async def cmd_download(callback: types.CallbackQuery, state: FSMContext):
    """Главное меню → скачивание. Удаляем клаву, просим ссылку."""
    await state.set_state(DownloadStates.waiting_for_url)
    await safe_edit_text(callback.message, "📥 Отправьте ссылку на видео:")
    await callback.answer()


@router.message(DownloadStates.waiting_for_url, F.text)
async def on_url_received(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    download_service: DownloadService,
):
    """Пользователь отправил ссылку → показываем инфо + клавиатуру форматов."""
    url = message.text.strip()

    # Шаг 1: Базовая валидация (протокол, домен)
    valid, error_text = download_service.validate_url(url)
    if not valid:
        await message.answer(error_text)
        return

    # Шаг 2: Попытка получить информацию о видео через yt-dlp
    info = await download_service.get_video_info(url)
    if info is None:
        await message.answer(
            "❌ Не удалось получить информацию о видео.\n\n"
            "Возможные причины:\n"
            "• Ссылка недействительна или видео удалено\n"
            "• Видео заблокировано в вашем регионе\n"
            "• Это ссылка на канал/плейлист, а не на конкретное видео\n\n"
            "Попробуйте другую ссылку."
        )
        return

    # Всё ок — сохраняем данные
    await state.update_data(
        url=url,
        title=info.title,
        duration=info.duration,
        filesize_mp4=info.filesize_mp4,
        filesize_mp3=info.filesize_mp3,
    )

    # Проверяем размеры для предупреждений
    warning_mp4 = _check_file_size(info.filesize_mp4)
    warning_mp3 = _check_file_size(info.filesize_mp3)

    await state.set_state(DownloadStates.waiting_for_format)

    # Формируем сообщение
    duration_str = _format_duration(info.duration)
    size_mp4_str = _format_filesize(info.filesize_mp4)
    size_mp3_str = _format_filesize(info.filesize_mp3)

    message_text = (
        f"📹 <b>{info.title}</b>\n"
        f"⏱ Длительность: {duration_str}\n\n"
        f"📦 Примерные размеры:\n"
        f"🎬 MP4 (видео): {size_mp4_str}\n"
        f"🎵 MP3 (аудио): {size_mp3_str}"
    )

    warnings = []
    if warning_mp4:
        warnings.append(f"⚠️ MP4: {warning_mp4}")
    if warning_mp3:
        warnings.append(f"⚠️ MP3: {warning_mp3}")

    if warnings:
        message_text += "\n\n" + "\n\n".join(warnings)

    message_text += "\n\nВыберите формат:"

    await message.answer(
        message_text,
        reply_markup=download_service.build_format_keyboard(),
    )


@router.callback_query(DownloadStates.waiting_for_format, F.data.startswith("format:"))
async def on_format_selected(
    callback: types.CallbackQuery,
    state: FSMContext,
    download_service: DownloadService,
    session: AsyncSession,
    db_user_id: int,
):
    """Пользователь выбрал формат → MP3: сразу скачиваем, MP4: показываем качества."""
    fmt = callback.data.split(":")[1]

    await state.update_data(format=fmt)

    if fmt == "mp3":
        # Редактируем сообщение → "⏳ Скачиваю..."
        await safe_edit_text(callback.message, "⏳ Скачиваю аудио...")
        await callback.answer()
        await _do_download(callback, state, download_service, session, db_user_id)
        return

    # Для MP4 — показываем выбор качества
    data = await state.get_data()
    info_obj = await download_service.get_video_info(data["url"])
    if info_obj is None:
        await safe_edit_text(callback.message, "❌ Не удалось получить информацию о видео.")
        await state.clear()
        await callback.answer()
        return

    raw_info = await _get_raw_video_info(data["url"])

    await state.set_state(DownloadStates.waiting_for_quality)
    # Редактируем сообщение → клавиатура качества
    await safe_edit_text(
        callback.message,
        "Выберите качество:",
        reply_markup=download_service.build_quality_keyboard(info_obj.qualities, raw_info),
    )
    await callback.answer()


@router.callback_query(DownloadStates.waiting_for_quality, F.data.startswith("quality:"))
async def on_quality_selected(
    callback: types.CallbackQuery,
    state: FSMContext,
    download_service: DownloadService,
    session: AsyncSession,
    db_user_id: int,
):
    """Пользователь выбрал качество → скачиваем."""
    quality = callback.data.split(":")[1]
    await state.update_data(quality=quality)

    # Редактируем сообщение → "⏳ Скачиваю..."
    await safe_edit_text(callback.message, "⏳ Скачиваю...")
    await callback.answer()
    await _do_download(callback, state, download_service, session, db_user_id)


@router.callback_query(DownloadStates.waiting_for_quality, F.data == "menu_download")
async def on_quality_back(callback: types.CallbackQuery, state: FSMContext):
    """Кнопка «Назад» из выбора качества."""
    await state.set_state(DownloadStates.waiting_for_format)
    await safe_edit_text(
        callback.message,
        "Выберите формат:",
        reply_markup=DownloadService.build_format_keyboard(),
    )
    await callback.answer()


@router.message(DownloadStates.waiting_for_url, ~F.text)
async def on_invalid_input_url(message: types.Message):
    """Невалидный ввод при ожидании URL (стикеры, фото, голосовые и т.д.)."""
    await message.answer(
        "📥 Пожалуйста, отправьте **ссылку текстом**.\n\n"
        "Пример:\n"
        "• `https://youtube.com/watch?v=...`"
    )


@router.message(DownloadStates.waiting_for_format, ~F.text)
async def on_invalid_input_format(message: types.Message):
    """Невалидный ввод при ожидании формата."""
    await message.answer(
        "👆 Пожалуйста, нажмите одну из кнопок формата ниже:\n"
        "🎵 MP3 или 🎬 MP4"
    )


@router.message(DownloadStates.waiting_for_format, F.text)
async def on_text_while_format(message: types.Message):
    """Пользователь отправил текст вместо нажатия кнопки формата."""
    await message.answer(
        "👆 Пожалуйста, нажмите одну из кнопок формата ниже:\n"
        "🎵 MP3 или 🎬 MP4"
    )


@router.message(DownloadStates.waiting_for_quality, ~F.text)
async def on_invalid_input_quality(message: types.Message):
    """Невалидный ввод при ожидании качества."""
    await message.answer(
        "👆 Пожалуйста, нажмите одну из кнопок качества ниже.\n"
        "Или вернитесь к выбору формата кнопкой «↩️ Назад»."
    )


@router.message(DownloadStates.waiting_for_quality, F.text)
async def on_text_while_quality(message: types.Message):
    """Пользователь отправил текст вместо нажатия кнопки качества."""
    await message.answer(
        "👆 Пожалуйста, нажмите одну из кнопок качества ниже.\n"
        "Или вернитесь к выбору формата кнопкой «↩️ Назад»."
    )


@router.message(F.command.in_(["cancel"]))
async def cmd_cancel(message: types.Message, state: FSMContext):
    """Отмена текущего процесса."""
    await state.clear()
    await message.answer("🏠 Главное меню:", reply_markup=MenuKeyboard.build())


async def _do_download(
    callback: types.CallbackQuery,
    state: FSMContext,
    download_service: DownloadService,
    session: AsyncSession,
    db_user_id: int,
):
    """Основной процесс скачивания и отправки файла."""
    from services.content_service import ContentService  # ← Импортируем внутри функции или добавьте вверху файла
    
    bot = callback.bot
    data = await state.get_data()
    url = data["url"]
    fmt = data["format"]
    quality = data.get("quality")

    result = None
    try:
        result = await download_service.download(
            url=url,
            output_format=fmt,
            quality=quality,
            user_id=db_user_id,
        )

        if result is None or not result.success:
            await safe_edit_text(callback.message, "❌ Ошибка при скачивании. Попробуйте позже.")
            await state.clear()
            return

        # Редактируем "⏳" → "⏳ Загружаю файл..."
        try:
            await safe_edit_text(callback.message, "⏳ Загружаю файл в Telegram...")
        except Exception as e:
            logger.warning(f"Could not edit progress message: {e}")

        success, error_or_file_id = await download_service.send_file(
            bot=bot,
            chat_id=callback.message.chat.id,
            filepath=result.filepath,
            title=result.title,
            filesize=result.filesize,
        )

        if success:
            file_id = error_or_file_id

            # ✅ Сохраняем в БД через ContentService с правильными аргументами
            if session:
                await ContentService.save_to_db(
                    session=session,
                    user_id=db_user_id,      # ← Исправлено: user_id (не db_user_id)
                    file_id=file_id,
                    title=result.title,
                    format=fmt,               # ← Исправлено: format (не fmt)
                    quality=quality,
                    filesize=result.filesize,
                    url=url,
                )

            # Удаляем сообщение "⏳" и отправляем файл
            try:
                await callback.message.delete()
            except Exception as e:
                logger.warning(f"Could not delete progress message: {e}")

            # Формируем caption для файла
            size_str = _format_filesize(result.filesize)
            now = datetime.now().strftime("%d.%m.%Y %H:%M")

            quality_str = f"{quality}p" if quality else "стандарт"

            caption = (
                f"📹 {result.title}\n"
                f"📦 {fmt.upper()} ({quality_str}) • {size_str}\n"
                f"📅 {now}"
            )

            # Отправляем caption отдельным сообщением после файла
            await callback.message.answer(caption)

            logger.info(f"Downloaded: {result.title} ({fmt}, {quality}) by user {db_user_id}")
        else:
            await safe_edit_text(callback.message, error_or_file_id)
            
    except Exception as e:
        logger.error(f"Download failed for user {db_user_id}: {e}")
        try:
            await safe_edit_text(callback.message, "❌ Произошла ошибка при скачивании. Попробуйте позже.")
        except Exception:
            await callback.message.answer("❌ Произошла ошибка при скачивании. Попробуйте позже.")
    finally:
        await state.clear()
        # Удаляем временный файл
        try:
            if result and result.filepath and result.filepath.exists():
                result.filepath.unlink()
                logger.debug(f"Deleted temp file: {result.filepath}")
        except Exception as e:
            logger.warning(f"Could not delete temp file: {e}")


def _format_duration(seconds: int | None) -> str:
    """Форматирование длительности видео в ЧЧ:ММ:СС."""
    if seconds is None:
        return "неизвестно"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _format_filesize(size_bytes: int | None) -> str:
    """Форматирование размера файла в читаемый вид."""
    if size_bytes is None:
        return "неизвестно"

    for unit in ['Б', 'КБ', 'МБ', 'ГБ']:
        if size_bytes < 1024.0:
            if unit in ['МБ', 'ГБ']:
                return f"{size_bytes:.1f} {unit}"
            return f"{size_bytes:.0f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} ТБ"


def _check_file_size(filesize: int | None) -> str | None:
    """Проверка размера файла. Возвращает предупреждение или None."""
    from config import settings
    from services.download_service import MAX_STD_API_BYTES, MAX_OPTIMAL_BYTES, MAX_LOCAL_API_BYTES

    if filesize is None:
        return None

    has_local_api = settings.LOCAL_BOT_API_URL is not None

    if filesize > MAX_LOCAL_API_BYTES:
        return (
            "⛔ Файл слишком большой для отправки через Telegram (лимит 2 ГБ).\n"
            "Бот не сможет отправить это видео."
        )

    if filesize > MAX_OPTIMAL_BYTES and has_local_api:
        return (
            "⚠️ Файл больше 500 МБ. Отправка может занять 10+ минут или завершиться ошибкой.\n"
            "Рекомендуем выбрать меньшее качество."
        )

    if filesize > MAX_STD_API_BYTES and not has_local_api:
        return (
            "⚠️ Файл больше 50 МБ. Для отправки таких файлов нужен локальный Telegram Bot API Server.\n"
            "Если он не настроен, бот не сможет отправить это видео."
        )

    return None


async def _get_raw_video_info(url: str) -> dict | None:
    """Получение raw информации о видео из yt-dlp."""
    import asyncio
    from services.download_service import _get_info_sync

    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _get_info_sync, url)
