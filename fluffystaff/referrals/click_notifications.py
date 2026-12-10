from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.dispatcher.event.bases import UNHANDLED
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.profile.models import User
from fluffystaff.referrals.activity_notifications import notify_referrer_of_activity
from fluffystaff.work_panel.access.checker import WorkerAccess

def pressed_button_text(callback: CallbackQuery, bot_id: int) -> str | None:
    data = callback.data
    message = callback.message
    if not data or data.startswith((
        "referrals:", "worker:", "worker_refs:", "ref_card:", "ref_balance:", "ref_funds:",
        "ref_message:", "ref_send:", "worker_dcity:", "worker_dcities:", "stock_",
    )):
        return None
    if (
        not isinstance(message, Message)
        or message.chat.id != callback.from_user.id
        or not message.from_user
        or message.from_user.id != bot_id
        or not message.reply_markup
    ):
        return None

    labels = {
        button.text
        for row in message.reply_markup.inline_keyboard
        for button in row
        if button.callback_data == data
    }
    return labels.pop() if len(labels) == 1 else None


async def notify_referrer_of_click(
    user_id: int, label: str, bot: Bot, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    await notify_referrer_of_activity(
        user_id,
        f"ℹ️ Пользователь /u{user_id} нажал кнопку «{label}».",
        User.share_referral_clicks,
        bot, worker_access, sessions,
    )


class ReferralClickNotifications(BaseMiddleware):
    async def __call__(
        self, handler: Callable[[CallbackQuery, dict[str, Any]], Awaitable[Any]],
        event: CallbackQuery, data: dict[str, Any],
    ) -> Any:
        label = pressed_button_text(event, data["bot"].id)
        result = await handler(event, data)
        if result is not UNHANDLED and label is not None:
            await notify_referrer_of_click(
                event.from_user.id, label, data["bot"], data["worker_access"], data["sessions"],
            )
        return result
