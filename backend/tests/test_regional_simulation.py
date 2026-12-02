from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.regional_baselines import weighted_mean


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    root = tmp_path_factory.mktemp("regional")
    app = create_app(Settings(geography_db_path=root / "geo.sqlite", environment_db_path=root / "env.sqlite",
                              scenario_db_path=root / "history.sqlite", import_path=root / "imports.json"))
    with TestClient(app) as http:
        yield http


def request(region, **overrides):
    return {"region": region, "scenario_name": "Regional scenario", "target_year": 2050,
            "temperature_change_c": "1", "rainfall_change_percent": "-100", "forest_cover_change_percent": "0",
            **overrides}


@pytest.mark.parametrize(("region", "value", "kind"), [
    ("india", "21.71", "country"),
    ("lgd-state-29", "20.19", "state"),
    ("lgd-state-4", "20.07", "union_territory"),
    ("lgd-district-545", "16.86", "district"),
])
def test_partial_footprints_and_period(client, region, value, kind):
    payload = request(region, baseline_options={"period": "2021"})
    run = client.post("/api/simulations", json=payload)
    assert run.status_code == 200, run.text
    run = run.json()
    assert run["model"]["version"] == "baseline-adjustment-v2"
    assert set(run["results"]) == {"forest_cover"}
    assert Decimal(run["results"]["forest_cover"]["projected_value"]) == Decimal(value)
    assert run["baseline_snapshot"]["geography"]["kind"] == kind
    assert run["baseline_snapshot"]["geography"]["location_id"] == region
    assert set(run["baseline_snapshot"]["missing_indicators"]) == {"temperature", "rainfall"}
    payload["baseline_options"]["period"] = "1900"
    assert client.post("/api/simulations", json=payload).status_code == 409


def test_city_opt_in_and_spatial_provenance(client):
    region = "census-town-803162"
    options = client.get(f"/api/simulations/baselines/{region}?period=1991%2F2020").json()
    assert options["available"] == []
    grid = next(row for row in options["alternatives"] if row["id"] == "lgd-district-525:nasa-power-bengaluru")
    assert "native" in grid["indicators"]["temperature"]["resolution"]
    assert client.post("/api/simulations", json=request(region)).status_code == 409
    parameters = {"period": "1991/2020", "substitute": grid["id"]}
    payload = request(region, baseline_options=parameters)
    denied = client.post("/api/simulations", json=payload)
    assert denied.status_code == 422 and denied.json()["error"]["code"] == "substitute_acknowledgment_required"
    parameters["acknowledge_substitute"] = True
    run = client.post("/api/simulations", json=payload)
    assert run.status_code == 200, run.text
    result = run.json()
    assert result["baseline_snapshot"]["provenance"]["temperature"]["location_id"] == "lgd-district-525"
    for indicator, preview in grid["indicators"].items():
        baseline = result["baseline_snapshot"]["indicators"][indicator]
        assert Decimal(preview["value"]) == Decimal(baseline["value"])
        assert preview["unit"] == baseline["unit"]
    assert result["baseline_snapshot"]["geography"]["location_id"] == region
    assert Decimal(result["results"]["rainfall"]["projected_value"]) == 0
    assert "forest_cover" not in result["results"]
    identifier = str(uuid4())
    save_payload = {"id": identifier, "request": payload, "baseline_snapshot": result["baseline_snapshot"],
                    "model_version": result["model"]["version"]}
    assert client.post("/api/scenarios", json=save_payload).status_code == 201
    for extension in ("csv", "pdf", "json"):
        assert client.get(f"/api/scenarios/{identifier}/reports/{extension}").status_code == 200
    response = client.post("/api/simulations/comparison", json={"region": region,
        "scenarios": ["baseline", "moderate"], "saved_ids": [identifier]})
    assert response.status_code == 200
    assert set(response.json()["columns"][0]["results"]) == {"temperature", "rainfall"}
    parameters["substitute"] = "india:fsi-isfr-2021-pib"
    assert client.post("/api/simulations", json=payload).json()["error"]["code"] == "invalid_substitute"


