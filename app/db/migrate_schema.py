"""
Schema migration: Add category/subcategory columns and SSO fields
"""

from sqlalchemy import inspect, text
from app.db.database import engine


def migrate_schema():
    """Add new columns for flexible categorization and SSO"""

    with engine.connect() as conn:
        # Add category and subcategory columns to products
        conn.execute(text("""
            ALTER TABLE products 
            ADD COLUMN IF NOT EXISTS category VARCHAR,
            ADD COLUMN IF NOT EXISTS subcategory VARCHAR
        """))

        # Make products columns nullable
        conn.execute(text("""
            ALTER TABLE products 
            ALTER COLUMN type DROP NOT NULL,
            ALTER COLUMN brand DROP NOT NULL,
            ALTER COLUMN description DROP NOT NULL,
            ALTER COLUMN attributes DROP NOT NULL
        """))

        # Make review_id and spec_id nullable
        conn.execute(text("""
            ALTER TABLE reviews 
            ALTER COLUMN review_id DROP NOT NULL
        """))

        conn.execute(text("""
            ALTER TABLE specs 
            ALTER COLUMN spec_id DROP NOT NULL
        """))

        # Add SSO fields to users table
        conn.execute(text("""
            ALTER TABLE users 
            ADD COLUMN IF NOT EXISTS email VARCHAR,
            ADD COLUMN IF NOT EXISTS name VARCHAR,
            ADD COLUMN IF NOT EXISTS google_id VARCHAR,
            ADD COLUMN IF NOT EXISTS auth_provider VARCHAR DEFAULT 'anonymous'
        """))

        # Make email and google_id unique (but handle NULL values)
        conn.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email 
            ON users(email) WHERE email IS NOT NULL;
            
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google_id 
            ON users(google_id) WHERE google_id IS NOT NULL;
        """))

        conn.commit()
        print("✓ Schema migration complete (with SSO support)")


# Columns newer than some databases the app may start on (SQLite test files, Postgres restores).
# Alembic adds them on a migrated database; this keeps the others readable.
ADDED_COLUMNS = {
    "support_tickets": {
        "priority": "VARCHAR",
        "safety_alert": "BOOLEAN DEFAULT FALSE",  # FALSE, not 0: Postgres rejects an integer default
    },
    # Phase 6, migration d6b2e8f1a4c7
    "orders": {"delivered_at": "TIMESTAMP WITH TIME ZONE", "expected_at": "TIMESTAMP WITH TIME ZONE"},
    "messages": {"parts": "JSON"},
}


def ensure_added_columns() -> None:
    """Add the columns in ADDED_COLUMNS that an older database is missing."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.connect() as conn:
        for table, additions in ADDED_COLUMNS.items():
            if table not in tables:
                continue
            present = {column["name"] for column in inspector.get_columns(table)}
            for column_name, ddl in additions.items():
                if column_name not in present:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column_name} {ddl}"))
        conn.commit()


if __name__ == "__main__":
    migrate_schema()
