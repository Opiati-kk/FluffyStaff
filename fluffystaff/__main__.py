import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiohttp import ClientSession
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from fluffystaff.balance.handlers import router as balance_router
from fluffystaff.config import Settings
from fluffystaff.information.handlers import router as information_router
from fluffystaff.items.handlers import router as items_router
from fluffystaff.menu.handlers import router as menu_router
from fluffystaff.orders.handlers import router as orders_router
from fluffystaff.profile.handlers import router as profile_router
from fluffystaff.profile.models import User
from fluffystaff.referrals.click_notifications import ReferralClickNotifications
from fluffystaff.referrals.handlers import router as referrals_router
from fluffystaff.work_panel.access.checker import WorkerAccess
from fluffystaff.work_panel.handlers import router as work_router


def create_dispatcher(
    sessions: async_sessionmaker,
    operator_username: str = "",
    worker_ids: frozenset[int] = frozenset(),
    worker_access: WorkerAccess | None = None,
    balance_admin_ids: frozenset[int] = frozenset(),
) -> Dispatcher:
    dispatcher = Dispatcher(
        sessions=sessions,
        operator_username=operator_username,
        worker_access=worker_access or WorkerAccess(worker_ids, sessions=sessions),
        balance_admin_ids=balance_admin_ids,
        events_isolation=SimpleEventIsolation(),
    )
    private = Router(name="private")
    private.message.filter(F.chat.type == ChatType.PRIVATE, F.from_user)
    private.callback_query.filter(F.message.chat.type == ChatType.PRIVATE)
    private.callback_query.outer_middleware(ReferralClickNotifications())
    private.include_routers(
        menu_router,
        items_router,
        profile_router,
        information_router,
        orders_router,
        work_router,
        referrals_router,
        balance_router,
    )
    dispatcher.include_router(private)
    return dispatcher


async def main():
    settings = Settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with engine.connect() as connection:
            await connection.execute(select(User.telegram_id).limit(0))

        async with ClientSession() as session, Bot(settings.bot_token.get_secret_value()) as bot:
            sessions = async_sessionmaker(engine)
            worker_access = WorkerAccess(
                settings.worker_ids,
                api_url=settings.worker_api_url,
                api_token=settings.worker_api_token.get_secret_value(),
                session=session,
                sessions=sessions,
            )
            dispatcher = create_dispatcher(
                sessions, settings.operator_username, worker_access=worker_access,
                balance_admin_ids=settings.balance_admin_ids,
            )
            await dispatcher.start_polling(bot, close_bot_session=False)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    asyncio.run(main())
