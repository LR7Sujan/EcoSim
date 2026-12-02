import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.environment.adapters import exchange, power_rows, POWER_FIELDS
from backend.app.environment.cache import Cache
from backend.app.environment.models import convert
from backend.app.environment.store import EnvironmentalStore
from backend.app.geography.store import GeographyStore
from backend.app.main import create_app

DATA = PROJECT_ROOT / "backend/data"


def test_offline_catalog_api(tmp_path):
    with TestClient(create_app(Settings(geography_db_path=tmp_path / "geo.sqlite",
                                       environment_db_path=tmp_path / "env.sqlite"))) as client:
        summary = client.get("/api/environment/coverage")
        assert summary.status_code == 200
        assert summary.json()["locations"] >= 38
        national = client.get("/api/environment/locations/india/observations?indicator=forest_cover").json()
        assert national["items"][0]["value"] == 21.71
        assert national["items"][0]["spatial_resolution"] == "National footprint"
        local = client.get("/api/environment/locations/lgd-district-525/observations?indicator=annual_rainfall").json()
        assert any(row["quality"] == "gridded_climate_estimate" for row in local["items"])
        assert any(row["quality"] == "direct_observation" and row["period"] == "1991/2020" for row in local["items"])
        assert client.get("/api/environment/locations/census-town-803194/observations").json()["total"] == 0


def test_aggregation_missing_values_and_leap_year():
    codes = {key: {f"2020{month:02}": 1 for month in range(1, 13)} for key in POWER_FIELDS}
    codes["T2M"]["202002"] = -999
    payload = dict(geometry={"coordinates": [77.59, 12.97]},
                   header={"sources": ["MERRA2"], "fill_value": -999},
                   parameters={key: {"units": "%"} for key in codes}, properties={"parameter": codes})
    for field in ("T2M", "T2M_MIN", "T2M_MAX"):
        payload["parameters"][field]["units"] = "C"
    payload["parameters"]["PRECTOTCORR"]["units"] = "mm/day"
    rows = list(power_rows(json.dumps(payload), "https://power.larc.nasa.gov/test", date(2026, 11, 29),
                           "lgd-district-525", 12.97, 77.59, 2020, 2020, "test-series"))
    assert next(row.value for row in rows if row.indicator == "annual_rainfall") == 366
    february = next(row for row in rows if row.indicator == "monthly_rainfall" and row.period == "2020-02")
    assert february.value == 29
    annual = next(row for row in rows if row.indicator == "temperature" and row.statistic == "annual")
    assert annual.value is None and annual.quality == "unavailable"


def test_geojson_import_idempotence_validation_and_rollback(tmp_path):
    geography = GeographyStore(tmp_path / "geo.sqlite", DATA / "geography/india.json")
    store = EnvironmentalStore(tmp_path / "env.sqlite", geography, DATA / "environment/observations.jsonl")
    row = dict(location_id="lgd-state-29", indicator="agricultural_land_area", value=200,
               unit="ha", period="2020", source_url="https://example.com",
               publication_date=None, retrieval_date="2026-11-29", spatial_resolution="State",
               quality="state_level_observation", methodology="Test fixture", series="test-series",
               statistic="assessment")
    def wrap(entries):
        return json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": item, "geometry": None} for item in entries
        ]}).encode()
    parsed = list(exchange(wrap([row]), "geojson"))
    assert parsed[0].value == 2
    assert store.import_records(parsed)["changed"] == 1
    assert store.import_records(parsed)["changed"] == 0
    with pytest.raises(ValueError, match="Unknown official location"):
        store.import_records(exchange(wrap([{**row, "value": 800}, {**row, "location_id": "missing"}]), "geojson"))
    assert store.observations("lgd-state-29", "agricultural_land_area", 10, 0)["items"][0]["value"] == 2
    with pytest.raises(ValueError):
        convert("temperature", True, "°C")
    with pytest.raises(FileNotFoundError):
        Cache(tmp_path, offline=True).fetch("https://example.com/not-cached")


def test_retry_and_conditional_cache(monkeypatch, tmp_path):
    from urllib.error import HTTPError
    from backend.app.environment import cache

    calls = []
    waits = []
    url = "https://example.com/records"
    class Response:
        headers = {"ETag": "v1"}
        def __enter__(self):
            return self
        def __exit__(self, *_):
            pass
        def read(self, _):
            return b"payload"

    def fetch(request, timeout):
        calls.append(request)
        if len(calls) == 1:
            raise HTTPError(url, 429, "rate limited", {"Retry-After": "7"}, None)
        if len(calls) == 3:
            raise HTTPError(url, 304, "unchanged", {}, None)
        return Response()

    monkeypatch.setattr(cache, "urlopen", fetch)
    monkeypatch.setattr(cache.time, "sleep", waits.append)
    first = Cache(tmp_path).fetch(url)
    assert 7 in waits
    assert Cache(tmp_path, offline=True).fetch(url) == first
    assert Cache(tmp_path, refresh=True).fetch(url) == first
    assert calls[-1].get_header("If-none-match") == "v1"


def test_initialized_observations_can_be_read_during_reserved_write(tmp_path):
    import sqlite3

    from backend.app.config import Settings
    from backend.app.main import create_app

    path = tmp_path / "environment.sqlite3"
    settings = Settings(environment_db_path=path, geography_db_path=tmp_path / "geography.sqlite3")
    url = "/api/environment/locations/india/observations"
    with TestClient(create_app(settings)) as first:
        assert first.get(url).status_code == 200
    writer = sqlite3.connect(path)
    try:
        writer.execute("BEGIN IMMEDIATE")
        with TestClient(create_app(settings)) as second:
            assert second.get(url).status_code == 200
    finally:
        writer.close()
