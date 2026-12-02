# EcoSim development progress

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Frontend and backend foundation, dependencies, configuration, health check and documentation | Complete |
| 2 | Professional landing page, navigation and interactive indicator preview | Complete |
| 3 | Application shell, workspace routes and shared design system | Complete |
| 4 | Environmental Data page, Mysuru baselines, CSV validation, import and export | Complete |
| 5 | Environmental analytics dashboard with regional baselines and verified charts | Complete |
| 6 | Simulation API, validated formulas, presets, baseline snapshots and comparison calculations | Complete |
| 7 | Interactive simulator, live estimates and baseline-versus-projection charts | Complete |
| 8 | Dedicated scenario comparison, grouped charts, shared baseline and CSV export | Complete |
| 9 | Environmental insights and sustainability recommendations | Complete |
| 10 | SQLite scenario persistence and history | Complete |
| 11 | Saved-scenario reports and PDF, CSV, JSON exports | Complete |
| 12 | About and Methodology, academic workflow and responsive navigation | Complete |
| 13 | UI/UX polish, responsive layout, accessibility and motion | Complete |
| 14 | Comprehensive testing, bug fixes, validation and persistence verification | Complete |
| 15 | Final documentation, academic demo and optional hosting preparation | Complete |
| 16 | Nationwide geography, versioned import and environmental coverage | Partial |
| 17 | Environmental ingestion, provenance and offline observations | Partial |
| 18 | Shared nationwide location selection and data-aware workflows | Complete |
| 19 | Interactive India environmental map and local boundary assets | Complete |
| 20 | Nationwide simulation resolver, regional baselines and partial scenarios | Complete |
| 21 | Nationwide environmental comparison and verified exports | Complete |
| 22 | Nationwide dashboard, regional analytics, data coverage and reviewed dataset exports | Complete |
| 23 | Nationwide integration audit, performance and final documentation | Complete |


## Phase 1 verification

- Clean frontend install with `npm ci`, TypeScript check and Vite production build passed.
- FastAPI tests passed (3 of 3) for the health response, allowed origin and denied origin, including preflights. The test client emitted one dependency deprecation warning.
- Python dependency integrity check passed. SQLite, Pandas, NumPy and ReportLab imported successfully.
- Live headless Chromium verified the connection across origins, responsive layout at 375 px and 1280 px, the API docs link target, and outage and recovery through the retry button. There were no uncaught browser errors.
- Checks ran on Linux using Node.js 24.22.3 and Python 3.12.14. The PowerShell commands are provided for local Windows use.

## Phase 2 verification

- TypeScript checking and the Vite production build passed.
- All 3 Phase 1 backend tests passed. The existing test-client deprecation warning still appears.
- Live Chromium verified the hero image and entrance, both hero CTAs, all four preview options, arrow-key selection, the mobile menu, Escape focus return, reduced motion and return-to-top navigation.
- Chromium found no horizontal overflow at 320, 375, 768, 781, 1024 or 1440 px. Desktop and mobile screenshots were visually reviewed.
- The footer health check detected a stopped backend and recovered after restart. No uncaught browser errors were observed.

The dashboard shows indicator definitions and units. The Start Simulation link takes users to the scenario introduction while dataset and simulation work remains pending.

## Phase 3 verification

- TypeScript and the Vite production build passed. Workspace components load separately from the landing page bundle.
- All three backend tests and the Python dependency integrity check passed. The existing test-client deprecation warning remains.
- Chromium tested all seven workspace routes through desktop navigation and the mobile drawer, including active links, breadcrumbs, and direct route reloads. It also verified the unknown-route recovery link.
- The workspace fit widths of 320, 375, 768, 900, 901, 1024, and 1440 px without horizontal overflow. Sidebar collapse, drawer Escape and focus return, and reduced-motion behavior were exercised.
- Chromium checked both themes after refresh, dark modal styling, keyboard slider input, tooltips, modal dismissal, toast dismissal, skeleton rendering and error recovery.
- The Phase 2 landing CTAs and indicator selection still work. The live footer health check recovered after a backend outage.

The dashboard displays the current indicator guide count. Six workspace pages are explicitly pending. The design-system route demonstrates UI components using local example inputs.

## Phase 4 verification

- Twenty backend tests passed, including prior health and CORS tests. Phase 4 cases cover the region catalog, curated baselines, export and reimport, persistent imports, invalid values and files, duplicate rows, batch rejection, a missing region, and empty or missing datasets. The existing test-client deprecation warning remains.
- TypeScript checks and the Vite production build passed.
- Chromium verified baseline cards, source links, three historical forest-cover points, real CSV download and import, invalid-file feedback, reload persistence and protection of the historical series from unverified imports.
- Chromium verified missing-data and retry states, dark mode and viewport widths of 320, 375, 768, 900, 901 and 1440 px. The landing page and live health check opened successfully.
- The curated seed uses IMD station normals and FSI district assessments. The temperature proxy is marked derived. README includes the source links, observation periods and a labeled demonstration CSV for manual testing.

