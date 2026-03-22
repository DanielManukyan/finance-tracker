from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.main_menu import reply_main_menu
from app.bot.utils import fmt_money
from app.services.transaction import monthly_totals
from app.services.user import ensure_user

router = Router(name="stats")


@router.message(F.text == "📊 Статистика")
async def show_stats(message: Message, session: AsyncSession) -> None:
    u = message.from_user
    if not u:
        return
    user = await ensure_user(
        session,
        telegram_id=u.id,
        username=u.username,
        first_name=u.first_name,
        last_name=u.last_name,
    )
    expense, income = await monthly_totals(session, user.id)
    balance = income - expense
    sign = "+" if balance >= 0 else ""
    await message.answer(
        "📊 <b>Статистика за текущий месяц</b>\n\n"
        f"Расходы: {fmt_money(expense)} ₽\n"
        f"Доходы: {fmt_money(income)} ₽\n"
        f"Баланс: {sign}{fmt_money(balance)} ₽",
        reply_markup=reply_main_menu(),
    )
