"""add product size

Revision ID: 65c3a90cdd6d
Revises: 3082745c3499
Create Date: 2026-11-15 19:37:12.234585

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "65c3a90cdd6d"
down_revision: Union[str, Sequence[str], None] = "3082745c3499"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "products",
        sa.Column("size_amount", sa.Numeric(precision=8, scale=2), nullable=True),
    )
    op.add_column("products", sa.Column("size_unit", sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("products", "size_unit")
    op.drop_column("products", "size_amount")
