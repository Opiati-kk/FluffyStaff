"""Add demo credits, favorites and purchase receipts."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users", sa.Column("demo_balance", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.create_table(
        "favorites",
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), primary_key=True),
        sa.Column("product_id", sa.String(32), primary_key=True),
        sa.Column("city_id", sa.String(32), nullable=False),
        sa.Column("district_id", sa.String(32), nullable=False),
    )
    op.create_table(
        "demo_purchases",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), nullable=False),
        sa.Column("price", sa.BigInteger(), nullable=False),
    )


def downgrade():
    op.drop_table("demo_purchases")
    op.drop_table("favorites")
    op.drop_column("users", "demo_balance")
