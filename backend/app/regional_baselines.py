"""Resolve exact-footprint observations and explicitly selected substitutes."""
from collections import defaultdict
from contextlib import closing
from decimal import Decimal, localcontext
from pathlib import Path

from pydantic import BaseModel, Field, HttpUrl, TypeAdapter

from .datasets import Indicator, Region, RULES
from .environment.models import Observation
from .simulation import CALCULATION_PRECISION, SimulationError
from .simulation_schemas import BaselineOptions, BaselineRecord, BaselineSnapshot, ObservationProvenance

LEGACY = {"lgd-district-545": "mysuru"}
METRICS = {"temperature": "temperature", "annual_rainfall": "rainfall", "forest_cover": "forest_cover"}
PREFERRED_PERIOD = "1991/2020"


class ComparableProvenance(ObservationProvenance):
    statistic: str


class AreaPartition(BaseModel):
    location_id: str
    catalog_version: str
    source_url: HttpUrl
    membership: dict[str, Decimal]
    reviewed_complete_nonoverlapping: bool = Field(strict=True)


def weighted_mean(values: dict[str, Decimal], areas: dict[str, Decimal]) -> Decimal:
    if not values or values.keys() != areas.keys() or any(not area.is_finite() or area <= 0 for area in areas.values()):
        raise ValueError("A complete, positive area partition is required.")
    if any(not value.is_finite() for value in values.values()):
        raise ValueError("Area aggregation requires finite values.")
    with localcontext() as context:
        context.prec = CALCULATION_PRECISION
        return sum(values[key] * areas[key] for key in values) / sum(areas.values())


def canonical_period(value: str):
    return value.replace("-", "/")


def preferred(rows, period, indicator):
    candidates = [pair for pair in rows if period is None or canonical_period(pair[0].observation_period) == period]
    if not candidates:
        return None
    return max(candidates, key=lambda pair: (
        {"verified": 2, "derived": 1}.get(pair[0].data_quality, 0),
        indicator != "forest_cover" and canonical_period(pair[0].observation_period) == PREFERRED_PERIOD,
        canonical_period(pair[0].observation_period)[-4:], pair[1].series, pair[0].source_url,
    ))


