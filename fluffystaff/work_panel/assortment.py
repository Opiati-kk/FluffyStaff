from secrets import token_hex
from typing import Literal

from aiogram import F, Router
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.items.assortment import catalog_for_viewer, save_assortment
from fluffystaff.items.catalog import (
    CITIES_PER_PAGE,
    CityChoice,
    CityPage,
    DistrictChoice,
    DistrictPage,
    city_keyboard,
    district_keyboard,
    district_page_count,
)
from fluffystaff.items.products import DEMO_PRODUCTS
from fluffystaff.items.worker_locations import cities_for_worker
from fluffystaff.menu.screens import edit_screen
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="worker_assortment")
PRODUCT_IDS = tuple(DEMO_PRODUCTS)
PRODUCTS_PER_PAGE = 12


class AssortmentCity(CityChoice, prefix="stock_city"):
    pass


class AssortmentCityPage(CityPage, prefix="stock_cities"):
    pass


class AssortmentDistrict(DistrictChoice, prefix="stock_district"):
    pass


class AssortmentDistrictPage(DistrictPage, prefix="stock_districts"):
    pass


class AssortmentEdit(CallbackData, prefix="stock_edit"):
    token: str
    step: Literal["page", "toggle", "save"]
    index: int = 0


async def can_edit(callback: CallbackQuery, worker_access: WorkerAccess) -> bool:
    if isinstance(callback.message, Message) and await worker_access.is_worker(callback.from_user.id):
        return True
    await callback.answer("Редактирование ассортимента недоступно.", show_alert=True)
    return False


@router.callback_query(F.data == "worker:edit_assortment")
@router.callback_query(AssortmentCityPage.filter())
async def pick_city(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker, callback_data: AssortmentCityPage | None = None,
) -> None:
    if not await can_edit(callback, worker_access):
        return
    await state.clear()
    cities = await cities_for_worker(callback.from_user.id, sessions)
    last_page = (len(cities) - 1) // CITIES_PER_PAGE
    page = min(max(callback_data.index, 0), last_page) if callback_data else 0
    caption = "📍 Выберите город"
    if last_page:
        caption += f"\nСтраница {page + 1} из {last_page + 1}"
    await edit_screen(callback, caption, city_keyboard(
        cities, page, last_page, choice=AssortmentCity, navigation_page=AssortmentCityPage, back="worker:menu",
    ))


