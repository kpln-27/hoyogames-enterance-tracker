from aiogram.fsm.state import State, StatesGroup


class Add(StatesGroup):
    reference = State()
