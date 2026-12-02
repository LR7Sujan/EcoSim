"""Analytics for indexed locations and provenance-preserving observation series."""
from collections import Counter, defaultdict
from contextlib import closing
from itertools import groupby
import json

from ..regional_baselines import LEGACY, preferred
from .models import MEASURES

KINDS = {
    "national": {"country"},
    "states": {"state", "union_territory"},
    "districts": {"district", "historic_district"},
    "cities": {"town", "urban_body"},
}
CORE = ("temperature", "annual_rainfall", "forest_cover")
POWER_TERMS = "https://power.larc.nasa.gov/docs/referencing/"
POWER_SOURCE = (
    "https://power.larc.nasa.gov/api/temporal/monthly/point?parameters=T2M,T2M_MIN,T2M_MAX,"
    "PRECTOTCORR,RH2M&community=AG&latitude=12.97&longitude=77.59&start=1991&end=2020&format=JSON"
)


class Analytics:
    def __init__(self, environment, resolver):
        self.environment = environment
        self.resolver = resolver
        self.geography = resolver.geography
        self._catalog_cache = None

    def catalog(self):
        self.geography.initialize()
        with closing(self.geography.connect()) as db, db:
            db.execute("BEGIN")
            version = self.geography.snapshot(db)["id"]
            cached = self._catalog_cache
            if cached is not None and cached[0] == version:
                return cached
            locations = tuple(dict(row) for row in db.execute(
                "SELECT id, name, kind, official_code FROM locations WHERE version=? ORDER BY name COLLATE NOCASE, id",
                (version,),
            ))
            catalog = (version, locations)
            self._catalog_cache = catalog
            return catalog

    def overview(self):
        version, locations = self.catalog()
        indexed = {row["id"]: row["kind"] for row in locations}
        self.environment.initialize()
        with closing(self.environment.connect()) as db, db:
            db.execute("BEGIN")
            coverage = Counter()
            count = assumed = unavailable = 0
            latest_retrieval = latest_publication = ""
            for row in db.execute("""
                SELECT location_id, quality, COUNT(*) AS n,
                       MAX(json_extract(payload,'$.retrieval_date')) AS retrieved,
                       MAX(json_extract(payload,'$.publication_date')) AS published
                FROM environmental_observations GROUP BY location_id, quality
            """):
                kind = indexed.get(row["location_id"])
                if kind is None:
                    continue
                if row["quality"] == "unavailable":
                    unavailable += row["n"]
                elif row["quality"] == "user_provided_assumption":
                    assumed += row["n"]
                else:
                    count += row["n"]
                    latest_retrieval = max(latest_retrieval, row["retrieved"] or "")
                    latest_publication = max(latest_publication, row["published"] or "")
                    coverage[row["location_id"]] += row["n"]
            latest = db.execute("SELECT * FROM environmental_imports ORDER BY id DESC LIMIT 1").fetchone()
            versions = db.execute(
                "SELECT * FROM environmental_imports WHERE changed>0 ORDER BY id DESC LIMIT 20"
            ).fetchall()
        return {"geography_version": version, "indexed": dict(Counter(indexed.values())),
                "covered": dict(Counter(indexed[key] for key in coverage)), "observations": count,
                "assumptions": assumed, "unavailable": unavailable, "latest_retrieval": latest_retrieval or None,
                "latest_publication": latest_publication or None, "last_import": dict(latest) if latest else None,
                "versions": [dict(row) for row in versions]}

    def coverage(self, level, query, limit, offset):
        _, locations = self.catalog()
        key = query.casefold().strip()
        matches = [row for row in locations if row["kind"] in KINDS[level] and (
            key in row["name"].casefold() or key == row["id"] or key == row["official_code"]
        )]
        page = [dict(row) for row in matches[offset:offset + limit]]
        aggregates = defaultdict(list)
        if page:
            self.environment.initialize()
            placeholders = ",".join("?" for _ in page)
            with closing(self.environment.connect()) as db:
                for row in db.execute(f"""
                    SELECT location_id, indicator, COUNT(*) AS observations
                    FROM environmental_observations WHERE location_id IN ({placeholders})
                    AND quality NOT IN ('unavailable','user_provided_assumption')
                    GROUP BY location_id, indicator ORDER BY indicator
                """, [row["id"] for row in page]):
                    aggregates[row["location_id"]].append(dict(row))
        for row in page:
            grouped = aggregates[row["id"]]
            available = {item["indicator"] for item in grouped}
            row.update(available=sorted(available), missing=[item for item in MEASURES if item not in available],
                       observations=sum(item["observations"] for item in grouped))
        return {"items": page, "total": len(matches)}

    def rows(self, location_id):
        self.environment.initialize()
        with closing(self.environment.connect()) as db:
            return [json.loads(row[0]) for row in db.execute("""
                SELECT payload FROM environmental_observations WHERE location_id=?
                AND quality NOT IN ('unavailable','user_provided_assumption')
                ORDER BY indicator, period, series, statistic
            """, (location_id,))]

    def region(self, location_id):
        location, _, _, _ = self.resolver.geography_for(location_id)
        direct, _ = self.resolver.collect(location_id, location["kind"])
        metrics = {}
        for indicator in CORE:
            match = preferred(direct.get("rainfall" if indicator == "annual_rainfall" else indicator, []), None, indicator)
            if match:
                record, origin = match
                metrics[indicator] = {**record.model_dump(mode="json"), "value": float(record.value),
                                      "provenance": origin.model_dump(mode="json")}
        rows = self.rows(location_id)
        groups = defaultdict(list)
        for row in rows:
            groups[tuple(row[key] for key in (
                "indicator", "statistic", "series", "source_url", "unit", "spatial_resolution", "quality",
            ))].append(row)
        historical, seasonal = [], []
        for (indicator, statistic, series, source, unit, resolution, quality), values in sorted(groups.items()):
            metadata = dict(indicator=indicator, statistic=statistic, series=series, source_url=source, unit=unit,
                            spatial_resolution=resolution, quality=quality)
            if indicator in CORE and statistic in {"annual", "assessment"} and len(values) > 1:
                historical.append({**metadata, "points": points(values)})
            if indicator == "monthly_rainfall" and statistic in {"monthly", "normal_monthly"}:
                for period, months in groupby(values, key=lambda row: row["period"][:-3]):
                    months = list(months)
                    if len(months) == 12:
                        seasonal.append({**metadata, "period": period, "points": points(months)})
        context = {}
        for row in rows:
            if row["indicator"] not in {*CORE, "monthly_rainfall"}:
                latest = context.get(row["indicator"])
                if latest is None or period_end(row) >= period_end(latest):
                    context[row["indicator"]] = row
        return {"location": location, "history_region_ids": [location_id, LEGACY[location_id]]
                if location_id in LEGACY else [location_id], "metrics": metrics, "context": list(context.values()),
                "historical": historical, "seasonal": sorted(
                    seasonal, key=lambda item: (item["statistic"] == "normal_monthly", item["period"]), reverse=True
                )}

    def sources(self, location_id):
        self.resolver.geography_for(location_id)
        grouped = defaultdict(set)
        for row in self.rows(location_id):
            grouped[(row["indicator"], row["statistic"], row["series"], row["source_url"],
                     row["spatial_resolution"], row["quality"])].add(row["period"])
        return [dict(zip(("indicator", "statistic", "series", "source_url", "spatial_resolution", "quality"), key),
                     periods=sorted(periods)) for key, periods in sorted(grouped.items())]

    def export(self, location_id):
        if location_id:
            self.resolver.geography_for(location_id)
        self.environment.initialize()
        with closing(self.environment.connect()) as db:
            return [{**json.loads(row[0]), "attribution": "NASA Langley Research Center POWER Project",
                     "redistribution_guidance": POWER_TERMS} for row in db.execute("""
                SELECT payload FROM environmental_observations WHERE series='nasa-power-bengaluru'
                AND location_id='lgd-district-525' AND quality='gridded_climate_estimate'
                AND json_extract(payload,'$.source_url')=? AND (? IS NULL OR location_id=?)
                ORDER BY indicator, period, statistic
            """, (POWER_SOURCE, location_id, location_id))]


def points(rows):
    return [{"period": row["period"], "value": row["value"]} for row in rows]


def period_end(row):
    return row["period"].split("/")[-1]
