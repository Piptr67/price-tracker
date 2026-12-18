"""add price_pln to price_history

Revision ID: af2d6620b70d
Revises: f63756a8104d
Create Date: 2026-12-18 00:57:14.595458

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "af2d6620b70d"
down_revision: Union[str, Sequence[str], None] = "f63756a8104d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("price_history", sa.Column("price_pln", sa.Numeric(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("price_history", "price_pln")
