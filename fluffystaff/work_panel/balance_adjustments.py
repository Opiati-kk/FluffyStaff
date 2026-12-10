import re
from secrets import token_hex

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.methods import SendMessage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.balance.models import BalanceAdjustment
from fluffystaff.profile.models import User
from fluffystaff.work_panel.access.checker import WorkerAccess
from fluffystaff.work_panel.referral_summary import (
    BalanceCardAction,
    ReferralCardAction,
    edit_text_screen,
    profile_scope,
)

router = Router(name="worker_balance")
MAX_BALANCE = 2**63 - 1


class AdjustmentInput(StatesGroup):
    amount = State()


class ConfirmAdjustment(CallbackData, prefix="ref_funds"):
    token: str


def back_to_card(user_id: int, title: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=title, callback_data=ReferralCardAction(user_id=user_id, step="back").pack(),
    )


async def has_access(
    actor_id: int, target_id: int, balance_admin_ids: frozenset[int], worker_access: WorkerAccess,
) -> bool:
    return (
        actor_id != target_id
        and 1 <= target_id <= MAX_BALANCE
        and actor_id in balance_admin_ids
        and await worker_access.is_worker(actor_id)
    )


async def look_up_balance(actor_id: int, target_id: int, sessions: async_sessionmaker) -> int | None:
    async with sessions() as session:
        return await session.scalar(select(User.balance_rub).where(*profile_scope(actor_id, target_id)))


@router.callback_query(BalanceCardAction.filter())
async def ask_for_amount(
    callback: CallbackQuery, callback_data: BalanceCardAction, state: FSMContext,
    worker_access: WorkerAccess, balance_admin_ids: frozenset[int], sessions: async_sessionmaker,
) -> None:
    actor, target = callback.from_user.id, callback_data.user_id
    if (
        not isinstance(callback.message, Message)
        or callback.message.text is None
        or not await has_access(actor, target, balance_admin_ids, worker_access)
        or await look_up_balance(actor, target, sessions) is None
    ):
        await callback.answer("Операция недоступна.", show_alert=True)
        return

    await state.clear()
    await state.set_data({"target": target, "operation": callback_data.operation})
    await state.set_state(AdjustmentInput.amount)
    prompt = (
        "Введите сумму пополнения в целых рублях."
        if callback_data.operation == "add"
        else "Введите новый баланс в целых рублях."
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[back_to_card(target, "❌ Отмена")]])
    await callback.answer()
    await edit_text_screen(callback.message, f"{prompt}\n\nПользователь: /u{target}", keyboard)


@router.message(AdjustmentInput.amount, F.text)
async def propose_adjustment(
    message: Message, state: FSMContext, worker_access: WorkerAccess,
    balance_admin_ids: frozenset[int], sessions: async_sessionmaker,
) -> None:
    data = await state.get_data()
    actor, target = message.from_user.id, data["target"]
    if not await has_access(actor, target, balance_admin_ids, worker_access):
        await state.clear()
        await message.answer("Операция недоступна.")
        return
    before = await look_up_balance(actor, target, sessions)
    if before is None:
        await state.clear()
        await message.answer("Карточка недоступна.")
        return

    digits = "".join(message.text.split())
    minimum = int(data["operation"] == "add")
    if not re.fullmatch(r"[0-9]{1,19}", digits) or not minimum <= int(digits) <= MAX_BALANCE:
        await message.answer("Введите целую сумму в рублях. Для пополнения сумма должна быть больше нуля.")
        return
    amount = int(digits)
    after = before + amount if data["operation"] == "add" else amount
    if after > MAX_BALANCE:
        await message.answer("Итоговый баланс слишком велик.")
        return

    token = token_hex(8)
    await state.update_data(token=token, before=before, after=after)
    await state.set_state(None)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="✅ Подтвердить", callback_data=ConfirmAdjustment(token=token).pack(),
        )],
        [back_to_card(target, "❌ Отмена")],
    ])
    await message.answer(
        f"Проверьте операцию для /u{target}.\n\n"
        f"Текущий баланс: {rubles(before)}\nНовый баланс: {rubles(after)}",
        reply_markup=keyboard,
    )


@router.callback_query(ConfirmAdjustment.filter())
async def confirm_adjustment(
    callback: CallbackQuery, callback_data: ConfirmAdjustment, bot: Bot, state: FSMContext,
    worker_access: WorkerAccess, balance_admin_ids: frozenset[int], sessions: async_sessionmaker,
) -> None:
    if not isinstance(callback.message, Message) or callback.message.text is None:
        await callback.answer("Откройте карточку заново.", show_alert=True)
        return

    data = await state.get_data()
    if data.get("token") != callback_data.token:
        await callback.answer("Операция уже закрыта. Откройте карточку заново.", show_alert=True)
        return
    actor, target = callback.from_user.id, data["target"]
    if not await has_access(actor, target, balance_admin_ids, worker_access):
        await state.clear()
        await callback.answer("Операция недоступна.", show_alert=True)
        return

    before, after = data["before"], data["after"]
    error = await record_adjustment(actor, target, callback_data.token, data, sessions)
    await state.clear()
    if error:
        await callback.answer(error, show_alert=True)
        return

    await callback.answer()
    notice = (
        f"💳 Администратор магазина пополнил ваш баланс на {rubles(after - before)}."
        if data["operation"] == "add"
        else f"📝 Администратор магазина изменил ваш баланс. Было {rubles(before)}."
    )
    delivery = "Пользователь уведомлён."
    try:
        await bot(SendMessage(
            chat_id=target, text=f"{notice}\nНовый баланс: {rubles(after)}.",
        ), request_timeout=5)
    except TelegramAPIError:
        delivery = "Telegram не доставил уведомление."

    keyboard = InlineKeyboardMarkup(inline_keyboard=[[back_to_card(target, "↩️ К карточке")]])
    await edit_text_screen(
        callback.message, f"✅ Баланс обновлён до {rubles(after)}.\n{delivery}", keyboard,
    )


async def record_adjustment(
    actor: int, target: int, token: str, data: dict, sessions: async_sessionmaker,
) -> str | None:
    before, after = data["before"], data["after"]
    async with sessions.begin() as session:
        profile = await session.scalar(
            select(User).where(*profile_scope(actor, target)).with_for_update()
        )
        if profile is None:
            return "Доступ изменился. Откройте карточку заново."
        if await session.get(BalanceAdjustment, token):
            return "Эта операция уже выполнена."
        if profile.balance_rub != before:
            return "Баланс изменился. Откройте карточку заново."

        profile.balance_rub = after
        session.add(BalanceAdjustment(
            id=token, admin_id=actor, user_id=target,
            operation=data["operation"], previous_rub=before, current_rub=after,
        ))

    return None
