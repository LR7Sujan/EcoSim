import json

from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.main import create_app


def test_map_coverage_and_observation_scope(tmp_path):
    app = create_app(Settings(environment_db_path=tmp_path / "env.sqlite",
                              geography_db_path=tmp_path / "geo.sqlite",
                              import_path=tmp_path / "imports.json"))
    with TestClient(app) as client:
        def layer(indicator):
            response = client.get("/api/environment/map", params={"indicator": indicator})
            assert response.status_code == 200
            return response.json()
        forest = layer("forest_cover")["values"]
        assert forest["india"]["value"] == 21.71
        assert forest["lgd-state-29"]["value"] == 20.19
        assert forest["lgd-district-545"]["value"] == 16.86
        assert all(row["period"] == "2021" for row in forest.values())
        temperature = layer("temperature")
        assert temperature["values"] == {}
        assert temperature["points"][0]["location_id"] == "lgd-district-525"
        assert temperature["points"][0]["period"] == "1991/2020"
        assert temperature["points"][0]["coordinates"] == [77.59, 12.97]
        assert layer("annual_rainfall")["points"][0]["unit"] == "mm"
        density = layer("population_density")["values"]
        assert density["india"]["value"] == 382
        assert all(key == "india" or key.startswith("census-district-") for key in density)
        assert layer("aqi") == {"values": {}, "points": []}
        assert layer("availability")["values"]["lgd-district-545"]["value"] == 5
        assert client.get("/api/environment/map?indicator=invalid").status_code == 422


def test_bundled_boundary_counts_and_locations():
    maps = PROJECT_ROOT / "frontend/public/maps"
    catalog = json.loads((PROJECT_ROOT / "backend/data/geography/india.json").read_text(encoding="utf-8"))
    official_ids = {record[0] for record in catalog["locations"]}
    def keys(path):
        content = json.loads(path.read_text(encoding="utf-8"))
        values = [feature["properties"]["id"] for feature in content["features"]]
        assert set(values) <= official_ids
        assert len(values) == len(set(values))
        return set(values)
    assert len(keys(maps / "states.json")) == 36
    assert sum(len(keys(path)) for path in maps.glob("lgd-state-*.json")) == 771
    assert len(keys(maps / "census-2011.json")) == 619
    assert len(keys(maps / "cities.json")) == 164
