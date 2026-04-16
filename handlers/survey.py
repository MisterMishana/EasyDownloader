from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from states import SurveyStates
from keyboards import MenuKeyboard, SurveyKeyboard
from services import SurveyService
from utils.safe_edit import safe_edit_text

router = Router()
logger = logging.getLogger(__name__)

# Текст вопросов
QUESTIONS = {
    "q1": (
        "🔹 <b>Вопрос 1 из 6:</b>\n\n"
        "Оцените удобство использования бота (от 1 до 5)\n\n"
        "1 — очень неудобно\n"
        "5 — очень удобно"
    ),
    "q2": (
        "🔹 <b>Вопрос 2 из 6:</b>\n\n"
        "Оцените удобство кнопочного интерфейса (от 1 до 5)\n\n"
        "1 — неудобно\n"
        "5 — очень удобно"
    ),
    "q3": (
        "🔹 <b>Вопрос 3 из 6:</b>\n\n"
        "Оцените стабильность работы бота (от 1 до 5)\n\n"
        "1 — часто возникают ошибки\n"
        "5 — работает стабильно"
    ),
    "q4": (
        "🔹 <b>Вопрос 4 из 6:</b>\n\n"
        "Оцените полезность функций бота (от 1 до 5)\n\n"
        "1 — бесполезно\n"
        "5 — очень полезно"
    ),
    "q5": (
        "🔹 <b>Вопрос 5 из 6:</b>\n\n"
        "Стали бы вы пользоваться ботом в будущем?"
    ),
    "q6": (
        "🔹 <b>Вопрос 6 из 6:</b> <i>(необязательно)</i>\n\n"
        "Что можно улучшить?\n\n"
        "Напишите короткий ответ или отправьте «Пропуск», чтобы пропустить."
    ),
}


def _validate_rating(text: str) -> tuple[bool, str]:
    """Валидация оценки от 1 до 5."""
    text = text.strip()
    if not text.isdigit():
        return False, "❌ Пожалуйста, введите число от 1 до 5."
    num = int(text)
    if num < 1 or num > 5:
        return False, "❌ Оценка должна быть от 1 до 5."
    return True, ""


def _validate_yes_no(text: str) -> tuple[bool, str]:
    """Валидация ответа Да/Нет."""
    if text.strip().lower() not in ("да", "нет"):
        return False, "❌ Пожалуйста, ответьте «Да» или «Нет»."
    return True, ""


@router.callback_query(F.data == "menu_survey")
async def start_survey(
    callback: types.CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    survey_service: SurveyService,
    db_user_id: int,
):
    """Начало опроса — проверяем, проходил ли уже."""
    if await survey_service.has_completed_survey(db_user_id, session):
        await safe_edit_text(
            callback.message,
            "✅ Вы уже проходили этот опрос.\n\n"
            "Спасибо за ваш вклад!",
            reply_markup=MenuKeyboard.build(),
        )
        await callback.answer()
        return

    await safe_edit_text(
        callback.message,
        QUESTIONS["q1"],
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q1)
    await callback.answer()


