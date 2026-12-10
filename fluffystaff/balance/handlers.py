import re
from typing import Literal

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.menu.handlers import BANNER
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.models import User
from fluffystaff.referrals.activity_notifications import notify_referrer_of_activity
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="balance")
MIN_TOP_UP = 3000


class TopUp(StatesGroup):
    amount = State()


class PaymentChoice(CallbackData, prefix="balance_method"):
    method: Literal["crypto", "operator", "back"]
    amount: int


def payment_button(text: str, method: Literal["crypto", "operator", "back"], amount: int) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=text,
        callback_data=PaymentChoice(method=method, amount=amount).pack(),
    )


def payment_screen(amount: int) -> tuple[str, InlineKeyboardMarkup]:
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [payment_button("🔹 CryptoBot", "crypto", amount)],
        [payment_button("Пополнить через оператора", "operator", amount)],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="balance:top_up")],
    ])
    return f"💳 Сумма: {rubles(amount)}\n\nВыберите способ оплаты.", keyboard


@router.callback_query(F.data.in_({"balance:top_up", "balance:demo_top_up"}))
async def open_balance(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer("Откройте меню заново.", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ Меню", callback_data="menu:open")],
    ])
    await edit_screen(callback, "💳 Введите сумму пополнения в рублях.", keyboard)
    await state.set_data({"prompt_id": callback.message.message_id})
    await state.set_state(TopUp.amount)


@router.message(TopUp.amount, F.text)
async def enter_amount(
    message: Message, state: FSMContext, bot: Bot, sessions: async_sessionmaker,
    worker_access: WorkerAccess,
) -> None:
    amount_text = "".join(message.text.split())
    data = await state.get_data()
    if not re.fullmatch(r"[0-9]{1,12}", amount_text) or int(amount_text) == 0:
        await message.answer("Введите положительное целое число, например 4000.")
        return

    amount = int(amount_text)
    if amount < MIN_TOP_UP:
        await message.answer(f"Минимальная сумма пополнения: {rubles(MIN_TOP_UP)}.")
        return

    caption, keyboard = payment_screen(amount)
    await state.clear()
    try:
        await bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=data["prompt_id"],
            caption=caption,
            reply_markup=keyboard,
        )
    except TelegramBadRequest as exc:
        if "message to edit not found" not in exc.message.lower():
            raise
        await message.answer_photo(FSInputFile(BANNER), caption=caption, reply_markup=keyboard)
    user_id = message.from_user.id
    await notify_referrer_of_activity(
        user_id,
        f"💳 Пользователь /u{user_id} ввёл сумму пополнения {rubles(amount)}.",
        User.share_referral_topup_amount,
        bot, worker_access, sessions,
    )


@router.callback_query(PaymentChoice.filter(F.method == "crypto"))
async def crypto_placeholder(callback: CallbackQuery) -> None:
    await callback.answer("CryptoBot пока недоступен.", show_alert=True)


@router.callback_query(PaymentChoice.filter(F.method == "operator"))
async def operator(
    callback: CallbackQuery, callback_data: PaymentChoice, operator_username: str
) -> None:
    contact = f"Контакт оператора: @{operator_username}" if operator_username else "Контакт оператора пока не указан."
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [payment_button("↩️ Назад", "back", callback_data.amount)],
    ])
    await edit_screen(callback, f"💬 Для пополнения баланса обратитесь к оператору.\n\n{contact}", keyboard)


@router.callback_query(PaymentChoice.filter(F.method == "back"))
async def back_to_methods(callback: CallbackQuery, callback_data: PaymentChoice) -> None:
    caption, keyboard = payment_screen(callback_data.amount)
    await edit_screen(callback, caption, keyboard)
