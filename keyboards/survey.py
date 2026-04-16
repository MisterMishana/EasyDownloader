from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


SURVEY_CANCEL_KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отменить опрос", callback_data="menu_survey_cancel")],
    ]
)

SURVEY_YES_NO_KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да", callback_data="survey_yes"),
            InlineKeyboardButton(text="❌ Нет", callback_data="survey_no"),
        ],
        [InlineKeyboardButton(text="❌ Отменить опрос", callback_data="menu_survey_cancel")],
    ]
)


class SurveyKeyboard:
    """Клавиатуры для опросов."""

    @staticmethod
    def build_cancel_keyboard() -> InlineKeyboardMarkup:
        return SURVEY_CANCEL_KEYBOARD

    @staticmethod
    def build_yes_no_keyboard() -> InlineKeyboardMarkup:
        return SURVEY_YES_NO_KEYBOARD
