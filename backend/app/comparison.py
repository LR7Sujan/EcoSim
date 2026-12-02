
from .datasets import Baseline
from .scenario_schemas import SavedScenario
from .interpretation import interpret
from .simulation import MODEL, REGIONAL_MODEL, SimulationError, calculate_difference, project, scenario_presets, snapshot_baseline
from .simulation_schemas import (
    Assumptions, BaselineSnapshot, ComparisonColumn, ComparisonIssue, ComparisonRequest, ComparisonResponse, Outcome,
)


def compare_selection(request: ComparisonRequest, data: Baseline | BaselineSnapshot | None,
                      saved: list[SavedScenario]) -> ComparisonResponse:
    """Calculate every selected projection from one shared baseline snapshot."""
    if len(request.scenarios) + len(request.saved_ids) > 4:
        raise SimulationError("comparison_limit", "Select up to four scenarios including the baseline.", "scenarios")
    if len(set(request.scenarios)) != len(request.scenarios) or len(set(request.saved_ids)) != len(request.saved_ids):
        raise SimulationError("duplicate_scenarios", "Select each scenario only once.", "scenarios")
    custom = request.custom
    if ("custom" in request.scenarios) != (custom is not None):
        raise SimulationError("custom_selection_mismatch", "Select the current custom scenario and supply its settings together.", "custom")
    if custom is not None and custom.region != request.region:
        raise SimulationError("region_mismatch", "All scenarios must belong to the comparison region.", "region")

    if saved:
        snapshot = saved[0].simulation.baseline_snapshot
        if any(item.simulation.baseline_snapshot.region.id != request.region for item in saved):
            raise SimulationError("region_mismatch", "All scenarios must belong to the comparison region.", "saved_ids")
        if any(item.simulation.baseline_snapshot != snapshot for item in saved):
            raise SimulationError("baseline_mismatch", "These saved scenarios use different baseline snapshots. Select runs that share the same baseline.", "saved_ids")
        if any(item.simulation.model.version != saved[0].simulation.model.version for item in saved):
            raise SimulationError("baseline_mismatch", "These saved scenarios use different model versions.", "saved_ids")
        if any(key != "baseline" for key in request.scenarios) and saved[0].simulation.model.version not in {MODEL.version, REGIONAL_MODEL.version}:
            raise SimulationError("baseline_mismatch", "Compare these saved scenarios separately from current presets.", "saved_ids")
    else:
        if data is None or request.region != data.region.id:
            raise SimulationError("region_mismatch", "All scenarios must belong to the comparison region.", "region")
        snapshot = data if isinstance(data, BaselineSnapshot) else snapshot_baseline(data)
    if custom and (custom.baseline_options or (snapshot.selection and snapshot.selection.substitute)) and custom.baseline_options != snapshot.selection:
        raise SimulationError("baseline_mismatch", "The custom scenario uses a different period or substitute.", "custom")
    if request.baseline_options and request.baseline_options != snapshot.selection:
        raise SimulationError("baseline_mismatch", "The selected baseline differs from the saved baseline.", "baseline_options")
    presets = {preset.id: preset for preset in scenario_presets()}
    columns = []
    issues = []
    for key in request.scenarios:
        if key == "baseline":
            results = {
                indicator: Outcome(projected_value=record.value, unit=record.unit,
                                   **calculate_difference(record.value, record.value, record.unit).model_dump())
                for indicator, record in snapshot.indicators.items()
            }
            columns.append(ComparisonColumn(id=key, kind="baseline", name="Baseline", results=results,
                                            insights=interpret(results)))
            continue

        if key == "custom" and custom is not None:
            kind, name, year = "custom", custom.scenario_name, custom.target_year
            assumptions = Assumptions.model_validate(custom.model_dump(include=set(Assumptions.model_fields)))
        else:
            preset = presets[key]
            kind, name, year, assumptions = "preset", preset.name, None, preset.assumptions
        try:
            results = project(snapshot, assumptions)
        except SimulationError as exc:
            issues.append(ComparisonIssue(scenario=key, message=str(exc)))
            continue
        columns.append(ComparisonColumn(id=key, kind=kind, name=name, target_year=year,
                                        assumptions=assumptions, results=results, insights=interpret(results)))
    for item in saved:
        simulation = item.simulation
        columns.append(ComparisonColumn(
            id=str(item.id), kind="saved", name=simulation.scenario_name, target_year=simulation.target_year,
            assumptions=simulation.assumptions, results=simulation.results, insights=simulation.insights,
        ))
    model = saved[0].simulation.model if saved else REGIONAL_MODEL if snapshot.geography else MODEL
    return ComparisonResponse(baseline_snapshot=snapshot, columns=columns, issues=issues, model=model.model_copy(deep=True))
