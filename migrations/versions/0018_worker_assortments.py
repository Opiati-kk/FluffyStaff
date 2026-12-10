"""Store a worker's assortment for a district."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "worker_assortments",
        sa.Column("worker_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), primary_key=True),
        sa.Column("city_id", sa.String(32), primary_key=True),
        sa.Column("district_id", sa.String(32), primary_key=True),
        sa.Column("product_ids", postgresql.ARRAY(sa.String(32)), nullable=False),
    )


def downgrade():
    op.drop_table("worker_assortments")
