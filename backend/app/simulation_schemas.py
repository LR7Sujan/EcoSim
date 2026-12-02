from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .datasets import Indicator, Record, Region
from .insight_schemas import EnvironmentalInsights

Change = Annotated[Decimal, Field(allow_inf_nan=False, max_digits=24, decimal_places=12)]
PercentChange = Annotated[Change, Field(ge=-100)]
RegionId = Annotated[str, StringConstraints(min_length=1, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
ScenarioName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class Assumptions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    temperature_change_c: Change = Field(description="Additive change in degrees Celsius.")
    rainfall_change_percent: PercentChange = Field(description="Relative change in rainfall, in percent.")
    forest_cover_change_percent: PercentChange = Field(description="Relative change in forest cover, in percent.")


class BaselineOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    period: str | None = Field(default=None, pattern=r"^[1-9][0-9]{3}(?:[-/][1-9][0-9]{3})?$")
    substitute: str | None = Field(default=None, pattern=r"^[a-z0-9-]+:[a-z0-9-]+$", max_length=181)
    acknowledge_substitute: bool = False


class SimulationRequest(Assumptions):
    region: RegionId
    baseline_options: BaselineOptions | None = None
    scenario_name: ScenarioName
    target_year: Annotated[int, Field(strict=True, ge=1000, le=9999, description="Four-digit scenario label.")]


class BaselineRecord(Record):
    model_config = ConfigDict(frozen=True)

    value: Decimal = Field(allow_inf_nan=False)


class BaselineGeography(BaseModel):
    location_id: str
    kind: str
    catalog_version: str


class ObservationProvenance(BaseModel):
    location_id: str
    quality: str
    resolution: str
    publication_date: str | None = None
    retrieval_date: str | None = None
    series: str
    components: list[dict[str, str]] | None = None


class BaselineSnapshot(BaseModel):
    region: Region
    indicators: dict[Indicator, BaselineRecord]
    geography: BaselineGeography | None = None
    provenance: dict[Indicator, ObservationProvenance] | None = None
    selection: BaselineOptions | None = None
    missing_indicators: list[Indicator] | None = None


class Difference(BaseModel):
    absolute_change: Decimal
    absolute_unit: str
    relative_change_percent: Decimal | None


class Outcome(Difference):
    projected_value: Decimal
    unit: str


class ModelMetadata(BaseModel):
    version: str
    interpretation: str
    target_year_role: str
    formulas: dict[Indicator, str]
    difference_definition: str
    limitations: tuple[str, ...]


class SimulationResponse(BaseModel):
    scenario_name: str
    target_year: int
    assumptions: Assumptions
    baseline_snapshot: BaselineSnapshot
    results: dict[Indicator, Outcome]
    model: ModelMetadata
    insights: EnvironmentalInsights


class ScenarioPreset(BaseModel):
    id: str
    name: str
    interpretation: Literal["Illustrative assumptions only. These are not scientific predictions."]
    assumptions: Assumptions


class ErrorIssue(BaseModel):
    field: str
    code: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    issues: list[ErrorIssue] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: ErrorDetail


ComparisonId = Literal["baseline", "best", "moderate", "worst", "custom"]


class ComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: RegionId
    baseline_options: BaselineOptions | None = None
    scenarios: Annotated[list[ComparisonId], Field(max_length=5)]
    saved_ids: Annotated[list[UUID], Field(max_length=5)] = Field(default_factory=list)
    custom: SimulationRequest | None = None


class ComparisonColumn(BaseModel):
    id: str
    kind: Literal["baseline", "preset", "custom", "saved"]
    name: str
    target_year: int | None = None
    assumptions: Assumptions | None = None
    results: dict[Indicator, Outcome]
    insights: EnvironmentalInsights


class ComparisonIssue(BaseModel):
    scenario: ComparisonId
    message: str


class ComparisonResponse(BaseModel):
    baseline_snapshot: BaselineSnapshot
    columns: list[ComparisonColumn]
    issues: list[ComparisonIssue]
    model: ModelMetadata
