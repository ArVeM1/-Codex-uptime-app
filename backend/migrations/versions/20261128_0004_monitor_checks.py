"""Schedule existing monitors immediately and store minute-level availability."""

from alembic import op
import sqlalchemy as sa

revision = "20261128_0004"
down_revision = "20260915_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Enable polling and minute history."""
    with op.batch_alter_table("monitors") as table:
        table.add_column(sa.Column("next_check", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
        table.add_column(sa.Column("lease", sa.String(36)))
        table.add_column(sa.Column("checked_at", sa.DateTime(timezone=True)))
        table.add_column(sa.Column("http_status", sa.Integer()))
        table.add_column(sa.Column("check_error", sa.String(32)))
        table.create_index("ix_monitors_next_check", ["next_check"])
    op.create_table(
        "check_minutes",
        sa.Column("monitor_id", sa.String(36), sa.ForeignKey("monitors.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("minute", sa.BigInteger(), primary_key=True),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("successful", sa.Integer(), nullable=False),
    )
    op.create_index("ix_check_minutes_minute", "check_minutes", ["minute"])


def downgrade() -> None:
    """Remove scheduling and historical counters."""
    op.drop_table("check_minutes")
    with op.batch_alter_table("monitors") as table:
        table.drop_index("ix_monitors_next_check")
        for column in ("next_check", "lease", "checked_at", "http_status", "check_error"):
            table.drop_column(column)
