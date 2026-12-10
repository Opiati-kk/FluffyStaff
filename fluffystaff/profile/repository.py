from aiogram.types import User as TelegramUser
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from fluffystaff.profile.models import User


async def save_user(session: AsyncSession, user: TelegramUser) -> User:
    statement = insert(User).values(
        telegram_id=user.id,
        first_name=user.first_name,
        username=user.username,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[User.telegram_id],
        set_={
            "first_name": statement.excluded.first_name,
            "username": statement.excluded.username,
        },
    ).returning(User)
    return (await session.scalars(statement)).one()
