"""Create URL and click analytics tables.

Revision ID: 0001_create_url_tables
Revises:
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_create_url_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "urls",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("original_url", sa.Text(), nullable=False),
        sa.Column("short_code", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "click_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "click_count >= 0",
            name="ck_urls_click_count_nonnegative",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("short_code", name="uq_urls_short_code"),
    )
    op.create_index("ix_urls_created_at", "urls", ["created_at"], unique=False)
    op.create_index("ix_urls_expires_at", "urls", ["expires_at"], unique=False)
    op.create_table(
        "url_clicks",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("url_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "clicked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["url_id"], ["urls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_url_clicks_url_id_clicked_at",
        "url_clicks",
        ["url_id", "clicked_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_url_clicks_url_id_clicked_at", table_name="url_clicks")
    op.drop_table("url_clicks")
    op.drop_index("ix_urls_expires_at", table_name="urls")
    op.drop_index("ix_urls_created_at", table_name="urls")
    op.drop_table("urls")
