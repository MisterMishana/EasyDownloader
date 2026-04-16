from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from states import FeedbackStates
from keyboards import MenuKeyboard
from services import FeedbackService
from utils.safe_edit import safe_edit_text

router = Router()
logger = logging.getLogger(__name__)

MIN_FEEDBACK_LENGTH = 10  # Минимальная длина отзыва


@router.callback_query(F.data == "menu_feedback")
async def start_feedback(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession, feedback_service: FeedbackService, db_user_id: int):
    """Начало отзыва — проверяем, оставлял ли уже."""
    if await feedback_service.has_completed_feedback(db_user_id, session):
        await safe_edit_text(
            callback.message,
            "✅ Вы уже оставляли отзыв.\n\n"
            "Спасибо за ваш вклад!",
            reply_markup=MenuKeyboard.build(),
        )
        await callback.answer()
        return

    await safe_edit_text(
        callback.message,
        "💬 Напишите ваш отзыв:\n\n"
        "Отправьте текстовое сообщение (минимум 10 символов).\n"
        "Для отмены используйте /cancel."
    )
    await state.set_state(FeedbackStates.waiting_for_feedback)
    await callback.answer()


@router.message(F.command.in_(["cancel"]), FeedbackStates.waiting_for_feedback)
async def cancel_feedback(message: types.Message, state: FSMContext):
    """Отмена отзыва."""
    await state.clear()
    await message.answer(
        "🏠 Главное меню:",
        reply_markup=MenuKeyboard.build(),
    )


@router.message(FeedbackStates.waiting_for_feedback, F.text)
async def save_feedback(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    feedback_service: FeedbackService,
    db_user_id: int,
):
    """Сохранение отзыва."""
    feedback_text = message.text.strip()

    if len(feedback_text) < MIN_FEEDBACK_LENGTH:
        await message.answer(
            f"❌ Отзыв слишком короткий. Напишите хотя бы {MIN_FEEDBACK_LENGTH} символов."
        )
        return

    success = await feedback_service.save_feedback(db_user_id, session, feedback_text)

    if success:
        await message.answer(
            "✅ Спасибо за ваш отзыв!\n\n"
            "Мы ценим ваше мнение ❤️",
            reply_markup=MenuKeyboard.build(),
        )
        logger.info(f"Feedback saved for user {db_user_id}")
        await state.clear()
    else:
        await message.answer(
            "❌ Произошла ошибка при сохранении отзыва. Попробуйте позже.",
            reply_markup=MenuKeyboard.build(),
        )


@router.message(FeedbackStates.waiting_for_feedback, ~F.text)
async def invalid_feedback_media(message: types.Message):
    """Невалидный ввод (стикеры, фото, голосовые)."""
    await message.answer(
        "❌ Пожалуйста, отправьте **текстовое** сообщение с отзывом."
    )
