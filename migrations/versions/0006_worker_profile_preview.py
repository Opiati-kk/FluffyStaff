"""Store private worker profile previews."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "worker_profile_previews",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True, autoincrement=False),
        sa.Column("balance_rub", sa.BigInteger()),
        sa.Column("order_count", sa.BigInteger()),
        sa.Column("registration_date", sa.Date()),
    )


def downgrade():
    op.drop_table("worker_profile_previews")
