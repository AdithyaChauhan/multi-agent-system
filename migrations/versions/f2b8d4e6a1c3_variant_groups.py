"""catalog data: products in another colour, or listed twice, share a variant group (Phase 6, cause 5)

Revision ID: f2b8d4e6a1c3
Revises: e7a3c5d9b2f8
Create Date: 2026-11-28 19:00:00.000000

The top 3 showed the same watch twice, and once the same Fire-Boltt Phoenix three times: the catalog
lists 41 exact duplicates and colour variants as separate products. app/catalog/variants.py groups
them (same brand and type, titles equal apart from colour words); search shows one card per group.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from app.catalog.variants import assign_variant_groups

revision: str = "f2b8d4e6a1c3"
down_revision: Union[str, Sequence[str], None] = "e7a3c5d9b2f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("products")}
    if "variant_group" not in columns:
        op.add_column("products", sa.Column("variant_group", sa.Integer(), nullable=True))
        op.create_index("ix_products_variant_group", "products", ["variant_group"])
    assign_variant_groups(op.get_bind())


def downgrade() -> None:
    op.drop_index("ix_products_variant_group", table_name="products")
    op.drop_column("products", "variant_group")
