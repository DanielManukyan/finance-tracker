from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, TransactionType


async def list_by_type(
    session: AsyncSession, user_id: int, t: TransactionType
) -> list[Category]:
    stmt = (
        select(Category)
        .where(Category.user_id == user_id, Category.type == t)
        .order_by(Category.name.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def try_create_category(
    session: AsyncSession, user_id: int, name: str, t: TransactionType
) -> tuple[Category | None, bool]:
    clean = name.strip()[:64]
    if not clean:
        return None, False
    stmt = select(Category).where(
        Category.user_id == user_id,
        Category.name == clean,
        Category.type == t,
    )
    if (await session.execute(stmt)).scalar_one_or_none():
        return None, False
    cat = Category(user_id=user_id, name=clean, type=t)
    session.add(cat)
    await session.flush()
    return cat, True
