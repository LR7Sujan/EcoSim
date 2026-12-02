import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.geography.store import GeographyStore
from backend.app.main import create_app

SEED = PROJECT_ROOT / "backend/data/geography/india.json"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    root = tmp_path_factory.mktemp("geo")
    with TestClient(create_app(Settings(geography_db_path=root / "geo.sqlite3",
                                        environment_db_path=root / "env.sqlite3",
                                        scenario_db_path=root / "sim.sqlite3"))) as test_client:
        yield test_client


def test_nationwide_coverage_and_hierarchy(client):
    coverage = client.get("/api/geography/coverage").json()
    counts = coverage["counts"]
    assert (counts["state"], counts["union_territory"]) == (28, 8)
    assert counts["district"] == 790
    assert counts["town"] == 7931
    assert counts["urban_body"] == 5050
    assert client.get("/api/geography/locations/india").json()["kind"] == "country"
    states = client.get("/api/geography/states").json()["items"]
    districts = [client.get(f"/api/geography/states/{state['id']}/districts").json()["total"] for state in states]
    assert all(districts)
    assert sum(districts) == counts["district"]
    assert coverage["metadata"]["national_environmental_baseline_available"] is False


def test_search_details_pagination_and_city_relationships(client):
    response = client.get("/api/geography/search", params={"q": "  mys ", "limit": 1}).json()
    assert response["total"] > 1 and len(response["items"]) == 1
    next_page = client.get("/api/geography/search", params={"q": "mys", "offset": 1, "limit": 1}).json()
    assert response["items"] != next_page["items"]
    assert client.get("/api/geography/search?q=%25").json()["total"] == 0
    assert client.get("/api/geography/search?q=%20").status_code == 422
    snapshot = json.loads(SEED.read_text(encoding="utf-8"))
    links = {}
    for child, parent, relation in snapshot["relationships"]:
        if relation == "official_coverage":
            links.setdefault(child, set()).add(parent)
    child, parents = next((child, parents) for child, parents in links.items() if len(parents) > 1)
    body = client.get(f"/api/geography/locations/{child}").json()
    assert {row["id"] for row in body["parents"] if row["relation"] == "official_coverage"} == parents
    for parent in parents:
        assert client.get(f"/api/geography/districts/{parent}/cities").json()["total"] > 0
    assert body["coordinates"] == []
    assert client.get("/api/geography/locations/missing").status_code == 404


def test_idempotence_invalid_import_and_version_history(tmp_path):
    db = GeographyStore(tmp_path / "geo.sqlite3")
    assert db.import_snapshot(SEED)
    assert not db.import_snapshot(SEED)
    data = json.loads(SEED.read_text(encoding="utf-8"))
    original = data["version"]
    data["version"] += "-test"
    data["locations"].append(data["locations"][0])
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Duplicate"):
        db.import_snapshot(path)
    data["locations"].pop()
    parent_edge = next(edge for edge in data["relationships"] if edge[0] == "lgd-district-545" and edge[2] == "administrative")
    data["relationships"].remove(parent_edge)
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Expected one administrative parent"):
        db.import_snapshot(path)
    data["relationships"].append(parent_edge)
    path.write_text(json.dumps(data))
    assert db.import_snapshot(path)
    with db.connect() as connection:
        assert db.snapshot(connection)["id"] == data["version"]
        assert db.snapshot(connection, original)["id"] == original


def test_picker_scope_duplicate_names_and_availability(client):
    states = client.get("/api/geography/search", params={"scope": "states", "q": "Kar"}).json()
    assert [item["id"] for item in states["items"]] == ["lgd-state-29"]
    result = client.get("/api/geography/search", params={"scope": "cities", "q": "Rajgarh"}).json()
    duplicates = [item for item in result["items"] if item["name"] == "Rajgarh (NP)"]
    assert len(duplicates) == 3
    assert len({item["id"] for item in duplicates}) == 3
    assert len({tuple(parent["id"] for parent in item["parents"]) for item in duplicates}) == 3
    for location, ready in [("india", False), ("lgd-state-29", False), ("lgd-district-545", True)]:
        result = client.get(f"/api/geography/locations/{location}/availability").json()
        assert result["simulation_ready"] is ready
        if ready:
            assert result["region_id"] == "mysuru"
        else:
            assert result["observation_count"] > 0
    city = client.get(f"/api/geography/locations/{duplicates[0]['id']}/availability").json()
    assert city["missing"] == ["temperature", "rainfall", "forest_cover"]
    assert city["observation_count"] == 0


def test_availability_handles_storage_failure(tmp_path):
    unusable = tmp_path / "directory"
    unusable.mkdir()
    with TestClient(create_app(Settings(geography_db_path=tmp_path / "geo.sqlite3",
                                       environment_db_path=unusable))) as client:
        assert client.get("/api/geography/locations/india/availability").status_code == 503
        assert client.get("/api/geography/states").status_code == 200


def test_locations_with_complete_baselines_can_run_at_each_level(tmp_path, monkeypatch):
    from backend.app.datasets import DatasetStore, Region

    # Synthetic test fixtures only. No geographic baseline data is copied into the release.
    original_regions = DatasetStore.regions
    original_baseline = DatasetStore.baseline
    levels = {"india": "India", "lgd-state-29": "Karnataka",
              "lgd-district-525": "Bengaluru Urban", "census-town-803194": "Mysore"}
    regions = {key: Region(id=key, name=name, state="", country="India") for key, name in levels.items()}

    def baseline(store, key):
        if key not in regions:
            return original_baseline(store, key)
        fixture = original_baseline(store, "mysuru")
        records = {indicator: row.model_copy(update={"region": key, "scope": "Test fixture"})
                   for indicator, row in fixture.baseline.items()}
        return fixture.model_copy(update={"region": regions[key], "baseline": records, "records": list(records.values())})

    monkeypatch.setattr(DatasetStore, "baseline", baseline)
    monkeypatch.setattr(DatasetStore, "regions", lambda store: {**original_regions(store), **regions})
    with TestClient(create_app(Settings(geography_db_path=tmp_path / "geo.sqlite3",
                                       environment_db_path=tmp_path / "env.sqlite3"))) as client:
        for key in levels:
            status = client.get(f"/api/geography/locations/{key}/availability").json()
            assert status["simulation_ready"] and status["region_id"] == key
            response = client.post("/api/simulations", json={"region": key, "scenario_name": "Test scenario",
                "target_year": 2050, "temperature_change_c": "1", "rainfall_change_percent": "0",
                "forest_cover_change_percent": "0"})
            assert response.status_code == 200
            assert response.json()["baseline_snapshot"]["region"]["id"] == key
