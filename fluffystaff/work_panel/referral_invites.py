import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.menu.screens import edit_screen
from fluffystaff.referrals.id_invites import store_invitation
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="worker_referral_invites")


class InviteByIdInput(StatesGroup):
    telegram_id = State()


def worker_menu_button(title: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=title, callback_data="worker:menu")],
    ])


@router.callback_query(F.data == "worker:invite_by_id")
async def ask_for_id(callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess) -> None:
    if not isinstance(callback.message, Message) or not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Приглашения недоступны.", show_alert=True)
        return
    await state.clear()
    await state.set_state(InviteByIdInput.telegram_id)
    await edit_screen(
        callback,
        "Введите числовой Telegram ID пользователя. Он сам сможет принять приглашение "
        "в разделе «Реферальная система».",
        worker_menu_button("❌ Отмена"),
    )


@router.message(InviteByIdInput.telegram_id, F.text)
async def invite_by_id(
    message: Message, state: FSMContext, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(message.from_user.id):
        await state.clear()
        await message.answer("Приглашения недоступны.")
        return
    value = message.text.strip()
    if not re.fullmatch(r"[0-9]{1,19}", value) or not 1 <= int(value) < 2**63:
        await message.answer("Введите числовой Telegram ID, например 123456789.")
        return
    target_id = int(value)
    if target_id == message.from_user.id:
        await message.answer("Нельзя пригласить свой аккаунт.")
        return

    await store_invitation(message.from_user, target_id, sessions)
    await state.clear()
    await message.answer(
        "Если этот пользователь уже запускал FluffyStaff и у него нет активной привязки "
        "или другого приглашения, он сможет принять приглашение в «Реферальной системе».",
        reply_markup=worker_menu_button("↩️ Меню воркера"),
    )
