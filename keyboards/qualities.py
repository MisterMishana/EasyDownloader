from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import Optional


def _format_size(size_bytes: Optional[int]) -> str:
    """Форматирование размера в читаемый вид."""
    if size_bytes is None:
        return "∞"
    
    mb = size_bytes / (1024 * 1024)
    if mb >= 1024:
        return f"{mb / 1024:.1f} ГБ"
    return f"{mb:.0f} МБ"


def build_qualities_keyboard(
    qualities: list[str],
    info: Optional[dict] = None,
    show_back: bool = True,
) -> InlineKeyboardMarkup:
    """
    Клавиатура выбора качества видео.
    
    qualities: ["1080", "720", "480", ...]
    info: raw dict из yt-dlp (для оценки размера каждого качества)
    """
    buttons = []
    
    # Формируем кнопки в 2 колонки
    for i in range(0, len(qualities), 2):
        row = []
        q1 = qualities[i]
        
        if info:
            from services.download_service import _estimate_quality_size
            size1 = _estimate_quality_size(info, q1)
            label1 = f"{q1}p ({_format_size(size1)})"
        else:
            label1 = f"{q1}p"
        
        row.append(InlineKeyboardButton(text=label1, callback_data=f"quality:{q1}"))
        
        # Вторая колонка (если есть)
        if i + 1 < len(qualities):
            q2 = qualities[i + 1]
            if info:
                from services.download_service import _estimate_quality_size
                size2 = _estimate_quality_size(info, q2)
                label2 = f"{q2}p ({_format_size(size2)})"
            else:
                label2 = f"{q2}p"
            
            row.append(InlineKeyboardButton(text=label2, callback_data=f"quality:{q2}"))
        
        buttons.append(row)

    if show_back:
        buttons.append([InlineKeyboardButton(text="↩️ Назад", callback_data="menu_download")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)