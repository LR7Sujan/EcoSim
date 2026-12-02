"""Render the verified comparison result without recomputing values in exports."""
import csv
import io

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate

from .exports import INDICATORS, csv_text, decimal_text
from .pdf import MARGIN, SECTION, TITLE, decorate_page, p, table


def report_rows(result):
    if hasattr(result, "columns"):
        snapshot = result.baseline_snapshot
        context = f"Scenario comparison · {snapshot.region.name} · {result.model.version}"
        notes = ["Hypothetical scenarios use the same baseline snapshot."]
        notes.extend(f"{issue.scenario}: {issue.message}" for issue in result.issues)
        rows = []
        for column in result.columns:
            for key, record in snapshot.indicators.items():
                outcome = column.results.get(key)
                if outcome is not None:
                    rows.append((column.name, key, outcome.projected_value, outcome.unit,
                                 record.observation_period, record.value, outcome, record.source, record.source_url, record.scope,
                                 "hypothetical" if column.kind != "baseline" else "shared baseline"))
        return context, notes, rows

    names = {region["id"]: region["name"] for region in result.regions}
    notes = [f"Differences use {result.regions[0]['name']} as the reference. Geography catalog: {result.catalog_version}."]
    rows = []
    for section in result.indicators:
        if section.warning:
            notes.append(f"{INDICATORS[section.indicator][0]}: {section.warning}")
        for value in section.values:
            reference = section.values[0].value if section.comparable else None
            rows.append((names[value.region_id], section.indicator, value.value, value.unit, value.period,
                         reference, value.difference, value.source, value.source_url, " · ".join(filter(None, (value.coverage, value.methodology))),
                         "comparable" if section.comparable else "context only" if value.value is not None else "unavailable"))
        for point in section.trend:
            for identifier, amount in point["values"].items():
                rows.append((names[identifier], section.indicator, amount, point["unit"], point["period"],
                             None, None, point["source"], None, None, "shared history"))
    return f"{result.mode.title()} comparison", notes, rows


def display(value, fallback=""):
    if value is None:
        return fallback
    return decimal_text(value) if hasattr(value, "adjusted") else str(value)


def build_comparison_csv(result):
    if hasattr(result, "columns"):
        return build_scenario_csv(result)
    _, _, rows = report_rows(result)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["name", "indicator", "value", "unit", "period", "reference_value", "absolute_change",
                     "absolute_unit", "relative_change_percent", "source", "source_url", "coverage", "status", "warning"])
    warnings = {section.indicator: section.warning for section in result.indicators}
    for name, key, value, unit, period, reference, difference, source, url, coverage, status in rows:
        writer.writerow([csv_text(name), key, display(value), csv_text(unit or ""), period, display(reference),
                         display(difference.absolute_change if difference else None),
                         difference.absolute_unit if difference else "",
                         display(difference.relative_change_percent if difference else None),
                         csv_text(source or ""), csv_text(url or ""), csv_text(coverage or ""), status,
                         csv_text(warnings.get(key) or "") if status != "shared history" else ""])
    return output.getvalue().encode("utf-8-sig")


def build_scenario_csv(result):
    snapshot = result.baseline_snapshot
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["region", "scenario_id", "scenario_name", "scenario_kind", "target_year", "indicator", "unit",
                     "baseline_value", "scenario_value", "absolute_change", "absolute_unit", "relative_change_percent",
                     "baseline_period", "baseline_coverage", "baseline_quality", "baseline_source",
                     "temperature_change_c", "rainfall_change_percent", "forest_cover_change_percent", "model_version"])
    for column in result.columns:
        assumptions = column.assumptions
        for indicator, record in snapshot.indicators.items():
            outcome = column.results.get(indicator)
            if outcome is None:
                continue
            writer.writerow([csv_text(snapshot.region.name), csv_text(column.id), csv_text(column.name), column.kind,
                             column.target_year, indicator, outcome.unit, record.value, outcome.projected_value,
                             outcome.absolute_change, outcome.absolute_unit, outcome.relative_change_percent,
                             csv_text(record.observation_period), csv_text(record.scope), record.data_quality, csv_text(record.source),
                             assumptions.temperature_change_c if assumptions else None,
                             assumptions.rainfall_change_percent if assumptions else None,
                             assumptions.forest_cover_change_percent if assumptions else None,
                             result.model.version])
    return output.getvalue().encode("utf-8-sig")


def build_comparison_pdf(result):
    title, notes, entries = report_rows(result)
    rows = []
    for name, key, value, unit, period, reference, difference, source, url, coverage, status in entries:
        absolute = f"{display(difference.absolute_change)} {difference.absolute_unit}" if difference else "—"
        relative = display(difference.relative_change_percent if difference else None)
        rows.append([name, INDICATORS[key][0], f"{display(value, 'Unavailable')} {unit or ''}\n{period or ''}\n{status}",
                     f"{display(reference, '—')}\n{absolute}\n{relative + '%' if relative else '—'}",
                     "\n".join(filter(None, (source, coverage, url)))])
    content = [p("Environmental comparison", TITLE), p(title, SECTION), *[p(note) for note in notes]]
    if rows:
        content.append(table(["Location or scenario", "Indicator", "Value and period",
                              "Reference and changes", "Source and coverage"], rows, [94, 78, 90, 107, 126]))
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=64, bottomMargin=54)
    doc.build(content, onFirstPage=decorate_page, onLaterPages=decorate_page)
    return buffer.getvalue()
