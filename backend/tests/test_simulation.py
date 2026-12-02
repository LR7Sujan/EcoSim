from decimal import Decimal, localcontext

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.config import Settings
from backend.app.datasets import Baseline, Record, Region, RULES
from backend.app.main import create_app
from backend.app.simulation import SimulationError, compare_scenarios, simulate
from backend.app.simulation_routes import simulation_router
from backend.app.simulation_schemas import SimulationRequest


def illustrative_baseline(temperature=25, rainfall=800, forest_cover=30):
    region = Region(id="illustrative", name="Illustrative region", state="", country="")
    values = {"temperature": temperature, "rainfall": rainfall, "forest_cover": forest_cover}
    return Baseline(region=region, records=[], baseline={
        indicator: Record(
            region=region.id, indicator=indicator, value=value, unit=RULES[indicator][0],
            observation_period="N/A", source="Unit test fixture", data_quality="demonstration",
            notes="Illustrative inputs only.",
        )
        for indicator, value in values.items()
    })


def payload(**changes):
    values = {
        "region": "illustrative",
        "scenario_name": "Illustrative scenario",
        "target_year": 2050,
        "temperature_change_c": "1.5",
        "rainfall_change_percent": "-10",
        "forest_cover_change_percent": "-15",
    }
    return values | changes


def run(data=None, **changes):
    return simulate(SimulationRequest.model_validate(payload(**changes)), data or illustrative_baseline())


def test_requested_example_and_provenance():
    data = illustrative_baseline()
    result = run(data)
    assert result.results["temperature"].projected_value == Decimal("26.5")
    assert result.results["rainfall"].projected_value == Decimal("720")
    forest = result.results["forest_cover"]
    assert forest.projected_value == Decimal("25.5")
    assert forest.absolute_change == Decimal("-4.5")
    assert forest.absolute_unit == "percentage points"
    assert forest.relative_change_percent == Decimal("-15")
    snapshot = result.baseline_snapshot.indicators["forest_cover"]
    assert snapshot.data_quality == "demonstration"
    assert snapshot.observation_period == "N/A"
    data.baseline["forest_cover"].value = 99
    assert snapshot.value == Decimal("30")
    assert result.model.version == "baseline-adjustment-v1"


def test_target_year_is_only_a_label():
    early = run(target_year=2000)
    late = run(target_year=2095)
    assert early.target_year != late.target_year
    assert early.results == late.results


def test_inclusive_boundaries():
    low = run(rainfall_change_percent=-100, forest_cover_change_percent=-100)
    assert low.results["rainfall"].projected_value == 0
    assert low.results["forest_cover"].projected_value == 0
    high = run(illustrative_baseline(forest_cover=50), forest_cover_change_percent=100)
    assert high.results["forest_cover"].projected_value == 100
    with pytest.raises(SimulationError, match="between 0% and 100%"):
        run(illustrative_baseline(forest_cover=50), forest_cover_change_percent="100.000000000001")


def test_zero_baselines_have_no_relative_difference():
    result = run(illustrative_baseline(temperature=0, rainfall=0, forest_cover=0))
    assert all(value.relative_change_percent is None for value in result.results.values())
    assert result.results["temperature"].absolute_change == Decimal("1.5")


def test_decimal_math_is_independent_of_callers_precision():
    data = illustrative_baseline(temperature=0.1, rainfall=0.3, forest_cover=12.3456789)
    with localcontext() as context:
        context.prec = 3
        result = run(data, temperature_change_c="0.2", rainfall_change_percent="0.1",
                     forest_cover_change_percent="0.123456789123")
    assert result.results["temperature"].projected_value == Decimal("0.3")
    assert result.results["rainfall"].projected_value == Decimal("0.3003")
    with localcontext() as context:
        context.prec = 50
        expected = Decimal("12.3456789") * (1 + Decimal("0.123456789123") / 100)
    assert result.results["forest_cover"].projected_value == expected


def test_same_baseline_scenario_comparison():
    reference = run(forest_cover_change_percent=0)
    candidate = run(forest_cover_change_percent=-15, scenario_name="Candidate")
    result = compare_scenarios(reference, candidate)
    assert result["forest_cover"].absolute_change == Decimal("-4.5")
    assert result["forest_cover"].relative_change_percent == Decimal("-15")
    assert result["temperature"].absolute_change == 0
    with pytest.raises(SimulationError, match="share the same baseline"):
        compare_scenarios(reference, run(illustrative_baseline(forest_cover=50)))


