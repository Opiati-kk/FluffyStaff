"""Audit changes to the store balance at the database level."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.create_check_constraint("ck_users_balance_rub_nonnegative", "users", "balance_rub >= 0")
    op.create_table(
        "balance_audit",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("previous_rub", sa.BigInteger(), nullable=False),
        sa.Column("current_rub", sa.BigInteger(), nullable=False),
        sa.Column("database_role", sa.Text(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.func.clock_timestamp(), nullable=False),
    )
    op.execute("""
        CREATE FUNCTION record_balance_change() RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            INSERT INTO balance_audit (telegram_id, previous_rub, current_rub, database_role)
            VALUES (
                NEW.telegram_id,
                CASE WHEN TG_OP = 'INSERT' THEN 0 ELSE OLD.balance_rub END,
                NEW.balance_rub,
                current_user
            );
            RETURN NULL;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER users_audit_balance_update
        AFTER UPDATE ON users
        FOR EACH ROW
        WHEN (OLD.balance_rub IS DISTINCT FROM NEW.balance_rub)
        EXECUTE FUNCTION record_balance_change()
    """)
    op.execute("""
        CREATE TRIGGER users_audit_opening_balance
        AFTER INSERT ON users
        FOR EACH ROW
        WHEN (NEW.balance_rub <> 0)
        EXECUTE FUNCTION record_balance_change()
    """)


def downgrade():
    op.execute("DROP TRIGGER users_audit_opening_balance ON users")
    op.execute("DROP TRIGGER users_audit_balance_update ON users")
    op.execute("DROP FUNCTION record_balance_change()")
    op.drop_table("balance_audit")
    op.drop_constraint("ck_users_balance_rub_nonnegative", "users", type_="check")
