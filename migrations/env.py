import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from fluffystaff.balance.models import BalanceAdjustment, BalanceAudit
from fluffystaff.config import DatabaseSettings
from fluffystaff.database import Base
from fluffystaff.items.models import (
    DemoPurchase, Favorite, Purchase, RecentView, WorkerAssortment, WorkerCity, WorkerDistrict,
)
from fluffystaff.profile.models import User  # Registers the users table in Base.metadata.
from fluffystaff.referrals.models import ManualReferralInvitation
from fluffystaff.work_panel.access.models import WorkerGrant
from fluffystaff.work_panel.models import WorkerProfilePreview


def run_migrations(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_online():
    engine = create_async_engine(DatabaseSettings().database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(run_online())
