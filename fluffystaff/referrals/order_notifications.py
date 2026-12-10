import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.profile.models import User
from fluffystaff.work_panel.access.checker import WorkerAccess

logger = logging.getLogger(__name__)


async def notify_referrer_of_order(
    buyer_id: int, bot: Bot, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    statement = select(User.referred_by).where(
        User.telegram_id == buyer_id,
        User.share_referral_profile,
        User.share_referral_orders,
        User.worker_order_notifications,
    )
    async with sessions() as session:
        worker_id = await session.scalar(statement)
    if not worker_id or not await worker_access.is_worker(worker_id):
        return

    async with sessions() as session:
        if await session.scalar(statement) != worker_id:
            return
    try:
        await bot.send_message(worker_id, f"📦 Приглашённый /u{buyer_id} оформил заказ.")
    except TelegramAPIError:
        logger.warning("Telegram did not deliver an opted-in order notification.")