## Phase 5 verification

- TypeScript and the Vite production build passed. All 20 existing backend tests passed with the existing test-client deprecation warning.
- Chromium compared the three final animated values and all three forest cover assessment values with the live baseline API. It verified that the current temperature and rainfall panels have no historical charts.
- Isolated browser fixtures verified that both climate charts render when two or more comparable verified years are present. Unverified observations and records for a different coverage were excluded. Fixture values were used only in the test.
- Chromium verified delayed loading, failure and retry, a configured region without records, region switching, the recent-scenarios empty state, simulator navigation, dark mode and responsive widths from 320 to 1440 px.
- The Phase 4 browser checks passed again for genuine chart values, CSV export and import, validation feedback, persistence, and loading error recovery.

## Phase 6 verification

- All 52 pytest cases passed. The existing Starlette test-client deprecation warning remains.
- The requested illustrative case returned exactly 26.5 °C, 720 mm and 25.5% forest cover. Tests covered zero references, both forest cover bounds, decimal precision, label-only target years, invalid and missing fields, non-finite values and baseline quality metadata.
- API tests exercised the loaded Mysuru baseline, all three presets, structured errors and unknown, incomplete and unavailable baselines.
- Comparison tests verified candidate-minus-reference differences and rejection when baseline snapshots differ. The frontend source was checked against the Phase 5 archive.

## Phase 7 verification

- TypeScript checking and the production build passed. All 52 backend tests passed with the existing test-client deprecation warning. Backend files match Phase 6.
- Chromium tested the region selector, name, all fixed years and custom year, all slider limits and synchronized number fields, three live API presets, custom mode, reset and validation errors.
- Desktop and mobile runs used the live API. Chromium verified preliminary values, the running state, final values and provenance against the response, the forest cover difference, stale-result feedback, model limitations, all three charts and structured error handling.
- The two-column layout switches to settings above results on mobile. Chromium verified dark mode, reduced-motion rendering and widths from 320 to 1440 px without horizontal overflow.
- Save Scenario is labeled and disabled for Phase 10. Compare Results shows baseline versus projection for the current scenario.

## Phase 8 verification

- All 60 backend tests passed with the existing test-client deprecation warning. Each preset and custom outcome was compared with the individual simulator endpoint, including absolute and relative changes and baseline provenance. The comparison service was verified to load the baseline once. Tests covered mismatched regions, invalid selections, zero references and out-of-range presets.
- TypeScript and the Vite production build passed.
- Chromium verified scenario selection and reset, the temporary custom scenario handoff, separate grouped charts and legends, table values and periods, CSV content, error recovery, dark mode, and layouts from 320 to 1440 px.
- Phase 7 browser checks passed again for presets, form validation, real simulation runs and in-page comparison charts.
- The current custom scenario is held in workspace memory. Persistent saved scenarios remain scheduled for Phase 10.

## Phase 9 verification

- All 89 pytest cases passed with the existing test-client deprecation warning. New cases covered all 27 combinations of increasing, decreasing and unchanged outcomes, recommendations and their triggers, zero baselines, and API consistency between simulation and comparison.
- TypeScript and the Vite production build passed.
- Chromium verified changing recommendations against live API responses, expandable explanations, baseline and custom selection, mobile dark mode and layouts from 320 to 1440 px. The Phase 8 comparison and CSV browser checks passed again.
- The rules use the direction of validated changes and provide educational actions. They contain no risk scoring, probabilities or confidence intervals.

## Phase 10 verification

- All 94 backend tests passed with the existing test-client deprecation warning. Coverage includes initialization, CRUD, duplicate, idempotent save, safe search, region and year filters, date ordering, pagination, input errors, storage errors and snapshot compatibility.
- TypeScript and the Vite production build passed. Chromium verified save and open, rename, duplicate, date and filter controls, dashboard recent runs, saved comparisons, cancellation and confirmation of deletion, dark mode and 320–1440 px layouts.
- The browser test stopped and started a new backend process using the same SQLite file. The reopened saved record exactly matched the pre-restart record.
- Backend tests changed the available dataset after a save. The existing run retained its stored results, and comparison preserved the original baseline. Comparison rejected runs with incompatible baseline snapshots.
- The Phase 9 browser checks passed again for simulator and comparison insights. Storage uses the local SQLite file and requires no account.

## Phase 11 verification

