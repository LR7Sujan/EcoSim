# EcoSim Phase 34 test report

| Verification | Observed result |
| --- | --- |
| Backend test suite | 162 passed. One existing Starlette test-client deprecation warning. |
| TypeScript and Vite production build | Passed. |
| Dataset manifest and SQLite checks | Passed for installed geography, environmental, air-quality, population and spatial databases. |
| Exhaustive geography checks | All 705,296 active records and 730,691 relationships match the selected import snapshot. Every official district, urban body and Census town ID was included in the coverage calculation. |
| Representative API checks | Geography, baseline and spatial endpoints passed for all 18 requested locations. Where data are absent, the API returned an empty or partial baseline. Three Rajgarh records were distinguished by both ID and parent context. |
| Map API checks | All 23 enabled layer slices returned data. |
| Chromium production integration | Verified all 36 temperature and rainfall polygons, legend colors against rendered fills, rainfall source link, Karnataka district drill-down, Mysuru map-to-simulator selection and preview, town search and grid-cell estimates, missing-value styling, and 358 CPCB markers. |

The backend included a regression for environmental reads during an independent reserved write lock. Browser runs used the installed nationwide databases and an isolated temporary scenario database. Browser checks cover representative interactions. The per-ID nationwide audit uses SQLite and the selected authoritative import snapshot.

See [NATIONWIDE_COVERAGE_REPORT.md](NATIONWIDE_COVERAGE_REPORT.md) for measured coverage and [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md) for limitations. The Phase 14 report is retained below.

## EcoSim Phase 14 test report

**Environment:** Linux, Python 3.12.14, Node.js 24.22.3, and headless Chromium against FastAPI and the Vite production preview. Browser checks used temporary SQLite and import files.

## Automated results

| Check | Result |
| --- | --- |
| `python -m pytest -q` | 111 passed, zero failures. One existing Starlette test-client deprecation warning. |
| `npm --prefix frontend run build` | TypeScript and Vite production build passed. |
| `tsc --noEmit --noUnusedLocals --noUnusedParameters` | Passed on the installed frontend toolchain. |
| `python -m pip check` | No broken requirements. |

Backend coverage included health and CORS, catalog and baseline loading, valid and invalid CSV handling, simulation formulas and boundary values, structured errors, SQLite CRUD and persistence, comparisons, directional interpretation rules, and PDF, CSV and JSON reporting. The report tests extracted PDF text and page numbers and compared exported fields with the saved record.

## Browser end-to-end results

The final Chromium run exited successfully. It opened the landing page, switched themes, opened the dashboard and confirmed Mysuru rainfall. It exercised the three presets, checked slider and numeric input synchronization, and verified that the form rejected an out-of-range temperature change.

The run then applied +1.5 °C, −10% rainfall and −15% forest cover to the bundled Mysuru baseline. Both the simulation response and rendered results matched the expected values.

| Indicator | Baseline | Expected and observed result |
| --- | --- | --- |
| Temperature proxy | 24.65 °C | 26.15 °C |
| Annual rainfall | 798.6 mm | 718.74 mm |
| Forest cover | 16.86% | 14.331% |

The test saved the result, compared it with the baseline and Moderate case, and downloaded a comparison CSV and all three report formats. It checked the PDF signature and compared report CSV values and the JSON payload with the saved simulation. It then stopped and restarted both Vite and FastAPI, reopened the scenario in History, and verified that the entire saved record exactly matched the pre-restart record.

The same run verified history rename, duplication, filtering, sorting, delete cancellation and confirmed deletion. It verified baseline CSV download, invalid import rejection, unchanged reimport and a valid new import.

Ten routes passed document-width checks at 360, 768, 1024 and 1440 px. Mobile drawer navigation passed. The browser emitted no unhandled page errors.

## Reproduced failures and fixes

| Reproduced failure | Fix |
| --- | --- |
| Five of six new dataset cases initially failed. A null or object catalog produced a 500 or an empty catalog. Non-finite and negative rainfall values in persisted import records reached baseline or export handling. | Require a JSON array for the catalog. Revalidate saved imports against the catalog, indicator rules and provenance before using them. Malformed data now yields a controlled 503. |
| An offset above the SQLite signed integer range produced a 500. | Reject out-of-range offsets in FastAPI with 422. The largest supported offset still returns a normal page. |
| Selecting the already active region could reset dashboard data without triggering a request. The browser timed out waiting for the rainfall metric. | Keep loaded data when the selected region is unchanged. The Environmental Data selector received the same guard. |

Early browser attempts also exposed test locator mistakes involving a visually hidden radio input and the saved scenario title. Those locators were corrected in the browser harness.

## Security and dependency review

- Reviewed SQLite queries. User-supplied values are bound parameters. Sort direction comes from a fixed pair of SQL keywords.
- Kept the 1 MiB and 5,000-row CSV limits. Oversized declared bodies are rejected before streaming, and streamed bodies are still counted. Tests exercised both paths.
- Tested the CORS allowlist and write preflights, including denied origins, methods and headers. The default configuration uses local frontend origins and leaves credentialed requests disabled.
- Searched project sources and configuration for common credential patterns. No embedded credentials were identified. Local configuration and databases are excluded from the release archive.
- Removed unused navigation descriptions and a type, made an internal simulator constant private, and removed the redundant direct NumPy requirement. Pandas continues to install NumPy as a dependency.

## Remaining limitations

- Browser checks ran in Chromium emulation. Safari, Firefox and physical mobile devices were outside this run.
- Mysuru is the bundled study region. Multi-region browsing with separately sourced observations was outside this run.
- The application is designed for local use. It has no authentication, and the JSON import store coordinates writes within one backend process. CORS governs browser access and does not authenticate direct API requests.
- Scope covered application regressions and targeted security checks. No dependency advisory scan or load test was executed.

