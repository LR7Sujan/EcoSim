"""Import reviewed environmental observations into EcoSim's separate observation store."""
import argparse
from pathlib import Path

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.environment import adapters
from backend.app.environment.cache import Cache, atomic_write
from backend.app.environment.store import EnvironmentalStore
from backend.app.geography.store import GeographyStore

DATA = PROJECT_ROOT / "backend/data"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["fsi", "imd", "power", "census", "exchange"])
    parser.add_argument("--cache", type=Path, default=DATA / "local/environment-cache")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--database", type=Path)
    parser.add_argument("--processed-output", type=Path)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--location")
    parser.add_argument("--latitude", type=float)
    parser.add_argument("--longitude", type=float)
    parser.add_argument("--start", type=int, default=1991)
    parser.add_argument("--end", type=int, default=2020)
    parser.add_argument("--series")
    options = parser.parse_args()
    settings = Settings()
    geography = GeographyStore(settings.geography_db_path, DATA / "geography/india.json")
    store = EnvironmentalStore(options.database or settings.environment_db_path, geography, DATA / "environment/observations.jsonl")
    cache = Cache(options.cache, offline=options.offline, refresh=options.refresh)
    print(f"Reading {options.source} source", flush=True)
    if options.source == "fsi":
        rows = adapters.forest_2021(*cache.fetch(adapters.FOREST_URL), store.locations())
    elif options.source == "imd":
        rows = adapters.imd_bengaluru(*cache.fetch(adapters.IMD_URL))
    elif options.source == "census":
        rows = adapters.census_2011(*cache.fetch(adapters.CENSUS_URL))
    elif options.source == "power":
        if not options.location or options.latitude is None or options.longitude is None or not options.series:
            parser.error("POWER requires a reviewed location ID, latitude, longitude and stable series ID")
        rows = adapters.power_point(cache, options.location, options.latitude, options.longitude,
                                    options.start, options.end, options.series)
    else:
        if not options.file or options.file.suffix.lower() not in {".csv", ".json", ".geojson"}:
            parser.error("Exchange requires a CSV, JSON or GeoJSON --file")
        rows = adapters.exchange(options.file.read_bytes(), options.file.suffix.lower()[1:])
    records = []
    for row in rows:
        records.append(row)
        if len(records) % 500 == 0:
            print(f"Parsed {len(records)} rows", flush=True)
    print(f"Parsed {len(records)} rows. Validating location codes and writing transaction.", flush=True)
    print(store.import_records(records, source=options.source), flush=True)
    if options.processed_output:
        path = options.processed_output
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(path, "".join(row.model_dump_json() + "\n" for row in records).encode())


if __name__ == "__main__":
    main()
