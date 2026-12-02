import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException, Query


def environment_router(store, baselines=None):
    router = APIRouter(prefix="/api/environment", tags=["Environmental observations"])

    def read(operation, *args):
        try:
            return operation(*args)
        except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
            raise HTTPException(503, "Environmental observation store unavailable.") from exc

    @router.get("/map")
    def map_layer(indicator: Literal["availability", "temperature", "annual_rainfall", "forest_cover", "population_density", "aqi"]):
        layer = read(store.map_data, indicator)
        if baselines and indicator in {"forest_cover", "availability"}:
            baseline = read(baselines.baseline, "mysuru")
            if indicator == "availability":
                if baseline.records:
                    layer["values"].setdefault("lgd-district-545", {"value": 0})["value"] += len(baseline.records)
            else:
                record = baseline.baseline.get("forest_cover")
                if record and record.observation_period == "2021" and record.scope == "Mysuru district":
                    layer["values"]["lgd-district-545"] = {
                        "value": record.value, "unit": record.unit, "period": record.observation_period,
                        "source_url": record.source_url, "spatial_resolution": record.scope, "methodology": record.notes,
                    }
        return layer

    @router.get("/coverage")
    def coverage():
        return read(store.summary)

    @router.get("/locations/{location_id}/observations")
    def observations(location_id: str, indicator: str | None = Query(None, max_length=50),
                     limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=1_000_000)):
        return read(store.observations, location_id, indicator, limit, offset)

    return router
