from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.items.models import Purchase
from fluffystaff.menu.keyboards import MAIN_MENU
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.repository import save_user

router = Router(name="profile")


@router.callback_query(F.data == "profile:open")
async def open_profile(callback: CallbackQuery, sessions: async_sessionmaker) -> None:
    async with sessions.begin() as session:
        profile = await save_user(session, callback.from_user)
        purchase_count = await session.scalar(
            select(func.count()).select_from(Purchase).where(Purchase.user_id == profile.telegram_id)
        )
        login = f"@{profile.username}" if profile.username else profile.first_name
        caption = (
            "👤 Ваш профиль\n\n"
            f"👤 Логин: {login}\n"
            f"🆔 ID: {profile.telegram_id}\n"
            f"📦 Количество заказов: {purchase_count}\n"
            "⚖️ Диспуты: 0\n\n"
            f"💳 Баланс: {rubles(profile.balance_rub)}\n\n"
            f"📅 Дата регистрации: {profile.created_at:%d.%m.%Y}\n\n"
            "💬 Чат сообщества появится позже."
        )
    await edit_screen(callback, caption, MAIN_MENU)
