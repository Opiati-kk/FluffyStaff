from aiogram import F, Router
from aiogram.filters.callback_data import CallbackData
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.items.models import Purchase
from fluffystaff.menu.screens import edit_screen, open_placeholder

router = Router(name="orders")

PURCHASES_PER_PAGE = 4


class PurchasePage(CallbackData, prefix="orders_page"):
    page: int


@router.callback_query(F.data == "orders:history")
async def open_orders(callback: CallbackQuery, sessions: async_sessionmaker) -> None:
    await show_purchase_page(callback, sessions, page=0)


@router.callback_query(PurchasePage.filter())
async def turn_purchase_page(
    callback: CallbackQuery, callback_data: PurchasePage, sessions: async_sessionmaker,
) -> None:
    await show_purchase_page(callback, sessions, callback_data.page)


async def show_purchase_page(callback: CallbackQuery, sessions: async_sessionmaker, page: int) -> None:
    if page < 0:
        await callback.answer("Эта страница недоступна.", show_alert=True)
        return
    statement = (
        select(Purchase)
        .where(Purchase.user_id == callback.from_user.id)
        .order_by(Purchase.created_at.desc().nulls_last(), Purchase.id.desc())
        .offset(page * PURCHASES_PER_PAGE)
        .limit(PURCHASES_PER_PAGE + 1)
    )
    async with sessions() as session:
        rows = (await session.scalars(statement)).all()
    if not rows and page:
        await callback.answer("Эта страница недоступна.", show_alert=True)
        return

    caption = "📦 Мои покупки"
    if not rows:
        caption += "\n\nЗдесь появятся ваши оформленные покупки."
    for purchase in rows[:PURCHASES_PER_PAGE]:
        if purchase.product_name is None:
            caption += f"\n\nЗаказ №{purchase.id} · {rubles(purchase.price_rub)}"
            continue
        caption += (
            f"\n\n{purchase.product_name[:90]} · {purchase.quantity} шт"
            f"\n{purchase.city_name} · {purchase.district_name}"
            f"\n{rubles(purchase.price_rub)} · {purchase.created_at:%d.%m.%Y}"
        )

    navigation = []
    if page:
        navigation.append(InlineKeyboardButton(
            text="◀ Предыдущая", callback_data=PurchasePage(page=page - 1).pack(),
        ))
    if len(rows) > PURCHASES_PER_PAGE:
        navigation.append(InlineKeyboardButton(
            text="Следующая ▶", callback_data=PurchasePage(page=page + 1).pack(),
        ))
    keyboard = [[InlineKeyboardButton(text="↩️ В меню", callback_data="menu:open")]]
    if navigation:
        keyboard.insert(0, navigation)
    await edit_screen(callback, caption, InlineKeyboardMarkup(inline_keyboard=keyboard))


@router.callback_query(F.data == "orders:delivery")
async def open_delivery(callback: CallbackQuery) -> None:
    await open_placeholder(callback, "🚚 Доставка")
