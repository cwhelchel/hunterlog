"""add qrz data to activator

Revision ID: ad083738e9d4
Revises: d5f0a4dc515c
Create Date: 2026-12-06 20:04:09.426137

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ad083738e9d4'
down_revision: Union[str, None] = 'd5f0a4dc515c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # add columns to hold QRZ.com data for activators
    op.add_column("activators", sa.Column("is_qrz", sa.Boolean, server_default=sa.text("0")))
    op.add_column("activators", sa.Column("qrz_img", sa.String, nullable=True))


def downgrade() -> None:
    op.drop_column("activators", "is_qrz")
    op.drop_column("activators", "qrz_img")
