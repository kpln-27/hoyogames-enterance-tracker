"""Personal daily reset reminders."""

import sqlalchemy as sa
from alembic import op

revision = "71ec4021ca37"
down_revision = "8b121512a9e3"


def upgrade():
    op.create_table(
        "reminders",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True),
        sa.Column("minutes_before", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("minutes_before BETWEEN 1 AND 1439"),
    )
    op.create_index("ix_reminders_due_at", "reminders", ["due_at"])


def downgrade():
    op.drop_table("reminders")
