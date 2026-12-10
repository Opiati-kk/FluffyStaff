from dataclasses import dataclass

from aiogram.types import User as TelegramUser
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fluffystaff.items.locations import City
from fluffystaff.items.models import WorkerAssortment
from fluffystaff.items.products import DEMO_PRODUCTS, district_products
from fluffystaff.items.worker_locations import catalog_owner_ids, load_catalog_cities
from fluffystaff.profile.repository import save_user


@dataclass(frozen=True)
class Catalog:
    cities: dict[str, City]
    assortments: dict[tuple[str, str], list[str]]

    def products_at(self, city_id: str, district_id: str) -> list[str]:
        city = self.cities.get(city_id)
        if city is None or district_id not in city.districts:
            return []
        selection = self.assortments.get((city_id, district_id))
        if selection is None:
            return district_products(city_id, district_id)
        return [product_id for product_id in selection if product_id in DEMO_PRODUCTS]


async def load_catalog(viewer_id: int, session: AsyncSession, *, own_only: bool = False) -> Catalog:
    owner_ids = [viewer_id] if own_only else await catalog_owner_ids(viewer_id, session)
    cities = await load_catalog_cities(viewer_id, owner_ids, session)
    rows = await session.scalars(
        select(WorkerAssortment)
        .where(WorkerAssortment.worker_id.in_(owner_ids))
        .order_by(WorkerAssortment.worker_id == viewer_id),
    )
    assortments = {(row.city_id, row.district_id): row.product_ids for row in rows}
    return Catalog(cities, assortments)


async def catalog_for_viewer(viewer_id: int, sessions: async_sessionmaker, *, own_only: bool = False) -> Catalog:
    async with sessions() as session:
        return await load_catalog(viewer_id, session, own_only=own_only)


async def save_assortment(
    worker: TelegramUser, city_id: str, district_id: str, selection: list[str], sessions: async_sessionmaker,
) -> bool:
    async with sessions.begin() as session:
        cities = await load_catalog_cities(worker.id, [worker.id], session)
        city = cities.get(city_id)
        if city is None or district_id not in city.districts:
            return False
        await save_user(session, worker)
        statement = insert(WorkerAssortment).values(
            worker_id=worker.id, city_id=city_id, district_id=district_id, product_ids=selection,
        )
        await session.execute(statement.on_conflict_do_update(
            index_elements=[WorkerAssortment.worker_id, WorkerAssortment.city_id, WorkerAssortment.district_id],
            set_={"product_ids": statement.excluded.product_ids},
        ))
        return True
