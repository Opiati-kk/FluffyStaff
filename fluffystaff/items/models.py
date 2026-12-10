from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class WorkerCity(Base):
    __tablename__ = "worker_cities"
    __table_args__ = (
        UniqueConstraint("worker_id", "name_key", name="uq_worker_cities_worker_name"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    worker_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    name: Mapped[str] = mapped_column(String(80))
    name_key: Mapped[str] = mapped_column(Text)


class WorkerDistrict(Base):
    __tablename__ = "worker_districts"
    __table_args__ = (
        UniqueConstraint("worker_id", "city_id", "name_key", name="uq_worker_districts_worker_city_name"),
    )

    id: Mapped[str] = mapped_column(String(14), primary_key=True)
    worker_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    city_id: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(80))
    name_key: Mapped[str] = mapped_column(Text)


class WorkerAssortment(Base):
    __tablename__ = "worker_assortments"

    worker_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"), primary_key=True)
    city_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    district_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    product_ids: Mapped[list[str]] = mapped_column(ARRAY(String(32)))


class Favorite(Base):
    __tablename__ = "favorites"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    city_id: Mapped[str] = mapped_column(String(32))
    district_id: Mapped[str] = mapped_column(String(32))


class DemoPurchase(Base):
    __tablename__ = "demo_purchases"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    price: Mapped[int] = mapped_column(BigInteger)


class Purchase(Base):
    __tablename__ = "purchases"
    __table_args__ = (Index("ix_purchases_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"))
    price_rub: Mapped[int] = mapped_column(BigInteger)
    product_name: Mapped[str | None] = mapped_column(Text)
    city_name: Mapped[str | None] = mapped_column(String(100))
    district_name: Mapped[str | None] = mapped_column(String(100))
    quantity: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecentView(Base):
    __tablename__ = "recent_views"
    __table_args__ = (Index("ix_recent_views_user_viewed", "user_id", "viewed_at"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    city_id: Mapped[str] = mapped_column(String(32))
    district_id: Mapped[str] = mapped_column(String(32))
    viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
