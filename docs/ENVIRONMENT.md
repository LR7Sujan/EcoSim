# Environmental data pipeline

EcoSim stores observations in a separate SQLite catalog, initialized on first use from the processed JSONL in `backend/data/environment/observations.jsonl`. Read APIs never contact external sources. The nationwide resolver uses footprint-matched observations from this catalog. The separate original study retains its reviewed baseline inputs.

## Bundled coverage

| Source | Observed period | Imported rows | Geographic scope |
| --- | --- | ---: | --- |
| [FSI ISFR 2021, as reproduced in PIB Annexure I](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2038299&lang=2&reg=3) | 2021 assessment | 74 | India and all 36 states and union territories |
| [IMD Bengaluru climatological table](https://mausam.imd.gov.in/bengaluru/mcdata/Extremes.pdf) | 1991–2020 normals | 39 | One Bengaluru station |
| [NASA POWER Monthly API](https://power.larc.nasa.gov/docs/services/api/temporal/) | 1991–2020 | 1,953 | One Bengaluru MERRA-2 grid point |
| [Census India A-01](https://censusindia.gov.in/nada/index.php/catalog/42526) | 2011 | 1,282, including 21 unavailable | India and 640 historical districts |

The snapshot holds 3,348 rows, with 3,327 usable values and 21 explicit unavailable records across 678 location IDs. Source data was retrieved on 29 November 2026. The forest annexure is dated 29 July 2024. The Census publication field records the archive entry date of 5 May 2022. IMD station and NASA API response publication dates were unspecified and remain null. Phase 16's national geography inventory is larger than this observed environmental coverage.

FSI percentages are retained as published. Forest areas are converted from hectares to square kilometres. Forest records are attached to the reported state, union territory or national footprint. The IMD series retains published mean daily minimum/maximum and monthly and annual rainfall normals for a station associated with the Bengaluru Urban district ID. The NASA series is also indexed by that district ID for discovery. Its resolution explicitly describes a point on the MERRA-2 grid, approximately 0.5° × 0.625°. Neither climate source represents the full district. NASA monthly precipitation rates are multiplied by calendar month length. Monthly rainfall totals are summed for annual rainfall. Annual mean temperature and humidity are day-weighted. Annual extrema use complete monthly extrema. The 1991–2020 estimates use all 30 complete annual values and leave incomplete aggregates unavailable.

Census uses historical district codes and publishes population density and area in the Census urban classification. That area represents administrative/statistical classification and is distinct from satellite-derived built-up land. Source rows for historical states and subdistricts are outside this import. Current district and city values are never inferred by copying historical or state-level values.

## Import commands

Run from the repository root. Install optional import dependencies with `python -m pip install -r backend/requirements-environment.txt`. The IMD PDF adapter also requires Poppler's `pdftotext` on PATH. The web app reads processed records with the regular backend requirements.

```text
python -m backend.scripts.import_environment fsi
python -m backend.scripts.import_environment imd
python -m backend.scripts.import_environment census
python -m backend.scripts.import_environment power --location lgd-district-525 --latitude 12.97 --longitude 77.59 --series nasa-power-bengaluru
```

Use reviewed point-to-location assignments and a distinct stable series ID per station, dataset or grid point. Climate refreshes support explicit `--start` and `--end` years. Use `--refresh` for conditional requests with ETag or Last-Modified and `--offline` to use previously cached artifacts. Requests are bounded and paced per host within an import process. Temporary failures retry and honor supported Retry-After delays. Run imports serially against each provider. Raw files remain under the ignored local cache. `--processed-output` exports normalized JSONL separately.

To load a reviewed CSV, JSON or GeoJSON export, use `python -m backend.scripts.import_environment exchange --file path/to/export.geojson`. Use an array for JSON and a FeatureCollection for GeoJSON. Feature properties or CSV columns must match the normalized metadata and contain an official `location_id`. Geometry is accepted as input context and does not trigger spatial intersection. Value and unit are converted only when supported and the original geography must match the declared quality. Missing and invalid values are distinguished. Imports use a single transaction and report parsed, processed and changed record counts. Identical rows are unchanged on reimport. Different series and observation periods remain independent.

## Read API and storage

- `GET /api/environment/coverage` returns row and location counts by series, indicator and quality.
- `GET /api/environment/locations/{location_id}/observations` returns paginated items with optional `indicator`, `limit` and `offset`.
- `ECOSIM_ENVIRONMENT_DB_PATH` overrides the default `backend/data/local/environment.sqlite3`. Back up that file if you import custom observations. The bundled snapshot can initialize an empty database without the raw cache.

## Source attribution and remaining gaps

This snapshot includes processed records with inline publisher links. NASA POWER data were obtained through the NASA Langley Research Center POWER web services using MERRA-2 meteorology. Use the [NASA POWER acknowledgement](https://power.larc.nasa.gov/docs/acknowledgements/) and [methodology citation guidance](https://power.larc.nasa.gov/docs/methodology/citations/) in derivative work.

The linked full raw downloads are excluded from this package. Check each provider's terms before publishing or redistributing a refreshed dataset. The [IITM historical regional rainfall](https://tropmet.res.in/static_pages.php?page_id=53.) series has separate research-use redistribution terms and was not included. The [OGD rainfall catalog](https://data.gov.in/catalog/rainfall-india) uses meteorological subdivisions, which require an official spatial crosswalk for administrative statistics. [CPCB air quality via OGD](https://data.gov.in/resource/real-time-air-quality-index-various-locations) is a station-level feed. A verified historical export and station-to-location crosswalk were not configured. AQI, PM2.5 and PM10 have schema support without imported values. No approved, code-matched agricultural land layer from ISRO Bhuvan was ingested. District/city-wide climate coverage, district/city forest observations, and multi-indicator national simulation baselines remain incomplete.

## Analytics and export

The dashboard counts location IDs from the active geography snapshot. The current LGD district count is separate from Census 2011 districts. Census town records and LGD urban local bodies use different source definitions and are displayed separately. Coverage counts exclude user assumptions and unavailable records. A linked station or grid observation counts toward coverage of its catalog ID even when no region-wide climate metric exists. The legacy registered study catalog is outside these coverage totals and remains visible on its own dashboard panel.

Historical charts use at least two years within one indicator, source series, unit, statistic, footprint and quality class. They show annual estimates or assessments at their original resolution. Seasonal rainfall requires 12 usable monthly totals from the same year or the same normals interval. A complete normal is the default when available. Missing periods are visible in the Data Coverage source list. Dates of source publication, source retrieval and successful local import describe separate events.

Observation schema v2 adds a transactional import log. New databases log the bundled seed at first load. Existing databases preserve their records and begin recording imports with the next successful non-empty batch. Reimporting identical observations records a successful run with zero changes and creates no dataset revision. A failed import rolls back its data and audit entry. Revision history shows the latest 20 data-changing imports.

CSV and JSON exports include observations from the reviewed bundled NASA POWER Bengaluru point series, with its request URL, retrieval date, attribution and [provider redistribution guidance](https://power.larc.nasa.gov/docs/referencing/). Check that guide before distributing to researchers. The downloadable dataset omits other series until their redistribution terms are reviewed. Coverage and analytics continue to work offline using the cached observations.
