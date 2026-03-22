from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def reply_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📤 Расход"),
                KeyboardButton(text="📥 Доход"),
            ],
            [
                KeyboardButton(text="📊 Статистика"),
                KeyboardButton(text="📜 Операции"),
            ],
            [KeyboardButton(text="📁 Категории")],
        ],
        resize_keyboard=True,
    )
