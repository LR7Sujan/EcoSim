import csv
import io
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.data_routes import data_router
from backend.app.datasets import COLUMNS, MAX_BYTES, DatasetStore
from backend.app.main import create_app


@pytest.fixture
def client(tmp_path):
    settings = Settings(import_path=tmp_path / "imports.json",
                        cors_origins=["http://localhost:5173"])
    with TestClient(create_app(settings)) as browser:
        yield browser


def csv_data(**overrides):
    row = dict(region="mysuru", indicator="rainfall", value="723", unit="mm",
               observation_period="2000", source="Local test fixture",
               data_quality="verified", notes="Testing import.", scope="Mysuru station")
    row.update(overrides)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerow(row)
    return output.getvalue().encode()


def upload(client, payload):
    return client.post("/api/datasets/import", content=payload,
                       headers={"Content-Type": "text/csv; charset=utf-8"})


def test_curated_regions_and_baselines(client):
    assert client.get("/api/regions").json() == [
        {"id": "mysuru", "name": "Mysuru", "state": "Karnataka", "country": "India"}
    ]
    response = client.get("/api/regions/mysuru/baseline")
    assert response.status_code == 200
    baseline = response.json()["baseline"]
    assert baseline["temperature"]["value"] == 24.65
    assert baseline["temperature"]["data_quality"] == "derived"
    assert baseline["rainfall"]["value"] == 798.6
    assert baseline["forest_cover"]["value"] == 16.86
    assert baseline["forest_cover"]["observation_period"] == "2021"
    assert client.get("/api/regions/unknown/baseline").status_code == 404


def test_csv_export_import_and_persistence(client, tmp_path):
    exported = client.get("/api/regions/mysuru/baseline.csv")
    assert exported.status_code == 200
    assert "attachment" in exported.headers["Content-Disposition"]
    assert upload(client, exported.content).json() == {"changed": 0}
    assert upload(client, csv_data()).json() == {"changed": 1}
    assert upload(client, csv_data()).json() == {"changed": 0}
    with TestClient(create_app(Settings(import_path=tmp_path / "imports.json"))) as restarted:
        data = restarted.get("/api/regions/mysuru/baseline").json()
        assert data["baseline"]["rainfall"]["value"] == 798.6
        assert any(row["observation_period"] == "2000" and row["data_quality"] == "unverified"
                   for row in data["records"])


@pytest.mark.parametrize("changes", [
    {"value": "NaN"}, {"value": "inf"}, {"value": "-2"},
    {"region": "unknown"}, {"unit": "cm"}, {"source": ""},
    {"notes": "=formula()"}, {"source_url": "javascript:void(0)"},
    {"observation_period": "2020-2010"}, {"observation_period": "unknown"},
    {"indicator": "forest_cover", "unit": "%", "value": "101"},
    {"data_quality": "demonstration", "observation_period": "2000"},
])
def test_invalid_record_rejected(client, changes):
    response = upload(client, csv_data(**changes))
    assert response.status_code == 422
    assert response.json()["detail"].startswith("Line 2:")


def test_batch_rejection_preserves_store(client, tmp_path):
    original = csv_data()
    assert upload(client, original).status_code == 200
    extra = csv_data(observation_period="2001").splitlines(keepends=True)[1]
    collision = csv_data(observation_period="1981-2010").splitlines(keepends=True)[1]
    assert upload(client, original + extra + collision).status_code == 422
    assert upload(client, original + original.splitlines(keepends=True)[1]).status_code == 422
    assert len(json.loads((tmp_path / "imports.json").read_text())) == 1


def test_file_validation_and_cors(client):
    assert upload(client, b"region,indicator\nx,y\n").status_code == 422
    assert upload(client, b"\x80").status_code == 422
    assert upload(client, csv_data().splitlines()[0]).status_code == 422
    assert upload(client, b"x" * (MAX_BYTES + 1)).status_code == 413
    assert client.post("/api/datasets/import", content=b"x", headers={
        "Content-Type": "text/csv", "Content-Length": str(MAX_BYTES + 1),
    }).status_code == 413
    assert client.post("/api/datasets/import", content=iter([b"x" * MAX_BYTES, b"x"]),
                       headers={"Content-Type": "text/csv"}).status_code == 413
    assert client.post("/api/datasets/import", json={}).status_code == 415
    response = client.options("/api/datasets/import", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200


def test_missing_records_and_missing_seed_file(tmp_path):
    directory = tmp_path / "seeds"
    directory.mkdir()
    (directory / "regions.json").write_bytes((PROJECT_ROOT / "backend/data/regions.json").read_bytes())
    curated = directory / "baselines.csv"
    curated.write_text(",".join(COLUMNS) + "\n", encoding="utf-8")
    app = FastAPI()
    app.include_router(data_router(DatasetStore(directory, tmp_path / "import.json")))
    with TestClient(app) as client:
        data = client.get("/api/regions/mysuru/baseline").json()
        assert data["records"] == []
        assert data["baseline"] == {}
        assert upload(client, csv_data(indicator="temperature", value="25", unit="°C",
                                       observation_period="N/A", data_quality="demonstration")).status_code == 200
        baseline = client.get("/api/regions/mysuru/baseline").json()["baseline"]
        assert baseline["temperature"]["data_quality"] == "demonstration"
        assert "rainfall" not in baseline
        curated.unlink()
        assert client.get("/api/regions/mysuru/baseline").status_code == 503


@pytest.mark.parametrize("catalog", [None, {}, "mysuru"])
def test_invalid_catalog_shape_returns_service_unavailable(tmp_path, catalog):
    (tmp_path / "regions.json").write_text(json.dumps(catalog), encoding="utf-8")
    app = FastAPI()
    app.include_router(data_router(DatasetStore(tmp_path, tmp_path / "imports.json")))
    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/api/regions").status_code == 503


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), -1])
def test_invalid_persisted_observation_returns_service_unavailable(client, tmp_path, bad_value):
    assert upload(client, csv_data()).status_code == 200
    path = tmp_path / "imports.json"
    records = json.loads(path.read_text())
    records[0]["value"] = bad_value
    path.write_text(json.dumps(records))
    with TestClient(create_app(Settings(import_path=path)), raise_server_exceptions=False) as restarted:
        assert restarted.get("/api/regions/mysuru/baseline").status_code == 503
        assert restarted.get("/api/regions/mysuru/baseline.csv").status_code == 503
