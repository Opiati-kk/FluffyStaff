from aiogram import F, Router
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.items.assortment import load_catalog
from fluffystaff.items.catalog import ProductChoice, back_button
from fluffystaff.items.models import RecentView
from fluffystaff.items.products import DEMO_PRODUCTS
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.repository import save_user

router = Router(name="recent")
RECENT_LIMIT = 12


async def record_view(
    callback: CallbackQuery, product: ProductChoice, sessions: async_sessionmaker,
) -> None:
    async with sessions.begin() as session:
        await save_user(session, callback.from_user)
        statement = insert(RecentView).values(
            user_id=callback.from_user.id,
            viewed_at=func.clock_timestamp(),
            **product.model_dump(),
        )
        await session.execute(statement.on_conflict_do_update(
            index_elements=[RecentView.user_id, RecentView.product_id],
            set_={
                "city_id": statement.excluded.city_id,
                "district_id": statement.excluded.district_id,
                "viewed_at": statement.excluded.viewed_at,
            },
        ))


@router.callback_query(F.data == "items:recent")
async def show_recent(callback: CallbackQuery, sessions: async_sessionmaker) -> None:
    statement = (
        select(RecentView)
        .where(RecentView.user_id == callback.from_user.id)
        .order_by(RecentView.viewed_at.desc(), RecentView.product_id)
    )
    keyboard = InlineKeyboardBuilder()
    shown = 0
    async with sessions() as session:
        catalog = await load_catalog(callback.from_user.id, session)
        for item in await session.scalars(statement):
            if item.product_id not in catalog.products_at(item.city_id, item.district_id):
                continue
            keyboard.button(
                text=DEMO_PRODUCTS[item.product_id],
                callback_data=ProductChoice(
                    city_id=item.city_id, district_id=item.district_id, product_id=item.product_id,
                ),
            )
            shown += 1
            if shown == RECENT_LIMIT:
                break

    caption = "🕘 Недавние"
    if not shown:
        caption += "\n\nЗдесь появятся товары, карточки которых вы открывали."
    keyboard.adjust(2)
    keyboard.row(back_button("menu:open"))
    await edit_screen(callback, caption, keyboard.as_markup())
