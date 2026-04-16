from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH)


@dataclass
class Settings:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    LOCAL_BOT_API_URL: str | None = os.getenv("LOCAL_BOT_API_URL") or None
    EXTERNAL_BASE_URL: str | None = os.getenv("EXTERNAL_BASE_URL") or None
    FILE_SERVER_PORT: int = int(os.getenv("FILE_SERVER_PORT", "8088"))
    DOWNLOAD_DIR: Path = BASE_DIR / "downloads"
    MAX_STD_API_BYTES: int = 49 * 1024 * 1024

    # Для локального Telegram Bot API (Docker)
    TELEGRAM_API_ID: str = os.getenv("TELEGRAM_API_ID", "")
    TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")

    def __post_init__(self):
        # Переопределяем LOCAL_BOT_API_URL если переменная окружения пустая или пробелы
        if not self.LOCAL_BOT_API_URL or not self.LOCAL_BOT_API_URL.strip():
            self.LOCAL_BOT_API_URL = None


settings = Settings()
settings.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
