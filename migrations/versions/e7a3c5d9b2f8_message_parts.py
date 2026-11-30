"""messages keep what the reply showed: product cards, filter chips, order cards (Phase 6, cause 2)

Revision ID: e7a3c5d9b2f8
Revises: d6b2e8f1a4c7
Create Date: 2026-11-28 18:00:00.000000

Reopening a chat restored only the reply text: cards, chips and a waiting Yes/No question were lost, so
the screen no longer matched what the conversation's state said was shown. Older messages stay text only.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e7a3c5d9b2f8"
down_revision: Union[str, Sequence[str], None] = "d6b2e8f1a4c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("messages")}
    if "parts" not in columns:
        op.add_column("messages", sa.Column("parts", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("messages", "parts")
