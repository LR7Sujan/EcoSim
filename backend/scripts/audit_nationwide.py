"""Read the installed snapshots and publish a reproducible coverage inventory."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import gzip
import json
from pathlib import Path
import sqlite3

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.environment.models import MEASURES

LEVELS = {"country": "National", "state": "State", "union_territory": "UT",
          "district": "District", "urban_body": "City¹", "town": "Town"}
POLLUTANTS = ("pm25", "pm10", "no2", "so2", "co", "ozone")


def read(path):
    uri = path.resolve().as_uri() + "?mode=ro"
    return closing(sqlite3.connect(uri, uri=True))


def inventory(local, geography):
    with read(geography) as db:
        version, raw = db.execute("SELECT id,metadata FROM geography_versions ORDER BY rowid DESC LIMIT 1").fetchone()
        metadata = json.loads(raw)
        snapshot = local / "india-phase25.json.gz"
        with gzip.open(snapshot, "rt", encoding="utf-8") as stream:
            expected = json.load(stream)
        assert expected["version"] == version, "Reference snapshot and active directory differ"
        locations = {id: (name, kind, code) for id,name,kind,code in db.execute(
            "SELECT id,name,kind,official_code FROM locations WHERE version=?", (version,))}
        expected_ids = {row[0]: (row[1],row[2],row[4]) for row in expected["locations"]}
        assert expected_ids == locations, "Imported names, codes or kinds differ from selected directory snapshot"
        installed_edges = set(db.execute(
            "SELECT child,parent,relation FROM administrative_relationships WHERE version=?", (version,)))
        assert installed_edges == set(map(tuple, expected["relationships"])), "Administrative relationship mismatch"
        assert all(child in locations and parent in locations and child != parent for child,parent,_ in installed_edges)
        kinds = Counter(row[1] for row in locations.values())
        assert kinds["state"] == 28 and kinds["union_territory"] == 8
        for kind,table in (("district","districts"),("urban_body","urban_local_bodies")):
            assert kinds[kind] == metadata["artifacts"][table]["rows"]
        assert not db.execute("""SELECT 1 FROM locations WHERE version=? AND official_code IS NOT NULL
            GROUP BY source,kind,official_code HAVING count(*)>1 LIMIT 1""", (version,)).fetchone()
        coordinates = dict(db.execute("""SELECT l.kind,count(*) FROM geographical_coordinates c JOIN locations l
            ON c.location=l.id AND c.version=l.version WHERE l.version=? GROUP BY l.kind""",(version,)))
        duplicate_names = db.execute("""SELECT count(*) FROM (
            SELECT lower(name) FROM locations WHERE version=? AND kind IN ('district','town','urban_body')
            GROUP BY lower(name) HAVING count(*)>1)""",(version,)).fetchone()[0]
    coverage = defaultdict(set, {indicator: set() for indicator in MEASURES})
    sources = []
    orphans = {}
    specifications = [
        ("environment.sqlite3", """SELECT indicator,series,count(*),sum(quality NOT IN ('unavailable','user_provided_assumption')),
            min(period),max(period) FROM environmental_observations GROUP BY indicator,series""",
         """SELECT indicator, location_id FROM environmental_observations WHERE quality NOT IN ('unavailable','user_provided_assumption')
            GROUP BY indicator,location_id"""),
        ("spatial_statistics.sqlite3", """SELECT indicator,source,count(*),count(value),min(period),max(period)
            FROM statistics GROUP BY indicator,source""",
         "SELECT indicator,location_id FROM statistics WHERE value IS NOT NULL GROUP BY indicator,location_id"),
    ]
    for filename, summary, supported in specifications:
        with read(local / filename) as db:
            for indicator,series,count,valid,first,last in db.execute(summary):
                sources.append([filename,indicator,series,count,valid,first,last])
                coverage[indicator]
            unknown = set()
            for indicator,identifier in db.execute(supported):
                if identifier in locations:
                    coverage[indicator].add(identifier)
                else:
                    unknown.add(identifier)
            orphans[filename] = sorted(unknown)
    with read(local / "air_quality.sqlite3") as db:
        air_imports = [json.loads(row[0]) for row in db.execute("SELECT manifest FROM imports ORDER BY source")]
        for indicator in ("aqi", *POLLUTANTS):
            table = "station_aqi" if indicator == "aqi" else "station_pollutants"
            condition = "a.count>0" if indicator == "aqi" else f"a.{indicator} IS NOT NULL"
            period = "local_date" if indicator == "aqi" else "observed_at"
            amount = "sum(count)" if indicator == "aqi" else f"count({indicator})"
            n,valid,first,last = db.execute(f"SELECT count(*),{amount},min({period}),max({period}) FROM {table}").fetchone()
            sources.append(["air_quality.sqlite3",indicator,table,n,valid,first,last])
            matched = coverage[f"{indicator} (linked station)"]
            for state,district,city in db.execute(f"""SELECT DISTINCT s.state_id,s.district_id,s.city_id
                FROM stations s JOIN {table} a ON s.id=a.station_id
                WHERE s.latitude IS NOT NULL AND {condition}"""):
                matched.update(i for i in (state,district,city) if i in locations)
            if matched:
                matched.add("india")
        grouped = coverage["aqi (published city bulletin)"]
        grouped.update(r[0] for r in db.execute("SELECT DISTINCT city_id FROM city_bulletins WHERE reporting_stations>0")
                       if r[0] in locations)
        n,first,last = db.execute("SELECT count(*),min(local_date),max(local_date) FROM city_bulletins").fetchone()
        sources.append(["air_quality.sqlite3","aqi","city_bulletins",n,n,first,last])
    maps = PROJECT_ROOT / "frontend/public/maps"
    map_districts = {f["properties"]["id"] for p in maps.glob("lgd-state-*.json")
                     for f in json.loads(p.read_text())["features"]}
    cohorts = {label: {id for id,row in locations.items() if row[1] == kind} for kind,label in LEVELS.items()}
    assert map_districts <= cohorts["District"]
    return dict(version=version, geography_metadata=metadata, counts=dict(kinds), coordinates=coordinates,
                duplicate_names=duplicate_names, relationships=len(installed_edges),
                database_sizes={name:(local/name).stat().st_size for name in
                    ("geography.sqlite3","environment.sqlite3","spatial_statistics.sqlite3","population_landuse.sqlite3","air_quality.sqlite3")},
                missing_district_polygons={i:locations[i][0] for i in sorted(cohorts["District"]-map_districts)},
                source_counts=sources, air_imports=air_imports, unknown_ids=orphans,
                cohorts={label: sorted(ids) for label,ids in cohorts.items()},
                supported={indicator: sorted(ids & set().union(*cohorts.values())) for indicator,ids in sorted(coverage.items())})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    settings = Settings()
    report = inventory(settings.environment_db_path.parent, settings.geography_db_path)
    args.output.write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
