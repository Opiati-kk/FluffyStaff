"""Audit confirmed administrator balance adjustments."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "balance_adjustments",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("admin_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("operation", sa.String(8), nullable=False),
        sa.Column("previous_rub", sa.BigInteger(), nullable=False),
        sa.Column("current_rub", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade():
    op.drop_table("balance_adjustments")
