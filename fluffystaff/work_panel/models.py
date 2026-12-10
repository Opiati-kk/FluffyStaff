from datetime import date

from sqlalchemy import BigInteger, Date
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class WorkerProfilePreview(Base):
    __tablename__ = "worker_profile_previews"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    balance_rub: Mapped[int | None] = mapped_column(BigInteger)
    order_count: Mapped[int | None] = mapped_column(BigInteger)
    registration_date: Mapped[date | None] = mapped_column(Date)
