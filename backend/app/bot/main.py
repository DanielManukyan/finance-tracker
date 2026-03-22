import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ErrorEvent
from sqlalchemy.exc import SQLAlchemyError

from app.bot.handlers import categories, common, stats, transactions
from app.bot.middlewares.db import DbSessionMiddleware
from app.config import BOT_TOKEN, DEBUG

log = logging.getLogger(__name__)


def _is_db_error(exc: BaseException) -> bool:
    if isinstance(exc, SQLAlchemyError):
        return True
    mod = getattr(type(exc), "__module__", "") or ""
    return "asyncpg" in mod or "sqlite" in mod


async def main() -> None:
    logging.basicConfig(
        level=logging.DEBUG if DEBUG else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if not BOT_TOKEN:
        raise SystemExit(
            "Укажите BOT_TOKEN в переменных окружения или в файле .env "
            "(см. backend/.env.example)."
        )

    bot = Bot(
        BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.middleware(DbSessionMiddleware())
    dp.include_router(common.router)
    dp.include_router(transactions.router)
    dp.include_router(stats.router)
    dp.include_router(categories.router)

    @dp.errors()
    async def _errors_handler(event: ErrorEvent, bot: Bot) -> bool:
        exc = event.exception
        log.exception("Update failed: %s", exc)
        if not _is_db_error(exc):
            return False
        text = (
            "Не удалось подключиться к базе данных. "
            "Проверьте <code>DATABASE_URL</code> в файле <code>backend/.env</code> "
            "или оставьте переменную пустой для SQLite (файл <code>finance_tracker.db</code>)."
        )
        u = event.update
        if u is None:
            return True
        chat_id = None
        if u.message:
            chat_id = u.message.chat.id
        elif u.callback_query and u.callback_query.message:
            chat_id = u.callback_query.message.chat.id
        if chat_id is not None:
            try:
                await bot.send_message(chat_id, text)
            except Exception:
                pass
        return True

    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
