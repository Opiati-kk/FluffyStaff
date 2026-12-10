from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.items.assortment import catalog_for_viewer
from fluffystaff.items.catalog import (
    CITIES_PER_PAGE,
    PRODUCTS_PER_PAGE,
    CityChoice,
    CityPage,
    DistrictChoice,
    DistrictPage,
    ProductChoice,
    ProductsPage,
    city_keyboard,
    demo_product_actions,
    district_keyboard,
    district_page_count,
    product_keyboard,
)
from fluffystaff.items.checkout import router as checkout_router
from fluffystaff.items.favorites import router as favorites_router
from fluffystaff.items.products import DEMO_PRODUCTS
from fluffystaff.items.recent import record_view, router as recent_router
from fluffystaff.items.worker_locations import cities_for_viewer
from fluffystaff.menu.screens import edit_screen

router = Router(name="items")
router.include_routers(checkout_router, favorites_router, recent_router)


@router.callback_query(F.data == "items:catalog")
async def choose_city(callback: CallbackQuery, sessions: async_sessionmaker) -> None:
    await show_city_page(callback, sessions, page=0)


@router.callback_query(CityPage.filter())
async def turn_city_page(
    callback: CallbackQuery, callback_data: CityPage, sessions: async_sessionmaker,
) -> None:
    await show_city_page(callback, sessions, page=callback_data.index)


async def show_city_page(callback: CallbackQuery, sessions: async_sessionmaker, page: int) -> None:
    cities = await cities_for_viewer(callback.from_user.id, sessions)
    last_page = (len(cities) - 1) // CITIES_PER_PAGE
    page = min(max(page, 0), last_page)
    caption = "📍 Выберите город"
    if last_page:
        caption += f"\nСтраница {page + 1} из {last_page + 1}"
    await edit_screen(callback, caption, city_keyboard(cities, page, last_page))


@router.callback_query(CityChoice.filter())
async def choose_district(
    callback: CallbackQuery, callback_data: CityChoice, sessions: async_sessionmaker,
) -> None:
    await show_district_page(callback, callback_data.city_id, sessions, page=0)


@router.callback_query(DistrictPage.filter())
async def turn_district_page(
    callback: CallbackQuery, callback_data: DistrictPage, sessions: async_sessionmaker,
) -> None:
    await show_district_page(callback, callback_data.city_id, sessions, page=callback_data.page)


async def show_district_page(
    callback: CallbackQuery, city_id: str, sessions: async_sessionmaker, page: int,
) -> None:
    cities = await cities_for_viewer(callback.from_user.id, sessions)
    city = cities.get(city_id)
    if city is None:
        await callback.answer("Этот город недоступен.", show_alert=True)
        return

    city_page = list(cities).index(city_id) // CITIES_PER_PAGE
    back = CityPage(index=city_page).pack() if city_page else "items:catalog"
    page_count = max(1, district_page_count(city))
    if not 0 <= page < page_count:
        await callback.answer("Эта страница недоступна.", show_alert=True)
        return

    prompt = f"📍 Выберите {city.area_label}" if city.districts else "Для этого города пока нет районов."
    caption = f"🏙 {city.name}\n\n{prompt}"
    if page_count > 1:
        caption += f"\nСтраница {page + 1} из {page_count}"
    await edit_screen(callback, caption, district_keyboard(city_id, city, page, back))


@router.callback_query(DistrictChoice.filter())
@router.callback_query(ProductsPage.filter())
async def open_catalog(
    callback: CallbackQuery, callback_data: DistrictChoice | ProductsPage, sessions: async_sessionmaker,
) -> None:
    catalog = await catalog_for_viewer(callback.from_user.id, sessions)
    city = catalog.cities.get(callback_data.city_id)
    if city is None or callback_data.district_id not in city.districts:
        await callback.answer("Этот район недоступен.", show_alert=True)
        return

    district_page = list(city.districts).index(callback_data.district_id) // city.districts_per_page
    back = DistrictPage(city_id=callback_data.city_id, page=district_page)
    product_ids = catalog.products_at(callback_data.city_id, callback_data.district_id)
    page = callback_data.page if isinstance(callback_data, ProductsPage) else 0
    last_page = max(0, (len(product_ids) - 1) // PRODUCTS_PER_PAGE)
    page = min(max(page, 0), last_page)
    caption = "🛍 Выберите товар" if product_ids else "В этом районе пока нет товаров."
    if last_page:
        caption += f"\nСтраница {page + 1} из {last_page + 1}"
    await edit_screen(
        callback,
        caption,
        product_keyboard(callback_data.city_id, callback_data.district_id, product_ids, page, back),
    )


@router.callback_query(ProductChoice.filter())
async def open_product(
    callback: CallbackQuery, callback_data: ProductChoice, sessions: async_sessionmaker,
) -> None:
    city_id, district_id, product_id = callback_data.city_id, callback_data.district_id, callback_data.product_id
    catalog = await catalog_for_viewer(callback.from_user.id, sessions)
    product_ids = catalog.products_at(city_id, district_id)
    if product_id not in product_ids:
        await callback.answer("Этот товар недоступен.", show_alert=True)
        return

    await record_view(callback, callback_data, sessions)
    city = catalog.cities[city_id]
    await edit_screen(
        callback,
        f"🛍 {DEMO_PRODUCTS[product_id]}\n📍 {city.name} · {city.districts[district_id]}"
        "\n\nВыберите количество.",
        demo_product_actions(callback_data, product_ids.index(product_id) // PRODUCTS_PER_PAGE),
    )


@router.callback_query(F.data == "items:demo_action")
async def show_demo_action(callback: CallbackQuery) -> None:
    await callback.answer("Кнопка пока в разработке.", show_alert=True)
