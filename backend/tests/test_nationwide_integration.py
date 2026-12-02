import csv
import io
import socket
from collections import defaultdict
from contextlib import closing
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.environment.models import Observation
from backend.app.environment.store import EnvironmentalStore
from backend.app.geography.store import GeographyStore
from backend.app.main import create_app

DATA = PROJECT_ROOT / "backend/data"


@pytest.fixture(scope="module")
def offline_catalog(tmp_path_factory):
    root = tmp_path_factory.mktemp("nationwide-release")
    settings = Settings(geography_db_path=root / "geo.sqlite3", environment_db_path=root / "env.sqlite3",
                        scenario_db_path=root / "history.sqlite3", import_path=root / "import.json")
    geography = GeographyStore(settings.geography_db_path, DATA / "geography/india.json")
    environment = EnvironmentalStore(settings.environment_db_path, geography, DATA / "environment/observations.jsonl")
    return settings, geography, environment


def test_all_indexed_relationships_and_indexed_search(offline_catalog):
    settings, geography, _ = offline_catalog
    geography.initialize()
    with closing(geography.connect()) as db:
        version = geography.snapshot(db)["id"]
        nodes = dict(db.execute("SELECT id, kind FROM locations WHERE version=?", (version,)))
        parents = defaultdict(set)
        for child, parent, relation in db.execute(
                "SELECT child, parent, relation FROM administrative_relationships WHERE version=?", (version,)):
            parents[child, relation].add(parent)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert sum(kind == "state" for kind in nodes.values()) == 28
        assert sum(kind == "union_territory" for kind in nodes.values()) == 8
        for node, kind in nodes.items():
            if kind in {"state", "union_territory"}:
                assert parents[node, "administrative"] == {"india"}
            if kind in {"district", "urban_body"}:
                assert len(parents[node, "administrative"]) == 1
                assert {nodes[id_] for id_ in parents[node, "administrative"]} <= {"state", "union_territory"}
            if kind == "town":
                assert {nodes[id_] for id_ in parents[node, "census_2011"]} == {"historic_district"}
        assert sum(kind == "urban_body" and not parents[node, "official_coverage"] for node, kind in nodes.items()) == 12
        plan = db.execute("""
            EXPLAIN QUERY PLAN SELECT location FROM location_aliases WHERE version=? AND search_key LIKE ?
        """, (version, "raj%")).fetchall()
        assert any("geo_lookup" in row["detail"] and "search_key>?" in row["detail"] for row in plan)

    with TestClient(create_app(settings)) as client:
        search = "/api/geography/search?q=rajgarh&scope=cities"
        response = client.get(search)
        assert response.status_code == 200 and "cache-control" not in response.headers
        assert len({item["id"] for item in response.json()["items"] if item["name"] == "Rajgarh (NP)"}) == 3
        pinned = client.get(f"{search}&version={version}")
        assert pinned.json() == response.json()
        assert "immutable" in pinned.headers["cache-control"]


def test_offline_observations_saved_snapshot_and_exports(offline_catalog, monkeypatch):
    settings, geography, environment = offline_catalog

    def no_network(*_args, **_kwargs):
        pytest.fail("A local read attempted to access a remote source")
    monkeypatch.setattr(socket, "create_connection", no_network)
    assert not geography.import_snapshot(DATA / "geography/india.json")
    with TestClient(create_app(settings)) as client:
        catalog = client.get("/api/analytics/overview").json()
        assert catalog["observations"] == 3327
        assert sum(catalog["covered"].values()) == 678
        rows = [Observation.model_validate_json(line) for line in
                (DATA / "environment/observations.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        assert environment.import_records(rows, source="repeat audit") == {"processed": 3348, "changed": 0}
        assert client.get("/api/analytics/overview").json()["observations"] == 3327

        ids = []
        for location, name, value in [
            ("india", "India", "21.71"),
            ("lgd-state-29", "Karnataka", "20.19"),
            ("lgd-district-545", "Mysuru", "16.86"),
        ]:
            request = {"region": location, "scenario_name": f"{name} release audit", "target_year": 2050,
                       "temperature_change_c": "1.5", "rainfall_change_percent": "-10",
                       "forest_cover_change_percent": "-10", "baseline_options": {"period": "2021"}}
            response = client.post("/api/simulations", json=request)
            assert response.status_code == 200, response.text
            run = response.json()
            snapshot = run["baseline_snapshot"]
            assert snapshot["geography"]["location_id"] == location
            assert set(snapshot["missing_indicators"]) == {"temperature", "rainfall"}
            assert Decimal(run["results"]["forest_cover"]["projected_value"]) == Decimal(value) * Decimal("0.9")
            identifier = str(uuid4())
            saved = client.post("/api/scenarios", json={"id": identifier, "request": request,
                                "baseline_snapshot": snapshot, "model_version": run["model"]["version"]})
            assert saved.status_code == 201, saved.text
            ids.append((identifier, name, run))

        india = next(row for row in rows if row.location_id == "india" and row.indicator == "forest_cover")
        assert environment.import_records([india.model_copy(update={"value": 22.0})])["changed"] == 1
        assert client.get("/api/analytics/regions/india").json()["metrics"]["forest_cover"]["value"] == 22
        assert client.get("/api/analytics/regions/census-town-803194").json()["metrics"] == {}

    with TestClient(create_app(settings)) as restarted:
        for identifier, name, run in ids:
            path = f"/api/scenarios/{identifier}"
            saved = restarted.get(path).json()
            assert saved["simulation"] == run
            assert restarted.get(f"{path}/reports/json").json()["scenario"] == saved
            csv_body = restarted.get(f"{path}/reports/csv").text.lstrip("\ufeff")
            row = next(csv.DictReader(io.StringIO(csv_body)))
            record = run["baseline_snapshot"]["indicators"]["forest_cover"]
            assert row["region"] == name and row["unit"] == "%" and row["source_url"] == record["source_url"]
            pdf = PdfReader(io.BytesIO(restarted.get(f"{path}/reports/pdf").content))
            rendered = " ".join(page.extract_text() for page in pdf.pages)
            assert name in rendered and "2021" in rendered and "Forest cover" in rendered
