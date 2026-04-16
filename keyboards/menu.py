from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


MENU_KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📥 Скачать", callback_data="menu_download")],
        [InlineKeyboardButton(text="📁 Скачанное", callback_data="menu_downloaded")],
        [InlineKeyboardButton(text="💬 Отзыв", callback_data="menu_feedback")],
        [InlineKeyboardButton(text="📊 Опрос", callback_data="menu_survey")],
    ]
)


class MenuKeyboard:
    """Обёртка для главного меню (для обратной совместимости)."""

    @staticmethod
    def build() -> InlineKeyboardMarkup:
        return MENU_KEYBOARD
