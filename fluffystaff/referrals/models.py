from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from fluffystaff.database import Base


class ManualReferralInvitation(Base):
    __tablename__ = "manual_referral_invitations"

    recipient_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), primary_key=True, autoincrement=False,
    )
    inviter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"))
    token: Mapped[str] = mapped_column(String(16))