class RegionalBaselines:
    def __init__(self, geography, environment, curated, partitions: Path | None = None):
        self.geography = geography
        self.environment = environment
        self.curated = curated
        self.partitions = partitions

    def geography_for(self, identifier):
        self.geography.initialize()
        with closing(self.geography.connect()) as db:
            snapshot = self.geography.snapshot(db)
            version = snapshot["id"]
            row = db.execute("SELECT id,name,kind FROM locations WHERE version=? AND id=?", (version, identifier)).fetchone()
            if row is None:
                raise SimulationError("region_not_found", "Location was not found in the geography catalog.", "region")
            districts = db.execute("""
                WITH RECURSIVE ancestors(id) AS (
                    SELECT parent FROM administrative_relationships WHERE version=? AND child=?
                    UNION
                    SELECT r.parent FROM administrative_relationships r JOIN ancestors a ON a.id=r.child WHERE r.version=?
                ) SELECT l.id,l.name,l.kind FROM locations l JOIN ancestors a ON l.id=a.id WHERE l.version=?
            """, (version, identifier, version, version)).fetchall()
            children = db.execute("""
                SELECT l.id FROM administrative_relationships r JOIN locations l ON l.version=r.version AND l.id=r.child
                WHERE r.version=? AND r.parent=? AND r.relation='administrative' AND l.kind IN ('state','union_territory','district')
            """, (version, identifier)).fetchall()
        return dict(row), version, [dict(item) for item in districts], {item["id"] for item in children}

    def observations(self, location, kind, *, include_statistic=False):
        self.environment.initialize()
        with closing(self.environment.connect()) as conn:
            rows = conn.execute("""
                SELECT payload FROM environmental_observations WHERE location_id=?
                AND indicator IN ('temperature','annual_rainfall','forest_cover')
                AND statistic IN ('annual','normal_annual','assessment')
                AND quality NOT IN ('unavailable','user_provided_assumption')
            """, (location,)).fetchall()
        for raw in rows:
            obs = Observation.model_validate_json(raw["payload"])
            indicator = METRICS[obs.indicator]
            cover = obs.spatial_resolution.casefold()
            area = (
                (kind in {"state", "union_territory"} and obs.quality == "state_level_observation")
                or (kind == "district" and obs.quality == "district_level_observation")
                or (kind == "country" and obs.quality == "direct_observation" and cover == "national footprint")
                or (kind in {"town", "urban_body"} and obs.quality == "direct_observation" and cover == "city footprint")
                or (
                    obs.quality == "derived_regional_estimate"
                    and (
                        (kind == "country" and "national" in cover)
                        or (kind in {"state", "union_territory"} and "state" in cover)
                        or (kind == "district" and "district" in cover)
                    )
                )
            )
            if not area and obs.quality not in {"direct_observation", "gridded_climate_estimate", "derived_regional_estimate"}:
                continue
            record = BaselineRecord(region=location, indicator=indicator, value=Decimal(str(obs.value)), unit=obs.unit,
                observation_period=obs.period, source=obs.series, source_url=str(obs.source_url),
                scope=obs.spatial_resolution, notes=obs.methodology,
                data_quality="derived" if obs.quality in {"gridded_climate_estimate", "derived_regional_estimate"} else "verified")
            if not valid(record):
                continue
            provenance_class = ComparableProvenance if include_statistic else ObservationProvenance
            metadata = {"statistic": obs.statistic} if include_statistic else {}
            yield area, record, provenance_class(location_id=location, quality=obs.quality,
                resolution=obs.spatial_resolution, series=obs.series, **metadata,
                publication_date=obs.publication_date.isoformat() if obs.publication_date else None,
                retrieval_date=obs.retrieval_date.isoformat())

    def collect(self, location, kind, *, include_statistic=False):
        direct, substitutes = defaultdict(list), defaultdict(list)
        rows = (self.observations(location, kind, include_statistic=True) if include_statistic
                else self.observations(location, kind))
        for area, row, origin in rows:
            (direct if area else substitutes)[row.indicator].append((row, origin))
        key = LEGACY.get(location, location)
        if key in self.curated.regions():
            for row in self.curated.baseline(key).records:
                if row.data_quality not in {"verified", "derived"}:
                    continue
                point = "station" in row.scope.casefold()
                # The existing mixed-scope Mysuru study remains available under its original legacy key.
                target = substitutes if point else direct
                record = BaselineRecord(**row.model_dump())
                if valid(record):
                    target[row.indicator].append((record, ObservationProvenance(location_id=location,
                        quality=row.data_quality, resolution=row.scope or "Curated study footprint", series="curated")))
        return direct, substitutes

    def aggregate(self, location, version, children, direct):
        if not self.partitions or not children:
            return
        entries = TypeAdapter(list[AreaPartition]).validate_json(self.partitions.read_bytes())
        matches = [entry for entry in entries if entry.location_id == location and entry.catalog_version == version]
        if not matches:
            return
        if len(matches) != 1:
            raise ValueError("Duplicate reviewed area partition.")
        partition = matches[0]
        if not partition.reviewed_complete_nonoverlapping or partition.membership.keys() != children:
            raise ValueError("Area weights must match the complete catalog partition.")
        groups = defaultdict(dict)
        for child in children:
            child_kind = "state" if location == "india" else "district"
            if child_kind == "state" and self.geography_for(child)[0]["kind"] == "union_territory":
                child_kind = "union_territory"
            for area, record, origin in self.observations(child, child_kind, include_statistic=True):
                if area:
                    groups[(record.indicator, record.observation_period, origin.series, origin.statistic)][child] = (record, origin)
        for (indicator, period, series, statistic), members in groups.items():
            if members.keys() != children:
                continue
            value = weighted_mean({child: item[0].value for child, item in members.items()}, partition.membership)
            resolution = "Area-weighted complete administrative footprint"
            record = BaselineRecord(region=location, indicator=indicator, value=value, unit=RULES[indicator][0],
                observation_period=period, source=series, source_url=str(partition.source_url), scope=resolution,
                notes=f"Complete, non-overlapping partition with matched period, source series and {statistic} statistic.",
                data_quality="derived")
            direct[indicator].append((record, ObservationProvenance(location_id=location,
                quality="derived_regional_estimate", resolution=resolution, series=series,
                components=[{"location_id": child, "area_km2": str(partition.membership[child]),
                             "value": str(members[child][0].value), "source_url": members[child][0].source_url}
                            for child in sorted(children)])))

    def candidates(self, region):
        identifier = next((key for key, value in LEGACY.items() if value == region), region)
        geo, version, ancestors, children = self.geography_for(identifier)
        direct, points = self.collect(identifier, geo["kind"])
        self.aggregate(identifier, version, children, direct)
        alternatives = defaultdict(lambda: defaultdict(list))
        for rows in points.values():
            for record, origin in rows:
                alternatives[f"{identifier}:{origin.series}"][record.indicator].append((record, origin))
        if geo["kind"] in {"town", "urban_body"}:
            for ancestor in ancestors:
                if ancestor["kind"] != "district":
                    continue
                district, grid = self.collect(ancestor["id"], ancestor["kind"])
                for pool in (district, grid):
                    for rows in pool.values():
                        for record, origin in rows:
                            alternatives[f"{ancestor['id']}:{origin.series}"][record.indicator].append((record, origin))
        return geo, version, ancestors, direct, alternatives

    def describe(self, region, period=None):
        _, _, _, direct, alternatives = self.candidates(region)
        pools = [direct, *alternatives.values()]
        periods = sorted({canonical_period(row.observation_period) for pool in pools for rows in pool.values()
                          for row, _ in rows}, reverse=True)
        selected = {indicator: pair[0] for indicator in RULES
                    if (pair := preferred(direct[indicator], period, indicator))}
        return {"periods": periods, "available": list(selected), "baseline": selected,
                "missing": [key for key in RULES if key not in selected],
            "alternatives": [{"id": key, "indicators": {indicator: {"period": pair[0].observation_period,
                    "resolution": pair[1].resolution, "source_url": pair[0].source_url,
                    "value": str(pair[0].value), "unit": pair[0].unit}
                    for indicator in RULES if indicator not in selected and (pair := preferred(pool[indicator], period, indicator))}}
                for key, pool in sorted(alternatives.items())]}

    def resolve(self, region, options: BaselineOptions):
        geo, version, ancestors, direct, alternatives = self.candidates(region)
        period = canonical_period(options.period) if options.period else None
        if options.substitute and not options.acknowledge_substitute:
            raise SimulationError("substitute_acknowledgment_required", "Acknowledge the substitute footprint before running.", "baseline_options")
        if options.substitute and options.substitute not in alternatives:
            raise SimulationError("invalid_substitute", "This substitute is not available for the selected location.", "baseline_options")
        alternate = alternatives.get(options.substitute, {})
        indicators, provenance = {}, {}
        used_substitute = False
        for indicator in RULES:
            pair = preferred(direct[indicator], period, indicator)
            if not pair:
                pair = preferred(alternate.get(indicator, []), period, indicator)
                used_substitute |= pair is not None
            if pair:
                indicators[indicator], provenance[indicator] = pair
        if options.substitute and not used_substitute:
            raise SimulationError("invalid_substitute", "The substitute has no missing indicator for this period.", "baseline_options")
        if not indicators:
            raise SimulationError("baseline_incomplete", "No simulation indicators are available for this location and period.", "baseline_options")
        state = next((row["name"] for row in ancestors if row["kind"] in {"state", "union_territory"}), "")
        return BaselineSnapshot(region=Region(id=region, name=geo["name"], state=state, country="India"),
            indicators=indicators, provenance=provenance, selection=options,
            geography={"location_id": geo["id"], "kind": geo["kind"], "catalog_version": version},
            missing_indicators=[key for key in RULES if key not in indicators])


def valid(row):
    unit, low, high = RULES[row.indicator]
    return row.unit == unit and row.value.is_finite() and low <= row.value <= high
