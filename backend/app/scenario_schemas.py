from uuid import UUID

from pydantic import BaseModel, ConfigDict

from .simulation_schemas import BaselineSnapshot, RegionId, ScenarioName, SimulationRequest, SimulationResponse


class SaveScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    request: SimulationRequest
    baseline_snapshot: BaselineSnapshot
    model_version: str


class RenameScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_name: ScenarioName


class SavedScenario(BaseModel):
    id: UUID
    created_at: str
    simulation: SimulationResponse


class ScenarioSummary(BaseModel):
    id: UUID
    scenario_name: str
    region: RegionId
    region_name: str
    target_year: int
    created_at: str


class ScenarioList(BaseModel):
    items: list[ScenarioSummary]
    total: int
