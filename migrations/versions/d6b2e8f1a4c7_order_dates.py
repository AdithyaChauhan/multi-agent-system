"""orders get their own dates: delivered_at and expected_at (Phase 6, cause 5)

Revision ID: d6b2e8f1a4c7
Revises: c3a9d2e7f4b1
Create Date: 2026-11-28 12:00:00.000000

Orders had no dates of their own, so tracking replies showed the mock carrier's fixed May 2026 dates
and no reply could say whether an order was late or still returnable. `created_at` stays the date the
order was placed. Existing orders are filled from it: a delivered order arrived 4 days after it was
placed, an order on its way is expected 6 days after. Eval fixtures and demo shoppers set their own.
"""

from datetime import timedelta
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d6b2e8f1a4c7"
down_revision: Union[str, Sequence[str], None] = "c3a9d2e7f4b1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DELIVERED_AFTER = timedelta(days=4)
EXPECTED_AFTER = timedelta(days=6)
ON_ITS_WAY = ("shipped", "in transit", "in_transit", "out for delivery", "out_for_delivery")


def upgrade() -> None:
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("orders")}
    for name in ("delivered_at", "expected_at"):
        if name not in columns:
            op.add_column("orders", sa.Column(name, sa.DateTime(timezone=True), nullable=True))

    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            "SELECT id, status, created_at FROM orders "
            "WHERE created_at IS NOT NULL AND delivered_at IS NULL AND expected_at IS NULL"
        )
    ).all()
    for row_id, status, created in rows:
        status = (status or "").lower()
        if status == "delivered":
            bind.execute(
                sa.text("UPDATE orders SET delivered_at = :d WHERE id = :i"),
                {"d": created + DELIVERED_AFTER, "i": row_id},
            )
        elif status in ON_ITS_WAY:
            bind.execute(
                sa.text("UPDATE orders SET expected_at = :d WHERE id = :i"),
                {"d": created + EXPECTED_AFTER, "i": row_id},
            )


def downgrade() -> None:
    op.drop_column("orders", "expected_at")
    op.drop_column("orders", "delivered_at")
