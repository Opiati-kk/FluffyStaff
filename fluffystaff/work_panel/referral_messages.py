from secrets import token_hex

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.methods import SendMessage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.work_panel.access.checker import WorkerAccess
from fluffystaff.work_panel.referral_summary import (
    MessageCardAction,
    card_button,
    edit_text_screen,
    find_shared_profile,
)

router = Router(name="worker_referral_messages")


class ReferralMessageInput(StatesGroup):
    text = State()


class ConfirmReferralMessage(CallbackData, prefix="ref_send"):
    token: str


async def can_send_message(
    worker_id: int, user_id: int, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> bool:
    if user_id == worker_id or not 1 <= user_id < 2**63 or not await worker_access.is_worker(worker_id):
        return False
    profile = await find_shared_profile(worker_id, user_id, sessions)
    return profile is not None and profile.allow_referrer_messages


@router.callback_query(MessageCardAction.filter())
async def ask_for_message(
    callback: CallbackQuery, callback_data: MessageCardAction, state: FSMContext,
    worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    target_id = callback_data.user_id
    if (
        not isinstance(callback.message, Message)
        or callback.message.text is None
        or not await can_send_message(callback.from_user.id, target_id, worker_access, sessions)
    ):
        await callback.answer("Отправка этому пользователю недоступна.", show_alert=True)
        return

    await state.clear()
    await state.set_data({"target_id": target_id})
    await state.set_state(ReferralMessageInput.text)
    await callback.answer()
    await edit_text_screen(
        callback.message, f"Введите сообщение для /u{target_id}.",
        InlineKeyboardMarkup(inline_keyboard=[[card_button("❌ Отмена", target_id, "back")]]),
    )


@router.message(ReferralMessageInput.text, F.text)
async def preview_message(
    message: Message, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    target_id = (await state.get_data())["target_id"]
    if not await can_send_message(message.from_user.id, target_id, worker_access, sessions):
        await state.clear()
        await message.answer("Отправка этому пользователю недоступна.")
        return

    text = message.text.strip()
    if not text or len(text.encode("utf-16-le")) // 2 > 3500:
        await message.answer("Введите сообщение длиной от 1 до 3500 символов.")
        return

    token = token_hex(8)
    await state.set_data({"target_id": target_id, "text": text, "token": token})
    await state.set_state(None)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="✉️ Отправить", callback_data=ConfirmReferralMessage(token=token).pack(),
        )],
        [card_button("❌ Отмена", target_id, "back")],
    ])
    await message.answer(
        f"Получатель: /u{target_id}\n\n{text}",
        reply_markup=keyboard,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


@router.callback_query(ConfirmReferralMessage.filter())
async def deliver_message(
    callback: CallbackQuery, callback_data: ConfirmReferralMessage, state: FSMContext,
    bot: Bot, worker_access: WorkerAccess, sessions: async_sessionmaker, balance_admin_ids: frozenset[int],
) -> None:
    data = await state.get_data()
    if (
        data.get("token") != callback_data.token
        or not isinstance(callback.message, Message)
        or callback.message.text is None
    ):
        await callback.answer("Черновик закрыт. Откройте карточку заново.", show_alert=True)
        return
    target_id = data["target_id"]
    if not await can_send_message(callback.from_user.id, target_id, worker_access, sessions):
        await state.clear()
        await callback.answer("Отправка этому пользователю недоступна.", show_alert=True)
        return

    await state.clear()
    await callback.answer()
    role = "администратора" if callback.from_user.id in balance_admin_ids else "воркера"
    result = "✅ Сообщение отправлено."
    try:
        await bot(SendMessage(
            chat_id=target_id,
            text=f"📩 Сообщение от {role} FluffyStaff\n\n{data['text']}",
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        ), request_timeout=5)
    except TelegramAPIError:
        result = "Telegram не подтвердил доставку сообщения."

    await edit_text_screen(
        callback.message, result,
        InlineKeyboardMarkup(inline_keyboard=[[card_button("↩️ К карточке", target_id, "back")]]),
    )
