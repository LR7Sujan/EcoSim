from decimal import Decimal, localcontext
from operator import add, mul

from .datasets import RULES, Baseline, Indicator
from .interpretation import interpret
from .simulation_schemas import (
    Assumptions, BaselineRecord, BaselineSnapshot, Difference, ModelMetadata,
    Outcome, ScenarioPreset, SimulationRequest, SimulationResponse,
)

CALCULATION_PRECISION = 64
HUNDRED = Decimal(100)
MODEL = ModelMetadata(
    version="baseline-adjustment-v1",
    interpretation="Illustrative what-if scenario; not a scientific forecast.",
    target_year_role="The target year labels the scenario and is not used in the formulas.",
    formulas={
        "temperature": "baseline_temperature + temperature_change_c",
        "rainfall": "baseline_rainfall × (1 + rainfall_change_percent / 100)",
        "forest_cover": "baseline_forest_cover × (1 + forest_cover_change_percent / 100)",
    },
    difference_definition="Absolute change is the signed difference in original units (percentage points for forest cover). Relative change divides that difference by the reference value and multiplies by 100.",
    limitations=(
        "The indicators are adjusted independently, without estimating interactions, time trends, or uncertainty.",
        "Baseline records can have different periods, geographic coverage, and data quality; see the baseline snapshot.",
        "A relative Celsius change is arithmetic only and has no physical ratio interpretation.",
        "Relative change is unavailable when the reference value is zero.",
    ),
)

REGIONAL_MODEL = MODEL.model_copy(update={
    "version": "baseline-adjustment-v2",
    "limitations": (*MODEL.limitations,
                    "Indicators without a compatible baseline are omitted. Acknowledged substitutes retain their original location and spatial resolution."),
})


PRESETS = (
    ("best", "Best case", "0.5", "5", "10"),
    ("moderate", "Moderate case", "1.5", "-10", "-5"),
    ("worst", "Worst case", "3", "-25", "-20"),
)


class SimulationError(ValueError):
    def __init__(self, code: str, message: str, field: str):
        super().__init__(message)
        self.code = code
        self.field = field


def scenario_presets() -> list[ScenarioPreset]:
    return [
        ScenarioPreset(
            id=key, name=name,
            interpretation="Illustrative assumptions only. These are not scientific predictions.",
            assumptions=Assumptions(
                temperature_change_c=Decimal(temperature),
                rainfall_change_percent=Decimal(rainfall),
                forest_cover_change_percent=Decimal(forest),
            ),
        )
        for key, name, temperature, rainfall, forest in PRESETS
    ]


def calculate_difference(reference: Decimal, value: Decimal, unit: str) -> Difference:
    with localcontext() as context:
        context.prec = CALCULATION_PRECISION
        change = value - reference
        return Difference(
            absolute_change=change,
            absolute_unit="percentage points" if unit == "%" else unit,
            relative_change_percent=change * HUNDRED / reference if reference else None,
        )


def snapshot_baseline(data: Baseline) -> BaselineSnapshot:
    indicators = {}
    for indicator, (unit, minimum, maximum) in RULES.items():
        row = data.baseline.get(indicator)
        if row is None:
            raise SimulationError("baseline_incomplete", f"Missing baseline for {indicator}.", indicator)
        value = Decimal(str(row.value))
        if (row.region != data.region.id or row.indicator != indicator or row.unit != unit
                or not value.is_finite() or not minimum <= value <= maximum):
            raise SimulationError("baseline_invalid", f"Invalid baseline for {indicator}.", indicator)
        indicators[indicator] = BaselineRecord(**row.model_dump(exclude={"value"}), value=value)
    return BaselineSnapshot(region=data.region.model_copy(deep=True), indicators=indicators)


def project(snapshot: BaselineSnapshot, assumptions: Assumptions) -> dict[Indicator, Outcome]:
    with localcontext() as context:
        context.prec = CALCULATION_PRECISION
        baseline = snapshot.indicators
        operations = {
            "temperature": (add, assumptions.temperature_change_c),
            "rainfall": (mul, 1 + assumptions.rainfall_change_percent / HUNDRED),
            "forest_cover": (mul, 1 + assumptions.forest_cover_change_percent / HUNDRED),
        }
        projections = {indicator: operations[indicator][0](record.value, operations[indicator][1])
                       for indicator, record in baseline.items()}
        if "forest_cover" in projections and not 0 <= projections["forest_cover"] <= HUNDRED:
            raise SimulationError("projection_out_of_range", "Projected forest cover must be between 0% and 100%.", "forest_cover_change_percent")
        if projections.get("rainfall", 0) < 0:
            raise SimulationError("projection_out_of_range", "Projected rainfall cannot be negative.", "rainfall_change_percent")
        return {
            indicator: Outcome(
                projected_value=value, unit=baseline[indicator].unit,
                **calculate_difference(baseline[indicator].value, value, baseline[indicator].unit).model_dump(),
            )
            for indicator, value in projections.items()
        }


def simulate(request: SimulationRequest, data: Baseline | BaselineSnapshot) -> SimulationResponse:
    snapshot = data if isinstance(data, BaselineSnapshot) else snapshot_baseline(data)
    model = REGIONAL_MODEL if snapshot.geography else MODEL
    if request.region != snapshot.region.id:
        raise SimulationError("region_mismatch", "The baseline belongs to a different region.", "region")

    assumptions = Assumptions.model_validate(request.model_dump(include=set(Assumptions.model_fields)))
    results = project(snapshot, assumptions)

    return SimulationResponse(
        scenario_name=request.scenario_name, target_year=request.target_year,
        assumptions=assumptions, baseline_snapshot=snapshot, results=results,
        model=model.model_copy(deep=True), insights=interpret(results),
    )


def compare_scenarios(reference: SimulationResponse, candidate: SimulationResponse) -> dict[Indicator, Difference]:
    """Compare two projections, using the first scenario as the reference."""
    if reference.baseline_snapshot != candidate.baseline_snapshot:
        raise SimulationError("baseline_mismatch", "Compare scenarios that share the same baseline snapshot.", "baseline_snapshot")
    return {
        indicator: calculate_difference(result.projected_value, candidate.results[indicator].projected_value, result.unit)
        for indicator, result in reference.results.items()
    }
