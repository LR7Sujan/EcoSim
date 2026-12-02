import csv
import io
import json
import re
from datetime import datetime
from decimal import Decimal

from ..scenario_schemas import SavedScenario

INDICATORS = {
    "temperature": ("Average annual temperature", "temperature_change_c", "°C"),
    "rainfall": ("Annual rainfall", "rainfall_change_percent", "% relative"),
    "forest_cover": ("Forest cover", "forest_cover_change_percent", "% relative"),
}

QUALITY_LABELS = {
    "verified": "Verified source",
    "derived": "Derived from source",
    "demonstration": "Illustrative / demonstration",
    "unverified": "Imported / unverified",
}

HYPOTHETICAL = "Hypothetical educational scenario. Results are not scientific forecasts."


def decimal_text(value: Decimal) -> str:
    """Keep the full value while removing redundant zeros for report display."""
    if not value:
        return "0"
    if value.adjusted() < -8 or value.adjusted() > 19:
        return str(value)
    formatted = format(value, "f")
    return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def csv_text(value: str) -> str:
    # Preserve literal user-supplied text when opened in a spreadsheet.
    if re.match(r"^\s*[=+@-]|^[\t\r\n]", value):
        return "'" + value
    return value


def build_csv(saved: SavedScenario, generated_at: datetime) -> bytes:
    run = saved.simulation
    snapshot = run.baseline_snapshot
    region = snapshot.region
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow([
        "simulation_id", "scenario_name", "region_id", "region", "state", "country",
        "target_year", "created_at", "generated_at", "model_version", "scenario_type",
        "indicator", "unit", "baseline_value", "projected_value",
        "absolute_change", "absolute_unit", "relative_change_percent",
        "assumption", "assumption_value", "assumption_unit",
        "observation_period", "baseline_scope", "data_quality", "dataset_source", "source_url", "baseline_notes",
        "official_location_id", "baseline_origin_id", "baseline_origin_quality", "acknowledged_substitute",
    ])
    for indicator, (_, assumption, assumption_unit) in INDICATORS.items():
        if indicator not in run.results:
            continue
        record = run.baseline_snapshot.indicators[indicator]
        result = run.results[indicator]
        provenance = (snapshot.provenance or {}).get(indicator)
        writer.writerow([
            str(saved.id), csv_text(run.scenario_name), region.id, csv_text(region.name),
            csv_text(region.state), csv_text(region.country), run.target_year, saved.created_at,
            generated_at.isoformat(), csv_text(run.model.version), "hypothetical_educational",
            indicator, result.unit, record.value, result.projected_value, result.absolute_change,
            result.absolute_unit, result.relative_change_percent, assumption,
            getattr(run.assumptions, assumption), assumption_unit, csv_text(record.observation_period),
            csv_text(record.scope), record.data_quality, csv_text(record.source),
            csv_text(record.source_url), csv_text(record.notes),
            snapshot.geography.location_id if snapshot.geography else "",
            provenance.location_id if provenance else "", provenance.quality if provenance else "",
            snapshot.selection.substitute if snapshot.selection and snapshot.selection.substitute else "",
        ])
    return buffer.getvalue().encode("utf-8-sig")


def build_json(saved: SavedScenario, generated_at: datetime) -> bytes:
    return (json.dumps({
        "report_title": "EcoSim Environmental Scenario Report",
        "generated_at": generated_at.isoformat(),
        "scenario_type": "hypothetical_educational",
        "interpretation": HYPOTHETICAL,
        "scenario": saved.model_dump(mode="json"),
    }, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
