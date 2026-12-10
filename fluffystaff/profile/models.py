from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, false, func, true
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("balance_rub >= 0", name="ck_users_balance_rub_nonnegative"),
        UniqueConstraint("worker_referral_code", name="uq_users_worker_referral_code"),
    )

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    first_name: Mapped[str] = mapped_column(String(255))
    username: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    demo_balance: Mapped[int] = mapped_column(BigInteger, server_default="0")
    balance_rub: Mapped[int] = mapped_column(BigInteger, server_default="0")
    worker_referral_code: Mapped[str | None] = mapped_column(String(24))
    referred_by: Mapped[int | None] = mapped_column(ForeignKey("users.telegram_id", name="fk_users_referred_by"))
    share_referral_profile: Mapped[bool] = mapped_column(server_default=false())
    share_referral_orders: Mapped[bool] = mapped_column(server_default=false())
    worker_order_notifications: Mapped[bool] = mapped_column(server_default=false())
    share_referral_clicks: Mapped[bool] = mapped_column(server_default=false())
    worker_click_notifications: Mapped[bool] = mapped_column(server_default=true())
    allow_referrer_messages: Mapped[bool] = mapped_column(server_default=false())
    share_referral_topup_amount: Mapped[bool] = mapped_column(server_default=false())
