import csv
from contextlib import closing
from io import StringIO

import pytest
from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.environment.models import Observation
from backend.app.environment.store import EnvironmentalStore
from backend.app.geography.store import GeographyStore
from backend.app.main import create_app

DATA = PROJECT_ROOT / "backend/data"


@pytest.fixture
def catalog(tmp_path):
    settings = Settings(geography_db_path=tmp_path / "geo.sqlite", environment_db_path=tmp_path / "env.sqlite",
                        scenario_db_path=tmp_path / "scenarios.sqlite", import_path=tmp_path / "imports.json")
    store = EnvironmentalStore(settings.environment_db_path, GeographyStore(settings.geography_db_path,
        DATA / "geography/india.json"), DATA / "environment/observations.jsonl")
    with TestClient(create_app(settings)) as client:
        yield client, store


def test_live_counts_coverage_and_scopes(catalog):
    client, _ = catalog
    data = client.get("/api/analytics/overview").json()
    geography = client.get("/api/geography/coverage").json()
    env = client.get("/api/environment/coverage").json()
    assert data["indexed"] == geography["counts"]
    assert data["observations"] == env["observations"]
    assert data["indexed"]["state"] + data["indexed"]["union_territory"] == 36
    assert data["covered"]["state"] + data["covered"]["union_territory"] == 36
    assert data["last_import"]["source"] == "bundled-v1"
    states = client.get("/api/analytics/coverage?level=states&q=Karnataka").json()
    state = states["items"][0]
    assert states["total"] == 1 and "forest_cover" in state["available"] and "temperature" in state["missing"]
    assert client.get("/api/analytics/coverage?level=districts&limit=1").json()["total"] == (
        data["indexed"]["district"] + data["indexed"]["historic_district"]
    )
    city = client.get("/api/analytics/coverage?level=cities&limit=1&offset=1").json()
    assert city["total"] == data["indexed"]["town"] + data["indexed"]["urban_body"]
    source = client.get(f"/api/analytics/coverage/{state['id']}/sources").json()
    assert any(row["periods"] == ["2021"] for row in source if row["indicator"] == "forest_cover")
    assert client.get("/api/analytics/coverage?level=invalid").status_code == 422


def test_region_charts_metric_footprint_and_history_identity(catalog):
    client, _ = catalog
    india = client.get("/api/analytics/regions/india").json()
    assert india["metrics"]["forest_cover"]["value"] == 21.71
    assert "temperature" not in india["metrics"]
    assert india["seasonal"] == []
    point = client.get("/api/analytics/regions/lgd-district-525").json()
    assert "annual_rainfall" not in point["metrics"]
    assert any("MERRA-2" in series["spatial_resolution"] for series in point["historical"])
    assert all(len(plot["points"]) == 12 for plot in point["seasonal"]) and point["seasonal"]
    city = client.get("/api/analytics/regions/census-town-803194").json()
    assert city["metrics"] == {} and city["historical"] == [] and city["context"] == []
    mysuru = client.get("/api/analytics/regions/lgd-district-545").json()
    assert mysuru["history_region_ids"] == ["lgd-district-545", "mysuru"]
    assert client.get("/api/analytics/regions/unknown").status_code == 404


def test_exports_have_attribution_and_exclude_unreviewed_rows(catalog):
    client, _ = catalog
    response = client.get("/api/analytics/export/json")
    rows = response.json()
    assert response.headers["content-disposition"].endswith('.json"')
    assert rows and {row["series"] for row in rows} == {"nasa-power-bengaluru"}
    assert all(row["attribution"] and row["redistribution_guidance"] for row in rows)
    assert client.get("/api/analytics/export/json?location_id=india").json() == []
    exported = list(csv.DictReader(StringIO(client.get("/api/analytics/export/csv").text)))
    assert len(rows) == len(exported) and float(exported[0]["value"]) == rows[0]["value"]


def test_import_audit_migration_and_atomicity(catalog):
    client, store = catalog
    store.initialize()
    with closing(store.connect()) as db, db:
        db.execute("DROP TABLE environmental_imports")
        db.execute("PRAGMA user_version=1")
    before = client.get("/api/analytics/overview").json()
    assert before["last_import"] is None and before["observations"] > 0
    row = Observation(location_id="india", indicator="agricultural_land_area", value=100, unit="km²",
                      period="2020", source_url="https://example.com/test", publication_date=None,
                      retrieval_date="2026-11-29", spatial_resolution="National footprint",
                      quality="direct_observation", methodology="Test fixture", series="test-series",
                      statistic="assessment")
    store.import_records([row], source="exchange")
    store.import_records([row], source="exchange")
    with pytest.raises(ValueError):
        store.import_records([row, row.model_copy(update={"location_id": "unknown"})])
    after = client.get("/api/analytics/overview").json()
    assert after["observations"] == before["observations"] + 1
    assert after["last_import"]["id"] == 2 and after["last_import"]["changed"] == 0
    assert len(after["versions"]) == 1 and after["versions"][0]["changed"] == 1
