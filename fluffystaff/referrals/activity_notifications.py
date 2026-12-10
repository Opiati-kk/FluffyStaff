import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.methods import SendMessage
from aiogram.types import LinkPreviewOptions
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import InstrumentedAttribute

from fluffystaff.profile.models import User
from fluffystaff.work_panel.access.checker import WorkerAccess

logger = logging.getLogger(__name__)


async def notify_referrer_of_activity(
    user_id: int, text: str, permission: InstrumentedAttribute[bool],
    bot: Bot, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    statement = select(User.referred_by).where(
        User.telegram_id == user_id,
        permission,
        User.worker_click_notifications,
    )
    try:
        async with sessions() as session:
            worker_id = await session.scalar(statement)
        if not worker_id or worker_id == user_id or not await worker_access.is_worker(worker_id):
            return

        async with sessions() as session:
            if await session.scalar(statement) != worker_id:
                return
        await bot(
            SendMessage(
                chat_id=worker_id,
                text=text,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            ),
            request_timeout=4,
        )
    except (SQLAlchemyError, TelegramAPIError):
        logger.warning("Opted-in referral activity notification could not be delivered.")
