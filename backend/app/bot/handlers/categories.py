from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.constants import MAIN_MENU_LABELS
from app.bot.keyboards.main_menu import reply_main_menu
from app.bot.states import AddCategoryStates
from app.models import TransactionType
from app.services.category import list_by_type, try_create_category
from app.services.user import ensure_user

router = Router(name="categories")


async def _ensure_from_message(message: Message, session: AsyncSession):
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


async def _ensure_from_callback(callback: CallbackQuery, session: AsyncSession):
    u = callback.from_user
    if not u:
        return None
    return await ensure_user(
        session,
        telegram_id=u.id,
        username=u.username,
        first_name=u.first_name,
        last_name=u.last_name,
    )


def _root_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Расходы", callback_data="catlist:expense"),
                InlineKeyboardButton(text="Доходы", callback_data="catlist:income"),
            ],
        ]
    )


def _type_from_token(token: str) -> TransactionType:
    return TransactionType.expense if token == "expense" else TransactionType.income


@router.message(F.text == "📁 Категории")
async def open_categories(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Выберите тип категорий:",
        reply_markup=_root_keyboard(),
    )


@router.callback_query(F.data == "catroot")
async def categories_root(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message:
        await callback.message.edit_text(
            "Выберите тип категорий:",
            reply_markup=_root_keyboard(),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("catlist:"))
async def show_category_list(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    await state.clear()
    if not callback.data or not callback.message:
        await callback.answer()
        return
    token = callback.data.split(":", 1)[1]
    t = _type_from_token(token)
    user = await _ensure_from_callback(callback, session)
    if not user:
        await callback.answer()
        return
    cats = await list_by_type(session, user.id, t)
    label = "расходов" if t == TransactionType.expense else "доходов"
    body = "\n".join(f"• {c.name}" for c in cats) if cats else "Список пуст."
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить",
                    callback_data=f"catadd:{token}",
                )
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="catroot")],
        ]
    )
    await callback.message.edit_text(
        f"<b>Категории {label}</b>\n\n{body}",
        reply_markup=kb,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("catadd:"))
async def start_add_category(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return
    token = callback.data.split(":", 1)[1]
    t = _type_from_token(token)
    user = await _ensure_from_callback(callback, session)
    if not user:
        await callback.answer()
        return
    await state.set_state(AddCategoryStates.name)
    await state.update_data(new_cat_type=t.value)
    kind = "расходов" if t == TransactionType.expense else "доходов"
    await callback.message.answer(
        f"Введите название категории для {kind} (до 64 символов):",
        reply_markup=reply_main_menu(),
    )
    await callback.answer()


@router.message(AddCategoryStates.name, F.text.in_(MAIN_MENU_LABELS))
async def add_category_abort_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Создание категории отменено.",
        reply_markup=reply_main_menu(),
    )


@router.message(AddCategoryStates.name, F.text)
async def finish_add_category(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    user = await _ensure_from_message(message, session)
    if not user:
        return
    data = await state.get_data()
    try:
        t = TransactionType(data["new_cat_type"])
    except (KeyError, ValueError):
        await state.clear()
        await message.answer("Сессия устарела. Откройте «Категории» снова.")
        return
    name = (message.text or "").strip()
    if not name:
        await message.answer("Название не может быть пустым.")
        return
    _, created = await try_create_category(session, user.id, name, t)
    if not created:
        await message.answer(
            "Категория с таким названием уже есть для этого типа.",
            reply_markup=reply_main_menu(),
        )
        return
    await state.clear()
    await message.answer(
        f"✅ Категория «{name[:64]}» добавлена.",
        reply_markup=reply_main_menu(),
    )
