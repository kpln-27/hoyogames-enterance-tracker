"""Personal server preference independent of public profile metadata."""

import sqlalchemy as sa
from alembic import op

revision = "ab6104dba4cf"
down_revision = "71ec4021ca37"


def upgrade():
    op.create_table(
        "server_preferences",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True),
        sa.Column("server", sa.String(), nullable=False),
        sa.Column("timezone", sa.String(), nullable=True),
    )


def downgrade():
    op.drop_table("server_preferences")