- All 99 backend tests passed with the existing test-client deprecation warning. Report tests compared CSV decimals, assumptions and source data with the saved record, matched the full JSON scenario, extracted required PDF sections and page numbers, and covered illustrative labels and error responses.
- TypeScript and the Vite production build passed. Chromium tested the empty state, saving a real run, opening Reports from its details, switching between two saved scenarios, all three downloads, notifications, a simulated download failure and retry, dark mode, and widths from 320 to 1440 px.
- Both pages of the sample Mysuru PDF were rendered and visually checked for readable tables, links, margins, page numbers and section breaks.

## Phase 12 verification

- All 99 backend tests passed with the existing test-client deprecation warning. TypeScript checks and the Vite production build passed.
- Chromium verified sidebar navigation, section links and direct links, links to the Environmental Data, Simulator and Reports pages, mobile dark mode, and layouts from 320 to 1440 px.
- The worked example matched the live simulation API for all three indicators. Dataset links matched the sources returned by the baseline API. The six workflow stages retained their reading order on desktop and mobile.

## Phase 13 verification

- Refined typography, card surfaces, form controls and navigation across the landing page and workspace. The selected theme now also applies to the landing page. Core transitions run in roughly 180–360 ms and respect reduced motion.
- Chromium checked 11 routes at 360, 768, 1024 and 1440 px in both themes. Checks covered horizontal overflow, visible heading and card bounds, and overlap in key layouts. Screenshots were reviewed for readability.
- Browser regression checks covered keyboard entry, skip navigation, sidebar collapse, the mobile drawer, dialog focus return, toasts, reduced motion, saving a simulation, rendering comparison bars, and downloading PDF, CSV and JSON reports.
- Shared text and button colors met the 4.5:1 contrast target in the sampled combinations. Sampled field boundaries met 3:1.
- TypeScript and the Vite production build passed. The frontend has no separate test script. All 99 backend tests passed with the existing dependency deprecation warning. All 29 backend files match Phase 12.

## Phase 14 verification

- All 111 backend tests passed. TypeScript, strict unused-code checks, the Vite production build and Python dependency integrity checks passed.
- Chromium verified the landing-to-report workflow, the Mysuru calculations and persistence across a restart of both services. It also checked history management, dataset import and export, and ten routes at four widths.
- Fixed malformed stored datasets, out-of-range SQLite offsets and repeated selections of the active dataset region. See [TEST_REPORT.md](TEST_REPORT.md) for actual results, initial failures and remaining limitations.

## Phase 15 verification

- Included the documentation in the release package, including the four-minute academic demo, user and deployment guides, API reference, dataset notes, model methodology and architecture.
- Reran 111 backend tests, the production build and the full Chromium workflow. Verified local startup, CORS, direct routes and consistency with live OpenAPI.
- Prepared Vercel and Render configuration with persistent storage paths. The phase covers deployment preparation. Provider deployment and GitHub publication require separate approval and were outside this verification run.

## Phase 16 verification

- Imported and checked 28 states, 8 union territories, 790 districts and 5,050 urban local bodies from the 28 November 2026 LGD extraction. The Census 2011 snapshot includes 640 historical districts and 7,931 distinct town codes.
- The geography API and Environmental Data directory provide coverage, indexed location search, paginated administrative listings and location details. Importing the same version is idempotent. Previous versions remain accessible, and geographic data is stored independently from saved simulations.
- No verified coordinates were available in the imported sources. Missing and ambiguous district links remain unresolved. Nationwide environmental simulations and national indicator analysis are pending verified baselines. See [Geographical catalog](docs/GEOGRAPHY.md) for counts, sources and import instructions.
- All 114 backend tests and the Vite production build passed. Chromium verified directory coverage and search, existing simulation and reports, and saved-history persistence after restarting both services. Ten routes passed at 360, 768, 1024 and 1440 px.

## Phase 17 verification

- Imported 3,348 normalized rows, including 3,327 usable values and 21 unavailable records across 678 official location IDs. The FSI layer covers India plus all 36 states and union territories. Census A-01 adds national and 640 historical district records. The climate layer currently contains one IMD station and one NASA grid point.
- Reran all four imports offline and confirmed zero changed rows. Added tests for provenance, transactional import, unit conversion, missing values, leap-year aggregation, retry handling, conditional requests and offline reads.
- All 118 backend tests and the TypeScript/Vite production build passed. Chromium verified national and state observation lookup, directory search, simulation, exports and persistence through a restart.
- Nationwide climate coverage, rural and urban air quality, agricultural land and broader forest histories still require approved, geographically matched inputs. See [Environmental data pipeline](docs/ENVIRONMENT.md).

## Phase 18 verification

