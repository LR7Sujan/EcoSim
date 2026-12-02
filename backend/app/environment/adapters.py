import calendar
import csv
import json
import re
from collections import defaultdict
from datetime import date
from io import StringIO
from urllib.parse import urlencode

from .models import MEASURES, Observation, convert

FOREST_URL = "https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2038299&lang=2&reg=3"
POWER_URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"
IMD_URL = "https://mausam.imd.gov.in/bengaluru/mcdata/Extremes.pdf"
POWER_FIELDS = {
    "T2M": "temperature", "T2M_MIN": "minimum_temperature", "T2M_MAX": "maximum_temperature",
    "PRECTOTCORR": "monthly_rainfall", "RH2M": "relative_humidity",
}


def make(indicator, value, unit, *, days=None, **fields):
    measured = convert(indicator, value, unit, days)
    if measured is None:
        fields["quality"] = "unavailable"
    return Observation(indicator=indicator, value=measured, unit=MEASURES[indicator][0], **fields)


def name_key(name):
    return " ".join(re.sub(r"[^a-z0-9 ]", "", name.lower().replace("&", " and ")).split())


def forest_2021(payload, retrieved, locations):
    from lxml import html

    expected = ["States/UTs", "Geographical area", "Forest Cover", "Percentage of Geographical Area"]
    cells = []
    for table in html.fromstring(payload).xpath("//table"):
        rows = [[" ".join(cell.text_content().split()) for cell in row.xpath("./td|./th")]
                for row in table.xpath("./tbody/tr|./tr")]
        if rows and rows[0] == expected and rows[-1][0] == "Grand Total":
            cells = rows[1:]
            break
    if len(cells) != 37:
        raise ValueError("Expected 36 jurisdictions and the national total in PIB Annexure I")
    lookup = {name_key(name): identifier for identifier, (name, kind) in locations.items()
              if kind in {"state", "union_territory"}}
    lookup.update({"an islands": "lgd-state-35", "a and n islands": "lgd-state-35",
                   "dadra and nagar haveli and daman and diu": "lgd-state-38", "grand total": "india"})
    seen = set()
    for name, *_, area, cover in cells:
        location = lookup[name_key(name.split("*")[0].split(" Shapefile")[0])]
        if location in seen:
            raise ValueError(f"Duplicate FSI location: {location}")
        seen.add(location)
        shared = dict(location_id=location, period="2021", statistic="assessment",
                      source_url=FOREST_URL, publication_date=date(2024, 7, 29), retrieval_date=retrieved,
                      series="fsi-isfr-2021-pib", quality="state_level_observation" if location != "india" else "direct_observation",
                      spatial_resolution="State/UT footprint" if location != "india" else "National footprint")
        note = "Published ISFR 2021 total from PIB Annexure I."
        if location in {"lgd-state-1", "lgd-state-37"}:
            note += " Published percentage uses the Survey of India shapefile area."
        yield make("forest_area", area.replace(",", ""), "ha", methodology=note + " Hectares divided by 100.", **shared)
        yield make("forest_cover", cover, "%", methodology=note + " Percentage as published.", **shared)


def power_point(cache, location_id, latitude, longitude, start, end, series):
    if not (6 <= latitude <= 38 and 67 <= longitude <= 98 and 1981 <= start <= end <= date.today().year):
        raise ValueError("Use a reviewed India point and a valid POWER year range")
    query = urlencode(dict(parameters=",".join(POWER_FIELDS), community="AG", latitude=latitude, longitude=longitude,
                           start=start, end=end, format="JSON"), safe=",")
    url = f"{POWER_URL}?{query}"
    body, retrieved = cache.fetch(url)
    return power_rows(body, url, retrieved, location_id, latitude, longitude, start, end, series)


def power_rows(body, url, retrieved, location_id, latitude, longitude, start, end, series):
    payload = json.loads(body)
    lon, lat, *_ = payload["geometry"]["coordinates"]
    if abs(lat-latitude) > 0.001 or abs(lon-longitude) > 0.001:
        raise ValueError("POWER response point differs from the requested point")
    if "MERRA2" not in payload["header"]["sources"]:
        raise ValueError("Unexpected POWER data lineage")
    parameters = payload["properties"]["parameter"]
    fill = payload["header"]["fill_value"]
    common = dict(location_id=location_id, source_url=url, publication_date=None, retrieval_date=retrieved,
                  spatial_resolution=f"MERRA-2 native 0.5° latitude × 0.625° longitude; point {latitude}, {longitude}; no area average",
                  quality="gridded_climate_estimate", series=series)
    yearly = defaultdict(dict)
    for field, indicator in POWER_FIELDS.items():
        unit = payload["parameters"][field]["units"]
        for year in range(start, end + 1):
            values = []
            weights = []
            for month in range(1, 13):
                days = calendar.monthrange(year, month)[1]
                raw = parameters[field].get(f"{year}{month:02}")
                record = make(indicator, None if raw == fill else raw, unit, days=days,
                              period=f"{year}-{month:02}", statistic="monthly",
                              methodology=("POWER monthly mean daily precipitation rate multiplied by calendar days."
                                           if field == "PRECTOTCORR" else f"Published POWER monthly {field} statistic."), **common)
                values.append(record.value)
                weights.append(days)
                yield record
            complete = all(value is not None for value in values)
            if field == "PRECTOTCORR":
                annual = sum(values) if complete else None
                annual_indicator, method = "annual_rainfall", "Sum of twelve monthly totals."
            elif field in {"T2M_MIN", "T2M_MAX"}:
                annual = (min if field == "T2M_MIN" else max)(values) if complete else None
                annual_indicator, method = indicator, "Extreme of twelve monthly POWER extrema."
            else:
                annual = sum(v * w for v, w in zip(values, weights)) / sum(weights) if complete else None
                annual_indicator, method = indicator, "Calendar-day-weighted mean of twelve monthly values."
            yearly[annual_indicator][year] = annual
            yield make(annual_indicator, annual, MEASURES[annual_indicator][0], period=str(year), statistic="annual",
                       methodology=method + " Incomplete years remain unavailable.", **common)
    if start == 1991 and end == 2020:
        for indicator in ("temperature", "annual_rainfall", "relative_humidity"):
            series_values = yearly[indicator].values()
            normal = sum(series_values) / 30 if all(v is not None for v in series_values) else None
            yield make(indicator, normal, MEASURES[indicator][0], period="1991/2020", statistic="normal_annual",
                       methodology="Arithmetic mean of 30 complete annual values; no gap filling.", **common)


