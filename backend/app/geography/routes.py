import json
import sqlite3
from collections import defaultdict
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query, Response

from .store import GeographyStore, search_key


def geography_router(store: GeographyStore, baselines=None, environment=None):
    router = APIRouter(prefix="/api/geography", tags=["Indian geography"])

    def read(operation, version, response=None):
        try:
            store.initialize()
            with closing(store.connect()) as db, db:
                db.execute("BEGIN")
                snapshot = store.snapshot(db, version)
                if snapshot is None:
                    raise HTTPException(404 if version else 503, "Geography snapshot not available.")
                result = operation(db, snapshot)
                if version is not None and response is not None:
                    response.headers["Cache-Control"] = "private, max-age=3600, immutable"
                return result
        except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
            raise HTTPException(503, "Geography data could not be loaded.") from exc

    def page(db, snapshot, condition, args, limit, offset):
        base = " FROM locations AS loc WHERE loc.version = ? AND " + condition
        params = (snapshot["id"], *args)
        total = db.execute("SELECT COUNT(*)" + base, params).fetchone()[0]
        rows = db.execute(
            "SELECT id, name, kind, source, official_code" + base +
            " ORDER BY name COLLATE NOCASE, id LIMIT ? OFFSET ?", (*params, limit, offset),
        )
        items = [dict(row) for row in rows]
        ancestry = parents(db, snapshot["id"], [item["id"] for item in items])
        for item in items:
            item["parents"] = ancestry[item["id"]]
        return {"version": snapshot["id"], "total": total, "items": items}

    def parents(db, version, location_ids):
        result = defaultdict(list)
        if not location_ids:
            return result
        placeholders = ",".join("?" for _ in location_ids)
        for row in db.execute(f"""
            WITH RECURSIVE ancestry(root, id, relation) AS (
                SELECT child, parent, relation FROM administrative_relationships
                WHERE version = ? AND child IN ({placeholders})
                UNION
                SELECT a.root, rel.parent, rel.relation FROM ancestry a
                CROSS JOIN administrative_relationships rel ON rel.version = ? AND rel.child = a.id
            ) SELECT a.root, l.id, l.name, l.kind, a.relation
            FROM ancestry a JOIN locations l ON l.id = a.id AND l.version = ?
            ORDER BY CASE l.kind WHEN 'country' THEN 0 WHEN 'state' THEN 1 WHEN 'union_territory' THEN 1
                          WHEN 'district' THEN 2 ELSE 3 END, l.name, l.id, a.relation
        """, (version, *location_ids, version, version)):
            ancestor = dict(row)
            result[ancestor.pop("root")].append(ancestor)
        return result

    @router.get("/locations/{location_id}/availability")
    def availability(location_id: str):
        def get(db, snap):
            row = db.execute("SELECT id FROM locations WHERE version=? AND id=?", (snap["id"], location_id)).fetchone()
            if row is None:
                raise HTTPException(404, "Location not found.")
            # Keep the original simulation key for existing Mysuru history and reports.
            region_id = {"lgd-district-545": "mysuru"}.get(location_id, location_id)
            catalogued = baselines is not None and region_id in baselines.regions()
            baseline = baselines.baseline(region_id).baseline if catalogued else {}
            missing = [key for key in ("temperature", "rainfall", "forest_cover") if key not in baseline]
            observed = environment.available_count(location_id) if environment is not None else 0
            return {"region_id": region_id, "baseline_registered": catalogued, "simulation_ready": not missing,
                    "missing": missing, "observation_count": observed}
        return read(get, None)

    def children(db, snapshot, parent, parent_kinds, condition, args, limit, offset):
        row = db.execute("SELECT kind FROM locations WHERE version = ? AND id = ?",
                         (snapshot["id"], parent)).fetchone()
        if row is None or row["kind"] not in parent_kinds:
            raise HTTPException(404, "Administrative parent not found.")
        return page(db, snapshot, condition, args, limit, offset)

    @router.get("/states")
    def states(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=1_000_000),
               version: str | None = Query(None, max_length=100)):
        return read(lambda db, snap: page(db, snap, "kind IN ('state','union_territory')", (), limit, offset), version)

    @router.get("/states/{state_id}/districts")
    def districts(state_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=1_000_000),
                  version: str | None = Query(None, max_length=100)):
        return read(lambda db, snap: children(db, snap, state_id, {"state", "union_territory"}, """
            kind = 'district' AND id IN (
                SELECT child FROM administrative_relationships WHERE version = ? AND parent = ?
                AND relation = 'administrative'
            )
        """, (snap["id"], state_id), limit, offset), version)

    @router.get("/districts/{district_id}/cities")
    def cities(district_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=1_000_000),
               version: str | None = Query(None, max_length=100)):
        return read(lambda db, snap: children(db, snap, district_id, {"district", "historic_district"}, """
            id IN (
                SELECT child FROM administrative_relationships WHERE version = ? AND parent = ?
                AND relation IN ('official_coverage', 'census_2011')
                UNION
                SELECT census.child FROM administrative_relationships AS census
                JOIN administrative_relationships AS crosswalk
                ON crosswalk.version = census.version AND crosswalk.child = census.parent
                WHERE census.version = ? AND crosswalk.parent = ?
                AND census.relation = 'census_2011' AND crosswalk.relation = 'official_crosswalk'
            )
        """, (snap["id"], district_id, snap["id"], district_id), limit, offset), version)

    @router.get("/search")
    def search(response: Response, q: str = Query(min_length=1, max_length=100), limit: int = Query(25, ge=1, le=100),
               offset: int = Query(0, ge=0, le=1_000_000), version: str | None = Query(None, max_length=100),
               scope: str | None = Query(None, pattern="^(states|cities|districts)$")):
        key = search_key(q)
        if not key:
            raise HTTPException(422, "Enter a location name or ID.")
        pattern = key.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        kind_filter = {"states": "kind IN ('state','union_territory')", "cities": "kind IN ('town','urban_body')",
                       "districts": "kind IN ('district','historic_district')"}
        condition = """id IN (
            SELECT ? UNION SELECT location FROM location_aliases
            WHERE version = ? AND search_key LIKE ? ESCAPE '\\'
        )"""
        if scope:
            condition += " AND " + kind_filter[scope]
        return read(lambda db, snap: page(db, snap, condition, (key, snap["id"], pattern), limit, offset),
                    version, response)

    @router.get("/locations/{location_id}")
    def detail(location_id: str, version: str | None = Query(None, max_length=100)):
        def get(db, snapshot):
            key = (snapshot["id"], location_id)
            row = db.execute("SELECT * FROM locations WHERE version = ? AND id = ?", key).fetchone()
            if not row:
                raise HTTPException(404, "Location not found.")
            return {**dict(row), "ancestors": parents(db, snapshot["id"], [location_id])[location_id], "aliases": [item[0] for item in db.execute(
                "SELECT alias FROM location_aliases WHERE version = ? AND location = ? AND alias != ? ORDER BY alias",
                (*key, row["name"]),
            )], "parents": [dict(item) for item in db.execute("""
                SELECT loc.id, loc.name, loc.kind, rel.relation
                FROM administrative_relationships AS rel JOIN locations AS loc
                ON loc.version = rel.version AND loc.id = rel.parent
                WHERE rel.version = ? AND rel.child = ? ORDER BY loc.id, rel.relation
            """, key)], "coordinates": [dict(item) for item in db.execute(
                "SELECT latitude, longitude FROM geographical_coordinates WHERE version = ? AND location = ?", key
            )]}
        return read(get, version)

    @router.get("/coverage")
    def coverage(version: str | None = Query(None, max_length=100)):
        def get(db, snapshot):
            key = (snapshot["id"],)
            return {"version": key[0], "counts": dict(db.execute(
                "SELECT kind, COUNT(*) FROM locations WHERE version = ? GROUP BY kind", key
            )), "sources": [dict(row) for row in db.execute(
                "SELECT id, title, url, observed_on FROM dataset_sources WHERE version = ? ORDER BY id", key
            )], "metadata": json.loads(snapshot["metadata"])}
        return read(get, version)

    return router
