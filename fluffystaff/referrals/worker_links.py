import re
from secrets import token_urlsafe

from aiogram.types import User as TelegramUser
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.profile.models import User
from fluffystaff.profile.repository import save_user


async def worker_referral_link(
    worker: TelegramUser, bot_username: str, sessions: async_sessionmaker,
) -> str:
    async with sessions.begin() as session:
        profile = await save_user(session, worker)
        if profile.worker_referral_code is None:
            profile.worker_referral_code = "ref_" + token_urlsafe(12)
        code = profile.worker_referral_code
    return f"https://t.me/{bot_username}?start={code}"


async def find_referrer(payload: str, sessions: async_sessionmaker) -> tuple[int, str | None] | None:
    if not payload or not re.fullmatch(r"ref_[A-Za-z0-9_-]{16}", payload):
        return None

    async with sessions() as session:
        row = (await session.execute(
            select(User.telegram_id, User.username).where(User.worker_referral_code == payload)
        )).one_or_none()
        return (row.telegram_id, row.username) if row is not None else None