def test_invalid_location_bad_values_and_boundaries(client):
    assert client.post("/api/simulations", json=request("invented-place")).status_code == 404
    assert client.post("/api/simulations", json=request("india", rainfall_change_percent="-101")).status_code == 422
    assert client.post("/api/simulations", json=request("lgd-state-31", forest_cover_change_percent="20")).status_code == 422
    run = client.post("/api/simulations", json=request("india", forest_cover_change_percent="-100")).json()
    assert Decimal(run["results"]["forest_cover"]["projected_value"]) == 0


def test_area_weighting_refuses_missing_coverage_and_inappropriate_weights():
    values = {"small": Decimal("10"), "large": Decimal("30")}
    areas = {"small": Decimal("1"), "large": Decimal("9")}
    assert weighted_mean(values, areas) == 28
    with pytest.raises(ValueError):
        weighted_mean(values, {"small": Decimal("1")})
    with pytest.raises(ValueError):
        weighted_mean(values, {**areas, "large": Decimal("0")})


def test_city_can_explicitly_choose_district_forest_only(client):
    region = "census-town-803194"
    payload = request(region, baseline_options={"period": "2021", "substitute": "lgd-district-545:curated",
                                                "acknowledge_substitute": True})
    response = client.post("/api/simulations", json=payload)
    assert response.status_code == 200, response.text
    stored = response.json()["baseline_snapshot"]
    assert stored["provenance"]["forest_cover"]["location_id"] == "lgd-district-545"
    assert stored["indicators"]["forest_cover"]["scope"] == "Mysuru district"


def test_aggregation_requires_matching_series_and_catalog_partition(tmp_path, monkeypatch):
    import json
    from collections import defaultdict
    from backend.app.regional_baselines import ComparableProvenance, RegionalBaselines
    from backend.app.simulation_schemas import BaselineRecord

    partition = tmp_path / "partition.json"
    config = {"location_id": "lgd-state-1", "catalog_version": "fixture", "source_url": "https://example.org/areas",
              "membership": {"lgd-district-1": "1", "lgd-district-2": "9"}, "reviewed_complete_nonoverlapping": True}
    partition.write_text(json.dumps([config]))
    service = RegionalBaselines(None, None, None, partition)

    def sample(location, kind, *, include_statistic=True, statistic="assessment"):
        value = 20 if location.endswith("-1") else 40
        row = BaselineRecord(region=location, indicator="forest_cover", value=value, unit="%",
            observation_period="2021", source="test", source_url="https://example.org/data",
            scope="District footprint", notes="Synthetic fixture", data_quality="verified")
        yield True, row, ComparableProvenance(location_id=location, quality="district_level_observation",
                                              resolution=row.scope, series="test", statistic=statistic)
    monkeypatch.setattr(service, "observations", sample)
    direct = defaultdict(list)
    service.aggregate(config["location_id"], "fixture", set(config["membership"]), direct)
    row, provenance = direct["forest_cover"][0]
    assert row.value == 38 and row.data_quality == "derived"
    assert len(provenance.components) == 2

    monkeypatch.setattr(service, "observations", lambda location, kind, **kwargs: sample(location, kind, **kwargs) if location.endswith("-1") else [])
    direct.clear()
    service.aggregate(config["location_id"], "fixture", set(config["membership"]), direct)
    assert not direct
    with pytest.raises(ValueError, match="complete catalog partition"):
        service.aggregate(config["location_id"], "fixture", {*config["membership"], "lgd-district-3"}, direct)

    monkeypatch.setattr(service, "observations", lambda location, kind, **kwargs: sample(
        location, kind, statistic="assessment" if location.endswith("-1") else "annual", **kwargs
    ))
    service.aggregate(config["location_id"], "fixture", set(config["membership"]), direct)
    assert not direct

    national = {**config, "location_id": "india", "membership": {"test-state-1": "1", "test-ut-2": "9"}}
    partition.write_text(json.dumps([national]))
    monkeypatch.setattr(service, "geography_for", lambda identifier: (
        {"kind": "union_territory" if identifier == "test-ut-2" else "state"}, "fixture", [], set()
    ))
    monkeypatch.setattr(service, "observations", sample)
    service.aggregate("india", "fixture", set(national["membership"]), direct)
    assert direct["forest_cover"][0][0].value == 38
