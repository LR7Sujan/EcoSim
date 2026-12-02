"""Build a geography snapshot from an LGD archive and the official Census workbook."""

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from backend.app.geography.store import GeographyStore

LGD_TABLES = ("states", "districts", "urban_local_bodies", "statewise_ulbs_coverage")
LGD_URL = "https://lgdirectory.gov.in/"
CENSUS_URL = "https://censusindia.gov.in/nada/index.php/catalog/42648"


def build(directory: Path, workbook: Path):
    from openpyxl import load_workbook
    from pyarrow.parquet import read_table

    manifest = json.loads((directory / "meta").read_text(encoding="utf-8"))
    sources = [["census-2011", "Census 2011 Location Code Directory (PC11_TV_DIR)", CENSUS_URL, "2011"]]
    artifacts = {"census-2011": hashlib.sha256(workbook.read_bytes()).hexdigest()}
    data = {}
    dates = []
    for table in LGD_TABLES:
        info = manifest["datasets"][table]["daily"]
        snapshot_date = date.fromisoformat(info["observed_on"]).isoformat()
        dates.append(snapshot_date)
        path = directory / table
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != info["file"]["sha256"]:
            raise ValueError(f"Checksum mismatch: {table}")
        data[table] = read_table(path).to_pylist()
        if len(data[table]) != info["rows"]:
            raise ValueError(f"Row count mismatch: {table}")
        sources.append([f"lgd-{table}", f"Local Government Directory / {table}", LGD_URL, snapshot_date])
        artifacts[table] = {"sha256": digest, "archive_url": info["file"]["url"]}

    locations = [["india", "India", "country", "census-2011", "00"]]
    links, aliases = set(), set()
    for row in data["states"]:
        code = row["state_code"]
        identifier = f"lgd-state-{code}"
        kind = {"S": "state", "U": "union_territory"}[row["state_or_ut"]]
        locations.append([identifier, row["state_name"], kind, "lgd-states", code])
        links.add((identifier, "india", "administrative"))
        if row["state_name_local"]:
            aliases.add((identifier, row["state_name_local"]))
    counts = Counter(row[2] for row in locations)
    if (counts["state"], counts["union_territory"]) != (28, 8):
        raise ValueError("Expected 28 states and 8 union territories.")

    historic_crosswalk = []
    for row in data["districts"]:
        code = row["district_code"]
        identifier = f"lgd-district-{code}"
        locations.append([identifier, row["district_name"], "district", "lgd-districts", code])
        links.add((identifier, f"lgd-state-{row['state_code']}", "administrative"))
        code_2011 = row["district_census_2011_code"]
        if code_2011 and int(code_2011):
            historic_crosswalk.append((str(code_2011).zfill(3), identifier))
    for row in data["urban_local_bodies"]:
        code = row["local_body_code"]
        identifier = f"lgd-urban-{code}"
        locations.append([identifier, row["local_body_name"], "urban_body", "lgd-urban_local_bodies", code])
        links.add((identifier, f"lgd-state-{row['state_code']}", "administrative"))
        if row["local_body_name_local"]:
            aliases.add((identifier, row["local_body_name_local"]))

    workbook_file = load_workbook(workbook, read_only=True, data_only=True)
    districts, towns = {}, {}
    census_town_suffix = re.compile(r"\(\s*(?:C\.?\s*T\.?|Census Town)\s*\)", re.I)
    try:
        rows = iter(workbook_file.active.values)
        if next(rows) != ("State Code", "District Code", "Sub District Code", "Town-Village Code", "Town-Village Name"):
            raise ValueError("Unexpected Census 2011 workbook headers.")
        for _, district, subdistrict, code, name in rows:
            if district and district != "000" and subdistrict == "00000" and code == "000000":
                if district in districts:
                    raise ValueError(f"Duplicate Census district code: {district}")
                districts[district] = name.strip()
            if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code) or not isinstance(name, str):
                continue
            # Statutory towns have their own code range. Census towns retain village-series codes.
            statutory = "800001" <= code <= "899999"
            census_town = "000001" <= code <= "799999" and census_town_suffix.search(name)
            if statutory or census_town:
                existing_name, parents = towns.setdefault(code, (name.strip(), set()))
                if existing_name != name.strip():
                    aliases.add((f"census-town-{code}", name.strip()))
                if district and district != "000":
                    parents.add(district)
    finally:
        workbook_file.close()
    for code, name in districts.items():
        locations.append([f"census-district-{code}", name, "historic_district", "census-2011", code])
    mapping_counts = Counter(code for code, _ in historic_crosswalk)
    for code, identifier in historic_crosswalk:
        if code in districts and mapping_counts[code] == 1:
            links.add((f"census-district-{code}", identifier, "official_crosswalk"))
    for code, (name, parents) in towns.items():
        identifier = f"census-town-{code}"
        locations.append([identifier, name, "town", "census-2011", code])
        links.update((identifier, f"census-district-{district}", "census_2011") for district in parents)

    ids = {row[0] for row in locations}
    unmatched_coverage = 0
    for row in data["statewise_ulbs_coverage"]:
        child = f"lgd-urban-{row['local_body_code']}"
        parent = f"lgd-district-{row['district_code']}"
        if child in ids and parent in ids:
            links.add((child, parent, "official_coverage"))
        else:
            unmatched_coverage += 1
    linked_bodies = {child for child, _, relation in links if relation == "official_coverage"}
    mapped_districts = {parent for _, parent, relation in links if relation == "official_crosswalk"}
    provenance = hashlib.sha256(json.dumps(artifacts, sort_keys=True).encode()).hexdigest()[:12]
    return {
        "version": f"india-lgd-{max(dates)}-census-2011-r2-{provenance}",
        "sources": sources, "locations": locations, "relationships": sorted(links), "aliases": sorted(aliases),
        "metadata": {
            "artifacts": artifacts,
            "census_2011_statutory_towns": sum(code.startswith("8") for code in towns),
            "census_2011_census_towns": sum(not code.startswith("8") for code in towns),
            "urban_bodies_spanning_districts": sum(count > 1 for count in Counter(
                child for child, _, relation in links if relation == "official_coverage"
            ).values()),
            "current_districts_without_unambiguous_census_crosswalk": len(data["districts"]) - len(mapped_districts),
            "census_towns_without_district": sum(not parents for _, parents in towns.values()),
            "urban_bodies_without_district_coverage": len(data["urban_local_bodies"]) - len(linked_bodies),
            "unmatched_coverage_rows": unmatched_coverage,
            "locations_with_coordinates": 0,
            "national_environmental_baseline_available": False,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--database", type=Path)
    parser.add_argument("--lgd", type=Path, help="Directory containing meta and the four LGD Parquet files.")
    parser.add_argument("--census", type=Path, help="Original PC11_TV_DIR.xlsx workbook.")
    options = parser.parse_args()
    if bool(options.lgd) != bool(options.census):
        parser.error("--lgd and --census must be provided together")
    if options.lgd:
        data = build(options.lgd, options.census)
        options.snapshot.parent.mkdir(parents=True, exist_ok=True)
        options.snapshot.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(data["version"], dict(Counter(row[2] for row in data["locations"])), data["metadata"])
    if options.database:
        print("Imported" if GeographyStore(options.database).import_snapshot(options.snapshot) else "Already imported")


if __name__ == "__main__":
    main()
