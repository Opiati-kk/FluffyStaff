from collections import defaultdict
from dataclasses import replace
from secrets import token_urlsafe
from typing import Literal
from unicodedata import normalize

from aiogram.types import User as TelegramUser
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fluffystaff.items.locations import CITIES, City
from fluffystaff.items.models import WorkerCity, WorkerDistrict
from fluffystaff.profile.models import User
from fluffystaff.profile.repository import save_user


def location_name_key(name: str) -> str:
    return normalize("NFC", name.casefold()).replace("ё", "е")


async def add_worker_city(worker: TelegramUser, name: str, sessions: async_sessionmaker) -> bool:
    key = location_name_key(name)
    if any(location_name_key(city.name) == key for city in CITIES.values()):
        return False

    async with sessions.begin() as session:
        await save_user(session, worker)
        statement = (
            insert(WorkerCity).values(worker_id=worker.id, name=name, name_key=key)
            .on_conflict_do_nothing(index_elements=[WorkerCity.worker_id, WorkerCity.name_key])
            .returning(WorkerCity.id)
        )
        return await session.scalar(statement) is not None


async def load_cities(
    viewer_id: int, owner_ids: list[int], session: AsyncSession,
) -> dict[str, City]:
    statement = select(WorkerCity).where(
        WorkerCity.worker_id.in_(owner_ids),
    ).order_by(WorkerCity.worker_id != viewer_id, WorkerCity.id.desc())
    custom = {f"w_{city.id}": City(city.name, {}) for city in await session.scalars(statement)}
    return {**custom, **CITIES}


async def cities_for_worker(worker_id: int, sessions: async_sessionmaker) -> dict[str, City]:
    async with sessions() as session:
        return await load_cities(worker_id, [worker_id], session)


async def catalog_owner_ids(viewer_id: int, session: AsyncSession) -> list[int]:
    referrer_id = await session.scalar(select(User.referred_by).where(User.telegram_id == viewer_id))
    return [viewer_id] if referrer_id is None else [viewer_id, referrer_id]


async def load_catalog_cities(
    viewer_id: int, owner_ids: list[int], session: AsyncSession,
) -> dict[str, City]:
    cities = await load_cities(viewer_id, owner_ids, session)
    statement = select(WorkerDistrict).where(
        WorkerDistrict.worker_id.in_(owner_ids),
    ).order_by(WorkerDistrict.worker_id != viewer_id, WorkerDistrict.name_key, WorkerDistrict.id)
    districts_by_city = defaultdict(dict)
    for district in await session.scalars(statement):
        if district.city_id in cities:
            districts_by_city[district.city_id][district.id] = district.name
    for city_id, districts in districts_by_city.items():
        city = cities[city_id]
        cities[city_id] = replace(city, districts={**districts, **city.districts})
    return cities


async def cities_for_viewer(viewer_id: int, sessions: async_sessionmaker) -> dict[str, City]:
    async with sessions() as session:
        owner_ids = await catalog_owner_ids(viewer_id, session)
        return await load_catalog_cities(viewer_id, owner_ids, session)


async def add_worker_district(
    worker: TelegramUser, city_id: str, name: str, sessions: async_sessionmaker,
) -> Literal["saved", "duplicate", "unavailable"]:
    key = location_name_key(name)
    async with sessions.begin() as session:
        city = (await load_cities(worker.id, [worker.id], session)).get(city_id)
        if city is None:
            return "unavailable"
        if any(location_name_key(district) == key for district in city.districts.values()):
            return "duplicate"
        await save_user(session, worker)
        # Keep the identifier short enough for Telegram's 64-byte callback limit.
        statement = (
            insert(WorkerDistrict).values(
                id=f"d_{token_urlsafe(9)}", worker_id=worker.id, city_id=city_id, name=name, name_key=key,
            )
            .on_conflict_do_nothing(
                index_elements=[WorkerDistrict.worker_id, WorkerDistrict.city_id, WorkerDistrict.name_key],
            )
            .returning(WorkerDistrict.id)
        )
        return "saved" if await session.scalar(statement) is not None else "duplicate"
