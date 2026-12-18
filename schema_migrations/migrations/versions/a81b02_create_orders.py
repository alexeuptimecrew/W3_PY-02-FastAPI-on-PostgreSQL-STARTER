"""create orders

Revision ID: a81b02
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "a81b02"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_email", sa.String(length=254), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("total", sa.Numeric(precision=10, scale=2), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("orders")
