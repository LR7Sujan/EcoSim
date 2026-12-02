import logging
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Response
from reportlab.platypus.doctemplate import LayoutError

from .reports.exports import build_csv, build_json
from .reports.pdf import build_pdf
from .scenario_routes import require_saved
from .scenario_store import ScenarioStore
from .simulation_routes import SimulationApiError, SimulationRoute
from .simulation_schemas import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)
EXPORTS = {
    "pdf": ("application/pdf", build_pdf),
    "csv": ("text/csv; charset=utf-8", build_csv),
    "json": ("application/json", build_json),
}


def report_router(store: ScenarioStore) -> APIRouter:
    router = APIRouter(prefix="/api/scenarios", tags=["Scenario reports"], route_class=SimulationRoute)

    @router.get("/{scenario_id}/reports/{format}", response_class=Response, responses={
        200: {"content": {kind.split(";")[0]: {"schema": {"type": "string", "format": "binary"}}
                          for kind, _ in EXPORTS.values()}},
        404: {"model": ErrorResponse, "description": "Saved scenario not found"},
        422: {"model": ErrorResponse, "description": "Invalid scenario ID or report format"},
        500: {"model": ErrorResponse, "description": "Report could not be generated"},
        503: {"model": ErrorResponse, "description": "Scenario database unavailable"},
    })
    def download_report(scenario_id: UUID, format: Literal["pdf", "csv", "json"]) -> Response:
        saved = require_saved(store.get(scenario_id))
        media_type, render = EXPORTS[format]
        try:
            payload = render(saved, datetime.now(UTC))
        except (LayoutError, ValueError) as exc:
            logger.exception("Could not render %s report for %s", format, scenario_id)
            raise SimulationApiError(500, ErrorDetail(code="report_failed", message="Could not generate this report.")) from exc
        return Response(payload, media_type=media_type, headers={
            "Content-Disposition": f'attachment; filename="ecosim-{scenario_id}.{format}"',
            "Cache-Control": "no-store",
        })

    return router
