from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


FORMAT_KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🎵 MP3", callback_data="format:mp3")],
        [InlineKeyboardButton(text="🎬 MP4", callback_data="format:mp4")],
    ]
)