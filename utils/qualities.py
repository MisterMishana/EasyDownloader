from __future__ import annotations
from pathlib import Path
from typing import Optional
import asyncio
import yt_dlp
import logging

logger = logging.getLogger(__name__)


class DownloaderError(Exception):
    pass


YT_OPTS_INFO = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "skip_download": True,
}


def get_qualities_sync(url: str) -> list[str]:
    """Синхронно получает список доступных качеств для URL."""
    try:
        with yt_dlp.YoutubeDL(YT_OPTS_INFO) as ydl:
            info = ydl.extract_info(url, download=False)

            heights = set()
            for fmt in info.get("formats", []):
                h = fmt.get("height")
                if h:
                    heights.add(str(h))

            return sorted(heights, key=lambda x: int(x), reverse=True)

    except yt_dlp.utils.DownloadError as e:
        logger.error(f"Failed to fetch info: {e}")
        raise DownloaderError(f"Не удалось получить информацию о видео: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise DownloaderError(f"Неизвестная ошибка: {e}")


async def get_qualities(url: str) -> list[str]:
    """Асинхронно получает список доступных качеств для URL."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, get_qualities_sync, url)
