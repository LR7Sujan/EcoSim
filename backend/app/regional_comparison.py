"""Compare only exact-footprint observations that share a measurement definition."""
from collections import defaultdict
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .datasets import Indicator, RULES
from .regional_baselines import canonical_period, preferred
from .simulation import SimulationError, calculate_difference
from .simulation_schemas import Difference, RegionId

LEVELS = {
    "city": {"town", "urban_body"},
    "district": {"district", "historic_district"},
    "state": {"state", "union_territory"},
}


class GeographicComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["city", "district", "state"]
    regions: list[RegionId] = Field(min_length=2, max_length=4)
    period: str | None = Field(default=None, pattern=r"^[1-9][0-9]{3}(?:[-/][1-9][0-9]{3})?$")


class GeographicValue(BaseModel):
    region_id: str
    value: Decimal | None = None
    unit: str | None = None
    period: str | None = None
    source: str | None = None
    source_url: str | None = None
    coverage: str | None = None
    methodology: str | None = None
    difference: Difference | None = None


class GeographicIndicator(BaseModel):
    indicator: Indicator
    comparable: bool
    warning: str | None = None
    values: list[GeographicValue]
    trend: list[dict] = Field(default_factory=list)


class GeographicComparison(BaseModel):
    mode: Literal["city", "district", "state"]
    regions: list[dict[str, str]]
    catalog_version: str
    period: str | None
    indicators: list[GeographicIndicator]


def geography_scale(kind):
    if kind == "historic_district":
        return "historic district"
    if kind in LEVELS["state"]:
        return "state/UT"
    if kind in LEVELS["city"]:
        return kind  # Municipal bodies and Census towns are distinct footprints.
    return kind


def definition(row, origin):
    period = canonical_period(row.observation_period)
    if origin.series == "curated":
        # A curated source label is not a universal method identifier.
        return origin.series, row.source_url or row.source, row.notes, row.unit, "/" in period
    # FSI publishes a common forest-cover definition across this assessment's jurisdictions.
    method = "" if origin.series == "fsi-isfr-2021-pib" else row.notes
    return origin.series, origin.quality, origin.statistic, row.unit, method


def index_rows(rows):
    indexed = {}
    for row, origin in rows:
        period = canonical_period(row.observation_period)
        key = period, definition(row, origin)
        pair = (row, origin)
        previous = indexed.get(key)
        indexed[key] = preferred([previous, pair] if previous else [pair], period, row.indicator)
    return indexed


def geographic_comparison(request, resolver):
    if len(set(request.regions)) != len(request.regions):
        raise SimulationError("duplicate_regions", "Select each location only once.", "regions")
    period = canonical_period(request.period) if request.period else None
    if period and "/" in period and period[:4] > period[-4:]:
        raise SimulationError("invalid_period", "The observation period must be chronological.", "period")
    regions, pools = [], []
    scale = set()
    version = ""
    for identifier in request.regions:
        row, observed_version, ancestors, _ = resolver.geography_for(identifier)
        if version and version != observed_version:
            raise SimulationError("baseline_mismatch", "The geography catalog changed. Run the comparison again.", "regions")
        version = observed_version
        if row["kind"] not in LEVELS[request.mode]:
            raise SimulationError("geography_scale_mismatch", "Choose locations at the selected comparison level.", "regions")
        scale.add(geography_scale(row["kind"]))
        path = " / ".join(dict.fromkeys(parent["name"] for parent in ancestors))
        regions.append({**row, "context": path})
        direct, _ = resolver.collect(identifier, row["kind"], include_statistic=True)
        pools.append({key: [pair for pair in candidates if pair[1].series != "curated"
            or pair[1].resolution.casefold() in {
                f"{row['name'].casefold()} district", "district footprint", "city footprint", "state/ut footprint",
            }] for key, candidates in direct.items()})

    indicators = []
    for indicator in RULES:
        entries = [index_rows(pool.get(indicator, [])) for pool in pools]
        common = sorted(set.intersection(*(set(entry) for entry in entries))) if len(scale) == 1 else []
        allowed = [key for key in common if period is None or key[0] == period]
        normals = [key for key in allowed if key[0] == "1991/2020" and indicator != "forest_cover"]
        selected = (normals or allowed or [None])[-1]
        chosen = [entry[selected] if selected else preferred(list(entry.values()), period, indicator) for entry in entries]
        reference = chosen[0][0] if selected else None
        values = []
        for region, pair in zip(regions, chosen):
            if pair is None:
                values.append(GeographicValue(region_id=region["id"]))
                continue
            row, origin = pair
            values.append(GeographicValue(region_id=region["id"], value=row.value, unit=row.unit,
                period=row.observation_period, source=row.source, source_url=row.source_url, coverage=origin.resolution, methodology=row.notes,
                difference=calculate_difference(reference.value, row.value, row.unit) if reference else None))
        annual_by_definition = defaultdict(list)
        for key in common:
            if len(key[0]) == 4:
                annual_by_definition[key[1]].append(key)
        trend_keys = max(annual_by_definition.values(), key=lambda keys: (len(keys), keys[-1]), default=[])
        trends = [
            {"period": key[0], "unit": entries[0][key][0].unit, "source": entries[0][key][0].source,
             "values": {region["id"]: str(entry[key][0].value) for region, entry in zip(regions, entries)}}
            for key in trend_keys
        ] if len(trend_keys) >= 2 else []
        warning = None
        if not selected:
            if len(scale) != 1:
                warning = "These locations have different footprint types. No differences or charts are calculated."
            elif any(pair is None for pair in chosen):
                warning = "At least one location lacks an exact-footprint observation for this indicator and period."
            else:
                warning = "No shared observation period and measurement definition. Values are shown for context only."
        indicators.append(GeographicIndicator(indicator=indicator, comparable=selected is not None,
            warning=warning, values=values, trend=trends))
    return GeographicComparison(mode=request.mode, regions=regions, catalog_version=version,
                                period=period, indicators=indicators)
