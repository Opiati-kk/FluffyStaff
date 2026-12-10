from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class BalanceAudit(Base):
    __tablename__ = "balance_audit"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger)
    previous_rub: Mapped[int] = mapped_column(BigInteger)
    current_rub: Mapped[int] = mapped_column(BigInteger)
    database_role: Mapped[str] = mapped_column(Text)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(),
    )


class BalanceAdjustment(Base):
    __tablename__ = "balance_adjustments"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    admin_id: Mapped[int] = mapped_column(BigInteger)
    user_id: Mapped[int] = mapped_column(BigInteger)
    operation: Mapped[str] = mapped_column(String(8))
    previous_rub: Mapped[int] = mapped_column(BigInteger)
    current_rub: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
