#!/usr/bin/env python3
"""Recompute every product's variant group (Phase 6): run after the catalog changes. Safe to re-run.

Products of one brand and type whose titles differ only in colour words share a group
(app/catalog/variants.py); search shows one card per group. Migration f2b8d4e6a1c3 runs this once.

    python scripts/group_variants.py --database-url postgresql://USER:PASSWORD@localhost:5433/multi_agent_baseline
"""

import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from app.catalog.variants import assign_variant_groups  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL", ""))
    args = parser.parse_args()
    if not args.database_url.startswith("postgresql"):
        print("needs a Postgres --database-url (or DATABASE_URL)")
        return 2
    with create_engine(args.database_url).begin() as conn:
        print(f"{assign_variant_groups(conn)} variant groups")
    return 0


if __name__ == "__main__":
    sys.exit(main())
