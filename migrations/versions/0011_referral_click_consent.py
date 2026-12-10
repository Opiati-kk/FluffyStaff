"""Store independent consent and recipient preference for click notices."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users", sa.Column("share_referral_clicks", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "users", sa.Column("worker_click_notifications", sa.Boolean(), server_default=sa.true(), nullable=False),
    )


def downgrade():
    op.drop_column("users", "worker_click_notifications")
    op.drop_column("users", "share_referral_clicks")
