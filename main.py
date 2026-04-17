import asyncio
import logging
import os
from pathlib import Path
from aiohttp import web

# Добавляем FFmpeg в PATH
FFMPEG_PATH = r"C:\Users\user\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin"
if FFMPEG_PATH not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_PATH + os.pathsep + os.environ.get("PATH", "")

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message

from config import settings
from middlewares import DatabaseMiddleware, ServiceMiddleware, UserMiddleware
from handlers import download_router, downloaded_router, feedback_router, survey_router
from keyboards import MenuKeyboard

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("tgbot")


async def start_handler(msg: Message):
    await msg.answer(
        "🤖 **EasyDownloader Bot**\n\n"
        "Бот для скачивания видео по ссылке.\n\n"
        "Выберите действие:",
        reply_markup=MenuKeyboard.build(),
        parse_mode="Markdown",
    )


from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode

def create_bot() -> Bot:
    # 🔥 ВАЖНО: передаём просто число (секунды), а не ClientTimeout!
    http_timeout = 900.0  # 15 минут
    
    if settings.LOCAL_BOT_API_URL:
        api = TelegramAPIServer.from_base(
            settings.LOCAL_BOT_API_URL.rstrip("/"),
            is_local=True
        )
        session = AiohttpSession(api=api, timeout=http_timeout)
        log.info(f"Using local Bot API: {settings.LOCAL_BOT_API_URL} (timeout={http_timeout}s)")
    else:
        session = AiohttpSession(timeout=http_timeout)
        log.info(f"Using standard Telegram API (timeout={http_timeout}s)")
    
    return Bot(
        token=settings.BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Middleware
dp.update.middleware(DatabaseMiddleware())
dp.update.middleware(UserMiddleware())
dp.update.middleware(ServiceMiddleware())

# Routers
dp.include_router(download_router)
dp.include_router(downloaded_router)
dp.include_router(feedback_router)
dp.include_router(survey_router)

# Start command
dp.message.register(start_handler, CommandStart())


def make_web_app() -> web.Application:
    app = web.Application()

    async def file_handler(request: web.Request):
        name = request.match_info["name"]
        path = settings.DOWNLOAD_DIR / name
        if not path.exists():
            return web.Response(status=404, text="Not found")
        return web.FileResponse(path)

    app.add_routes([web.get("/files/{name}", file_handler)])
    return app


async def main():
    if not settings.BOT_TOKEN:
        raise SystemExit("BOT_TOKEN не задан в .env")

    # Инициализация БД
    from database.database import init_db
    await init_db()
    log.info("Database initialized")

    bot = create_bot()

    # Запуск файлового сервера
    web_app = make_web_app()
    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", settings.FILE_SERVER_PORT)
    await site.start()
    log.info(f"File server started on http://0.0.0.0:{settings.FILE_SERVER_PORT}/files/<name>")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        log.error(f"Polling stopped with error: {e}", exc_info=True)
    finally:
        try:
            await bot.session.close()
        except Exception:
            pass
        try:
            await runner.cleanup()
        except Exception:
            pass


if __name__ == "__main__":
    async def run_with_restart():
        while True:
            try:
                await main()
            except Exception as e:
                log.error(f"Bot crashed: {e}, restarting in 5 seconds...")
                await asyncio.sleep(5)

    asyncio.run(run_with_restart())
