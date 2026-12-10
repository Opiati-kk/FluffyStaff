from aiogram import F, Router
from aiogram.types import CallbackQuery

from fluffystaff.menu.screens import edit_screen, open_placeholder

router = Router(name="information")


@router.callback_query(F.data == "info:open")
async def open_information(callback: CallbackQuery) -> None:
    await edit_screen(
        callback,
        "ℹ️ FluffyStaff\n\nВ профиле доступны данные вашего аккаунта Telegram. "
        "Чтобы вернуться на главный экран, нажмите «В меню».",
    )


@router.callback_query(F.data == "info:support")
async def open_support(callback: CallbackQuery) -> None:
    await open_placeholder(callback, "💬 Оператор")
