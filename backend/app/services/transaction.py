from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Transaction, TransactionType


async def add_transaction(
    session: AsyncSession,
    *,
    user_id: int,
    amount: Decimal,
    t: TransactionType,
    category_id: int | None,
    description: str | None,
) -> Transaction:
    tx = Transaction(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
        type=t,
        description=description,
    )
    session.add(tx)
    await session.flush()
    await session.refresh(tx)
    return tx


async def list_recent(
    session: AsyncSession, user_id: int, limit: int = 15
) -> list[Transaction]:
    stmt = (
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .options(selectinload(Transaction.category))
        .order_by(Transaction.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


def _calendar_month_bounds_local() -> tuple[datetime, datetime]:
    now = datetime.now()
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end


async def monthly_totals(session: AsyncSession, user_id: int) -> tuple[Decimal, Decimal]:
    start, end = _calendar_month_bounds_local()
    base_filters = (
        Transaction.user_id == user_id,
        Transaction.created_at >= start,
        Transaction.created_at < end,
    )
    stmt_exp = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        *base_filters,
        Transaction.type == TransactionType.expense,
    )
    stmt_inc = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        *base_filters,
        Transaction.type == TransactionType.income,
    )
    exp = Decimal(str((await session.execute(stmt_exp)).scalar_one()))
    inc = Decimal(str((await session.execute(stmt_inc)).scalar_one()))
    return exp, inc
