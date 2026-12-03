# EcoSim project context

## Objective

Build an educational web application that explores possible environmental changes under user-defined assumptions using documented baseline climate data and environmental indicators. Scenario results show their baseline, assumptions, units, limitations and data provenance. Never fabricate environmental observations or scientific forecasts.

## Architecture and stack

| Area | Technology and role |
| --- | --- |
| Web | React, TypeScript and Vite |
| Interface | Tailwind CSS, shadcn/ui component conventions, Framer Motion and Lucide React |
| Charts | Recharts for the Environmental Data and analytics dashboard charts |
| HTTP API | Python and FastAPI, with explicit allowed frontend origins and a configuration model |
| Data processing | Pandas for CSV numeric validation and serialization, with NumPy installed as a Pandas dependency |
| Persistence | Python's standard-library SQLite driver for saved scenario history |
| Reports | ReportLab for academic scenario reports, alongside CSV and JSON exports |

`frontend/src/lib/api.ts` owns browser-to-API requests. `frontend/src/components/ui/` holds reusable controls. `backend/app/config.py` loads configuration, and `backend/app/main.py` creates the FastAPI app. The browser calls `GET /api/health` directly so local startup exercises the real CORS configuration. The health endpoint verifies API availability. A shared root environment file configures local development.

The public landing page lives at `/`. `frontend/src/Routes.tsx` defines the internal routes under `/app`, and `frontend/src/workspace/WorkspaceShell.tsx` provides shared navigation and the page frame. Workspace theme preferences are stored in the browser. The design system route demonstrates shared controls without creating simulation data.

Phase 4 adds the regional dataset catalog and reviewed baseline records under `backend/data/`. FastAPI serves the catalog, baseline selections, CSV exports and local CSV imports. The Environmental Data page displays each record’s period, coverage, quality, and source, and charts only reviewed, comparable observations. Local imports are stored separately from curated records.

Phase 5 loads the same region catalog and baselines on the analytics dashboard. It shares the annual series selection and chart renderer with Environmental Data. Each chart requires two distinct verified years for the same indicator, unit and coverage. A baseline may still be shown when no historical series exists.

Phase 6 provides the Python simulation engine and FastAPI endpoints under `/api/simulations`. Each run uses the region's loaded baselines and returns the copied records, assumptions, decimal results and model metadata. A Python comparison service compares runs on a shared baseline. Target years label user-defined scenarios.

Phase 7 connects the Scenario Simulator workspace route to the Phase 6 API and Phase 4 baseline loader. Live estimates are calculated in the browser for feedback. Validated results, provenance and model limitations come from the backend response. Comparison charts show the baseline and projection within the current run. Phase 10 adds persistent scenario storage.

Phase 8 adds a dedicated Scenario Comparison route. The backend uses one snapshot to calculate all selected scenarios via the same Decimal engine. The simulator shares the latest custom request through workspace memory. Comparison columns identify whether a result comes from the baseline, a preset, a custom run or a saved record.

Phase 9 interprets validated results in `backend/app/interpretation.py`. Directional rules select status labels, conditional explanations and potential sustainability actions. The simulator and comparison pages display the returned rule results, and each recommendation records which rules triggered it.

Phase 10 adds SQLite-backed scenario history. The save endpoint verifies the scenario's baseline and model before storing the authoritative simulation response. Saved runs preserve source records, results and insights. Comparison uses the original snapshot when saved runs are included and rejects incompatible snapshots.

Phase 11 generates PDF, CSV and JSON exports from saved SQLite records. The Reports page selects a saved simulation and sends a download request to FastAPI. Source records, assumptions, formulas, results, and insights come from the stored snapshot.

Phase 12 adds the academic About and Methodology page. The page documents the implemented application, identifies the bundled source records, and walks through the Moderate case with the same formulas as the simulation engine. The worked example stays tied to the bundled baseline so the calculation is reproducible.

## Development rules

- Work phase by phase. Inspect existing files before changes and preserve working behavior.
- Keep code modular and complete each feature through its normal entry point.
- Prefer maintainable implementations and freely available dependencies. Avoid paid API requirements.
- Make the interface responsive, keyboard accessible and respectful of reduced-motion preferences.
- Show source provenance for observations and label model assumptions and uncertainty clearly.
- Execute tests before marking a phase complete and record actual results.

