"""Per-user game visibility preferences."""

import sqlalchemy as sa
from alembic import op

revision = "921acfac8b71"
down_revision = "87b35a964aea"


def upgrade():
    op.create_table(
        "saved_uids",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True),
        sa.Column("game", sa.String(), primary_key=True),
        sa.Column("uid", sa.String(), nullable=False),
    )
    op.execute(
        "INSERT INTO saved_uids (telegram_id,game,uid) SELECT telegram_id,'genshin',saved_uid FROM server_preferences WHERE saved_uid IS NOT NULL"
    )
    with op.batch_alter_table("server_preferences") as table:
        table.drop_column("saved_uid")
    op.create_table(
        "hidden_games",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True),
        sa.Column("game", sa.String(), primary_key=True),
    )


def downgrade():
    op.add_column(
        "server_preferences", sa.Column("saved_uid", sa.String(), nullable=True)
    )
    op.execute(
        "INSERT OR IGNORE INTO server_preferences (telegram_id,server) SELECT telegram_id,'Europe' FROM saved_uids WHERE game='genshin'"
    )
    op.execute(
        "UPDATE server_preferences SET saved_uid=(SELECT uid FROM saved_uids WHERE game='genshin' AND telegram_id=server_preferences.telegram_id)"
    )
    op.drop_table("saved_uids")
    op.drop_table("hidden_games")
