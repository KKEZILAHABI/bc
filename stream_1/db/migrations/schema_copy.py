"""Generates contracts/schema.sql: python -m stream_1.db.migrations.schema_copy."""

from pathlib import Path

from stream_1.db.migrations.runner import migration_files

SCHEMA_FILE = Path(__file__).parents[3] / "contracts" / "schema.sql"


def joined_migrations() -> str:
    """Return all migrations joined in order."""
    return "\n".join(path.read_text(encoding="utf-8") for path in migration_files())


if __name__ == "__main__":
    SCHEMA_FILE.write_text(joined_migrations(), encoding="utf-8")