@router.callback_query(F.data == "menu_survey_cancel")
async def cancel_survey(callback: types.CallbackQuery, state: FSMContext):
    """Отмена опроса — возвращаемся в меню."""
    await safe_edit_text(
        callback.message,
        "🏠 Главное меню:",
        reply_markup=MenuKeyboard.build(),
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "survey_yes", SurveyStates.waiting_for_q5)
@router.callback_query(F.data == "survey_no", SurveyStates.waiting_for_q5)
async def handle_q5_callback(
    callback: types.CallbackQuery,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 5 через callback (Да/Нет)."""
    answer = "Да" if callback.data == "survey_yes" else "Нет"

    # Проверяем, не проходил ли юзер опрос пока отвечал
    if await survey_service.has_completed_survey(db_user_id, session):
        await safe_edit_text(
            callback.message,
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        await callback.answer()
        return

    await state.update_data(q5=answer)

    # Переходим к вопросу 6
    await safe_edit_text(
        callback.message,
        QUESTIONS["q6"],
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q6)
    await callback.answer()


@router.message(Command("cancel"), SurveyStates.waiting_for_q1)
@router.message(Command("cancel"), SurveyStates.waiting_for_q2)
@router.message(Command("cancel"), SurveyStates.waiting_for_q3)
@router.message(Command("cancel"), SurveyStates.waiting_for_q4)
@router.message(Command("cancel"), SurveyStates.waiting_for_q5)
@router.message(Command("cancel"), SurveyStates.waiting_for_q6)
async def cancel_survey_cmd(message: types.Message, state: FSMContext):
    """Отмена опроса командой /cancel."""
    await message.answer(
        "🏠 Главное меню:",
        reply_markup=MenuKeyboard.build(),
    )
    await state.clear()


@router.message(SurveyStates.waiting_for_q1, ~F.text)
@router.message(SurveyStates.waiting_for_q2, ~F.text)
@router.message(SurveyStates.waiting_for_q3, ~F.text)
@router.message(SurveyStates.waiting_for_q4, ~F.text)
@router.message(SurveyStates.waiting_for_q5, ~F.text)
@router.message(SurveyStates.waiting_for_q6, ~F.text)
async def invalid_survey_input(message: types.Message):
    """Невалидный ввод в опросе (стикеры, фото, голосовые)."""
    await message.answer("❌ Пожалуйста, отправьте **текстовое** сообщение.")


@router.message(SurveyStates.waiting_for_q1, F.text)
async def handle_q1(
    message: types.Message,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 1 — удобство бота."""
    valid, error = _validate_rating(message.text)
    if not valid:
        await message.answer(error)
        return

    await state.update_data(q1=message.text.strip())

    # Проверяем, не проходил ли юзер опрос пока отвечал
    if await survey_service.has_completed_survey(db_user_id, session):
        await message.answer(
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        return

    await message.answer(
        f"{QUESTIONS['q2']}\n\n"
        f"<i>Ваш ответ на вопрос 1: {message.text}/5</i>",
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q2)


@router.message(SurveyStates.waiting_for_q2, F.text)
async def handle_q2(
    message: types.Message,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 2 — удобство интерфейса."""
    valid, error = _validate_rating(message.text)
    if not valid:
        await message.answer(error)
        return

    await state.update_data(q2=message.text.strip())

    if await survey_service.has_completed_survey(db_user_id, session):
        await message.answer(
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        return

    data = await state.get_data()
    await message.answer(
        f"{QUESTIONS['q3']}\n\n"
        f"<i>Ваши ответы: Q1: {data['q1']}/5, Q2: {message.text}/5</i>",
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q3)


@router.message(SurveyStates.waiting_for_q3, F.text)
async def handle_q3(
    message: types.Message,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 3 — стабильность."""
    valid, error = _validate_rating(message.text)
    if not valid:
        await message.answer(error)
        return

    await state.update_data(q3=message.text.strip())

    if await survey_service.has_completed_survey(db_user_id, session):
        await message.answer(
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        return

    data = await state.get_data()
    await message.answer(
        f"{QUESTIONS['q4']}\n\n"
        f"<i>Ваши ответы: Q1: {data['q1']}/5, Q2: {data['q2']}/5, Q3: {message.text}/5</i>",
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q4)


@router.message(SurveyStates.waiting_for_q4, F.text)
async def handle_q4(
    message: types.Message,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 4 — полезность функций."""
    valid, error = _validate_rating(message.text)
    if not valid:
        await message.answer(error)
        return

    await state.update_data(q4=message.text.strip())

    if await survey_service.has_completed_survey(db_user_id, session):
        await message.answer(
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        return

    data = await state.get_data()
    await message.answer(
        f"{QUESTIONS['q5']}\n\n"
        f"<i>Ваши ответы: Q1: {data['q1']}/5, Q2: {data['q2']}/5, Q3: {data['q3']}/5, Q4: {message.text}/5</i>",
        reply_markup=SurveyKeyboard.build_yes_no_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q5)


@router.message(SurveyStates.waiting_for_q5, F.text)
async def handle_q5_text(
    message: types.Message,
    state: FSMContext,
    survey_service: SurveyService,
    session: AsyncSession,
    db_user_id: int,
):
    """Ответ на вопрос 5 текстом (Да/Нет) — если пользователь написал, а не нажал кнопку."""
    valid, error = _validate_yes_no(message.text)
    if not valid:
        await message.answer(error)
        return

    answer = message.text.strip().capitalize()

    if await survey_service.has_completed_survey(db_user_id, session):
        await message.answer(
            "✅ Вы уже проходили этот опрос.",
            reply_markup=MenuKeyboard.build(),
        )
        await state.clear()
        return

    await state.update_data(q5=answer)

    data = await state.get_data()
    await message.answer(
        f"{QUESTIONS['q6']}\n\n"
        f"<i>Ваши ответы: Q1: {data['q1']}/5, Q2: {data['q2']}/5, Q3: {data['q3']}/5, Q4: {data['q4']}/5, Q5: {answer}</i>",
        reply_markup=SurveyKeyboard.build_cancel_keyboard(),
    )
    await state.set_state(SurveyStates.waiting_for_q6)


@router.message(SurveyStates.waiting_for_q6, F.text)
async def finish_survey(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    survey_service: SurveyService,
    db_user_id: int,
):
    """Ответ на вопрос 6 и завершение опроса."""
    answer = message.text.strip()

    # Если пользователь написал «Пропуск» или аналог — считаем за пустой ответ
    if answer.lower() in ("пропуск", "skip", "нет", "не хочу", "ничего"):
        answer = None

    data = await state.get_data()

    success = await survey_service.save_survey(
        user_id=db_user_id,
        session=session,
        q1=data["q1"],
        q2=data["q2"],
        q3=data["q3"],
        q4=data["q4"],
        q5=data["q5"],
        q6=answer,
    )

    if success:
        q6_display = answer if answer else "<i>пропущено</i>"
        await message.answer(
            f"✅ <b>Спасибо за прохождение опроса!</b>\n\n"
            f"Ваши ответы:\n"
            f"🔹 Удобство бота: <b>{data['q1']}/5</b>\n"
            f"🔹 Удобство интерфейса: <b>{data['q2']}/5</b>\n"
            f"🔹 Стабильность: <b>{data['q3']}/5</b>\n"
            f"🔹 Полезность функций: <b>{data['q4']}/5</b>\n"
            f"🔹 Буду пользоваться: <b>{data['q5']}</b>\n"
            f"🔹 Что улучшить: <b>{q6_display}</b>\n\n"
            f"Ваши ответы помогут нам стать лучше! 💙",
            reply_markup=MenuKeyboard.build(),
        )
        logger.info(f"Survey completed by user {db_user_id}")
    else:
        await message.answer(
            "❌ Произошла ошибка при сохранении. Попробуйте позже.",
            reply_markup=MenuKeyboard.build(),
        )

    await state.clear()
