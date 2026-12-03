"""merge_v0135_and_fork_heads

Revision ID: d5e6f7a8b9c0
Revises: e8a3c7d9f1b4, 5e7a2c9d4b13
Create Date: 2026-12-03 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import open_webui.internal.db

revision: str = 'd5e6f7a8b9c0'
down_revision: Union[str, None] = ('e8a3c7d9f1b4', '5e7a2c9d4b13')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
