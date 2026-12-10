from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class WorkerGrant(Base):
    __tablename__ = "worker_grants"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
