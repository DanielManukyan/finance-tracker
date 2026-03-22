from decimal import Decimal

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.constants import MAIN_MENU_LABELS
from app.bot.keyboards.main_menu import reply_main_menu
from app.bot.states import AddTransactionStates
from app.bot.utils import fmt_money, parse_amount
from app.models import Category, TransactionType
from app.services.category import list_by_type
from app.services.transaction import add_transaction, list_recent as fetch_recent
from app.services.user import ensure_user

router = Router(name="transactions")


def _tx_type_label(t: TransactionType) -> str:
    return "расход" if t == TransactionType.expense else "доход"


async def _category_keyboard(
    session: AsyncSession, user_id: int, t: TransactionType
) -> InlineKeyboardMarkup:
    cats = await list_by_type(session, user_id, t)
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text=c.name, callback_data=f"txcat:{c.id}")]
        for c in cats
    ]
    rows.append(
        [InlineKeyboardButton(text="Без категории", callback_data="txcat:0")]
    )
    rows.append([InlineKeyboardButton(text="Отмена", callback_data="txcancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _resolve_user(message: Message, session: AsyncSession):
    u = message.from_user
    if not u:
        return None
    return await ensure_user(
        session,
        telegram_id=u.id,
        username=u.username,
        first_name=u.first_name,
        last_name=u.last_name,
    )


@router.message(F.text == "📤 Расход")
async def start_expense(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    user = await _resolve_user(message, session)
    if not user:
        return
    await state.set_state(AddTransactionStates.amount)
    await state.update_data(tx_type=TransactionType.expense.value)
    await message.answer(
        "Введите сумму расхода (например: <code>1500</code> или <code>99,50</code>).",
        reply_markup=reply_main_menu(),
    )


@router.message(F.text == "📥 Доход")
async def start_income(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    user = await _resolve_user(message, session)
    if not user:
        return
    await state.set_state(AddTransactionStates.amount)
    await state.update_data(tx_type=TransactionType.income.value)
    await message.answer(
        "Введите сумму дохода (например: <code>50000</code> или <code>1200,25</code>).",
        reply_markup=reply_main_menu(),
    )


@router.message(AddTransactionStates.amount, F.text.in_(MAIN_MENU_LABELS))
async def amount_step_abort_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Ввод суммы прерван. Нажмите нужную кнопку ещё раз.",
        reply_markup=reply_main_menu(),
    )


@router.message(AddTransactionStates.amount, F.text)
async def amount_entered(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    user = await _resolve_user(message, session)
    if not user:
        return
    amount = parse_amount(message.text or "")
    if amount is None:
        await message.answer("Не получилось разобрать сумму. Попробуйте ещё раз.")
        return
    data = await state.get_data()
    raw_type = data.get("tx_type")
    try:
        t = TransactionType(raw_type)
    except (TypeError, ValueError):
        await state.clear()
        await message.answer("Сессия устарела. Начните заново с кнопки Расход/Доход.")
        return
    await state.update_data(amount=str(amount))
    await state.set_state(AddTransactionStates.category)
    kb = await _category_keyboard(session, user.id, t)
    await message.answer(
        f"Сумма: <b>{fmt_money(amount)} ₽</b> ({_tx_type_label(t)}).\n"
        "Выберите категорию:",
        reply_markup=kb,
    )


@router.callback_query(F.data == "txcancel")
async def tx_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message:
        await callback.message.edit_text("Операция отменена.")
    await callback.answer()


@router.callback_query(F.data.startswith("txcat:"), AddTransactionStates.category)
async def category_picked(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return
    try:
        cid = int(callback.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await callback.answer("Некорректные данные", show_alert=True)
        return
    await state.update_data(category_id=str(cid))
    await state.set_state(AddTransactionStates.description)
    await callback.message.edit_text(
        "Комментарий к операции (или отправьте «<code>-</code>», чтобы пропустить)."
    )
    await callback.answer()


@router.message(AddTransactionStates.description, F.text.in_(MAIN_MENU_LABELS))
async def description_abort_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Запись не сохранена. Нажмите Расход/Доход, чтобы начать сначала.",
        reply_markup=reply_main_menu(),
    )


@router.message(AddTransactionStates.description, F.text)
async def description_entered(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    user = await _resolve_user(message, session)
    if not user:
        return
    data = await state.get_data()
    try:
        t = TransactionType(data["tx_type"])
        amount = Decimal(str(data["amount"]))
        cid_raw = int(data.get("category_id", "0"))
    except (KeyError, ValueError):
        await state.clear()
        await message.answer("Сессия устарела. Начните заново.")
        return

    category_id: int | None = None
    if cid_raw != 0:
        stmt = select(Category).where(
            Category.id == cid_raw,
            Category.user_id == user.id,
            Category.type == t,
        )
        row = (await session.execute(stmt)).scalar_one_or_none()
        if not row:
            await state.clear()
            await message.answer("Категория недоступна. Начните запись заново.")
            return
        category_id = cid_raw

    text = (message.text or "").strip()
    description = None if text == "-" else text[:2000] or None

    await add_transaction(
        session,
        user_id=user.id,
        amount=amount,
        t=t,
        category_id=category_id,
        description=description,
    )
    await state.clear()

    cat_name = "без категории"
    if category_id is not None:
        stmt = select(Category.name).where(Category.id == category_id)
        name = (await session.execute(stmt)).scalar_one_or_none()
        if name:
            cat_name = name

    sign = "−" if t == TransactionType.expense else "+"
    await message.answer(
        "✅ Записано:\n"
        f"{sign}{fmt_money(amount)} ₽ · {_tx_type_label(t)} · {cat_name}"
        + (f"\n<i>{description}</i>" if description else ""),
        reply_markup=reply_main_menu(),
    )


@router.message(F.text == "📜 Операции")
async def list_recent(message: Message, session: AsyncSession) -> None:
    user = await _resolve_user(message, session)
    if not user:
        return
    txs = await fetch_recent(session, user.id)
    if not txs:
        await message.answer("Пока нет операций.", reply_markup=reply_main_menu())
        return
    lines: list[str] = []
    for tx in txs:
        sign = "−" if tx.type == TransactionType.expense else "+"
        cat = tx.category.name if tx.category else "—"
        note = tx.description or ""
        lines.append(
            f"{tx.created_at:%d.%m %H:%M}  {sign}{fmt_money(tx.amount)} ₽  {cat}"
            + (f"  {note}" if note else "")
        )
    await message.answer(
        "<b>Последние операции</b>\n\n" + "\n".join(lines),
        reply_markup=reply_main_menu(),
    )
