"""Store districts published by an individual worker."""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "worker_districts",
        sa.Column("id", sa.String(14), primary_key=True),
        sa.Column("worker_id", sa.BigInteger(), sa.ForeignKey("users.telegram_id"), nullable=False),
        sa.Column("city_id", sa.String(32), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("name_key", sa.Text(), nullable=False),
        sa.UniqueConstraint("worker_id", "city_id", "name_key", name="uq_worker_districts_worker_city_name"),
    )


def downgrade():
    op.drop_table("worker_districts")
