from aiogram.fsm.state import State, StatesGroup


class AddTransactionStates(StatesGroup):
    amount = State()
    category = State()
    description = State()


class AddCategoryStates(StatesGroup):
    name = State()
