import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

from pydantic import ValidationError

from .scenario_schemas import SavedScenario, ScenarioList, ScenarioSummary
from .simulation_schemas import SimulationResponse


class ScenarioStore:
    def __init__(self, path: Path):
        self.path = path
        self._initialized = False
        self._lock = Lock()

    def _connect(self) -> sqlite3.Connection:
        self.initialize()
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self._lock:
            if self._initialized:
                return
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path)) as connection, connection:
                connection.executescript("""
                    CREATE TABLE IF NOT EXISTS scenarios (
                        id TEXT PRIMARY KEY,
                        scenario_name TEXT NOT NULL,
                        region TEXT NOT NULL,
                        region_name TEXT NOT NULL,
                        target_year INTEGER NOT NULL,
                        created_at TEXT NOT NULL,
                        payload TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS scenarios_created ON scenarios(created_at, id);
                    CREATE INDEX IF NOT EXISTS scenarios_region_year ON scenarios(region, target_year);
                """)
            self._initialized = True

    @staticmethod
    def _read(connection: sqlite3.Connection, scenario_id: UUID) -> SavedScenario | None:
        row = connection.execute("SELECT * FROM scenarios WHERE id = ?", (str(scenario_id),)).fetchone()
        if row is None:
            return None
        try:
            simulation = SimulationResponse.model_validate_json(row["payload"])
        except ValidationError as exc:
            raise sqlite3.DatabaseError("Invalid stored scenario payload") from exc
        simulation = simulation.model_copy(update={"scenario_name": row["scenario_name"]})
        return SavedScenario(id=scenario_id, created_at=row["created_at"], simulation=simulation)

    def get(self, scenario_id: UUID) -> SavedScenario | None:
        with closing(self._connect()) as connection:
            return self._read(connection, scenario_id)

    def create(self, scenario_id: UUID, simulation: SimulationResponse) -> SavedScenario:
        region = simulation.baseline_snapshot.region
        with closing(self._connect()) as connection, connection:
            connection.execute("""
                INSERT INTO scenarios (id, scenario_name, region, region_name, target_year, created_at, payload)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO NOTHING
            """, (str(scenario_id), simulation.scenario_name, region.id, region.name, simulation.target_year,
                  datetime.now(UTC).isoformat(), simulation.model_dump_json()))
            return self._read(connection, scenario_id)

    def list(self, *, search: str, region: str | None, year: int | None,
             newest_first: bool, limit: int, offset: int) -> ScenarioList:
        clauses = []
        parameters = []
        if search:
            clauses.append("instr(lower(scenario_name), lower(?)) > 0")
            parameters.append(search)
        if region:
            clauses.append("region = ?")
            parameters.append(region)
        if year is not None:
            clauses.append("target_year = ?")
            parameters.append(year)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        order = "DESC" if newest_first else "ASC"
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN")
            total = connection.execute("SELECT COUNT(*) FROM scenarios" + where, parameters).fetchone()[0]
            rows = connection.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at FROM scenarios"
                + where + f" ORDER BY created_at {order}, id {order} LIMIT ? OFFSET ?",
                (*parameters, limit, offset),
            ).fetchall()
        return ScenarioList(items=[ScenarioSummary(**dict(row)) for row in rows], total=total)

    def rename(self, scenario_id: UUID, name: str) -> SavedScenario | None:
        with closing(self._connect()) as connection, connection:
            connection.execute("UPDATE scenarios SET scenario_name = ? WHERE id = ?", (name, str(scenario_id)))
            return self._read(connection, scenario_id)

    def duplicate(self, scenario_id: UUID) -> SavedScenario | None:
        copy_id = uuid4()
        with closing(self._connect()) as connection, connection:
            connection.execute("""
                INSERT INTO scenarios (id, scenario_name, region, region_name, target_year, created_at, payload)
                SELECT ?, substr(scenario_name, 1, 113) || ' (copy)', region, region_name, target_year, ?, payload
                FROM scenarios WHERE id = ?
            """, (str(copy_id), datetime.now(UTC).isoformat(), str(scenario_id)))
            return self._read(connection, copy_id)

    def delete(self, scenario_id: UUID) -> bool:
        with closing(self._connect()) as connection, connection:
            result = connection.execute("DELETE FROM scenarios WHERE id = ?", (str(scenario_id),))
            return result.rowcount > 0
