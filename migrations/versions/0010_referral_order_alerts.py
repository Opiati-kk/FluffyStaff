"""Store separate consent and worker preferences for order alerts."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    for column in ("share_referral_orders", "worker_order_notifications"):
        op.add_column(
            "users", sa.Column(column, sa.Boolean(), server_default=sa.false(), nullable=False),
        )


def downgrade():
    for column in ("worker_order_notifications", "share_referral_orders"):
        op.drop_column("users", column)
