import csv
import io
import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import JSONResponse

from ..simulation import SimulationError
from .analytics import Analytics
from .models import Observation


def analytics_router(environment, resolver):
    router = APIRouter(prefix="/api/analytics", tags=["Environmental analytics"])
    analytics = Analytics(environment, resolver)

    def read(operation, *args):
        try:
            return operation(*args)
        except SimulationError as exc:
            raise HTTPException(404, "Location not found.") from exc
        except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
            raise HTTPException(503, "Analytics data could not be loaded.") from exc

    @router.get("/overview")
    def overview():
        return read(analytics.overview)

    @router.get("/coverage")
    def coverage(level: Literal["national", "states", "districts", "cities"] = "states",
                 q: str = Query("", max_length=100), limit: int = Query(20, ge=1, le=100),
                 offset: int = Query(0, ge=0, le=100_000)):
        return read(analytics.coverage, level, q, limit, offset)

    @router.get("/coverage/{location_id}/sources")
    def sources(location_id: str):
        return read(analytics.sources, location_id)

    @router.get("/regions/{location_id}")
    def region(location_id: str):
        return read(analytics.region, location_id)

    @router.get("/export/{format}")
    def export(format: Literal["csv", "json"], location_id: str | None = Query(None, max_length=80)):
        rows = read(analytics.export, location_id)
        headers = {"Content-Disposition": f'attachment; filename="ecosim-environment.{format}"'}
        if format == "json":
            return JSONResponse(rows, headers=headers)
        file = io.StringIO()
        columns = [*Observation.model_fields, "attribution", "redistribution_guidance"]
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "'" + value if isinstance(value, str) and value.lstrip().startswith(
                ("=", "+", "-", "@")
            ) else value for key, value in row.items()})
        return Response(file.getvalue(), media_type="text/csv", headers=headers)

    return router
