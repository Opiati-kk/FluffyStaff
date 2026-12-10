"""Store purchase details and recently viewed products."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("purchases", sa.Column("product_name", sa.Text()))
    op.add_column("purchases", sa.Column("city_name", sa.String(100)))
    op.add_column("purchases", sa.Column("district_name", sa.String(100)))
    op.add_column("purchases", sa.Column("quantity", sa.Integer()))
    op.add_column("purchases", sa.Column("created_at", sa.DateTime(timezone=True)))
    op.alter_column("purchases", "created_at", server_default=sa.func.now())
    op.create_index("ix_purchases_user_created", "purchases", ["user_id", "created_at"])
    op.create_table(
        "recent_views",
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), primary_key=True),
        sa.Column("product_id", sa.String(32), primary_key=True),
        sa.Column("city_id", sa.String(32), nullable=False),
        sa.Column("district_id", sa.String(32), nullable=False),
        sa.Column("viewed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_recent_views_user_viewed", "recent_views", ["user_id", "viewed_at"])


def downgrade():
    op.drop_table("recent_views")
    op.drop_index("ix_purchases_user_created", table_name="purchases")
    for column in ("created_at", "quantity", "district_name", "city_name", "product_name"):
        op.drop_column("purchases", column)
