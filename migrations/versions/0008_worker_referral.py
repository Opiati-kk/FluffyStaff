"""Store worker referral codes and accepted invitations."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("worker_referral_code", sa.String(24)))
    op.add_column("users", sa.Column("referred_by", sa.BigInteger()))
    op.create_unique_constraint("uq_users_worker_referral_code", "users", ["worker_referral_code"])
    op.create_foreign_key("fk_users_referred_by", "users", "users", ["referred_by"], ["telegram_id"])


def downgrade():
    op.drop_constraint("fk_users_referred_by", "users", type_="foreignkey")
    op.drop_constraint("uq_users_worker_referral_code", "users", type_="unique")
    op.drop_column("users", "referred_by")
    op.drop_column("users", "worker_referral_code")
