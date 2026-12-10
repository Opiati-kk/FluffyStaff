from secrets import token_hex
from typing import Literal

from aiogram import Bot, Router
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.items.assortment import catalog_for_viewer, load_catalog
from fluffystaff.items.catalog import FavoriteChoice, ProductChoice, QuantityChoice, back_button
from fluffystaff.items.locations import City
from fluffystaff.items.models import Purchase
from fluffystaff.items.products import DEMO_PRODUCTS, product_variants
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.repository import save_user
from fluffystaff.referrals.order_notifications import notify_referrer_of_order
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="checkout")


class CheckoutAction(CallbackData, prefix="it_order"):
    token: str
    step: Literal["review", "cancel", "purchase"]


async def show_summary(callback: CallbackQuery, quote: dict, city: City) -> None:
    item = ProductChoice.model_validate(quote["item"])
    caption = (
        f"🛍 {DEMO_PRODUCTS[item.product_id]}\n\n"
        f"Город: {city.name}\n"
        f"Район: {city.districts[item.district_id]}\n"
        f"Количество: {quote['quantity']} шт\n"
        f"Цена: {rubles(quote['price'])}"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="✅ Всё верно",
            callback_data=CheckoutAction(token=quote["token"], step="review").pack(),
        )],
        [InlineKeyboardButton(
            text="⭐ В избранное", callback_data=FavoriteChoice(**item.model_dump()).pack(),
        )],
        [back_button(item.pack()), InlineKeyboardButton(text="Меню", callback_data="menu:open")],
    ])
    await edit_screen(callback, caption, keyboard)


@router.callback_query(QuantityChoice.filter())
async def choose_quantity(
    callback: CallbackQuery, callback_data: QuantityChoice, state: FSMContext, sessions: async_sessionmaker,
) -> None:
    catalog = await catalog_for_viewer(callback.from_user.id, sessions)
    if callback_data.product_id not in catalog.products_at(
        callback_data.city_id, callback_data.district_id,
    ):
        await callback.answer("Этот товар недоступен.", show_alert=True)
        return
    price = product_variants(callback_data.product_id).get(callback_data.quantity)
    if price is None:
        await callback.answer("Этот вариант недоступен.", show_alert=True)
        return
    quote = {
        "token": token_hex(8),
        "item": callback_data.model_dump(exclude={"quantity"}),
        "quantity": callback_data.quantity,
        "price": price,
        "confirmed": False,
    }
    await state.clear()
    await state.update_data(demo_quote=quote)
    await show_summary(callback, quote, catalog.cities[callback_data.city_id])


@router.callback_query(CheckoutAction.filter())
async def checkout(
    callback: CallbackQuery,
    callback_data: CheckoutAction,
    state: FSMContext,
    sessions: async_sessionmaker,
    bot: Bot,
    worker_access: WorkerAccess,
) -> None:
    quote = (await state.get_data()).get("demo_quote")
    if quote is None or quote["token"] != callback_data.token:
        await callback.answer("Откройте карточку товара заново.", show_alert=True)
        return

    token = quote["token"]
    price = quote["price"]
    item = ProductChoice.model_validate(quote["item"])
    if callback_data.step in ("review", "cancel"):
        catalog = await catalog_for_viewer(callback.from_user.id, sessions)
        if item.product_id not in catalog.products_at(item.city_id, item.district_id):
            await state.clear()
            await callback.answer("Этот товар недоступен.", show_alert=True)
            return

    if callback_data.step == "review":
        quote["confirmed"] = True
        await state.update_data(demo_quote=quote)
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="✅ Оформить", callback_data=CheckoutAction(token=token, step="purchase").pack(),
            )],
            [InlineKeyboardButton(
                text="↩️ Отменить", callback_data=CheckoutAction(token=token, step="cancel").pack(),
            )],
        ])
        await edit_screen(callback, f"Подтвердите заказ\n\nСписать {rubles(price)} с баланса?", keyboard)
        return

    if callback_data.step == "cancel":
        quote["confirmed"] = False
        await state.update_data(demo_quote=quote)
        await show_summary(callback, quote, catalog.cities[item.city_id])
        return
    if not quote["confirmed"]:
        await callback.answer("Сначала подтвердите заказ.", show_alert=True)
        return

    created = False
    async with sessions.begin() as session:
        # PostgreSQL keeps the user row locked after the profile upsert until commit.
        user = await save_user(session, callback.from_user)
        catalog = await load_catalog(user.telegram_id, session)
        available = item.product_id in catalog.products_at(item.city_id, item.district_id)
        receipt = await session.get(Purchase, token)
        if available and receipt is None and user.balance_rub >= price:
            city = catalog.cities[item.city_id]
            user.balance_rub -= price
            receipt = Purchase(
                id=token,
                user_id=user.telegram_id,
                price_rub=price,
                product_name=DEMO_PRODUCTS[item.product_id],
                city_name=city.name,
                district_name=city.districts[item.district_id],
                quantity=quote["quantity"],
            )
            session.add(receipt)
            created = True
        remaining = user.balance_rub

    if not available:
        await state.clear()
        await callback.answer("Этот товар недоступен.", show_alert=True)
        return

    if receipt is None:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Пополнить баланс", callback_data="balance:top_up")],
            [InlineKeyboardButton(text="Меню", callback_data="menu:open")],
        ])
        await edit_screen(callback, f"🚫 Недостаточно средств\n\nБаланс: {rubles(remaining)}", keyboard)
        return

    await state.clear()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Мои покупки", callback_data="orders:history")],
        [InlineKeyboardButton(text="Меню", callback_data="menu:open")],
    ])
    await edit_screen(callback, f"✅ Заказ оформлен\n\nБаланс: {rubles(remaining)}", keyboard)
    if created:
        await notify_referrer_of_order(callback.from_user.id, bot, worker_access, sessions)
