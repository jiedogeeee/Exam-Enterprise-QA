from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize enterprise QA SQLite database.")
    parser.add_argument(
        "--data-root",
        default=str(Path(__file__).resolve().parents[4] / "enterprise-qa-data"),
        help="Path to enterprise-qa-data directory.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output database path. Defaults to <data-root>/enterprise.db",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing database file.",
    )
    args = parser.parse_args()

    data_root = Path(args.data_root).resolve()
    schema_path = data_root / "schema.sql"
    seed_path = data_root / "seed_data.sql"
    output_path = Path(args.output).resolve() if args.output else data_root / "enterprise.db"

    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    if not seed_path.exists():
        raise FileNotFoundError(f"Seed file not found: {seed_path}")

    if output_path.exists():
        if not args.force:
            raise FileExistsError(f"Database already exists: {output_path}. Use --force to overwrite.")
        output_path.unlink()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(output_path)
    try:
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        connection.executescript(seed_path.read_text(encoding="utf-8"))
        connection.commit()
    finally:
        connection.close()

    print(f"Initialized database: {output_path}")


if __name__ == "__main__":
    main()
