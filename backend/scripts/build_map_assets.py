"""Simplify LGD/BharatMaps GeoJSONL and match Natural Earth points with the LGD catalog."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union
from shapely.validation import make_valid


def normalize(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().split(" (")[0])


def precision(value):
    if isinstance(value, (list, tuple)):
        return [precision(item) for item in value]
    return round(value, 5)


def boundary_records(source, code, prefix, locations, tolerance):
    matching = defaultdict(list)
    with source.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            identifier = f"{prefix}-{record['properties'][code]}"
            if identifier in locations and record["geometry"]:
                matching[identifier].append(shape(record["geometry"]).simplify(tolerance, preserve_topology=True))
    for identifier, shapes in sorted(matching.items()):
        geometry = unary_union([make_valid(item) for item in shapes])
        if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
            continue
        yield identifier, geometry


def save(path, features):
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def feature(identifier, name, geometry):
    data = mapping(geometry)
    return {"type": "Feature", "properties": {"id": identifier, "name": name},
            "geometry": {"type": data["type"], "coordinates": precision(data["coordinates"])}}


def run(args):
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    locations = {row[0]: row[1:3] for row in catalog["locations"]}
    parents = defaultdict(set)
    for child, parent, _ in catalog["relationships"]:
        parents[child].add(parent)

    states = dict(boundary_records(args.states, "State_LGD", "lgd-state", locations, .025))
    district_sets = defaultdict(list)
    for identifier, geom in boundary_records(args.districts, "dist_lgd", "lgd-district", locations, .012):
        state = next(iter(parents[identifier]))
        district_sets[state].append(feature(identifier, locations[identifier][0], geom))
    args.output.mkdir(parents=True, exist_ok=True)
    save(args.output / "states.json", [feature(key, locations[key][0], value) for key, value in states.items()])
    for state, features in district_sets.items():
        save(args.output / f"{state}.json", features)

    def ancestor_states(identifier):
        if identifier in states:
            return {identifier}
        return set().union(*(ancestor_states(parent) for parent in parents[identifier]))

    matches = defaultdict(list)
    for identifier, (name, kind) in locations.items():
        if kind == "town":
            matches[normalize(name)].append(identifier)
    # Reviewed place-name changes for the 2011 Census entities.
    matches["mysuru"].append("census-town-803194")
    matches["bengaluru"].append("census-town-803162")
    cities = []
    used_ids = set()
    data = json.loads(args.cities.read_text(encoding="utf-8"))
    for row in data["features"]:
        info = row["properties"]
        if info["adm0_a3"] != "IND":
            continue
        point = shape(row["geometry"])
        candidates = set()
        for name in (info["name"], info["namealt"] or ""):
            for identifier in matches[normalize(name)]:
                if any(states[state].covers(point) for state in ancestor_states(identifier)):
                    candidates.add(identifier)
        if len(candidates) == 1:
            identifier = candidates.pop()
            if identifier not in used_ids:
                cities.append(feature(identifier, info["name"], point))
                used_ids.add(identifier)
    historic = []
    if args.census:
        import shapefile

        reader = shapefile.Reader(str(args.census), encoding="latin1")
        for row in reader.iterShapeRecords():
            code = row.record["censuscode"]
            identifier = f"census-district-{code:03d}" if isinstance(code, int) else ""
            if identifier not in locations or normalize(row.record["DISTRICT"]) != normalize(locations[identifier][0]):
                continue
            geom = make_valid(shape(row.shape.__geo_interface__)).simplify(.022, preserve_topology=True)
            if not geom.is_empty and geom.geom_type in {"Polygon", "MultiPolygon"}:
                historic.append(feature(identifier, locations[identifier][0], geom))
        ids = [item["properties"]["id"] for item in historic]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate historical district polygon ID")
        save(args.output / "census-2011.json", historic)
    save(args.output / "cities.json", cities)
    (args.output / "coverage.json").write_text(json.dumps({
        "states": len(states), "districts": sum(map(len, district_sets.values())),
        "district_sets": sorted(district_sets), "cities": len(cities), "historic_districts": len(historic),
    }), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "states", "districts", "cities", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--census", type=Path)
    run(parser.parse_args())
