import re
from typing import Literal

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import func, or_, select, update
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.profile.models import User
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="worker_referral_summary")
PROFILES_PER_PAGE = 5
SHARED_DETAILS = select(User.telegram_id, User.first_name, User.username, User.created_at)
CARD_DETAILS = SHARED_DETAILS.add_columns(
    User.share_referral_orders, User.worker_order_notifications,
    User.share_referral_clicks, User.worker_click_notifications,
    User.allow_referrer_messages,
    User.share_referral_topup_amount,
)

LEGACY_LOGGING_STEPS = {"enable", "disable", "enable_clicks", "disable_clicks"}
CardStep = Literal[
    "enable_logging", "disable_logging", "unlink", "confirm_unlink", "back",
    "enable", "disable", "enable_clicks", "disable_clicks",
]


class ReferralPage(CallbackData, prefix="worker_refs"):
    index: int


class ReferralCardAction(CallbackData, prefix="ref_card"):
    user_id: int
    step: CardStep


class BalanceCardAction(CallbackData, prefix="ref_balance"):
    user_id: int
    operation: Literal["add", "set"]


class MessageCardAction(CallbackData, prefix="ref_message"):
    user_id: int


def profile_scope(worker_id: int, target_id: int):
    return (
        User.telegram_id == target_id,
        User.referred_by == worker_id,
        User.share_referral_profile,
    )


async def find_shared_profile(worker_id: int, target_id: int, sessions: async_sessionmaker) -> Row | None:
    async with sessions() as session:
        return (await session.execute(CARD_DETAILS.where(*profile_scope(worker_id, target_id)))).one_or_none()


def card_button(
    text: str, user_id: int, step: CardStep,
) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=ReferralCardAction(user_id=user_id, step=step).pack())


def card_screen(row: Row, can_adjust_balance: bool) -> tuple[str, InlineKeyboardMarkup]:
    username = f"@{row.username}" if row.username else "не указан"
    buttons = []
    if can_adjust_balance:
        buttons.extend([
            [InlineKeyboardButton(
                text="💳 Пополнить баланс",
                callback_data=BalanceCardAction(user_id=row.telegram_id, operation="add").pack(),
            )],
            [InlineKeyboardButton(
                text="📝 Изменить баланс",
                callback_data=BalanceCardAction(user_id=row.telegram_id, operation="set").pack(),
            )],
        ])
    if row.allow_referrer_messages:
        buttons.append([InlineKeyboardButton(
            text="✉️ Отправить сообщение",
            callback_data=MessageCardAction(user_id=row.telegram_id).pack(),
        )])
    preferences = []
    if row.share_referral_orders:
        preferences.append(row.worker_order_notifications)
    if row.share_referral_clicks or row.share_referral_topup_amount:
        preferences.append(row.worker_click_notifications)
    if preferences:
        is_on = any(preferences)
        if all(preferences):
            status = "включено"
        elif is_on:
            status = "включено частично"
        else:
            status = "выключено"
        buttons.append([card_button(
            "🔕 Выключить логирование" if is_on else "🔔 Включить логирование",
            row.telegram_id,
            "disable_logging" if is_on else "enable_logging",
        )])
    else:
        status = "пользователь не дал разрешение"
    caption = (
        f"👤 {row.first_name}\n"
        f"Telegram ID: {row.telegram_id}\n"
        f"Тег: {username}\n"
        f"Дата регистрации: {row.created_at:%d.%m.%Y}\n\n"
        f"Логирование: {status}"
    )
    buttons.append([card_button("Отвязать приглашённого", row.telegram_id, "unlink")])
    buttons.append([InlineKeyboardButton(text="👥 Мои мамонты", callback_data="worker:referrals")])
    return caption, InlineKeyboardMarkup(inline_keyboard=buttons)


async def edit_text_screen(message: Message, caption: str, keyboard: InlineKeyboardMarkup) -> None:
    try:
        await message.edit_text(caption, reply_markup=keyboard)
    except TelegramBadRequest as exc:
        if "message is not modified" not in exc.message.lower():
            raise


def page_button(text: str, index: int) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=ReferralPage(index=index).pack())


