# Nationwide environmental comparison

Open **Scenario Comparison** and pick a mode. Scenario versus scenario compares up to four entries on one region's shared baseline or saved snapshot. Baseline versus hypothetical pairs that baseline with a single preset, saved scenario, or current custom run. Select the study location using the workspace picker.

City, district and state/UT modes use separate regional search. Select two to four places. The first is the reference. An optional exact observation period accepts a year such as `2021` or a normal such as `1991/2020`. Without a period, the engine prefers a shared 1991–2020 climate normal when available and otherwise uses the latest compatible period for each indicator.

## Comparison rules

- Each indicator is checked independently for a shared footprint type, source definition, units, measurement statistic and period. State and UT whole-jurisdiction assessments can share a layer. Historical and present-day districts and Census towns and urban bodies are treated as different footprint types.
- A district or grid-point substitute used in a hypothetical city run remains a substitute. Geographic comparisons use exact-footprint observations and do not carry over substitute settings.
- When a common basis is unavailable, existing individual values can appear as context. They do not feed a comparative chart or differences. Missing values stay unavailable.
- The first reference's value is subtracted from each compatible location. Forest cover differences use percentage points. Relative differences use the original reference value and are unavailable when it is zero. Celsius-relative changes are arithmetic only.
- A historical chart requires at least two shared annual or assessment years for the same definition. Normals do not form a yearly trend. Historical charts use the common years independently of the optional snapshot period.
- The bundled forest cover assessment supports state/UT comparisons. The bundled climate point data cannot support city-wide or district-wide temperature and rainfall comparisons. The bundled release has insufficient shared years for a nationwide trend; the trend rules are tested with synthetic series.

## Exports and API

Use **Export PDF** or **Export CSV** after running a comparison. The server validates the same selection and produces the report from that request. Regional exports label unavailable and context-only values. If the observation database is updated between viewing a result and exporting it, rerun the comparison to view the latest data.

- `POST /api/simulations/geographic-comparison` takes `mode` (city, district or state), `regions` (two to four official IDs), and optional `period`.
- `POST /api/simulations/geographic-comparison/export/{file_format}` exports the regional request.
- `POST /api/simulations/comparison/export/{file_format}` exports the existing scenario request. Across scenario choices and saved IDs, the limit is four entries, including any explicit baseline.
- File formats are `pdf` and `csv`.