## Release documentation

Phase 13 refined the frontend design and verified the workspace across viewport sizes and themes. Phase 14 added regression coverage for malformed datasets, SQLite pagination and unchanged region selections. Phase 15 prepares a local academic release and optional hosting configuration.

See the [architecture](docs/ARCHITECTURE.md), [API reference](docs/API.md), [dataset notes](docs/DATASETS.md), [model methodology](docs/METHODOLOGY.md), and [deployment guide](DEPLOYMENT_GUIDE.md). Saved runs and imported records use separate local files. Hosted persistence requires both file paths to point to a writable persistent volume. External publication and hosting require the project owner's approval.

## Nationwide geography

Phase 16 adds a versioned India geography catalog with stable LGD and Census identities, source metadata and administrative relationships. It stores its own SQLite data, independently of the scenario database. Environmental Data exposes national coverage and place search. The existing simulation catalog still describes regions with available environmental observations. Geographic inclusion alone does not supply a simulation baseline. See [Geographical catalog](docs/GEOGRAPHY.md).

## Environmental observations

Phase 17 adds a provenance-rich environmental observation store keyed to official geography IDs. The India location directory can display it offline from a bundled processed snapshot. Station/grid series, state assessments and historical Census districts retain their source footprint and observation period. The scenario engine continues to use its explicit, separate baseline catalog. See [Environmental data pipeline](docs/ENVIRONMENT.md).

## Shared location selection

Phase 18 uses official geography IDs in one browser-persisted workspace location picker. The availability API checks the exact location for imported environmental records and looks up the simulation baseline separately. Existing Mysuru scenario IDs stay compatible through one backend mapping. New baseline registrations can use the national, state, district or town ID directly.

Phase 20 links the observation store to the regional simulation resolver. Model v2 supports exact periods, partial runs, acknowledged substitutes and optional aggregation over reviewed area partitions. The original v1 study and the mathematical formulas remain available. See [Nationwide baseline selection](docs/METHODOLOGY.md#nationwide-baseline-selection).

## Nationwide analytics dashboard

Phase 22 reads the geography and nationwide observation stores through `/api/analytics`. The dashboard separates indexed coverage from regional metrics and presents station and grid series with their original spatial scope. The coverage route exposes observation sources, period gaps and import revisions. The existing legacy study baseline and saved history remain available. See [analytics data rules](docs/ENVIRONMENT.md#analytics-and-export).

## Nationwide release and performance

Phase 23 audits the integrated geography, observation, simulation, reporting and web workflows. The geography database resolves aliases through its prefix index and fetches a page’s ancestors in one indexed traversal. Pinned search versions can be cached. The analytics service reuses immutable catalog rows by active version and reads observation counts and values live. The frontend loads dashboard chart bundles only when required and loads local map boundaries by layer. Geographic sources have different vintages and footprints. Preserve the official codes, provenance, unavailable indicators and saved baseline snapshots when updating data. See the [nationwide release reference](docs/NATIONWIDE_RELEASE.md).


## Design & UI/UX Standards

EcoSim follows a restrained, scientific-analytics product aesthetic (inspired by tools like Linear, Stripe Dashboard, Vercel Dashboard, ArcGIS, and Climate Data Store) while preserving its own emerald and forest-green identity across light and dark themes:

- **Visual restraint**: Avoid generic AI aesthetics—no excessive rounded/nested cards, glowing borders, unnecessary glassmorphism, decorative floating elements, excessive pill badges, or purple/blue gradients.
- **Typography & data**: Use Inter with consistent heading hierarchy, readable contrast, tabular numbers (`tabular-nums`) for all environmental statistics, clear units, and observation periods.
- **Motion**: Use purposeful, fast transitions (page/chart transitions, sidebar expansion, loading skeletons, numerical updates) and always respect `prefers-reduced-motion`.
- **Copy & honesty**: Use concise, descriptive interface text without marketing buzzwords; never fabricate environmental values or fake loading/API states, and handle genuinely missing data transparently.
- **Functional quality**: Every visible control must work across desktop, tablet, and mobile with full keyboard accessibility.
