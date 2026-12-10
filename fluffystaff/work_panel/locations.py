from unicodedata import normalize

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.items.catalog import CITIES_PER_PAGE, CityChoice, CityPage, city_keyboard
from fluffystaff.items.worker_locations import add_worker_city, add_worker_district, cities_for_worker
from fluffystaff.menu.screens import edit_screen
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="worker_locations")
LOCATION_NAME_LIMIT = 80
CANCEL = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="❌ Отмена", callback_data="worker:menu")],
])
WORKER_MENU = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="↩️ Меню воркера", callback_data="worker:menu")],
])


class CityInput(StatesGroup):
    name = State()


class DistrictInput(StatesGroup):
    name = State()


class DistrictCityChoice(CityChoice, prefix="worker_dcity"):
    pass


class DistrictCityPage(CityPage, prefix="worker_dcities"):
    pass


def parse_location_name(text: str) -> str | None:
    name = normalize("NFC", " ".join(text.split()))
    if name and len(name) <= LOCATION_NAME_LIMIT and name.isprintable():
        return name
    return None


@router.callback_query(F.data == "worker:add_city")
async def ask_for_city(callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess) -> None:
    if not isinstance(callback.message, Message) or not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Добавление города недоступно.", show_alert=True)
        return
    await state.clear()
    await state.set_state(CityInput.name)
    await edit_screen(callback, "Введите название города.", CANCEL)


@router.message(CityInput.name, F.text)
async def save_city(
    message: Message, state: FSMContext, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(message.from_user.id):
        await state.clear()
        await message.answer("Добавление города недоступно.")
        return

    name = parse_location_name(message.text)
    if name is None:
        await message.answer(f"Введите название города длиной до {LOCATION_NAME_LIMIT} символов.")
        return
    if not await add_worker_city(message.from_user, name, sessions):
        await message.answer("Такой город уже есть в основном или вашем каталоге. Введите другое название.")
        return

    await state.clear()
    await message.answer(
        f"✅ Город «{name}» добавлен. Он виден в каталоге вам и привязанным к вам пользователям.",
        reply_markup=WORKER_MENU,
    )


@router.callback_query(F.data == "worker:add_district")
@router.callback_query(DistrictCityPage.filter())
async def pick_district_city(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker, callback_data: DistrictCityPage | None = None,
) -> None:
    if not isinstance(callback.message, Message) or not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Добавление района недоступно.", show_alert=True)
        return
    await state.clear()
    cities = await cities_for_worker(callback.from_user.id, sessions)
    last_page = (len(cities) - 1) // CITIES_PER_PAGE
    page = min(max(callback_data.index, 0), last_page) if callback_data else 0
    caption = "📍 Выберите город, в который хотите добавить район"
    if last_page:
        caption += f"\nСтраница {page + 1} из {last_page + 1}"
    keyboard = city_keyboard(
        cities, page, last_page, choice=DistrictCityChoice, navigation_page=DistrictCityPage,
        back="worker:menu",
    )
    await edit_screen(callback, caption, keyboard)


@router.callback_query(DistrictCityChoice.filter())
async def ask_for_district(
    callback: CallbackQuery, callback_data: DistrictCityChoice, state: FSMContext,
    worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not isinstance(callback.message, Message) or not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Добавление района недоступно.", show_alert=True)
        return
    cities = await cities_for_worker(callback.from_user.id, sessions)
    city = cities.get(callback_data.city_id)
    if city is None:
        await callback.answer("В этот город нельзя добавить район.", show_alert=True)
        return
    await state.clear()
    await state.update_data(city_id=callback_data.city_id)
    await state.set_state(DistrictInput.name)
    await edit_screen(callback, f"🏙 {city.name}\n\nВведите название района.", CANCEL)


@router.message(DistrictInput.name, F.text)
async def save_district(
    message: Message, state: FSMContext, worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(message.from_user.id):
        await state.clear()
        await message.answer("Добавление района недоступно.")
        return

    name = parse_location_name(message.text)
    if name is None:
        await message.answer(f"Введите название района длиной до {LOCATION_NAME_LIMIT} символов.")
        return
    city_id = (await state.get_data())["city_id"]
    result = await add_worker_district(message.from_user, city_id, name, sessions)
    if result == "duplicate":
        await message.answer("Такой район уже есть в этом городе. Введите другое название.")
        return

    await state.clear()
    if result == "unavailable":
        await message.answer("В этот город нельзя добавить район.", reply_markup=WORKER_MENU)
        return
    await message.answer(
        f"✅ Район «{name}» добавлен. Он виден в каталоге вам и привязанным к вам пользователям.",
        reply_markup=WORKER_MENU,
    )