## Phase 15 release verification

- The full backend suite passed again with 111 tests and the existing Starlette test-client warning. Python dependency integrity, TypeScript and the Vite production build passed.
- FastAPI started successfully. The Vite development server and production preview served a direct workspace URL. The API returned health and expected CORS headers. Every live OpenAPI method and path matched the reference.
- The Chromium workflow passed again, including report downloads, a restart of both services, persisted history, dataset imports and ten routes at four viewport widths.
- Local checks parsed both hosting configuration files, checked both data paths against the disk mount, and resolved relative Markdown links. Vercel, Render, GitHub publication and Windows PowerShell execution were outside this local Linux verification run.

## Phase 20 regional simulation checks

The full backend suite passed with 132 tests. Coverage includes national, state, UT, district and city requests, exact period filtering, missing baselines, invalid geography IDs, substitute acknowledgment and provenance, negative and bounded values, partial comparisons and report generation. The area aggregation tests use synthetic fixtures. TypeScript and Vite production build passed. Chromium at 390 px ran an India forest-only scenario and a city scenario with an acknowledged grid substitute, then saved it and downloaded the PDF.

## Phase 21 nationwide comparison checks

All 141 backend tests and the production build passed. The API validated state forest-cover results and calculated differences for eight states and union territories. City and district coverage gaps, shared-year selection with synthetic series, and both export formats were tested. Chromium checked all five modes at 390 px, verified the selection cap, and downloaded regional CSV/PDF and scenario PDF reports.

## Phase 22

| Check | Observed result |
| --- | --- |
| `.venv/bin/python -m pytest -q` | 145 passed. One existing Starlette test-client deprecation warning. |
| `.venv/bin/python -m pip check` | No broken requirements. |
| `npm --prefix frontend run build` | TypeScript and Vite production build passed. |
| Live Chromium dashboard and Data Coverage | API loading and retry, map selection, India/Karnataka saved-run filtering, Bengaluru seasonal chart values, coverage search and pagination, source inspection and both downloads passed. |
| Responsive Chromium checks | Dashboard and Data Coverage fit at 360, 768, 1024 and 1440 px. Bengaluru charts also passed in dark mode at these widths. |

The first 360 px Bengaluru chart check exposed horizontal overflow. The long native series selector and the chart’s transient resize width both contributed. The selector now stays within its panel and the chart container clips transient drawing outside its width. The final responsive checks passed.

Backend tests compared analytics counts with the underlying catalogs, checked spatial footprint rules, verified CSV and JSON row parity, and exercised the schema v1 migration and import rollback. The bundled climate station and grid series remain geographically limited. Legacy import dates are available only when an audit entry exists.

The Phase 21 Chromium comparison regression also passed, including the four-entry cap, compatibility and difference displays, and CSV/PDF downloads.

## Phase 23 nationwide integration audit

| Check | Observed result |
| --- | --- |
| Final backend suite | 147 passed. The Starlette test-client deprecation warning remains. |
| Dependency integrity | Python package integrity check found no broken requirements. |
| Frontend type check and production build | Passed with `npm --prefix frontend run build`. |
| Administrative relationships | Verified all 36 state/territory links to India, all 790 district parent links, all 7,931 Census town-to-historical-district memberships and all 5,050 urban-body state/territory memberships. Twelve urban bodies have no usable district coverage link. |
| Repeat imports and offline operation | The geography CLI returned `Imported` then `Already imported`. Reapplying the 3,348 processed observation rows changed zero records. The offline integration test blocked remote socket connections, and Chromium exercised local map assets with nonlocal browser requests blocked. The cache tests covered offline reads, hashes, retry and conditional requests with fixtures. |
| Geography, analytics and simulation | India, Karnataka and Mysuru used the correct forest footprint and values. The engine refused to combine mismatched statistic types in a reviewed partition. Synthetic state and national partitions verified the unequal-area result of 38%. District results used the published assessment. |
| Saved history and reports | After changing the temporary national baseline and reopening the app against the same database, all three saved runs retained the original values and geography. CSV, JSON and extracted PDF text were checked. |
| Chromium integration | Dashboard, local map, selection synchronization, missing values, analytics download, simulator substitutes, saved reports, scenario comparison and Methodology passed. Analytics and Methodology layouts were checked at 360, 768, 1024 and 1440 px. |

A 360 px Methodology overflow was reproduced and fixed by constraining the grid’s content track and allowing long text to wrap. SQLite’s query plan initially scanned a whole version of the relationship index during recursive ancestry resolution. Ancestor lookups now drive traversal by child key, and the prefix query uses the alias index’s range scan. One test initially omitted its search parameters on the pinned-version request; the corrected integration test passed.

Local warm FastAPI TestClient measurements used 60 sequential requests per case on the bundled snapshot. Median and p95 were 8.24 and 9.54 ms for the 15-result scoped Rajgarh query, 16.31 and 20.82 ms for the broad one-letter query with a 100-result page, and 5.68 and 40.42 ms for an exact town ID. These are local API latency measurements. Chromium confirmed that the region chart bundle is fetched when Bengaluru data is displayed and is absent from the no-chart initial dashboard load.

The audit covered the bundled source snapshots and exercised replay and provider-cache logic. Refreshing source data, verifying every source geometrically against ground truth, and performance on a deployed service were outside the measured checks. See the [release reference](docs/NATIONWIDE_RELEASE.md) for the data and map gaps.

The mobile location-picker regression passed after its older harness was updated for the current dashboard cards and partial-run behavior. It exercised the three same-named Rajgarh results, search API failure and retry, district drill-down, and location persistence across routes and reloads.