- The nationwide picker replaces separate baseline-only controls on Dashboard, Simulator, Environmental Data, Comparison and Reports. It provides a national shortcut, a state-to-city hierarchy, debounced city search, location breadcrumbs and browser-persisted shortcuts.
- All 121 backend tests passed, covering the hierarchy across 36 jurisdictions, duplicate names, missing data, provider failure and synthetic complete baseline fixtures for each administrative level. The TypeScript/Vite production build passed.
- The bundled Mysuru simulation baseline is still the only complete set. India-wide geographic selection and observations are available, with simulation enabled only for registered locations with complete baseline inputs.
- Chromium at 390 px verified national data, state-to-district drill-down, duplicate city suggestions, search failure and retry, a Mysuru simulation and PDF, recent/favorite shortcuts, and location synchronization and clearing across reloads.

## Phase 19 verification

- Added the Leaflet map to the workspace and synchronized selections with the shared location picker. The map works without an external tile service.
- Bundled 36 state and UT boundaries, 771 matched current district boundaries, 619 Census-era district boundaries and 164 city points. State district files and the historical layer load on demand. City rendering is limited to 48 visible markers.
- All 123 backend tests and the TypeScript/Vite production build passed. Chromium at 390 px verified state, district and city clicks, location sync, zoom, measured forest values, neutral no-data fill, climate and historical layers, and API failure fallback.
- AQI remains unavailable and climate coverage is one grid point. See [map documentation](docs/MAP.md) for sources, licenses, coverage and regeneration.

## Phase 20 verification

- Model v2 resolves official location IDs and exact observation periods, supports partial calculations and requires acknowledgment for a district or climate-grid substitute. Saved runs and exports retain their baseline provenance. The original Mysuru study and its formulas remain available.
- Added area weighting for approved, complete administrative partitions. Synthetic tests covered unequal areas, incomplete observations and partition membership. The release uses the published national FSI baseline and contains no approved area partition manifest.
- All 132 backend tests and the TypeScript/Vite production build passed. Chromium at 390 px verified an India forest-only run, city substitute acknowledgment, unavailable-indicator handling, saving and PDF export.
- Forest coverage is available for India and all 36 states and union territories. Complete local baselines remain limited, and taking a district or grid substitute does not create a verified city observation. See [methodology](docs/METHODOLOGY.md#nationwide-baseline-selection).

## Phase 21 verification

- Added five comparison modes and a four-entry limit. Geographic comparison uses the same footprint type, indicator definition, unit and observation period. Context-only values never enter difference calculations or comparative charts.
- Tests exercised Karnataka, Maharashtra, Tamil Nadu, Rajasthan, Delhi, Assam, Goa and Jharkhand. Additional cases covered unsupported city and district indicators, incompatible footprints, invalid IDs, period selection, synthetic shared-year trends, and PDF/CSV exports.
- All 141 backend tests and the TypeScript/Vite production build passed. Chromium at 390 px checked searchable regional selection, the four-entry limit, correct state differences, city and district gaps, both scenario modes, and report downloads.
- Bundled state forest cover is comparable for 2021. Geographic climate comparisons and nationwide historical trends remain limited by matched observations. See [comparison methodology](docs/COMPARISON.md).

## Phase 22 verification

- The Dashboard now reads live catalog counts, includes an interactive map preview, and shows region-wide metrics, single-source historical series, complete monthly rainfall distributions, contextual indicators and recent saved runs for the selected location.
- Added a paginated Data Coverage page with source periods, missing indicators, import dates and observation revisions. CSV and JSON exports include 1,953 reviewed NASA POWER grid records with attribution.
- The bundled geography snapshot contains 28 states, 8 union territories, 790 current districts and 7,931 Census towns, with 640 historical districts and 5,050 urban local bodies tracked separately. The nationwide observation store contains 3,327 usable observations at 678 indexed locations and 21 unavailable rows.
- All 145 backend tests passed. The frontend type check and Vite production build passed. Chromium verified both analytics pages at 360, 768, 1024 and 1440 px, including loading, API retry, map selection, chart values, filtering and downloads.
- City-wide and district-wide climate coverage remains sparse. The bundled Bengaluru station and grid series retain their original footprints. Earlier database imports without timestamp records remain unrecorded. See [analytics data rules](docs/ENVIRONMENT.md#analytics-and-export).

## Phase 23 verification

- Verified the complete bundled state/territory and district inventories, administrative and historical town links, duplicate-name search, offline reads and idempotent imports.
- Verified published area baselines, synthetic national and state area weighting, partial simulation rules, original snapshots after a baseline update, and PDF/CSV/JSON metadata.
- Improved indexed geographic search and paged ancestry lookups, cached geography by immutable version, deferred dashboard charts, and fixed responsive overflow on Methodology.
- All 147 backend tests passed. The frontend type check, Vite production build and nationwide Chromium checks passed. See [test results](TEST_REPORT.md#phase-23-nationwide-integration-audit) and the [release reference](docs/NATIONWIDE_RELEASE.md).
- Geographic links and environmental coverage remain limited by their source vintages and footprints. The bundled map lacks 19 current district matches, and the nationwide catalog does not contain city-level climate coverage.
