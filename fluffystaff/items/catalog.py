from itertools import islice

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from fluffystaff.balance.formatting import rubles
from fluffystaff.items.locations import City
from fluffystaff.items.products import DEMO_PRODUCTS, product_variants

CITIES_PER_PAGE = 14
PRODUCTS_PER_PAGE = 24


class CityChoice(CallbackData, prefix="items_city"):
    city_id: str


class CityPage(CallbackData, prefix="items_cities"):
    index: int


class DistrictPage(CallbackData, prefix="items_page"):
    city_id: str
    page: int


class DistrictChoice(CallbackData, prefix="items_district"):
    city_id: str
    district_id: str


class ProductsPage(DistrictChoice, prefix="items_products"):
    page: int


class ProductChoice(CallbackData, prefix="items_product"):
    city_id: str
    district_id: str
    product_id: str


class QuantityChoice(ProductChoice, prefix="it_qty"):
    quantity: int


class FavoriteChoice(ProductChoice, prefix="it_fav"):
    pass


def product_keyboard(
    city_id: str, district_id: str, product_ids: list[str], page: int, back: DistrictPage,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * PRODUCTS_PER_PAGE
    for product_id in product_ids[start:start + PRODUCTS_PER_PAGE]:
        builder.button(
            text=f"🔮 {DEMO_PRODUCTS[product_id]}",
            callback_data=ProductChoice(
                city_id=city_id, district_id=district_id, product_id=product_id,
            ),
        )
    builder.adjust(2)
    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton(
            text="◀ Предыдущая",
            callback_data=ProductsPage(city_id=city_id, district_id=district_id, page=page - 1).pack(),
        ))
    if start + PRODUCTS_PER_PAGE < len(product_ids):
        navigation.append(InlineKeyboardButton(
            text="Следующая ▶",
            callback_data=ProductsPage(city_id=city_id, district_id=district_id, page=page + 1).pack(),
        ))
    if navigation:
        builder.row(*navigation)
    builder.row(back_button(back.pack()))
    return builder.as_markup()


def demo_product_actions(product: ProductChoice, page: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for quantity, price in product_variants(product.product_id).items():
        builder.button(
            text=f"{quantity} шт · {rubles(price)}",
            callback_data=QuantityChoice(**product.model_dump(), quantity=quantity),
        )
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="📦 Предзаказ", callback_data="items:demo_action"))
    builder.row(InlineKeyboardButton(
        text="⭐ В избранное", callback_data=FavoriteChoice(**product.model_dump()).pack(),
    ))
    back = ProductsPage(city_id=product.city_id, district_id=product.district_id, page=page)
    builder.row(back_button(back.pack()))
    return builder.as_markup()


def city_keyboard(
    cities: dict[str, City], page: int, last_page: int, *,
    choice: type[CityChoice] = CityChoice, navigation_page: type[CityPage] = CityPage,
    back: str = "menu:open",
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * CITIES_PER_PAGE
    for city_id, city in islice(cities.items(), start, start + CITIES_PER_PAGE):
        builder.button(text=f"🏙 {city.name}", callback_data=choice(city_id=city_id))
    builder.adjust(2)
    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton(
            text="◀ Предыдущая", callback_data=navigation_page(index=page - 1).pack(),
        ))
    if page < last_page:
        navigation.append(InlineKeyboardButton(
            text="Следующая ▶", callback_data=navigation_page(index=page + 1).pack(),
        ))
    if navigation:
        builder.row(*navigation)
    builder.row(back_button(back))
    return builder.as_markup()


def district_page_count(city: City) -> int:
    return (len(city.districts) + city.districts_per_page - 1) // city.districts_per_page


def district_keyboard(
    city_id: str, city: City, page: int, back: str = "items:catalog", *,
    choice: type[DistrictChoice] = DistrictChoice, navigation_page: type[DistrictPage] = DistrictPage,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * city.districts_per_page
    stop = start + city.districts_per_page
    for district_id, name in islice(city.districts.items(), start, stop):
        builder.button(
            text=f"📍 {name}",
            callback_data=choice(city_id=city_id, district_id=district_id),
        )
    builder.adjust(2)

    navigation = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="◀ Предыдущая",
                callback_data=navigation_page(city_id=city_id, page=page - 1).pack(),
            )
        )
    if page + 1 < district_page_count(city):
        navigation.append(
            InlineKeyboardButton(
                text="Следующая ▶",
                callback_data=navigation_page(city_id=city_id, page=page + 1).pack(),
            )
        )
    if navigation:
        builder.row(*navigation)

    builder.row(back_button(back))
    return builder.as_markup()


def back_button(callback_data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text="↩️ Назад", callback_data=callback_data)
