import asyncio

from app import models  # noqa: F401 — регистрация моделей в metadata
from app.db import Base, engine


async def init() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(init())