async def summary(
    worker_id: int, page: int, sessions: async_sessionmaker,
) -> tuple[str, InlineKeyboardMarkup]:
    async with sessions() as session:
        counts = await session.execute(
            select(func.count(), func.count().filter(User.share_referral_profile))
            .where(User.referred_by == worker_id)
        )
        total, visible = counts.one()
        last = max(0, (visible - 1) // PROFILES_PER_PAGE)
        page = min(max(page, 0), last)
        rows = (await session.execute(
            SHARED_DETAILS.where(User.referred_by == worker_id, User.share_referral_profile)
            .order_by(User.created_at.desc(), User.telegram_id)
            .offset(page * PROFILES_PER_PAGE)
            .limit(PROFILES_PER_PAGE)
        )).all()

    caption = f"👥 Ваши мамонты\n\nПриняли приглашение: {total}"
    if not rows:
        caption += "\n\nПока никто не открыл доступ к профилю."
    for row in rows:
        username = f"@{row.username}" if row.username else "не указан"
        caption += (
            f"\n\n👤 /u{row.telegram_id}\n"
            f"Тег: {username}\n"
            f"Дата регистрации: {row.created_at:%d.%m.%Y}"
        )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            page_button("⬅️", max(0, page - 1)),
            page_button(f"{page + 1}/{last + 1}", page),
            page_button("➡️", min(last, page + 1)),
        ],
        [page_button("⏮ Начало", 0), page_button("Конец ⏭", last)],
        [InlineKeyboardButton(text="↩️ Меню воркера", callback_data="worker:menu")],
    ])
    return caption, keyboard


@router.message(Command(re.compile(r"u[0-9]{1,19}\Z")))
async def open_shared_profile(
    message: Message, command: CommandObject, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
    balance_admin_ids: frozenset[int],
) -> None:
    worker_id = message.from_user.id
    target_id = int(command.command[1:])
    if not await worker_access.is_worker(worker_id) or not 1 <= target_id < 2**63:
        await message.answer("Карточка недоступна.")
        return

    row = await find_shared_profile(worker_id, target_id, sessions)
    if row is None:
        await message.answer("Карточка недоступна.")
        return

    await state.clear()
    caption, keyboard = card_screen(row, worker_id in balance_admin_ids and worker_id != target_id)
    await message.answer(caption, reply_markup=keyboard)


@router.callback_query(ReferralCardAction.filter())
async def act_on_card(
    callback: CallbackQuery, callback_data: ReferralCardAction, worker_access: WorkerAccess,
    sessions: async_sessionmaker, state: FSMContext, balance_admin_ids: frozenset[int],
) -> None:
    worker_id, target_id = callback.from_user.id, callback_data.user_id
    if (
        not await worker_access.is_worker(worker_id)
        or not 1 <= target_id < 2**63
        or not isinstance(callback.message, Message)
        or callback.message.text is None
    ):
        await callback.answer("Карточка недоступна.", show_alert=True)
        return

    row = await find_shared_profile(worker_id, target_id, sessions)
    if row is None:
        await callback.answer("Карточка недоступна.", show_alert=True)
        return
    await state.clear()
    step = callback_data.step
    can_adjust_balance = worker_id in balance_admin_ids and worker_id != target_id
    if step == "unlink":
        caption = "Отвязать приглашённого? Связь по этой ссылке и разрешения будут сброшены."
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [card_button("Подтвердить отвязку", target_id, "confirm_unlink")],
            [card_button("Отмена", target_id, "back")],
        ])
    elif step == "back" or step in LEGACY_LOGGING_STEPS:
        caption, keyboard = card_screen(row, can_adjust_balance)
    else:
        statement = update(User).where(*profile_scope(worker_id, target_id))
        if step == "confirm_unlink":
            statement = statement.values(
                referred_by=None,
                share_referral_profile=False,
                share_referral_orders=False,
                worker_order_notifications=False,
                share_referral_clicks=False,
                share_referral_topup_amount=False,
                worker_click_notifications=True,
                allow_referrer_messages=False,
            )
        else:
            enabled = step == "enable_logging"
            statement = statement.where(or_(
                User.share_referral_orders, User.share_referral_clicks, User.share_referral_topup_amount,
            )).values(
                worker_order_notifications=enabled, worker_click_notifications=enabled,
            )
        async with sessions.begin() as session:
            updated = await session.scalar(statement.returning(User.telegram_id))
        if updated is None:
            await callback.answer("Операция недоступна.", show_alert=True)
            return

        if step == "confirm_unlink":
            caption, keyboard = await summary(worker_id, 0, sessions)
        else:
            row = await find_shared_profile(worker_id, target_id, sessions)
            if row is None:
                await callback.answer("Карточка недоступна.", show_alert=True)
                return
            caption, keyboard = card_screen(row, can_adjust_balance)

    await callback.answer()
    await edit_text_screen(callback.message, caption, keyboard)


@router.callback_query(F.data == "worker:referrals")
async def open_summary(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        caption, keyboard = await summary(callback.from_user.id, 0, sessions)
        await callback.message.answer(caption, reply_markup=keyboard)


@router.callback_query(ReferralPage.filter())
async def turn_page(
    callback: CallbackQuery, callback_data: ReferralPage, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await callback.answer()
    if not isinstance(callback.message, Message) or callback.message.text is None:
        return
    caption, keyboard = await summary(callback.from_user.id, callback_data.index, sessions)
    await edit_text_screen(callback.message, caption, keyboard)
