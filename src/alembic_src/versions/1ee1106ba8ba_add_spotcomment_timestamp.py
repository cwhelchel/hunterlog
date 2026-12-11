"""add spotcomment timestamp

Revision ID: 1ee1106ba8ba
Revises: ad083738e9d4
Create Date: 2026-12-09 18:36:07.498160

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1ee1106ba8ba'
down_revision: Union[str, None] = 'ad083738e9d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("comments", sa.Column(
        "inserted",
        sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("comments", column_name="inserted")
