import json
import sqlite3
from urllib.parse import parse_qs, urlsplit
from contextlib import closing
from pathlib import Path
from threading import Lock

from .models import Observation

SCHEMA = """
CREATE TABLE IF NOT EXISTS environmental_observations (
    location_id TEXT NOT NULL,
    indicator TEXT NOT NULL,
    period TEXT NOT NULL,
    statistic TEXT NOT NULL,
    series TEXT NOT NULL,
    quality TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY (location_id, indicator, period, statistic, series)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS environment_series ON environmental_observations(series, quality);
CREATE TABLE IF NOT EXISTS environmental_metadata (key TEXT PRIMARY KEY);
"""


IMPORT_SCHEMA = """
CREATE TABLE IF NOT EXISTS environmental_imports (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    imported_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    processed INTEGER NOT NULL,
    changed INTEGER NOT NULL
);
"""


class EnvironmentalStore:
    def __init__(self, path: Path, geography, seed: Path):
        self.path = path
        self.geography = geography
        self.seed = seed
        self.lock = Lock()
        self.ready = False

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def locations(self, *, identifiers=None):
        self.geography.initialize()
        with closing(self.geography.connect()) as db:
            version = self.geography.snapshot(db)
            if identifiers is None:
                rows = db.execute("SELECT id, name, kind FROM locations WHERE version = ?", (version["id"],))
                return {row["id"]: (row["name"], row["kind"]) for row in rows}
            locations = {}
            ordered = sorted(identifiers)
            for start in range(0, len(ordered), 500):
                batch = ordered[start:start + 500]
                placeholders = ",".join("?" for _ in batch)
                rows = db.execute(f"SELECT id, name, kind FROM locations WHERE version=? AND id IN ({placeholders})",
                                  (version["id"], *batch))
                locations.update({row["id"]: (row["name"], row["kind"]) for row in rows})
            return locations

    def initialize(self):
        with self.lock:
            if self.ready:
                return
            with closing(self.connect()) as conn:
                version = conn.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    conn.executescript("BEGIN;\n" + SCHEMA + IMPORT_SCHEMA + "\nPRAGMA user_version=2;\nCOMMIT;")
                elif version == 1:
                    conn.executescript("BEGIN;\n" + IMPORT_SCHEMA + "\nPRAGMA user_version=2;\nCOMMIT;")
                elif version != 2:
                    raise sqlite3.DatabaseError("Unsupported environmental schema")
                if conn.execute("SELECT 1 FROM environmental_metadata WHERE key='bundled-v1'").fetchone():
                    self.ready = True
                    return
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    if not conn.execute("SELECT 1 FROM environmental_metadata WHERE key='bundled-v1'").fetchone():
                        source = (Observation.model_validate_json(line)
                                  for line in self.seed.read_text(encoding="utf-8").splitlines() if line.strip())
                        source = list(source)
                        result = self._write(conn, source, self.locations(identifiers={row.location_id for row in source}))
                        self._record_import(conn, "bundled-v1", result)
                        conn.execute("INSERT INTO environmental_metadata VALUES ('bundled-v1')")
            self.ready = True

    def import_records(self, rows, *, source="local import"):
        self.initialize()
        rows = list(rows)
        locations = self.locations(identifiers={row.location_id for row in rows})
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            result = self._write(conn, rows, locations)
            self._record_import(conn, source, result)
            return result

    @staticmethod
    def _record_import(conn, source, result):
        if result["processed"]:
            conn.execute("INSERT INTO environmental_imports(source, processed, changed) VALUES (?, ?, ?)",
                         (source, result["processed"], result["changed"]))

    @staticmethod
    def _write(conn, rows, locations):
        seen = {}
        changed = 0
        for row in rows:
            if row.location_id not in locations:
                raise ValueError(f"Unknown official location ID: {row.location_id}")
            kind = locations[row.location_id][1]
            if (row.quality == "state_level_observation" and kind not in {"state", "union_territory"}
                    or row.quality == "district_level_observation" and kind not in {"district", "historic_district"}):
                raise ValueError("Observation quality is inconsistent with the location scope")
            key = (row.location_id, row.indicator, row.period, row.statistic, row.series)
            payload = row.model_dump_json(exclude_unset=True)
            if key in seen and seen[key] != payload:
                raise ValueError(f"Conflicting duplicate observation: {key}")
            seen[key] = payload
            changed += conn.execute("""
                INSERT INTO environmental_observations VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(location_id, indicator, period, statistic, series) DO UPDATE SET
                    payload=excluded.payload, quality=excluded.quality
                WHERE excluded.payload != environmental_observations.payload
                  AND json_extract(excluded.payload,'$.retrieval_date') >=
                      json_extract(environmental_observations.payload,'$.retrieval_date')
            """, (*key, row.quality, payload)).rowcount
        return {"processed": len(seen), "changed": changed}

    def summary(self):
        self.initialize()
        with closing(self.connect()) as conn:
            rows = conn.execute("""
                SELECT series, indicator, quality, COUNT(*) AS observations,
                    COUNT(DISTINCT location_id) AS locations
                FROM environmental_observations GROUP BY series, indicator, quality
                ORDER BY series, indicator, quality
            """)
            totals = conn.execute("""
                SELECT COUNT(*) AS rows, SUM(CASE WHEN quality != 'unavailable' THEN 1 ELSE 0 END) AS observations,
                    COUNT(DISTINCT CASE WHEN quality != 'unavailable' THEN location_id END) AS locations
                FROM environmental_observations
            """).fetchone()
            return {**dict(totals), "breakdown": [dict(row) for row in rows]}

    def available_count(self, location_id):
        self.initialize()
        with closing(self.connect()) as conn:
            return conn.execute("SELECT COUNT(*) FROM environmental_observations WHERE location_id=? AND quality!='unavailable'",
                                (location_id,)).fetchone()[0]

    def map_data(self, indicator, forest_year=None):
        self.initialize()
        with closing(self.connect()) as conn:
            if indicator == "availability":
                return {"values": {row[0]: {"value": row[1]} for row in conn.execute(
                    "SELECT location_id, COUNT(*) FROM environmental_observations "
                    "WHERE quality!='unavailable' GROUP BY location_id"
                )}, "points": []}
            # Keep one consistent FSI assessment on the layer.
            values = {}
            if indicator == "forest_cover":
                year = forest_year or "2023"
                rows = conn.execute("""
                    SELECT payload FROM environmental_observations
                    WHERE indicator='forest_cover' AND statistic='assessment' AND series='fsi-isfr-2023'
                    AND period=? AND quality IN ('direct_observation','state_level_observation','district_level_observation')
                """, (year,)).fetchall()
                if not rows and forest_year in {None, "2021"}:
                    rows = conn.execute("""
                        SELECT payload FROM environmental_observations
                        WHERE indicator='forest_cover' AND series='fsi-isfr-2021-pib' AND quality!='unavailable'
                    """).fetchall()
                values = {row["location_id"]: row for row in (json.loads(raw[0]) for raw in rows)}
            if indicator == "population_density":
                rows = conn.execute("""
                    SELECT payload FROM environmental_observations
                    WHERE indicator='population_density' AND series='census-a01-2011' AND quality!='unavailable'
                """)
                values = {row["location_id"]: row for row in (json.loads(raw[0]) for raw in rows)}
            points = []
            if indicator in {"temperature", "annual_rainfall"}:
                sources = ("nasa-power-national-t2m",) if indicator == "temperature" else (
                    "nasa-power-national-prectotcorr", "imd-national-rainfall")
                for source in sources:
                    for row in conn.execute("""
                        SELECT location_id, payload FROM environmental_observations
                        WHERE indicator=? AND series=? AND statistic='normal_annual' AND period='1991/2020'
                        AND (
                            (quality='derived_regional_estimate' AND json_extract(payload,'$.climate.footprint')='polygon'
                                AND json_extract(payload,'$.climate.area_fraction')>=0.94999999)
                            OR (quality='gridded_climate_estimate' AND location_id LIKE 'census-town-%'
                                AND json_extract(payload,'$.climate.footprint')='point')
                        )
                    """, (indicator, source)):
                        values[row["location_id"]] = json.loads(row["payload"])
                if values:
                    return {"values": values, "points": []}
                rows = conn.execute(
                    "SELECT payload FROM environmental_observations WHERE indicator=? "
                    "AND statistic='normal_annual' AND period='1991/2020' AND quality='gridded_climate_estimate'",
                    (indicator,),
                )
                for raw in rows:
                    row = json.loads(raw[0])
                    coordinates = row.get("climate")
                    if coordinates:
                        lon, lat = coordinates.get("longitude"), coordinates.get("latitude")
                    else:
                        params = parse_qs(urlsplit(row["source_url"]).query)
                        try:
                            lon, lat = float(params["longitude"][0]), float(params["latitude"][0])
                        except (KeyError, ValueError, IndexError):
                            continue
                    if lon is not None and lat is not None and -180 <= lon <= 180 and -90 <= lat <= 90:
                        points.append({**row, "coordinates": [lon, lat]})
            return {"values": values, "points": points}

    def observations(self, location_id, indicator, limit, offset):
        self.initialize()
        clause = "location_id=?" + (" AND indicator=?" if indicator else "")
        params = (location_id, indicator) if indicator else (location_id,)
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN")
            total = conn.execute("SELECT COUNT(*) FROM environmental_observations WHERE " + clause, params).fetchone()[0]
            rows = conn.execute("SELECT payload FROM environmental_observations WHERE " + clause +
                                " ORDER BY period DESC, indicator, statistic, series LIMIT ? OFFSET ?", (*params, limit, offset))
            return {"total": total, "items": [json.loads(row["payload"]) for row in rows]}