@pytest.mark.parametrize(("field", "value"), [
    ("temperature_change_c", None), ("temperature_change_c", True),
    ("temperature_change_c", "NaN"), ("rainfall_change_percent", "Infinity"),
    ("forest_cover_change_percent", "-Infinity"),
    ("rainfall_change_percent", "-100.1"), ("forest_cover_change_percent", "-101"),
    ("rainfall_change_percent", "ten percent"), ("target_year", 2050.5),
    ("target_year", "2050"), ("target_year", False), ("target_year", 999),
    ("scenario_name", "   "), ("region", "Mysuru, Karnataka"),
    ("forest_cover_change_points", 10),
])
def test_invalid_request_values(field, value):
    with pytest.raises(ValidationError):
        SimulationRequest.model_validate(payload(**{field: value}))


@pytest.mark.parametrize("field", [name for name, field in SimulationRequest.model_fields.items() if field.is_required()])
def test_missing_required_input(field):
    request = payload()
    del request[field]
    with pytest.raises(ValidationError):
        SimulationRequest.model_validate(request)


def test_missing_or_invalid_baseline():
    data = illustrative_baseline()
    del data.baseline["rainfall"]
    with pytest.raises(SimulationError, match="Missing baseline"):
        run(data)
    with pytest.raises(SimulationError, match="Invalid baseline"):
        run(illustrative_baseline(rainfall=float("nan")))
    with pytest.raises(SimulationError, match="Invalid baseline"):
        run(illustrative_baseline(forest_cover=101))


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Settings(import_path=tmp_path / "imports.json"))) as client:
        yield client


def test_endpoints_with_live_mysuru_baseline(client):
    response = client.post("/api/simulations", json=payload(region="mysuru"))
    assert response.status_code == 200
    body = response.json()
    source = client.get("/api/regions/mysuru/baseline").json()
    snapshot = body["baseline_snapshot"]["indicators"]
    assert snapshot["temperature"]["data_quality"] == "derived"
    assert Decimal(snapshot["rainfall"]["value"]) == Decimal(str(source["baseline"]["rainfall"]["value"]))
    assert Decimal(body["results"]["rainfall"]["projected_value"]) == Decimal("718.74")
    assert client.get("/api/health").status_code == 200


def test_presets(client):
    expected = [["0.5", "5", "10"], ["1.5", "-10", "-5"], ["3", "-25", "-20"]]
    response = client.get("/api/simulations/presets")
    assert response.status_code == 200
    for preset, alternate in zip(response.json(), expected, strict=True):
        assert "Illustrative" in preset["interpretation"]
        fields = preset["assumptions"]
        assert [fields["temperature_change_c"], fields["rainfall_change_percent"],
                fields["forest_cover_change_percent"]] == alternate


def test_structured_errors(client):
    target = "/api/simulations"
    unknown = client.post(target, json=payload(region="unlisted"))
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "region_not_found"
    invalid = client.post(target, json=payload(region="mysuru", forest_cover_change_percent=1000))
    assert invalid.status_code == 422
    assert invalid.json()["error"]["issues"][0]["field"] == "forest_cover_change_percent"
    for content in ("{", '{"temperature_change_c": NaN}', '{"rainfall_change_percent": 1e999}'):
        response = client.post(target, content=content, headers={"Content-Type": "application/json"})
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_request"


def test_incomplete_baseline_api(tmp_path):
    from backend.app.datasets import DatasetStore, COLUMNS

    (tmp_path / "regions.json").write_text('[{"id":"illustrative","name":"Example","state":"","country":""}]')
    seeds = tmp_path / "baselines.csv"
    seeds.write_text(",".join(COLUMNS) + "\n")
    app = FastAPI()
    app.include_router(simulation_router(DatasetStore(tmp_path, tmp_path / "imports.json")))
    with TestClient(app) as client:
        response = client.post("/api/simulations", json=payload())
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "baseline_incomplete"
        seeds.unlink()
        unavailable = client.post("/api/simulations", json=payload())
        assert unavailable.status_code == 503
        assert unavailable.json()["error"]["code"] == "dataset_unavailable"
