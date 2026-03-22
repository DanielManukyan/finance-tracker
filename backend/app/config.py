import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import URL

_BACKEND_DIR = Path(__file__).resolve().parent.parent

_DEFAULT_SQLITE_URL = URL.create(
    "sqlite+aiosqlite",
    database=str((_BACKEND_DIR / "finance_tracker.db").resolve()),
).render_as_string(hide_password=False)


def _clean_token(raw: str) -> str:
    t = raw.strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
        t = t[1:-1].strip()
    return t


def _is_placeholder_token(token: str) -> bool:
    if not token:
        return True
    return token.replace(" ", "").lower() == "your_telegram_bot_token"


load_dotenv(_BACKEND_DIR / ".env")

BOT_TOKEN: str = _clean_token(os.getenv("BOT_TOKEN", ""))
if _is_placeholder_token(BOT_TOKEN):
    _ex = dotenv_values(_BACKEND_DIR / ".env.example")
    _from_example = _clean_token(_ex.get("BOT_TOKEN") or "")
    if not _is_placeholder_token(_from_example):
        BOT_TOKEN = _from_example
DATABASE_URL: str = os.getenv("DATABASE_URL") or _DEFAULT_SQLITE_URL
DEBUG: bool = os.getenv("DEBUG", "false").lower() in ("1", "true", "yes")
