from aiogram.fsm.state import State, StatesGroup


class DownloadStates(StatesGroup):
    waiting_for_url = State()
    waiting_for_format = State()
    waiting_for_quality = State()
