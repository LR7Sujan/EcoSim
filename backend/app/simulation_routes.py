import sqlite3
from typing import Literal

from fastapi import APIRouter, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRoute

from .comparison import compare_selection
from .datasets import Baseline, DatasetStore
from .regional_comparison import GeographicComparison, GeographicComparisonRequest, geographic_comparison
from .reports.comparisons import build_comparison_csv, build_comparison_pdf
from .scenario_store import ScenarioStore
from .simulation import SimulationError, scenario_presets, simulate
from .simulation_schemas import (
    BaselineOptions, ComparisonRequest, ComparisonResponse, ErrorDetail, ErrorIssue, ErrorResponse, ScenarioPreset, SimulationRequest, SimulationResponse,
)


class SimulationApiError(Exception):
    def __init__(self, status: int, detail: ErrorDetail):
        super().__init__(detail.message)
        self.status = status
        self.detail = detail


class SimulationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def structured_handler(request: Request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                issues = [
                    ErrorIssue(field=".".join(str(part) for part in error["loc"] if part != "body") or "body",
                               code=error["type"], message=error["msg"])
                    for error in exc.errors()
                ]
                detail = ErrorDetail(code="invalid_request", message="Check the scenario inputs.", issues=issues)
                return JSONResponse(ErrorResponse(error=detail).model_dump(mode="json"), status_code=422)
            except SimulationApiError as exc:
                return JSONResponse(ErrorResponse(error=exc.detail).model_dump(mode="json"), status_code=exc.status)
            except (sqlite3.Error, OSError):
                detail = ErrorDetail(code="storage_unavailable", message="The saved scenario database could not be accessed.")
                return JSONResponse(ErrorResponse(error=detail).model_dump(mode="json"), status_code=503)

        return structured_handler


def lookup_baseline(store: DatasetStore, region: str) -> Baseline:
    try:
        return store.baseline(region)
    except KeyError as exc:
        raise SimulationApiError(404, ErrorDetail(code="region_not_found", message="Region not found.")) from exc
    except (OSError, ValueError) as exc:
        raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable", message="The baseline dataset could not be loaded.")) from exc

def domain_error(exc: SimulationError) -> SimulationApiError:
    status = {"region_not_found": 404, "baseline_incomplete": 409, "baseline_invalid": 503,
              "stale_run": 409, "id_conflict": 409, "baseline_mismatch": 409, "scenario_not_found": 404}.get(exc.code, 422)
    detail = ErrorDetail(code=exc.code, message=str(exc), issues=[
        ErrorIssue(field=exc.field, code=exc.code, message=str(exc)),
    ])
    return SimulationApiError(status, detail)


def resolve_baseline(store, regional, region, options):
    if regional is None:
        return lookup_baseline(store, region)
    try:
        official_id = region == "india" or region.startswith(("lgd-", "census-"))
        if options is None and not official_id and region in store.regions():
            return lookup_baseline(store, region)
        return regional.resolve(region, options or BaselineOptions())
    except SimulationError:
        raise
    except ValueError as exc:
        raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable",
            message="The regional baseline dataset could not be loaded.")) from exc


def simulation_router(store: DatasetStore, scenarios: ScenarioStore | None = None, regional=None) -> APIRouter:
    router = APIRouter(prefix="/api/simulations", tags=["Environmental simulation"], route_class=SimulationRoute)

    @router.get("/presets")
    def presets() -> list[ScenarioPreset]:
        return scenario_presets()

    responses = {
        404: {"model": ErrorResponse, "description": "Region is unknown"},
        409: {"model": ErrorResponse, "description": "One or more required baseline records are missing"},
        422: {"model": ErrorResponse, "description": "Inputs or projected values failed validation"},
        503: {"model": ErrorResponse, "description": "Baseline data is unavailable or invalid"},
    }

    @router.get("/baselines/{region}")
    def baseline_options(region: str, period: str | None = Query(default=None, pattern=r"^[1-9][0-9]{3}(?:[-/][1-9][0-9]{3})?$")):
        if regional is None:
            raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable", message="Regional catalog unavailable."))
        try:
            result = regional.describe(region, period.replace("-", "/") if period else None)
            result["alternatives"] = [item for item in result["alternatives"] if item["indicators"]]
            return result
        except SimulationError as exc:
            raise domain_error(exc) from exc
        except ValueError as exc:
            raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable",
                message="The regional baseline dataset could not be loaded.")) from exc

    @router.post("", responses=responses)
    def run(request: SimulationRequest) -> SimulationResponse:
        try:
            return simulate(request, resolve_baseline(store, regional, request.region, request.baseline_options))
        except SimulationError as exc:
            raise domain_error(exc) from exc

    @router.post("/comparison", responses=responses)
    def comparison(request: ComparisonRequest) -> ComparisonResponse:
        try:
            if len(request.scenarios) + len(request.saved_ids) > 4:
                raise SimulationError("comparison_limit", "Select up to four scenarios including the baseline.", "scenarios")
            if not request.scenarios and not request.saved_ids:
                raise SimulationError("invalid_request", "Select at least one scenario.", "scenarios")
            saved = []
            for scenario_id in request.saved_ids:
                entry = scenarios.get(scenario_id) if scenarios is not None else None
                if entry is None:
                    raise SimulationError("scenario_not_found", "A selected saved scenario was not found.", "saved_ids")
                saved.append(entry)
            options = request.baseline_options or (request.custom.baseline_options if request.custom else None)
            data = None if saved else resolve_baseline(store, regional, request.region, options)
            return compare_selection(request, data, saved)
        except SimulationError as exc:
            raise domain_error(exc) from exc

    @router.post("/geographic-comparison")
    def compare_regions(request: GeographicComparisonRequest) -> GeographicComparison:
        if regional is None:
            raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable", message="Regional catalog unavailable."))
        try:
            return geographic_comparison(request, regional)
        except SimulationError as exc:
            raise domain_error(exc) from exc
        except ValueError as exc:
            raise SimulationApiError(503, ErrorDetail(code="dataset_unavailable",
                message="The geographic comparison dataset could not be loaded.")) from exc

    def export(result, file_format):
        if file_format == "pdf":
            content, media = build_comparison_pdf(result), "application/pdf"
        else:
            content, media = build_comparison_csv(result), "text/csv"
        return Response(content=content, media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="ecosim-comparison.{file_format}"'})

    @router.post("/geographic-comparison/export/{file_format}")
    def export_regions(file_format: Literal["pdf", "csv"], request: GeographicComparisonRequest):
        return export(compare_regions(request), file_format)

    @router.post("/comparison/export/{file_format}")
    def export_scenarios(file_format: Literal["pdf", "csv"], request: ComparisonRequest):
        return export(comparison(request), file_format)

    return router
