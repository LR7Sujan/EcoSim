"""Idempotent PostgreSQL schema and scenario migration script for EcoSim."""

import sqlite3
from contextlib import closing
from pathlib import Path

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.scenario_store import PostgresScenarioStore


def migrate(sqlite_path: Path | None = None, database_url: str | None = None) -> int:
    settings = Settings()
    target_url = database_url or settings.database_url
    if not target_url:
        raise SystemExit("ECOSIM_DATABASE_URL (or DATABASE_URL / POSTGRES_URL) is required.")

    source_db = sqlite_path or (PROJECT_ROOT / "backend" / "data" / "local" / "scenarios.sqlite3")
    pg_store = PostgresScenarioStore(target_url)
    pg_store.initialize()

    if not source_db.exists():
        print(f"Schema initialized. No local SQLite file at {source_db}; 0 rows migrated.")
        return 0

    with closing(sqlite3.connect(source_db)) as s_conn:
        s_conn.row_factory = sqlite3.Row
        rows = s_conn.execute(
            "SELECT id, scenario_name, region, region_name, target_year, created_at, payload FROM scenarios"
        ).fetchall()

    migrated = 0
    with closing(pg_store._connect()) as p_conn:
        cur = p_conn.cursor()
        for row in rows:
            cur.execute(
                """
                INSERT INTO scenarios (id, scenario_name, region, region_name, target_year, created_at, payload)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    row["id"],
                    row["scenario_name"],
                    row["region"],
                    row["region_name"],
                    row["target_year"],
                    row["created_at"],
                    row["payload"],
                ),
            )
            migrated += cur.rowcount
        p_conn.commit()

    print(f"PostgreSQL schema ready. Migrated {migrated} new scenario(s) from {source_db} (total source: {len(rows)}).")
    return migrated


if __name__ == "__main__":
    migrate()
