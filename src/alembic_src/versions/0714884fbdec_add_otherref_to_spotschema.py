"""add otherRef to spotschema

Revision ID: 0714884fbdec
Revises: 1ee1106ba8ba
Create Date: 2026-12-12 22:42:19.018025

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0714884fbdec'
down_revision: Union[str, None] = '1ee1106ba8ba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("spots", sa.Column("otherReferences", sa.String, nullable=True))


def downgrade() -> None:
    op.drop_column("spots", "otherReferences")
