from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, TransactionType, User

_DEFAULT_EXPENSE = ("Еда", "Транспорт", "Дом", "Развлечения", "Прочее")
_DEFAULT_INCOME = ("Зарплата", "Подарок", "Инвестиции", "Прочее")


def _display_name(first_name: str | None, last_name: str | None) -> str:
    parts = [p for p in (first_name, last_name) if p]
    return " ".join(parts).strip() or "Пользователь"


async def ensure_user(
    session: AsyncSession,
    *,
    telegram_id: int,
    username: str | None,
    first_name: str | None,
    last_name: str | None,
) -> User:
    result = await session.execute(select(User).where(User.id == telegram_id))
    user = result.scalar_one_or_none()
    full_name = _display_name(first_name, last_name)
    if user:
        changed = False
        if user.username != username:
            user.username = username
            changed = True
        if user.full_name != full_name:
            user.full_name = full_name
            changed = True
        if changed:
            await session.flush()
        return user

    user = User(id=telegram_id, username=username, full_name=full_name)
    session.add(user)
    await session.flush()

    for name in _DEFAULT_EXPENSE:
        session.add(
            Category(user_id=telegram_id, name=name, type=TransactionType.expense)
        )
    for name in _DEFAULT_INCOME:
        session.add(
            Category(user_id=telegram_id, name=name, type=TransactionType.income)
        )
    await session.flush()
    return user
