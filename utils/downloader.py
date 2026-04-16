from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import asyncio
import yt_dlp
import logging

logger = logging.getLogger(__name__)


@dataclass
class DownloadResult:
    filepath: Path
    title: str
    filesize: int


class DownloaderError(Exception):
    pass


YT_OPTS_BASE = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "restrictfilenames": True,
    "retries": 3,
    "fragment_retries": 3,
}


def _get_format(fmt: str, quality: Optional[str]) -> str:
    if fmt == "mp3":
        return "bestaudio/best"
    if quality:
        return f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best"
    return "bv*+ba/b"


def download_video_sync(
    url: str,
    out_dir: Path,
    fmt: str = "mp4",
    quality: Optional[str] = None,
) -> DownloadResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    outtmpl = str(out_dir / "%(title).80s.%(ext)s")

    ydl_opts = {
        **YT_OPTS_BASE,
        "outtmpl": outtmpl,
        "format": _get_format(fmt, quality),
    }

    if fmt == "mp3":
        ydl_opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = Path(ydl.prepare_filename(info))

            if fmt == "mp3":
                filename = filename.with_suffix(".mp3")
            else:
                filename = filename.with_suffix(".mp4")

            if not filename.exists():
                filename = Path(ydl.prepare_filename(info))

            title = info.get("title") or "video"
            filesize = filename.stat().st_size
            return DownloadResult(filepath=filename, title=title, filesize=filesize)

    except yt_dlp.utils.DownloadError as e:
        logger.error(f"Download error: {e}")
        raise DownloaderError(f"Failed to download: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise DownloaderError(f"Unexpected error: {e}")


async def download_video(
    url: str,
    out_dir: Path,
    fmt: str = "mp4",
    quality: Optional[str] = None,
) -> DownloadResult:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None, download_video_sync, url, out_dir, fmt, quality
    )