@router.callback_query(AssortmentCity.filter())
@router.callback_query(AssortmentDistrictPage.filter())
async def pick_district(
    callback: CallbackQuery, callback_data: AssortmentCity | AssortmentDistrictPage,
    state: FSMContext, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await can_edit(callback, worker_access):
        return
    catalog = await catalog_for_viewer(callback.from_user.id, sessions, own_only=True)
    city_id = callback_data.city_id
    city = catalog.cities.get(city_id)
    if city is None:
        await callback.answer("Этот город недоступен.", show_alert=True)
        return
    await state.clear()
    page_count = max(1, district_page_count(city))
    page = callback_data.page if isinstance(callback_data, AssortmentDistrictPage) else 0
    page = min(max(page, 0), page_count - 1)
    city_page = list(catalog.cities).index(city_id) // CITIES_PER_PAGE
    back = AssortmentCityPage(index=city_page).pack()
    prompt = f"📍 Выберите {city.area_label}" if city.districts else "Для этого города пока нет районов."
    caption = f"🏙 {city.name}\n\n{prompt}"
    if page_count > 1:
        caption += f"\nСтраница {page + 1} из {page_count}"
    await edit_screen(callback, caption, district_keyboard(
        city_id, city, page, back, choice=AssortmentDistrict, navigation_page=AssortmentDistrictPage,
    ))


@router.callback_query(AssortmentDistrict.filter())
async def open_editor(
    callback: CallbackQuery, callback_data: AssortmentDistrict, state: FSMContext,
    worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await can_edit(callback, worker_access):
        return
    catalog = await catalog_for_viewer(callback.from_user.id, sessions, own_only=True)
    city_id, district_id = callback_data.city_id, callback_data.district_id
    city = catalog.cities.get(city_id)
    if city is None or district_id not in city.districts:
        await callback.answer("Этот район недоступен.", show_alert=True)
        return
    district_page = list(city.districts).index(district_id) // city.districts_per_page
    draft = {
        "token": token_hex(8),
        "message_id": callback.message.message_id,
        "city_id": city_id,
        "district_id": district_id,
        "location": f"{city.name} · {city.districts[district_id]}",
        "selection": catalog.products_at(city_id, district_id),
        "back": AssortmentDistrictPage(city_id=city_id, page=district_page).pack(),
    }
    await state.clear()
    await state.update_data(assortment=draft)
    await show_editor(callback, draft, page=0)


async def show_editor(callback: CallbackQuery, draft: dict, page: int) -> None:
    token = draft["token"]
    selected = set(draft["selection"])
    last_page = (len(PRODUCT_IDS) - 1) // PRODUCTS_PER_PAGE
    page = min(max(page, 0), last_page)
    start = page * PRODUCTS_PER_PAGE
    keyboard = InlineKeyboardBuilder()
    for index, product_id in enumerate(PRODUCT_IDS[start:start + PRODUCTS_PER_PAGE], start=start):
        mark = "✅" if product_id in selected else "⬜"
        keyboard.button(
            text=f"{mark} {DEMO_PRODUCTS[product_id]}",
            callback_data=AssortmentEdit(token=token, step="toggle", index=index),
        )
    keyboard.adjust(2)
    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton(
            text="◀ Предыдущая", callback_data=AssortmentEdit(token=token, step="page", index=page - 1).pack(),
        ))
    if page < last_page:
        navigation.append(InlineKeyboardButton(
            text="Следующая ▶", callback_data=AssortmentEdit(token=token, step="page", index=page + 1).pack(),
        ))
    if navigation:
        keyboard.row(*navigation)
    keyboard.row(
        InlineKeyboardButton(text="💾 Сохранить", callback_data=AssortmentEdit(token=token, step="save").pack()),
        InlineKeyboardButton(text="❌ Отмена", callback_data=draft["back"]),
    )
    caption = (
        f"📍 {draft['location']}\n\n"
        f"Отметьте товары для каталога. Выбрано: {len(selected)}.\n"
        f"Страница {page + 1} из {last_page + 1}"
    )
    await edit_screen(callback, caption, keyboard.as_markup())


@router.callback_query(AssortmentEdit.filter())
async def edit_assortment(
    callback: CallbackQuery, callback_data: AssortmentEdit, state: FSMContext,
    worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await can_edit(callback, worker_access):
        return
    draft = (await state.get_data()).get("assortment")
    if not draft or callback_data.token != draft["token"] or callback.message.message_id != draft["message_id"]:
        await callback.answer("Откройте редактирование района заново.", show_alert=True)
        return

    selection = draft["selection"]
    if callback_data.step == "save":
        saved = await save_assortment(
            callback.from_user, draft["city_id"], draft["district_id"], selection, sessions,
        )
        await state.clear()
        if not saved:
            await callback.answer("Этот район недоступен.", show_alert=True)
            return
        keyboard = InlineKeyboardBuilder()
        keyboard.button(text="↩️ К районам", callback_data=draft["back"])
        keyboard.button(text="Меню воркера", callback_data="worker:menu")
        await edit_screen(
            callback, f"✅ Ассортимент сохранён\n\n📍 {draft['location']}\nТоваров в каталоге: {len(selection)}",
            keyboard.as_markup(),
        )
        return

    index = callback_data.index
    if callback_data.step == "page":
        await show_editor(callback, draft, index)
        return
    if not 0 <= index < len(PRODUCT_IDS):
        await callback.answer("Этот товар недоступен.", show_alert=True)
        return
    product_id = PRODUCT_IDS[index]
    if product_id in selection:
        selection.remove(product_id)
    else:
        selection.append(product_id)
    await state.update_data(assortment=draft)
    await show_editor(callback, draft, index // PRODUCTS_PER_PAGE)
