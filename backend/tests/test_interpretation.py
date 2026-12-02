from decimal import Decimal
from itertools import product

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.datasets import RULES, Baseline, Record, Region
from backend.app.interpretation import interpret
from backend.app.main import create_app
from backend.app.simulation import simulate
from backend.app.simulation_schemas import Outcome, SimulationRequest

INDICATORS = ("temperature", "rainfall", "forest_cover")
ACTION_IDS = {
    ("temperature", 1): {"urban_green_spaces", "renewable_energy"},
    ("temperature", -1): {"renewable_energy"},
    ("rainfall", 1): {"rainwater_harvesting"},
    ("rainfall", -1): {"water_conservation", "sustainable_irrigation", "rainwater_harvesting"},
    ("forest_cover", 1): {"biodiversity_protection"},
    ("forest_cover", -1): {"afforestation", "biodiversity_protection"},
}
DIRECTION = {-1: "decreasing", 0: "unchanged", 1: "increasing"}


@pytest.mark.parametrize("signs", tuple(product((-1, 0, 1), repeat=3)))
def test_all_direction_combinations(signs):
    results = {
        indicator: Outcome(
            projected_value=Decimal(10) + Decimal(sign) * Decimal("0.0000001"), unit=RULES[indicator][0],
            absolute_change=Decimal(sign) * Decimal("0.0000001"),
            absolute_unit=RULES[indicator][0], relative_change_percent=None,
        )
        for indicator, sign in zip(INDICATORS, signs, strict=True)
    }
    insights = interpret(results)
    expected = {}
    for indicator, sign in zip(INDICATORS, signs, strict=True):
        rule_id = f"{indicator}.{DIRECTION[sign]}"
        insight = next(item for item in insights.indicators if item.indicator == indicator)
        assert insight.rule_id == rule_id
        assert insight.direction == DIRECTION[sign]
        for action in ACTION_IDS.get((indicator, sign), set()):
            expected.setdefault(action, set()).add(rule_id)
    assert len(insights.recommendations) == len(expected)
    assert {item.id: set(item.triggered_by) for item in insights.recommendations} == expected


def request(**changes):
    return {
        "region": "mysuru", "scenario_name": "Interpretation exercise", "target_year": 2050,
        "temperature_change_c": "-0.5", "rainfall_change_percent": "10", "forest_cover_change_percent": "-10",
    } | changes


def test_zero_baseline_uses_actual_deltas_instead_of_input_sign():
    region = Region(id="mysuru", name="Test region", state="", country="")
    baseline = Baseline(region=region, records=[], baseline={
        indicator: Record(
            region=region.id, indicator=indicator, unit=RULES[indicator][0],
            value=0, observation_period="N/A", source="Test fixture", data_quality="demonstration", notes="",
        )
        for indicator in INDICATORS
    })
    result = simulate(SimulationRequest.model_validate(request()), baseline)
    assert [item.direction for item in result.insights.indicators] == ["decreasing", "unchanged", "unchanged"]
    assert [item.id for item in result.insights.recommendations] == ["renewable_energy"]


def test_insights_follow_validated_results_and_match_comparison_api(tmp_path):
    with TestClient(create_app(Settings(import_path=tmp_path / "imports.json"))) as client:
        first = client.post("/api/simulations", json=request())
        assert first.status_code == 200
        insights = first.json()["insights"]
        assert [item["direction"] for item in insights["indicators"]] == ["decreasing", "increasing", "decreasing"]
        assert "afforestation" in [item["id"] for item in insights["recommendations"]]

        second = client.post("/api/simulations", json=request(
            temperature_change_c="0.5", rainfall_change_percent="-10", forest_cover_change_percent="10",
        ))
        assert second.status_code == 200
        assert "water_conservation" in [item["id"] for item in second.json()["insights"]["recommendations"]]
        assert "afforestation" not in [item["id"] for item in second.json()["insights"]["recommendations"]]

        comparison = client.post("/api/simulations/comparison", json={
            "region": "mysuru", "scenarios": ["baseline", "custom"], "custom": request(),
        })
        assert comparison.status_code == 200
        baseline, custom = comparison.json()["columns"]
        assert baseline["insights"]["recommendations"] == []
        assert custom["insights"] == insights
