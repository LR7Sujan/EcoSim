# EcoSim nationwide release reference

The bundled catalogs index 28 states, 8 union territories, 790 current districts, 640 historical Census districts, 7,931 Census town codes and 5,050 urban local bodies. The observation SQLite database contains 3,348 rows. Of these, 3,327 usable values are attached to 678 indexed IDs, and 21 records are explicitly unavailable. See the [geography accounting](GEOGRAPHY.md#snapshot-accounting) and [observation breakdown](ENVIRONMENT.md#bundled-coverage).

## Sources and reuse

| Source | Processing and reuse record |
| --- | --- |
| [Local Government Directory](https://lgdirectory.gov.in/) via the [dated LGD archive](https://ramseraph.github.io/opendata/lgd/) | Normalized from official administrative codes and archived coverage files. Keep archive metadata and attribution. Check source-specific reuse rights before republishing downloaded directory files. |
| [Census 2011 town directory](https://censusindia.gov.in/nada/index.php/catalog/42648) and [A-01](https://censusindia.gov.in/nada/index.php/catalog/42526) | Historical codes, district relationships, density and urban area. Keep the Census period and original catalog links. These observation series are outside the reviewed data download allowlist. |
| [FSI 2021 via PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2038299&lang=2&reg=3) and [IMD Bengaluru](https://mausam.imd.gov.in/bengaluru/mcdata/Extremes.pdf) | Published forest assessment and station normals with source provenance. Raw files and those observation series are outside the reviewed analytics downloads. |
| [NASA POWER](https://power.larc.nasa.gov/docs/referencing/) | One MERRA-2 grid point. The reviewed export includes attribution, retrieval date and original request URL. NASA POWER asks for notification in specified redistribution and publication cases. |
| Local map assets | [Map source and licensing inventory](MAP.md#boundary-and-point-sources) identifies the CC0 derivative archive, DataMeet’s CC BY 2.5 India historical layer and public-domain Natural Earth points. The boundaries are approximate joins to newer LGD codes. |

The release includes processed observations and map derivatives. The [environment guide](ENVIRONMENT.md) records source periods, conversions and aggregation rules. Raw source downloads and the import cache stay local. Archived observations and map coverage are snapshots.

## Storage and update workflow

| Storage | Core schema and identifiers |
| --- | --- |
| Geography SQLite | `geography_versions` tracks version and checksum. `dataset_sources`, `locations`, `administrative_relationships`, `location_aliases` and `geographical_coordinates` are versioned. Location IDs are source-qualified. See the [DDL](../backend/app/geography/schema.sql). |
| Environmental SQLite | `environmental_observations` uses location, indicator, period, statistic and series as its key. Payloads retain value, units and provenance. `environmental_imports` logs successful writes and `environmental_metadata` tracks seed installation. See the [store schema](../backend/app/environment/store.py). |
| Scenario SQLite | `scenarios` indexes saved scenario identity, region and dates. Its stored simulation contains copied baseline values, provenance, assumptions and results. See the [scenario schema](../backend/app/scenario_store.py). |
| Registered study imports | Local JSON stores user-imported CSV records independently of the nationwide catalogs. |

Run from the repository root in PowerShell. These steps stage a geography update and use a separate observations database for verification.

```powershell
$EcoPython = ".\.venv\Scripts\python.exe"
& $EcoPython -m pip install -r backend\requirements-geography.txt -r backend\requirements-environment.txt
& $EcoPython -m backend.scripts.fetch_geography ./backend/data/local/geography-input
& $EcoPython -m backend.scripts.import_geography --lgd ./backend/data/local/geography-input --census ./backend/data/local/geography-input/census-codes.xlsx --snapshot ./backend/data/local/india-new.json
& $EcoPython -m backend.scripts.import_geography --snapshot ./backend/data/local/india-new.json --database ./backend/data/local/geography-staging.sqlite3
$env:ECOSIM_GEOGRAPHY_DB_PATH = "backend/data/local/geography-staging.sqlite3"
& $EcoPython -m backend.scripts.import_environment fsi --refresh --database ./backend/data/local/environment-staging.sqlite3
```

The fetch reads the latest archive manifest. Review coverage, source dates, hashes, stable IDs and unresolved links in staging. Open the staging catalogs through the two SQLite environment variables and verify missing indicators, the map and a sample report. For production or classroom use, back up the live stores, then import the reviewed geography file into the live geography SQLite and apply the reviewed observation imports to the live observation SQLite. Use the same configured geography catalog when validating observation IDs. Rebuild map assets separately when the available boundary sources change. See [map generation](MAP.md#local-delivery).

The other import commands are in the [environment guide](ENVIRONMENT.md#import-commands). Use `--offline` to repeat an import from its checksum-validated raw cache and `--refresh` for supported conditional requests. The IMD adapter needs Poppler’s `pdftotext`. Local startup can seed the bundled processed records without any of these tools or the raw cache. The [README](../README.md#windows-powershell-setup) contains exact startup commands.

## Missing data and calculations

A catalog match does not imply a climate observation. Historic Census relationships keep their original vintage. Multi-district urban bodies can appear in more than one listing, and ambiguous or missing current links stay unresolved. Maps use neutral styling for unmatched observations. Scenario runs can use a partial baseline. A substitute station, grid or district baseline requires explicit acknowledgment, and exports retain its original footprint.

Temperature is the baseline plus a Celsius change. Rainfall and forest cover are baseline times one plus the relative change divided by 100. Rainfall stays nonnegative; forest cover stays within 0–100%. An area-weighted result requires a reviewed complete, non-overlapping partition and matched indicator, observation period, statistic and source series. The release uses published area baselines. It contains no reviewed partition manifest, and it does not assemble district averages from towns. The target year is a scenario label. See the [full model assumptions and limitations](METHODOLOGY.md#nationwide-baseline-selection).
