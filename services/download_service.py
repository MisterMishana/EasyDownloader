from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
import logging

from config import settings
from utils.downloader import download_video as fetch_video, DownloadResult as FetchResult, DownloaderError
from utils.qualities import get_qualities
from database.repositories.content_repository import ContentRepository
from keyboards.formats import FORMAT_KEYBOARD
from keyboards.qualities import build_qualities_keyboard

logger = logging.getLogger(__name__)

# Константы размеров
MAX_STD_API_BYTES = 49 * 1024 * 1024  # ~50 МБ (стандартный API)
MAX_OPTIMAL_BYTES = 500 * 1024 * 1024  # 500 МБ (оптимально для стабильной отправки)
MAX_LOCAL_API_BYTES = 2048 * 1024 * 1024  # 2 ГБ (локальный Bot API Server)


@dataclass
class DownloadResult:
    """Результат скачивания."""
    filepath: Path
    title: str
    filesize: int
    file_id: Optional[str] = None
    success: bool = True


class DownloadService:
    """
    Сервис для скачивания видео/аудио.
    Объединяет: клавиатуры, скачивание, запись в БД, отправку файлов.
    """

    @staticmethod
    def validate_url(url: str) -> tuple[bool, str]:
        """Валидация URL."""
        if not url or not url.strip():
            return False, "❌ Ссылка не может быть пустой."

        url = url.strip()
        
        # Проверка протокола
        if not (url.startswith("http://") or url.startswith("https://")):
            return False, "❌ Ссылка должна начинаться с http:// или https://"

        # Проверка допустимых доменов
        allowed_domains = [
            "youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com",
            "vk.com", "www.vk.com", "vk.ru", "www.vk.ru", "m.vk.com", "m.vk.ru",
            "vkvideo.ru", "www.vkvideo.ru",
        ]
        
        domain_valid = any(domain in url.lower() for domain in allowed_domains)
        if not domain_valid:
            return False, (
                "❌ Поддерживаются только YouTube и VK Video.\n\n"
                "Примеры ссылок:\n"
                "• YouTube: https://youtube.com/watch?v=...\n"
                "• VK Video: https://vk.com/video-..."
            )

        return True, ""

    @staticmethod
    async def get_video_info(url: str) -> Optional[VideoInfo]:
        """Получение информации о видео через yt-dlp."""
        try:
            loop = asyncio.get_running_loop()
            info = await loop.run_in_executor(None, _get_info_sync, url)
            if info:
                # Оцениваем размеры для обоих форматов
                mp4_size = _estimate_filesize(info, fmt="mp4")
                mp3_size = _estimate_filesize(info, fmt="mp3")
                
                return VideoInfo(
                    title=info.get("title", "video"),
                    duration=info.get("duration"),
                    qualities=_extract_heights(info),
                    filesize_mp4=mp4_size,
                    filesize_mp3=mp3_size,
                )
            return None
        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
            return None

    @staticmethod
    def build_format_keyboard() -> InlineKeyboardMarkup:
        """Клавиатура выбора формата."""
        return FORMAT_KEYBOARD

    @staticmethod
    def build_quality_keyboard(
        qualities: list[str],
        raw_info: Optional[dict] = None,
    ) -> InlineKeyboardMarkup:
        """Клавиатура выбора качества."""
        return build_qualities_keyboard(qualities, raw_info)

    @staticmethod
    async def download(
        url: str,
        output_format: str = "mp4",
        quality: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Optional[DownloadResult]:
        """
        Скачивание видео/аудио.
        output_format: 'mp4' или 'mp3'
        quality: например '1080', '720' и т.д.
        """
        try:
            fmt = output_format.lower()
            quality_param = quality if fmt == "mp4" else None
            
            result: FetchResult = await fetch_video(
                url=url,
                out_dir=settings.DOWNLOAD_DIR,
                fmt=fmt,
                quality=quality_param,
            )
            
            return DownloadResult(
                filepath=result.filepath,
                title=result.title,
                filesize=result.filesize,
                success=True,
            )
        except DownloaderError as e:
            logger.error(f"Download failed: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during download: {e}")
            return None
    @staticmethod
    async def send_file(
        bot: Bot,
        chat_id: int,
        filepath: Path,
        title: str,
        filesize: int,
        max_retries: int = 3,
    ) -> tuple[bool, str]:
        """
        Отправка скачанного файла пользователю с детальным логированием.
        """
        import asyncio
        import time
        from aiogram.types import FSInputFile
        
        last_error = None
        file_path = filepath.resolve()
        
        # 🔹 Базовые проверки
        if not file_path.exists():
            logger.error(f"❌ File not found: {file_path}")
            return False, "❌ Файл не найден на диске"
        
        is_local = getattr(bot.session.api, 'is_local', False)
        max_size = MAX_LOCAL_API_BYTES if is_local else MAX_STD_API_BYTES
        
        if filesize > max_size:
            limit_mb = max_size // (1024 * 1024)
            actual_mb = filesize // (1024 * 1024)
            logger.warning(f"❌ File too large: {actual_mb} MB > {limit_mb} MB")
            return False, f"❌ Файл слишком большой ({actual_mb} МБ > {limit_mb} МБ)"

        # 🔹 Логирование сессии (для отладки)
        session_timeout = getattr(bot.session, 'timeout', 'unknown')
        logger.info(f"🔍 Session config: is_local={is_local}, timeout={session_timeout}")

        for attempt in range(1, max_retries + 1):
            try:
                # 🚀 СТАРТ ОТПРАВКИ
                start_time = time.time()
                file_size_mb = filesize / (1024 * 1024)
                logger.info(f"📤 [{attempt}/{max_retries}] START: {filepath.name} | {file_size_mb:.2f} MB | chat_id={chat_id}")
                
                safe_caption = title.replace("<", "").replace(">", "").replace("&", "").replace("|", "")
                input_file = FSInputFile(path=str(file_path), filename=filepath.name)

                # 📡 Отправка
                if filepath.suffix.lower() == ".mp3":
                    logger.info(f"⬆️ Sending as audio...")
                    msg = await bot.send_audio(
                        chat_id=chat_id,
                        audio=input_file,
                        caption=safe_caption,
                    )
                    file_id = msg.audio.file_id
                    file_type = "audio"
                else:
                    logger.info(f"⬆️ Sending as document...")
                    msg = await bot.send_document(
                        chat_id=chat_id,
                        document=input_file,
                        caption=safe_caption,
                    )
                    file_id = msg.document.file_id
                    file_type = "document"

                # ✅ УСПЕШНО
                elapsed = time.time() - start_time
                speed_mbps = (filesize / 1024 / 1024) / elapsed * 8 if elapsed > 0 else 0
                logger.info(
                    f"✅ SUCCESS: {filepath.name} | "
                    f"Time: {elapsed:.1f}s | "
                    f"Speed: {speed_mbps:.2f} Mbps | "
                    f"Type: {file_type} | "
                    f"file_id: {file_id}"
                )
                return True, file_id

            except Exception as e:
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                last_error = f"{type(e).__name__}: {str(e)}"
                
                # ❌ ОШИБКА
                logger.warning(
                    f"⚠️ FAILED [{attempt}/{max_retries}]: {filepath.name} | "
                    f"Elapsed: {elapsed:.1f}s | "
                    f"Error: {last_error}"
                )
                
                # 🔍 Детали для частых ошибок
                if "ServerDisconnected" in last_error:
                    logger.error("💡 Hint: Local Bot API server may have crashed. Check docker logs.")
                elif "timeout" in last_error.lower():
                    logger.error("💡 Hint: Increase timeout in AiohttpSession (current: {session_timeout})")
                elif "Unsupported URL protocol" in last_error:
                    logger.error("💡 Hint: Check is_local=True and file path format for Docker")
                
                if attempt < max_retries:
                    wait_time = 2 ** attempt
                    logger.info(f"🔄 Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)

        # 🔴 ВСЕ ПОПЫТКИ ИСЧЕРПАНЫ
        logger.error(f"❌ FINAL FAIL: {filepath.name} after {max_retries} attempts | Last error: {last_error}")
        return False, f"❌ Ошибка отправки после {max_retries} попыток: {last_error}"


@dataclass
class VideoInfo:
    """Информация о видео."""
    title: str
    duration: Optional[int]
    qualities: list[str]
    filesize_mp4: Optional[int] = None  #预估 размер для MP4
    filesize_mp3: Optional[int] = None  #预估 размер для MP3


def _extract_heights(info: dict) -> list[str]:
    """Извлечение доступных качеств из информации о видео."""
    STANDARD_QUALITIES = {"1080", "720", "480", "360", "240", "144"}
    
    heights = set()
    for fmt in info.get("formats", []):
        h = fmt.get("height")
        if h:
            heights.add(str(h))
    
    # Фильтруем только стандартные качества, которые есть в видео
    available = sorted(
        [q for q in STANDARD_QUALITIES if q in heights],
        key=lambda x: int(x),
        reverse=True,
    )
    
    return available


def _estimate_filesize(info: dict, fmt: str = "mp4") -> Optional[int]:
    """
   预估文件大小 для указанного формата.
    
    fmt: 'mp4' или 'mp3'
    """
    formats = info.get("formats", [])
    if not formats:
        return None
    
    if fmt == "mp3":
        # Для MP3: ищем лучший аудио-поток
        audio_formats = [f for f in formats if f.get("acodec") and f.get("vcodec") == "none"]
        if audio_formats:
            # Берём самый высокий битрейт
            best_audio = max(audio_formats, key=lambda f: f.get("abr", 0))
            if best_audio.get("filesize"):
                return best_audio["filesize"]
            if best_audio.get("filesize_approx"):
                return best_audio["filesize_approx"]
            # Оцениваем по битрейту и длительности
            duration = info.get("duration")
            abr = best_audio.get("abr", 128)  # kbps
            if duration:
                return int((abr * 1000 * duration) / 8)  # kbps → байты
        return None
    
    else:  # mp4
        # Для MP4: пробуем получить из requested_formats (если yt-dlp уже выбрал)
        if info.get("requested_formats"):
            total_size = sum(
                f.get("filesize") or f.get("filesize_approx", 0)
                for f in info["requested_formats"]
            )
            if total_size > 0:
                return total_size

        # Ищем лучший видео+аудио формат
        best = info.get("best")
        if best:
            if best.get("filesize"):
                return best["filesize"]
            if best.get("filesize_approx"):
                return best["filesize_approx"]
        
        # Оцениваем по битрейту
        duration = info.get("duration")
        bitrate = info.get("bitrate") or info.get("tbr")
        if duration and bitrate:
            return int((bitrate * 1000 * duration) / 8)

        return None


def _estimate_quality_size(info: dict, quality: str) -> Optional[int]:
    """
   预估指定质量的文件大小.

    quality: '1080', '720', '480' и т.д.
    """
    formats = info.get("formats") or []
    if not formats:
        return None

    quality_int = int(quality) if quality else None
    if quality_int is None:
        return None

    # Ищем видео с нужной высотой
    matching = [
        f for f in formats
        if f.get("height") == quality_int and f.get("vcodec") != "none"
    ]

    if not matching:
        return None

    # Берём лучший по битрейту
    best = max(matching, key=lambda f: f.get("tbr") or 0)

    # Пробуем получить точный размер
    if best.get("filesize"):
        return best["filesize"]
    if best.get("filesize_approx"):
        return best["filesize_approx"]

    # Оцениваем: видео + аудио
    duration = info.get("duration")
    if not duration:
        return None
        
    vbr = best.get("tbr") or 0  # kbps

    # Ищем аудио-поток
    audio_formats = [f for f in formats if f.get("acodec") and f.get("vcodec") == "none"]
    abr = 128  # default
    if audio_formats:
        abr = max((f.get("abr") or 128) for f in audio_formats)

    # (видео + аудио) битрейт * длительность / 8 = байты
    try:
        return int(((vbr + abr) * 1000 * duration) / 8)
    except (TypeError, ValueError):
        return None


def _format_bytes(size_bytes: int) -> str:
    """Форматирование размера файла в читаемый вид."""
    for unit in ['Б', 'КБ', 'МБ', 'ГБ']:
        if size_bytes < 1024.0:
            if unit in ['МБ', 'ГБ']:
                return f"{size_bytes:.1f} {unit}"
            return f"{size_bytes:.0f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} ТБ"


def _get_info_sync(url: str) -> Optional[dict]:
    """Синхронное получение информации о видео (для run_in_executor)."""
    import yt_dlp
    
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)
    except Exception as e:
        logger.error(f"yt-dlp info extraction error: {e}")
        return None
