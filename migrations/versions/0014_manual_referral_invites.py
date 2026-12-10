"""Store pending invitations entered by Telegram ID."""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "manual_referral_invitations",
        sa.Column(
            "recipient_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id", ondelete="CASCADE"),
            primary_key=True, autoincrement=False,
        ),
        sa.Column(
            "inviter_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token", sa.String(16), nullable=False),
    )


def downgrade():
    op.drop_table("manual_referral_invitations")
