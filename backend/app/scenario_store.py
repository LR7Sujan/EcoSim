import sqlite3
import ssl
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, unquote, urlparse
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


def _parse_pg_params(database_url: str) -> dict:
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)
    sslmode = (query.get("sslmode") or [""])[0].lower()
    kwargs = {
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
        "database": parsed.path.lstrip("/") or "postgres",
    }
    if sslmode in {"require", "verify-ca", "verify-full"} or "ssl=true" in parsed.query.lower():
        ctx = ssl.create_default_context()
        if sslmode == "require":
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        kwargs["ssl_context"] = ctx
    return kwargs


class PostgresScenarioStore:
    """PostgreSQL-backed scenario store for persistent serverless deployments."""

    def __init__(self, database_url: str):
        self.database_url = database_url
        self._params = _parse_pg_params(database_url)
        self._initialized = False
        self._lock = Lock()

    def _connect(self):
        import pg8000.dbapi

        self.initialize()
        return pg8000.dbapi.connect(**self._params)

    def initialize(self) -> None:
        with self._lock:
            if self._initialized:
                return
            import pg8000.dbapi

            with closing(pg8000.dbapi.connect(**self._params)) as conn:
                cur = conn.cursor()
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS scenarios (
                        id TEXT PRIMARY KEY,
                        scenario_name TEXT NOT NULL,
                        region TEXT NOT NULL,
                        region_name TEXT NOT NULL,
                        target_year INTEGER NOT NULL,
                        created_at TEXT NOT NULL,
                        payload TEXT NOT NULL
                    )
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS scenarios_created ON scenarios(created_at, id)")
                cur.execute("CREATE INDEX IF NOT EXISTS scenarios_region_year ON scenarios(region, target_year)")
                conn.commit()
            self._initialized = True

    @staticmethod
    def _read_row(row, scenario_id: UUID) -> SavedScenario | None:
        if row is None:
            return None
        _, scenario_name, _, _, _, created_at, payload = row
        simulation = SimulationResponse.model_validate_json(payload)
        simulation = simulation.model_copy(update={"scenario_name": scenario_name})
        return SavedScenario(id=scenario_id, created_at=created_at, simulation=simulation)

    def get(self, scenario_id: UUID) -> SavedScenario | None:
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at, payload "
                "FROM scenarios WHERE id = %s",
                (str(scenario_id),),
            )
            return self._read_row(cur.fetchone(), scenario_id)

    def create(self, scenario_id: UUID, simulation: SimulationResponse) -> SavedScenario:
        region = simulation.baseline_snapshot.region
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO scenarios (id, scenario_name, region, region_name, target_year, created_at, payload)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    str(scenario_id),
                    simulation.scenario_name,
                    region.id,
                    region.name,
                    simulation.target_year,
                    datetime.now(UTC).isoformat(),
                    simulation.model_dump_json(),
                ),
            )
            conn.commit()
            cur.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at, payload "
                "FROM scenarios WHERE id = %s",
                (str(scenario_id),),
            )
            return self._read_row(cur.fetchone(), scenario_id)

    def list(
        self, *, search: str, region: str | None, year: int | None, newest_first: bool, limit: int, offset: int
    ) -> ScenarioList:
        clauses = []
        parameters: list = []
        if search:
            clauses.append("POSITION(LOWER(%s) IN LOWER(scenario_name)) > 0")
            parameters.append(search)
        if region:
            clauses.append("region = %s")
            parameters.append(region)
        if year is not None:
            clauses.append("target_year = %s")
            parameters.append(year)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        order = "DESC" if newest_first else "ASC"
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM scenarios" + where, tuple(parameters))
            total = cur.fetchone()[0]
            cur.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at FROM scenarios"
                + where
                + f" ORDER BY created_at {order}, id {order} LIMIT %s OFFSET %s",
                (*parameters, limit, offset),
            )
            rows = cur.fetchall()
        items = [
            ScenarioSummary(
                id=r[0], scenario_name=r[1], region=r[2], region_name=r[3], target_year=r[4], created_at=r[5]
            )
            for r in rows
        ]
        return ScenarioList(items=items, total=total)

    def rename(self, scenario_id: UUID, name: str) -> SavedScenario | None:
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute("UPDATE scenarios SET scenario_name = %s WHERE id = %s", (name, str(scenario_id)))
            conn.commit()
            cur.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at, payload "
                "FROM scenarios WHERE id = %s",
                (str(scenario_id),),
            )
            return self._read_row(cur.fetchone(), scenario_id)

    def duplicate(self, scenario_id: UUID) -> SavedScenario | None:
        copy_id = uuid4()
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO scenarios (id, scenario_name, region, region_name, target_year, created_at, payload)
                SELECT %s, SUBSTRING(scenario_name FROM 1 FOR 113) || ' (copy)', region, region_name, target_year, %s, payload
                FROM scenarios WHERE id = %s
                """,
                (str(copy_id), datetime.now(UTC).isoformat(), str(scenario_id)),
            )
            conn.commit()
            cur.execute(
                "SELECT id, scenario_name, region, region_name, target_year, created_at, payload "
                "FROM scenarios WHERE id = %s",
                (str(copy_id),),
            )
            return self._read_row(cur.fetchone(), copy_id)

    def delete(self, scenario_id: UUID) -> bool:
        with closing(self._connect()) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM scenarios WHERE id = %s", (str(scenario_id),))
            deleted = cur.rowcount > 0
            conn.commit()
            return deleted


def create_scenario_store(path: Path, database_url: str | None = None):
    if database_url and database_url.strip():
        return PostgresScenarioStore(database_url.strip())
    return ScenarioStore(path)
