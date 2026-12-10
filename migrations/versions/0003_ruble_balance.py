"""Add a ruble balance and purchase records."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users", sa.Column("balance_rub", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.create_table(
        "purchases",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), nullable=False),
        sa.Column("price_rub", sa.BigInteger(), nullable=False),
    )


def downgrade():
    op.drop_table("purchases")
    op.drop_column("users", "balance_rub")
