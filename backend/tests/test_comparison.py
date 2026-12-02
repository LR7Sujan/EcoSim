from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.datasets import RULES, Baseline, Record, Region
from backend.app.main import create_app
from backend.app.simulation_routes import simulation_router


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Settings(import_path=tmp_path / "imports.json"))) as client:
        yield client


def custom_request(region="mysuru"):
    return {"region": region, "scenario_name": "Class exercise", "target_year": 2050,
            "temperature_change_c": "1.5", "rainfall_change_percent": "-10",
            "forest_cover_change_percent": "-15"}


@pytest.mark.parametrize("scenarios", [["baseline", "best", "moderate", "worst"], ["baseline", "custom"]])
def test_comparison_matches_individual_runs_for_every_indicator(client, scenarios):
    body = {"region": "mysuru", "scenarios": scenarios,
            "custom": custom_request() if "custom" in scenarios else None}
    response = client.post("/api/simulations/comparison", json=body)
    assert response.status_code == 200
    comparison = response.json()
    assert comparison["issues"] == []
    assert [column["id"] for column in comparison["columns"]] == body["scenarios"]
    presets = {item["id"]: item["assumptions"] for item in client.get("/api/simulations/presets").json()}
    for column in comparison["columns"]:
        if column["id"] == "baseline":
            for indicator, outcome in column["results"].items():
                record = comparison["baseline_snapshot"]["indicators"][indicator]
                assert outcome["projected_value"] == record["value"]
                assert Decimal(outcome["absolute_change"]) == Decimal(0)
            continue
        request = custom_request() if column["id"] == "custom" else custom_request() | presets[column["id"]]
        single = client.post("/api/simulations", json=request).json()
        assert column["results"] == single["results"]
        assert comparison["baseline_snapshot"] == single["baseline_snapshot"]
        assert column["target_year"] == (2050 if column["id"] == "custom" else None)
    records = comparison["baseline_snapshot"]["indicators"]
    assert records["temperature"]["observation_period"] != records["forest_cover"]["observation_period"]


@pytest.mark.parametrize(("scenarios", "custom", "code"), [
    (["best", "best"], None, "duplicate_scenarios"),
    (["baseline", "best", "moderate", "worst", "custom"], custom_request(), "comparison_limit"),
    (["custom"], None, "custom_selection_mismatch"),
    (["best"], custom_request(), "custom_selection_mismatch"),
    (["custom"], custom_request("other"), "region_mismatch"),
    ([], None, "invalid_request"),
    (["saved"], None, "invalid_request"),
])
def test_comparison_errors(client, scenarios, custom, code):
    response = client.post("/api/simulations/comparison", json={
        "region": "mysuru", "scenarios": scenarios, "custom": custom,
    })
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code


def test_shared_snapshot_partial_invalid_preset_and_zero_reference():
    class CountingStore:
        calls = 0

        def baseline(self, region):
            self.calls += 1
            values = {"temperature": 0, "rainfall": 0, "forest_cover": 99}
            return Baseline(region=Region(id=region, name="Fixture", state="", country=""), records=[], baseline={
                key: Record(region=region, indicator=key, value=value, unit=RULES[key][0],
                            observation_period="N/A", source="Fixture", data_quality="demonstration", notes="")
                for key, value in values.items()
            })

    store = CountingStore()
    app = FastAPI()
    app.include_router(simulation_router(store))
    with TestClient(app) as client:
        response = client.post("/api/simulations/comparison", json={
            "region": "fixture", "scenarios": ["baseline", "best", "worst"],
        })
    assert store.calls == 1
    assert response.status_code == 200
    data = response.json()
    assert [column["id"] for column in data["columns"]] == ["baseline", "worst"]
    assert data["issues"][0]["scenario"] == "best"
    assert data["columns"][1]["results"]["rainfall"]["relative_change_percent"] is None
