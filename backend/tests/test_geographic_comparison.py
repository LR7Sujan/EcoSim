import csv
import io
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.regional_baselines import ComparableProvenance
from backend.app.regional_comparison import GeographicComparisonRequest, geographic_comparison
from backend.app.simulation_schemas import BaselineRecord


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    root = tmp_path_factory.mktemp("geographic-comparison")
    app = create_app(Settings(geography_db_path=root / "geography.sqlite", environment_db_path=root / "environment.sqlite",
                              scenario_db_path=root / "scenarios.sqlite", import_path=root / "imports.json"))
    with TestClient(app) as http:
        yield http


@pytest.mark.parametrize(("regions", "expected"), [
    (["lgd-state-29", "lgd-state-27", "lgd-state-33", "lgd-state-8"], ["20.19", "16.51", "20.31", "4.87"]),
    (["lgd-state-7", "lgd-state-18", "lgd-state-30", "lgd-state-20"], ["13.15", "36.09", "60.62", "29.76"]),
])
def test_comparable_published_state_values(client, regions, expected):
    response = client.post("/api/simulations/geographic-comparison", json={"mode": "state", "regions": regions})
    assert response.status_code == 200, response.text
    data = response.json()
    assert [entry["id"] for entry in data["regions"]] == regions
    assert not data["indicators"][0]["comparable"]
    assert not data["indicators"][1]["comparable"]
    forest = data["indicators"][2]
    assert forest["comparable"] and not forest["trend"]
    assert [Decimal(entry["value"]) for entry in forest["values"]] == list(map(Decimal, expected))
    for entry, amount in zip(forest["values"], expected):
        delta = Decimal(amount) - Decimal(expected[0])
        assert Decimal(entry["difference"]["absolute_change"]) == delta
        assert entry["difference"]["absolute_unit"] == "percentage points"
        assert abs(Decimal(entry["difference"]["relative_change_percent"]) - delta / Decimal(expected[0]) * 100) < Decimal("1e-24")
        assert entry["period"] == "2021"
    with_other_period = client.post("/api/simulations/geographic-comparison",
        json={"mode": "state", "regions": regions, "period": "1991/2020"}).json()
    assert not with_other_period["indicators"][2]["comparable"]
    assert all(entry["value"] is None for entry in with_other_period["indicators"][2]["values"])


@pytest.mark.parametrize(("mode", "regions"), [
    ("city", ["census-town-803162", "census-town-803194"]),
    ("district", ["lgd-district-525", "lgd-district-545"]),
    ("district", ["census-district-577", "lgd-district-545"]),
])
def test_no_cross_footprint_or_point_substitution(client, mode, regions):
    data = client.post("/api/simulations/geographic-comparison", json={"mode": mode, "regions": regions}).json()
    assert all(section["warning"] and not section["comparable"] for section in data["indicators"])
    assert all(row["difference"] is None for section in data["indicators"] for row in section["values"])
    if mode == "city":
        assert all(row["value"] is None for section in data["indicators"] for row in section["values"])


def test_exports_and_input_guardrails(client):
    url = "/api/simulations/geographic-comparison"
    request = {"mode": "state", "regions": ["lgd-state-29", "lgd-state-27"]}
    csv_file = client.post(url + "/export/csv", json=request)
    assert csv_file.status_code == 200
    rows = list(csv.DictReader(io.StringIO(csv_file.content.decode("utf-8-sig"))))
    assert any(row["name"] == "Maharashtra" and row["absolute_change"] == "-3.68" for row in rows)
    pdf_file = client.post(url + "/export/pdf", json=request)
    assert pdf_file.status_code == 200 and pdf_file.content.startswith(b"%PDF")
    assert client.post(url, json={**request, "regions": request["regions"] * 3}).status_code == 422
    assert client.post(url, json={**request, "regions": [request["regions"][0]] * 2}).status_code == 422
    assert client.post(url, json={**request, "mode": "city"}).status_code == 422
    assert client.post(url, json={**request, "regions": ["invalid-location", request["regions"][0]]}).status_code == 404
    for extension in ("pdf", "csv"):
        result = client.post(f"/api/simulations/comparison/export/{extension}",
            json={"region": "mysuru", "scenarios": ["baseline", "moderate"]})
        assert result.status_code == 200


def test_trends_require_shared_years_statistic_and_series():
    class Fixture:
        def geography_for(self, identifier):
            return {"id": identifier, "kind": "state", "name": identifier}, "fixture", [], set()

        def collect(self, identifier, kind, *, include_statistic):
            rows = []
            for year in ("2019", "2020", "2021"):
                record = BaselineRecord(region=identifier, indicator="rainfall", value=10, unit="mm",
                    observation_period=year, source="fixture", scope="State footprint", notes="", data_quality="verified")
                statistic = "assessment" if year == "2021" and identifier == "second" else "annual"
                rows.append((record, ComparableProvenance(location_id=identifier, quality="state_level_observation",
                    resolution="State footprint", series="fixture", statistic=statistic)))
            return {"rainfall": rows}, {}

    request = GeographicComparisonRequest(mode="state", regions=["first", "second"])
    rainfall = geographic_comparison(request, Fixture()).indicators[1]
    assert [row["period"] for row in rainfall.trend] == ["2019", "2020"]
    assert rainfall.values[0].period == "2020"
