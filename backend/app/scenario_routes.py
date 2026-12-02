from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response

from .datasets import DatasetStore
from .scenario_schemas import RenameScenarioRequest, SavedScenario, SaveScenarioRequest, ScenarioList
from .scenario_store import ScenarioStore
from .simulation import SimulationError, simulate
from .simulation_routes import SimulationRoute, domain_error, resolve_baseline
from .simulation_schemas import Assumptions, BaselineOptions, RegionId


def matches_save(saved: SavedScenario, body: SaveScenarioRequest) -> bool:
    simulation = saved.simulation
    return (
        simulation.scenario_name == body.request.scenario_name
        and simulation.target_year == body.request.target_year
        and simulation.baseline_snapshot == body.baseline_snapshot
        and simulation.baseline_snapshot.region.id == body.request.region
        and (simulation.baseline_snapshot.selection == body.request.baseline_options
             or (body.request.baseline_options is None and simulation.baseline_snapshot.selection == BaselineOptions()))
        and simulation.model.version == body.model_version
        and simulation.assumptions == Assumptions.model_validate(body.request.model_dump(include=set(Assumptions.model_fields)))
    )


def scenario_router(datasets: DatasetStore, store: ScenarioStore, regional=None) -> APIRouter:
    router = APIRouter(prefix="/api/scenarios", tags=["Saved scenarios"], route_class=SimulationRoute)

    @router.get("")
    def list_scenarios(
        search: Annotated[str, Query(max_length=120)] = "",
        region: Annotated[RegionId | None, Query()] = None,
        year: Annotated[int | None, Query(ge=1000, le=9999)] = None,
        sort: Literal["newest", "oldest"] = "newest",
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
    ) -> ScenarioList:
        return store.list(search=search.strip(), region=region, year=year, newest_first=sort == "newest",
                          limit=limit, offset=offset)

    @router.post("", status_code=201)
    def save_scenario(body: SaveScenarioRequest) -> SavedScenario:
        saved = store.get(body.id)
        if saved is None:
            try:
                simulation = simulate(body.request, resolve_baseline(datasets, regional, body.request.region, body.request.baseline_options))
            except SimulationError as exc:
                raise domain_error(exc) from exc
            if simulation.baseline_snapshot != body.baseline_snapshot or simulation.model.version != body.model_version:
                raise domain_error(SimulationError("stale_run", "The baseline or model changed. Run the scenario again before saving.", "baseline_snapshot"))
            saved = store.create(body.id, simulation)
        if not matches_save(saved, body):
            raise domain_error(SimulationError("id_conflict", "This save ID is already associated with a different scenario.", "id"))
        return saved

    @router.get("/{scenario_id}")
    def read_scenario(scenario_id: UUID) -> SavedScenario:
        return require_saved(store.get(scenario_id))

    @router.patch("/{scenario_id}")
    def rename_scenario(scenario_id: UUID, body: RenameScenarioRequest) -> SavedScenario:
        return require_saved(store.rename(scenario_id, body.scenario_name))

    @router.post("/{scenario_id}/duplicate", status_code=201)
    def duplicate_scenario(scenario_id: UUID) -> SavedScenario:
        return require_saved(store.duplicate(scenario_id))

    @router.delete("/{scenario_id}", status_code=204)
    def delete_scenario(scenario_id: UUID) -> Response:
        if not store.delete(scenario_id):
            require_saved(None)
        return Response(status_code=204)

    return router


def require_saved(saved: SavedScenario | None) -> SavedScenario:
    if saved is None:
        raise domain_error(SimulationError("scenario_not_found", "Saved scenario not found.", "scenario_id"))
    return saved
