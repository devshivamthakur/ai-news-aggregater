"""digest preferences and delivery tracking

Revision ID: 4e3df588d7b0
Revises: 4e3df588d7af
Create Date: 2026-12-13 00:00:00.000000

Adds per-user digest preferences (how many stories per email) and a
``digest_deliveries`` table so the same story is never emailed to the same
user twice. Written to be idempotent and to work on both PostgreSQL and
SQLite (the schema is inspected before each change).
"""
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = '4e3df588d7b0'
down_revision = '4e3df588d7af'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "users" in tables:
        user_cols = {col["name"] for col in inspector.get_columns("users")}
        if "digest_max_articles" not in user_cols:
            op.add_column(
                "users",
                sa.Column(
                    "digest_max_articles",
                    sa.Integer(),
                    nullable=False,
                    server_default="10",
                ),
            )

    if "digest_deliveries" not in tables:
        op.create_table(
            "digest_deliveries",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("news_id", sa.Integer(), nullable=False),
            sa.Column("sent_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["news_id"], ["news.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id", "news_id", name="uq_digest_deliveries_user_news"
            ),
        )
        op.create_index(
            "ix_digest_deliveries_id", "digest_deliveries", ["id"], unique=False
        )
        op.create_index(
            "ix_digest_deliveries_user_sent_at",
            "digest_deliveries",
            ["user_id", "sent_at"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "digest_deliveries" in tables:
        op.drop_table("digest_deliveries")

    if "users" in tables:
        user_cols = {col["name"] for col in inspector.get_columns("users")}
        if "digest_max_articles" in user_cols:
            with op.batch_alter_table("users") as batch_op:
                batch_op.drop_column("digest_max_articles")