def imd_bengaluru(payload, retrieved):
    from subprocess import run

    text = run(["pdftotext", "-layout", "-", "-"], input=payload, capture_output=True, check=True, timeout=30).stdout.decode()
    if "CLIMATOLOGICAL TABLE FOR BENGALURU" not in text or "PERIOD: 1991-2020" not in text:
        raise ValueError("Unexpected IMD station table")
    rows = re.findall(r"^\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Annual)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)", text, re.M)
    if [row[0] for row in rows] != [*calendar.month_abbr[1:], "Annual"]:
        raise ValueError("Incomplete IMD station table")
    for month, (_, maximum, minimum, rainfall) in enumerate(rows, 1):
        annual = month == 13
        common = dict(location_id="lgd-district-525", source_url=IMD_URL, publication_date=None, retrieval_date=retrieved,
                      spatial_resolution="Bengaluru IMD station point indexed under Bengaluru Urban district",
                      quality="direct_observation", period="1991/2020" if annual else f"1991/2020-{month:02}",
                      statistic="normal_annual" if annual else "normal_monthly", series="imd-bengaluru-station")
        yield make("maximum_temperature", maximum, "°C", methodology="Published mean daily maximum.", **common)
        yield make("minimum_temperature", minimum, "°C", methodology="Published mean daily minimum.", **common)
        yield make("annual_rainfall" if annual else "monthly_rainfall", rainfall, "mm",
                   methodology="Published mean rainfall total.", **common)


def exchange(payload, fmt):
    """Process a normalized publisher export, optionally from a GeoJSON FeatureCollection."""
    if fmt == "csv":
        rows = csv.DictReader(StringIO(payload.decode("utf-8-sig")))
    else:
        data = json.loads(payload)
        if fmt == "geojson":
            if data.get("type") != "FeatureCollection":
                raise ValueError("Expected a GeoJSON FeatureCollection")
            rows = (feature["properties"] for feature in data["features"])
        else:
            if not isinstance(data, list):
                raise ValueError("Expected a JSON array")
            rows = data
    for row in rows:
        row = dict(row)
        indicator, value, unit = (row.pop(key) for key in ("indicator", "value", "unit"))
        row["publication_date"] = row.get("publication_date") or None
        yield make(indicator, value, unit, **row)


CENSUS_URL = "https://censusindia.gov.in/nada/index.php/catalog/42526/download/46152/A-1_NO_OF_VILLAGES_TOWNS_HOUSEHOLDS_POPULATION_AND_AREA.xlsx"


def census_2011(payload, retrieved):
    from io import BytesIO
    from openpyxl import load_workbook

    workbook = load_workbook(BytesIO(payload), read_only=True, data_only=True)
    try:
        rows = workbook.active.iter_rows(min_row=2, max_col=15, values_only=True)
        header = next(rows)
        if header[1] != "District Code" or header[14] != "Population per sq. km.":
            raise ValueError("Unexpected Census A-01 headers")
        for row in rows:
            state, district, subdistrict, level, _, residence = row[:6]
            if subdistrict != "00000" or residence not in {"Total", "Urban"}:
                continue
            if state == "00" and level == "INDIA":
                location, scope, quality = "india", "2011 national footprint", "direct_observation"
            elif level == "DISTRICT" and isinstance(district, str) and re.fullmatch(r"[0-9]{3}", district):
                location = f"census-district-{district}"
                scope, quality = "Historical Census 2011 district footprint", "district_level_observation"
            else:
                continue
            density = residence == "Total"
            value = row[14] if density else row[13]
            if value in {"-", "–", "—"}:
                value = None
            yield make("population_density" if density else "urban_land_area", value,
                       "people/km²" if density else "km²", location_id=location, period="2011",
                       source_url=CENSUS_URL, publication_date=date(2022, 5, 5), retrieval_date=retrieved,
                       spatial_resolution=scope, quality=quality, series="census-a01-2011", statistic="assessment",
                       methodology=("Published total population density from Census A-01."
                                    if density else "Published area under Census urban classification; no built-up-area estimate."))
    finally:
        workbook.close()
