from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.datasets import Baseline, DatasetStore
from backend.app.main import create_app
from backend.app.scenario_routes import scenario_router
from backend.app.scenario_store import ScenarioStore
from backend.app.simulation_routes import simulation_router


def prepare(client, name="My scenario", year=2050):
    settings = dict(region="mysuru", scenario_name=name, target_year=year,
                    temperature_change_c="1.5", rainfall_change_percent="-10", forest_cover_change_percent="-15")
    result = client.post("/api/simulations", json=settings).json()
    return {
        "id": str(uuid4()), "request": settings, "baseline_snapshot": result["baseline_snapshot"],
        "model_version": result["model"]["version"],
    }, result


@pytest.fixture
def settings(tmp_path):
    return Settings(import_path=tmp_path / "imports.json", scenario_db_path=tmp_path / "scenarios.sqlite3")


def test_crud_and_restart(settings):
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/scenarios").json() == {"items": [], "total": 0}
        body, result = prepare(client)
        response = client.post("/api/scenarios", json=body)
        assert response.status_code == 201
        saved = response.json()
        assert saved["simulation"] == result
        assert client.post("/api/scenarios", json=body).json() == saved
        assert client.get("/api/scenarios").json()["total"] == 1
    with TestClient(create_app(settings)) as client:
        path = "/api/scenarios/" + saved["id"]
        assert client.get(path).json() == saved
        renamed = client.patch(path, json={"scenario_name": " Renamed run "}).json()
        assert renamed["simulation"]["scenario_name"] == "Renamed run"
        assert renamed["simulation"]["results"] == result["results"]
        assert renamed["simulation"]["insights"] == result["insights"]
        assert renamed["created_at"] == saved["created_at"]
        duplicated = client.post(path + "/duplicate").json()
        assert duplicated["id"] != saved["id"]
        assert duplicated["simulation"]["scenario_name"] == "Renamed run (copy)"
        assert duplicated["simulation"]["baseline_snapshot"] == result["baseline_snapshot"]
        assert duplicated["simulation"]["results"] == result["results"]
        assert client.delete(path).status_code == 204
        assert client.get(path).status_code == 404
        assert client.delete(path).status_code == 404
        assert client.get("/api/scenarios/" + duplicated["id"]).status_code == 200


def test_query_filters_and_literal_input(settings):
    with TestClient(create_app(settings)) as client:
        first, _ = prepare(client, "Alpha %_ name", 2040)
        second, _ = prepare(client, "Second", 2050)
        for body in (first, second):
            assert client.post("/api/scenarios", json=body).status_code == 201
        newest = client.get("/api/scenarios").json()["items"]
        assert [row["id"] for row in newest] == [second["id"], first["id"]]
        filtered = client.get("/api/scenarios", params={"search": "%_", "year": 2040, "region": "mysuru"}).json()
        assert [row["id"] for row in filtered["items"]] == [first["id"]]
        assert client.get("/api/scenarios", params={"search": "' OR 1=1 --"}).json()["total"] == 0
        assert client.get("/api/scenarios", params={"region": "other"}).json()["total"] == 0
        paged = client.get("/api/scenarios", params={"sort": "oldest", "limit": 1, "offset": 1}).json()
        assert paged["total"] == 2 and paged["items"][0]["id"] == second["id"]


def test_input_and_conflict_responses(settings):
    with TestClient(create_app(settings)) as client:
        body, _ = prepare(client)
        data = body | {"model_version": "other-version"}
        assert client.post("/api/scenarios", json=data).json()["error"]["code"] == "stale_run"
        assert client.post("/api/scenarios", json=body).status_code == 201
        body["request"]["scenario_name"] = "Different run"
        assert client.post("/api/scenarios", json=body).json()["error"]["code"] == "id_conflict"
        for invalid in ({"sort": "arbitrary"}, {"limit": 101}, {"year": 999}):
            assert client.get("/api/scenarios", params=invalid).status_code == 422
        assert client.get("/api/scenarios/invalid").status_code == 422
        path = "/api/scenarios/" + body["id"]
        assert client.patch(path, json={"scenario_name": " "}).status_code == 422
        assert client.patch(path, json={"target_year": 2035}).status_code == 422
        assert client.post("/api/scenarios/" + str(uuid4()) + "/duplicate").status_code == 404


def test_dataset_change_preserves_old_saved_snapshot_and_checks_comparison(settings):
    class ChangeableDataset(DatasetStore):
        rainfall: float | None = None

        def baseline(self, region_id: str) -> Baseline:
            baseline = super().baseline(region_id)
            if self.rainfall is not None:
                baseline.baseline["rainfall"].value = self.rainfall
                baseline.baseline["rainfall"].observation_period = "2020"
            return baseline

    datasets = ChangeableDataset(PROJECT_ROOT / "backend" / "data", settings.import_path)
    store = ScenarioStore(settings.scenario_db_path)
    app = FastAPI()
    app.include_router(simulation_router(datasets, store))
    app.include_router(scenario_router(datasets, store))
    with TestClient(app) as client:
        original, result = prepare(client)
        assert client.post("/api/scenarios", json=original).status_code == 201
        datasets.rainfall = 900
        assert client.post("/api/scenarios", json=original).status_code == 201
        late_submit = original | {"id": str(uuid4())}
        assert client.post("/api/scenarios", json=late_submit).status_code == 409
        path = "/api/scenarios/" + original["id"]
        assert client.get(path).json()["simulation"] == result
        duplicate = client.post(path + "/duplicate").json()
        response = client.post("/api/simulations/comparison", json={
            "region": "mysuru", "scenarios": ["best"], "saved_ids": [original["id"], duplicate["id"]],
        })
        assert response.status_code == 200
        data = response.json()
        assert data["columns"][1]["results"] == data["columns"][2]["results"] == result["results"]
        assert data["baseline_snapshot"] == result["baseline_snapshot"]
        assert Decimal(data["columns"][0]["results"]["rainfall"]["projected_value"]) == Decimal("838.530")
        new, _ = prepare(client, "New baseline")
        assert client.post("/api/scenarios", json=new).status_code == 201
        mismatch = client.post("/api/simulations/comparison", json={
            "region": "mysuru", "scenarios": [], "saved_ids": [original["id"], new["id"]],
        })
        assert mismatch.status_code == 409
        assert mismatch.json()["error"]["code"] == "baseline_mismatch"


def test_storage_error_is_structured(tmp_path):
    with TestClient(create_app(Settings(scenario_db_path=tmp_path))) as client:
        response = client.get("/api/scenarios")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "storage_unavailable"
        assert client.get("/api/health").status_code == 200


def test_offset_must_fit_sqlite_integer(settings):
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
        response = client.get("/api/scenarios", params={"offset": 2**63})
        assert response.status_code == 422
        assert response.json()["error"]["issues"][0]["field"] == "query.offset"
        assert client.get("/api/scenarios", params={"offset": 2**63 - 1}).json()["items"] == []
