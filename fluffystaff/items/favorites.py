from aiogram import F, Router
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.items.assortment import catalog_for_viewer, load_catalog
from fluffystaff.items.catalog import FavoriteChoice, ProductChoice, back_button
from fluffystaff.items.models import Favorite
from fluffystaff.items.products import DEMO_PRODUCTS
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.repository import save_user

router = Router(name="favorites")


@router.callback_query(FavoriteChoice.filter())
async def add_favorite(
    callback: CallbackQuery, callback_data: FavoriteChoice, sessions: async_sessionmaker,
) -> None:
    catalog = await catalog_for_viewer(callback.from_user.id, sessions)
    if callback_data.product_id not in catalog.products_at(
        callback_data.city_id, callback_data.district_id,
    ):
        await callback.answer("Этот товар недоступен.", show_alert=True)
        return

    async with sessions.begin() as session:
        await save_user(session, callback.from_user)
        statement = insert(Favorite).values(user_id=callback.from_user.id, **callback_data.model_dump())
        await session.execute(statement.on_conflict_do_update(
            index_elements=[Favorite.user_id, Favorite.product_id],
            set_={"city_id": statement.excluded.city_id, "district_id": statement.excluded.district_id},
        ))
    await callback.answer("Товар в избранном.")


@router.callback_query(F.data == "items:favorites")
async def show_favorites(callback: CallbackQuery, sessions: async_sessionmaker) -> None:
    statement = select(Favorite).where(Favorite.user_id == callback.from_user.id).order_by(Favorite.product_id)
    keyboard = InlineKeyboardBuilder()
    async with sessions() as session:
        catalog = await load_catalog(callback.from_user.id, session)
        for item in await session.scalars(statement):
            if item.product_id in catalog.products_at(item.city_id, item.district_id):
                keyboard.button(
                    text=DEMO_PRODUCTS[item.product_id],
                    callback_data=ProductChoice(
                        city_id=item.city_id, district_id=item.district_id, product_id=item.product_id,
                    ),
                )
    caption = "⭐ Избранное"
    if not keyboard.export():
        caption += "\n\nДобавьте товар из его карточки."
    keyboard.adjust(2)
    keyboard.row(back_button("menu:open"))
    await edit_screen(callback, caption, keyboard.as_markup())
