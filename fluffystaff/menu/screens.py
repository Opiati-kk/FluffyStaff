from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from fluffystaff.menu.keyboards import BACK_TO_MENU


async def edit_screen(
    callback: CallbackQuery,
    caption: str,
    keyboard: InlineKeyboardMarkup = BACK_TO_MENU,
) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    try:
        await callback.message.edit_caption(caption=caption, reply_markup=keyboard)
    except TelegramBadRequest as exc:
        if "message is not modified" not in exc.message.lower():
            raise


async def open_placeholder(callback: CallbackQuery, title: str) -> None:
    await edit_screen(callback, f"{title}\n\nРаздел пока в разработке.")
