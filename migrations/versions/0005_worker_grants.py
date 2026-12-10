"""Store local worker grants."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "worker_grants",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True, autoincrement=False),
    )


def downgrade():
    op.drop_table("worker_grants")
