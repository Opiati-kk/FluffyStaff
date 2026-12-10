from secrets import token_hex

from aiogram.types import User as TelegramUser
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.profile.models import User
from fluffystaff.profile.repository import save_user
from fluffystaff.referrals.models import ManualReferralInvitation
from fluffystaff.work_panel.access.checker import WorkerAccess


async def store_invitation(
    worker: TelegramUser, target_id: int, sessions: async_sessionmaker,
) -> None:
    async with sessions.begin() as session:
        await save_user(session, worker)
    async with sessions.begin() as session:
        target = await session.scalar(
            select(User).where(User.telegram_id == target_id, User.referred_by.is_(None)).with_for_update()
        )
        if target is None:
            return
        statement = insert(ManualReferralInvitation).values(
            recipient_id=target_id, inviter_id=worker.id, token=token_hex(8),
        ).on_conflict_do_nothing(index_elements=[ManualReferralInvitation.recipient_id])
        await session.execute(statement)


async def resolve_invitation(
    target_id: int, token: str, accept: bool, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> bool:
    if accept:
        async with sessions() as session:
            inviter_id = await session.scalar(select(ManualReferralInvitation.inviter_id).where(
                ManualReferralInvitation.recipient_id == target_id,
                ManualReferralInvitation.token == token,
            ))
        if inviter_id is None or inviter_id == target_id or not await worker_access.is_worker(inviter_id):
            return False

    async with sessions.begin() as session:
        target = await session.scalar(select(User).where(User.telegram_id == target_id).with_for_update())
        pending = await session.get(ManualReferralInvitation, target_id)
        if target is None or pending is None or pending.token != token:
            return False
        if accept:
            if target.referred_by is not None or pending.inviter_id != inviter_id:
                return False
            target.referred_by = pending.inviter_id
        await session.delete(pending)
    return True
