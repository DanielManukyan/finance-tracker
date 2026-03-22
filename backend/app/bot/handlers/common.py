from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.main_menu import reply_main_menu
from app.services.user import ensure_user

router = Router(name="common")


@router.message(Command("start"))
async def cmd_start(
    message: Message,
    session: AsyncSession,
) -> None:
    u = message.from_user
    if not u:
        return
    await ensure_user(
        session,
        telegram_id=u.id,
        username=u.username,
        first_name=u.first_name,
        last_name=u.last_name,
    )
    await message.answer(
        "Привет! Я помогу вести учёт доходов и расходов.\n\n"
        "Выберите действие на клавиатуре или используйте команды:\n"
        "/help — справка\n"
        "/cancel — отменить текущий шаг",
        reply_markup=reply_main_menu(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Как пользоваться:\n"
        "• 📤 Расход / 📥 Доход — пошагово запишите операцию (сумма → категория → комментарий).\n"
        "• 📊 Статистика — суммы за текущий месяц.\n"
        "• 📜 Операции — последние записи.\n"
        "• 📁 Категории — список и добавление своих категорий.\n\n"
        "Сумму можно вводить как 1500 или 99,50.",
        reply_markup=reply_main_menu(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Шаг отменён.", reply_markup=reply_main_menu())
