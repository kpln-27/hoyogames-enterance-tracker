"""Personal language and manually saved Genshin UID."""

import sqlalchemy as sa
from alembic import op

revision = "87b35a964aea"
down_revision = "ab6104dba4cf"


def upgrade():
    op.add_column(
        "server_preferences", sa.Column("language", sa.String(), nullable=True)
    )
    op.add_column(
        "server_preferences", sa.Column("saved_uid", sa.String(), nullable=True)
    )


def downgrade():
    with op.batch_alter_table("server_preferences") as table:
        table.drop_column("saved_uid")
        table.drop_column("language")
