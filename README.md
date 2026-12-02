# EcoSim — Environmental and Climate Scenario Simulator

EcoSim is an educational simulator for asking how user-defined changes would affect documented environmental baselines. It includes an India-wide geographical directory, a partial nationwide observation catalog and a complete worked example for Mysuru, Karnataka. Outputs are hypothetical calculations without scientific validation for climate forecasting.

## Choose a study location

Select **Browse locations** at the top of the workspace. Choose India, drill down by state and district, or search for a city or town. For the bundled simulation example, choose **Karnataka → Mysuru → Use Mysuru**. The picker shows data availability. In Simulator, choose a baseline period and run with the available indicators. District or climate-grid alternatives require explicit acknowledgment. See [Nationwide baseline methodology](docs/METHODOLOGY.md#nationwide-baseline-selection). See [shared location selection](docs/GEOGRAPHY.md#shared-study-location).

Explore the [India Environmental Map](docs/MAP.md) for interactive boundaries, map layers and offline operation.

See [Nationwide comparison](docs/COMPARISON.md) for comparison modes, source compatibility and exports.

## Verified nationwide coverage

| Catalog layer | Bundled coverage |
| --- | --- |
| India geography | 28 states, 8 union territories and 790 current districts in the 28 November 2026 LGD snapshot |
| Historical geography | 640 Census 2011 districts and 7,931 distinct Census town codes |
| Urban administration | 5,050 LGD urban local bodies, including 12 without a usable district coverage link |
| Observations | 3,327 usable records at 678 location IDs and 21 explicit unavailable rows |
| Forest | ISFR 2021 covers India and all 36 states and union territories. The original Mysuru study also includes district forest records. |
| Climate | Nationwide catalog has one Bengaluru station and one Bengaluru grid point. The original Mysuru study includes its own station normals. |
| Interactive map | 36 state and territory shapes, 771 current district shapes, 619 historical district shapes and 164 city markers |

LGD local bodies and Census towns are separate geographic inventories. Coverage counts include station and grid records linked to catalog IDs. These do not provide full district or city climate coverage. The map and processed observations work offline while the local frontend and API are running.

See [source and license inventory](docs/NATIONWIDE_RELEASE.md#sources-and-reuse), [database schema and updates](docs/NATIONWIDE_RELEASE.md#storage-and-update-workflow), and [simulation methodology](docs/METHODOLOGY.md).

## Features and stack

- Explore the India-wide dashboard and Data Coverage page for regional indicators, source footprints, historical charts and approved dataset exports.
- Run custom scenarios or illustrative presets, compare results, and read rule-based sustainability recommendations.
- Save, rename, duplicate and delete simulations. Export saved scenarios as PDF, CSV or JSON.
- Use the responsive workspace in light or dark mode and review the methodology inside the app.

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Radix UI, Framer Motion, Lucide and Recharts |
| Backend | Python, FastAPI, Pydantic, Pandas and Decimal arithmetic |
| Persistence and exports | SQLite, JSON, CSV and ReportLab |

```text
EcoSim/
  frontend/          Vite application, UI and Vercel configuration
    src/workspace/   Dashboard, data, simulator, comparison, history and reports
  backend/
    app/             FastAPI routes, simulation engine, persistence and exports
    data/            Bundled baseline CSV and region catalog
    tests/           Backend tests
  docs/              API, datasets, methodology, architecture and demo
  render.yaml        Optional Render Blueprint
```

## Website Preview

### Landing Page

The public landing page introduces EcoSim's purpose, provides direct entry points to the **Scenario Simulator** and **Dashboard**, and includes an interactive indicator preview alongside a live backend connection check.

![EcoSim Landing Page Hero](docs/screenshots/desktop/landing-page.png)

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/landing-page-features.png" alt="EcoSim Landing Page Features Section" width="100%" />
      <br />
      <sub><strong>Platform Features:</strong> Overview of interactive modeling, verified baselines, and exportable reports.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/methodology.png" alt="EcoSim About and Methodology Page" width="100%" />
      <br />
      <sub><strong>About &amp; Methodology:</strong> Transparent formulas, Decimal arithmetic precision, and worked examples.</sub>
    </td>
  </tr>
</table>

### Environmental Dashboard

The Environmental Dashboard summarizes national India catalog coverage alongside regional baseline metrics—**average annual temperature (°C)**, **annual rainfall (mm)**, and **forest cover (%)**—for the selected study location (shown here for **Kerala**).

![EcoSim Environmental Dashboard for Kerala](docs/screenshots/desktop/environmental-dashboard.png)

### Interactive Scenario Simulator

Users can select a simulation-ready baseline (such as **Mysuru, Karnataka**), choose a target year and preset (**Best**, **Moderate**, **Worst**, or **Custom**), adjust temperature, rainfall, and forest-cover sliders with live estimates, and run API-validated calculations.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/scenario-simulator.png" alt="EcoSim Scenario Simulator Initial Interface" width="100%" />
      <br />
      <sub><strong>Initial Interface:</strong> Baseline period selection, scenario inputs, and live preview cards.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/simulation-results.png" alt="EcoSim Completed Simulation Results" width="100%" />
      <br />
      <sub><strong>Validated Results:</strong> Projected 2050 Moderate Case outcomes (26.15 °C, 718.74 mm, 16.017% forest cover) with provenance.</sub>
    </td>
  </tr>
</table>

### Nationwide Environmental Map

The interactive India Environmental Map visualizes offline LGD state/district boundaries, Census 2011 historical districts, city markers, and observation layers across India.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/india-temperature-map.png" alt="India Environmental Map Average Temperature Layer" width="100%" />
      <br />
      <sub><strong>Average Temperature (°C):</strong> 1991–2020 NASA POWER grid normals.</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/india-rainfall-map.png" alt="India Environmental Map Annual Rainfall Layer" width="100%" />
      <br />
      <sub><strong>Annual Rainfall (mm):</strong> Bundled station and grid normals.</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/india-forest-cover-map.png" alt="India Environmental Map Forest Cover Layer" width="100%" />
      <br />
      <sub><strong>Forest Cover (%):</strong> ISFR 2021 state and UT assessments.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/district-environmental-map.png" alt="India District-Level Population Density Map" width="100%" />
      <br />
      <sub><strong>District Layer:</strong> Census 2011 historical district boundaries.</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/city-environmental-map.png" alt="Maharashtra District and City Map" width="100%" />
      <br />
      <sub><strong>State &amp; City Drilldown:</strong> Maharashtra districts and city markers.</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/screenshots/desktop/nationwide-location-search.png" alt="Nationwide Location Search Picker" width="100%" />
      <br />
      <sub><strong>Location Picker:</strong> Search states, districts, and towns (e.g., Rajasthan).</sub>
    </td>
  </tr>
</table>

### Scenario Comparison

Compare the regional baseline against **Best case**, **Moderate case**, **Worst case**, and **Custom** projections side by side using a shared baseline snapshot.

![EcoSim Scenario Comparison](docs/screenshots/desktop/scenario-comparison.png)

### Environmental Data and Coverage

Inspect provenance-rich environmental records per region (shown for **Rajasthan**) alongside nationwide dataset coverage, source footprints, and import version history.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/environmental-data.png" alt="EcoSim Environmental Data for Rajasthan" width="100%" />
      <br />
      <sub><strong>Environmental Data:</strong> Sourced regional observations, units, and quality tags.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/data-coverage.png" alt="EcoSim Nationwide Data Coverage" width="100%" />
      <br />
      <sub><strong>Data Coverage:</strong> Indexed LGD/Census counts and observation freshness.</sub>
    </td>
  </tr>
</table>

### Simulation History and Reports

Saved simulations persist in SQLite for filtering, renaming, duplicating, and exporting as formatted **PDF**, **CSV**, or **JSON** reports.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/simulation-history.png" alt="EcoSim Simulation History" width="100%" />
      <br />
      <sub><strong>Simulation History:</strong> Search, filter, and manage saved scenario runs.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/desktop/reports.png" alt="EcoSim Reports Export Page" width="100%" />
      <br />
      <sub><strong>Reports:</strong> Export saved scenarios as academic PDF, CSV, or JSON.</sub>
    </td>
  </tr>
</table>

### Light and Dark Mode

The workspace supports both **Light Mode** and **Dark Mode** with persistent theme preferences and high-contrast typography, charts, and map legends.

<table>
  <tr>
    <th align="center" width="50%">Light Mode</th>
    <th align="center" width="50%">Dark Mode</th>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/light-mode/landing-page.png" alt="EcoSim Landing Page in Light Mode" width="100%" />
      <br />
      <sub>Landing Page (Light)</sub>
    </td>
    <td align="center">
      <img src="docs/screenshots/dark-mode/landing-page.png" alt="EcoSim Landing Page in Dark Mode" width="100%" />
      <br />
      <sub>Landing Page (Dark)</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/light-mode/environmental-dashboard.png" alt="EcoSim Dashboard in Light Mode" width="100%" />
      <br />
      <sub>Environmental Dashboard (Light)</sub>
    </td>
    <td align="center">
      <img src="docs/screenshots/dark-mode/environmental-dashboard.png" alt="EcoSim Dashboard in Dark Mode" width="100%" />
      <br />
      <sub>Environmental Dashboard (Dark)</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/light-mode/scenario-simulator.png" alt="EcoSim Scenario Simulator in Light Mode" width="100%" />
      <br />
      <sub>Scenario Simulator (Light)</sub>
    </td>
    <td align="center">
      <img src="docs/screenshots/dark-mode/scenario-simulator.png" alt="EcoSim Scenario Simulator in Dark Mode" width="100%" />
      <br />
      <sub>Scenario Simulator (Dark)</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/light-mode/india-forest-cover-map.png" alt="EcoSim India Map in Light Mode" width="100%" />
      <br />
      <sub>India Environmental Map (Light)</sub>
    </td>
    <td align="center">
      <img src="docs/screenshots/dark-mode/india-forest-cover-map.png" alt="EcoSim India Map in Dark Mode" width="100%" />
      <br />
      <sub>India Environmental Map (Dark)</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/light-mode/scenario-comparison.png" alt="EcoSim Scenario Comparison in Light Mode" width="100%" />
      <br />
      <sub>Scenario Comparison (Light)</sub>
    </td>
    <td align="center">
      <img src="docs/screenshots/dark-mode/scenario-comparison.png" alt="EcoSim Scenario Comparison in Dark Mode" width="100%" />
      <br />
      <sub>Scenario Comparison (Dark)</sub>
    </td>
  </tr>
</table>

### Mobile Responsive Design

EcoSim adapts cleanly to mobile viewports (`390 × 844`), stacking controls, cards, and maps with an accessible slide-over navigation drawer.

<table>
  <tr>
    <td align="center" width="20%">
      <img src="docs/screenshots/mobile/mobile-landing-page.png" alt="EcoSim Mobile Landing Page" width="100%" />
      <br />
      <sub>Landing Page</sub>
    </td>
    <td align="center" width="20%">
      <img src="docs/screenshots/mobile/mobile-navigation-drawer.png" alt="EcoSim Mobile Navigation Drawer" width="100%" />
      <br />
      <sub>Navigation Drawer</sub>
    </td>
    <td align="center" width="20%">
      <img src="docs/screenshots/mobile/mobile-dashboard.png" alt="EcoSim Mobile Dashboard" width="100%" />
      <br />
      <sub>Dashboard</sub>
    </td>
    <td align="center" width="20%">
      <img src="docs/screenshots/mobile/mobile-scenario-simulator.png" alt="EcoSim Mobile Scenario Simulator" width="100%" />
      <br />
      <sub>Simulator</sub>
    </td>
    <td align="center" width="20%">
      <img src="docs/screenshots/mobile/mobile-environmental-map.png" alt="EcoSim Mobile Environmental Map" width="100%" />
      <br />
      <sub>India Map</sub>
    </td>
  </tr>
</table>

## Documentation

- [India geography catalog](docs/GEOGRAPHY.md) and [environmental observation pipeline](docs/ENVIRONMENT.md)
- [User guide](USER_GUIDE.md) and [four-minute demonstration](docs/DEMO.md)
- [API reference](docs/API.md), [datasets](docs/DATASETS.md), [methodology](docs/METHODOLOGY.md) and [architecture](docs/ARCHITECTURE.md)
- [Deployment guide](DEPLOYMENT_GUIDE.md), [test report](TEST_REPORT.md) and [development progress](DEVELOPMENT_PROGRESS.md)

## Windows PowerShell setup

Install Node.js 22.12+ (or a newer LTS release) and Python 3.12. Run the following from the project root:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
npm.cmd --prefix frontend ci
```

If Windows has Python 3.12 but no `py` launcher, run `python -m venv .venv` instead. The commands use the virtual environment's executable directly, so activation and execution-policy changes are unnecessary.

### Start the backend in terminal 1

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

### Start the frontend in terminal 2

```powershell
npm.cmd --prefix frontend run dev
```

### Verify

1. Open [EcoSim](http://localhost:5173/) and scroll to **Backend connection** in the footer. Confirm that it shows **API connected**.
2. Open [the health endpoint](http://localhost:8000/api/health) and confirm that it returns `{"status":"ok","service":"ecosim-api"}`.
3. Open **API docs** from EcoSim and confirm that Swagger lists `GET /api/health`.
4. Stop the backend with Ctrl+C and select **Check again** in EcoSim. Expect **API unavailable**. Restart the backend and select **Check again**. Expect **API connected**.
5. Use the landing-page **Dashboard preview** and choose a different indicator. Confirm that its description and unit update. Use Tab to focus the selector and the arrow keys to change indicators.
6. Select **Start Simulation** to open the simulator. **Explore Dashboard** opens the live dashboard.
7. At a mobile viewport (for example, 375 px wide), open the navigation menu and follow a section link. Confirm that the menu closes. Reopen it and press Escape to confirm focus returns to the menu button.
8. Enable reduced motion in system settings or DevTools. Refresh and confirm the content appears without entrance animations and section links jump directly.

### Verify the workspace

1. Select **Open workspace** on the landing page or open [the workspace](http://localhost:5173/app/dashboard). Navigate through all seven entries and check that the selected entry, breadcrumb and page title agree.
2. Collapse and expand the desktop sidebar. At 375 px, open the drawer, select a page, and confirm the drawer closes. Reopen it and press Escape.
3. Switch to dark mode from the header and reload. Confirm the preference persists, then switch back to light mode.
4. Open **Design system** using the sliders icon in the header. Try the text input and slider, open the modal, press Escape, show and dismiss a notification, and recover from the example error.
5. Open an unknown workspace path such as `/app/missing` and use **Back to dashboard**.

When hosting the Vite build, configure the static host to serve `index.html` for client-side routes such as `/app/reports`.

### Verify the analytics dashboard

1. Open [Dashboard](http://localhost:5173/app/dashboard) with the Vite and FastAPI services running. Check the selected region, observation periods, dataset quality and three baseline cards.
2. Open **View exact chart values** under **Forest cover** and compare the assessment values with **View environmental data**. The bundled climate normals do not contain a temperature or rainfall year-by-year series, so those panels explain why a chart is unavailable.
3. Confirm **Quick Start Simulation** opens the simulator route. The dashboard lists the three most recently saved runs.
4. Test at a narrow viewport and switch to dark mode. With reduced motion enabled, the baseline values appear immediately. If the API is stopped, refresh the dashboard, restart the API and select **Try again**.

### Verify the interactive scenario simulator

1. Open [Scenario Simulator](http://localhost:5173/app/simulator) with both services running. Select a study region, enter a name and choose 2030, 2040, 2050, or enter a custom future year.
2. Select each preset and check that the sliders and number fields update together. Edit an assumption to switch to **Custom scenario**. The form accepts changes in increments of 0.1. The year labels the scenario.
3. Check the **Live preview**, then use **Run Simulation**. The API response controls the final values, source details, model limitations and baseline-to-projection changes.
4. Use **Compare Results** to open separate temperature, rainfall and forest cover charts. **Reset** clears the form and current results. **Save Scenario** stores the displayed run and offers a link to open it.
5. Repeat at a mobile width. The settings should appear first, followed by the live preview and results. With reduced motion enabled, result values appear without counting animation.

### Verify scenario comparison

1. Open [Scenario Comparison](http://localhost:5173/app/comparison) and select a study region. Toggle Baseline, Best case, Moderate case and Worst case. Removing Baseline hides its standalone card and table rows. It stays the reference for changes and grouped bars.
2. Run a **Custom scenario** in the simulator, then select **Open Scenario Comparison**. The latest successful custom run travels across workspace navigation for this visit. Reloading or resetting the simulator clears it. Its assumptions are reevaluated with the same freshly loaded baseline as the presets. Open **Saved scenarios** or select saved rows in **Simulation History** to compare them.
3. Compare the charts and table. Each chart uses its own unit. Observation periods and quality are shown for each baseline indicator. The presets have no target year, while a custom scenario keeps its target year label.
4. Export the CSV and compare the numbers with the table. The file includes the backend's decimal values, assumptions, differences and baseline provenance. **Reset Comparison** returns to the default region and selection.

The comparison UI sends `POST /api/simulations/comparison` with a `region`, a list of selected `scenarios`, and the simulator request as `custom` when selected. The API reads one baseline snapshot. It returns validated columns and an issue for any individual scenario with an out-of-range projection.

### Verify the environmental insights

1. Run a scenario in the simulator and scroll to **Environmental insights**. Open **Why this matters** for an indicator and **Why it was suggested** under an action.
2. Switch from the Best case to the Worst case and run again. Lower rainfall adds water conservation and sustainable irrigation. Lower forest cover adds afforestation.
3. Open Scenario Comparison and change **Scenario to interpret**. The Baseline option shows no changes and suggests no actions.

The simulation response includes an `insights` object. The comparison endpoint returns it in each validated column. The `directional-insights-v1` rules use the sign of the unrounded baseline-to-scenario difference. Each rule ID identifies the indicator and direction, and `triggered_by` lists the rules behind each action. Zero changes add no actions. Changes of different sizes in the same direction get the same rule. These are educational discussion prompts, with no estimates of impact severity or confidence.

### Verify Simulation History

1. Run a scenario and select **Save Scenario**, then **Open Saved Scenario**. Stop and restart the backend. The same history link should show the same values, sources and model version.
2. On [Simulation History](http://localhost:5173/app/history), search by name, filter by region and year, and change date order. Select **Apply filters** to run the search.
3. Use the row actions to rename or duplicate a run. Delete asks for confirmation. Only confirm deletion on a test copy or a run you intend to remove.
4. Select saved runs from the same region and choose **Compare selected**. The comparison uses their original stored baseline. Saved runs with different snapshots or model versions must be compared separately. Eligible current presets are evaluated using the shared saved baseline.
5. Return to the dashboard and check **Recent scenarios**.

SQLite initializes on the first storage request. The default file is `backend/data/local/scenarios.sqlite3`. Set `ECOSIM_SCENARIO_DB_PATH` to an alternative path when needed. The file stores UUIDs, UTC creation timestamps, and simulation payloads containing assumptions, results, insights, source records and model metadata. Rename changes the displayed name. Duplicate creates a new ID and timestamp from the stored snapshot. Saving verifies the displayed baseline and model against the current backend. If either changed between run and save, rerun before saving. Once saved, a record can be opened without querying the baseline dataset.

| Method | Scenario storage endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/scenarios` | List and search using `search`, `region`, `year`, `sort`, `limit` and `offset` |
| POST | `/api/scenarios` | Save using a client UUID, original simulation request, baseline snapshot and model version. Retrying an identical save keeps one record |
| GET | `/api/scenarios/{id}` | Read a saved run |
| PATCH | `/api/scenarios/{id}` | Rename with `scenario_name` |
| POST | `/api/scenarios/{id}/duplicate` | Copy a saved run |
| DELETE | `/api/scenarios/{id}` | Delete a saved run |

The comparison endpoint accepts optional `saved_ids`. The application is intended for local use and does not require an account.

### Verify report downloads

1. Save a simulation and open [Reports](http://localhost:5173/app/reports). You can also choose **Export report** from an open saved run.
2. Select a saved scenario and download PDF, CSV and JSON. Compare the scenario name, target year, baseline values, projected values and changes with the saved run.
3. Check the PDF for numbered pages, readable tables, source links and observation periods. The PDF labels hypothetical scenarios and flags demonstration records as illustrative.
4. Open the CSV as UTF-8 and the JSON in a text editor. The CSV has one row per indicator with full decimal values. The JSON includes the entire saved record inside `scenario`, plus export metadata. CSV text that could be interpreted as a spreadsheet formula is escaped.

Download API: `GET /api/scenarios/{id}/reports/{format}`. Formats are `pdf`, `csv` and `json`. Reports read the saved snapshot from SQLite and never recalculate it from current datasets.

### Verify About and Methodology

Open [About and Methodology](http://localhost:5173/app/methodology) from the workspace navigation. Use the section links to move between the project overview, source records, model example, architecture, and limitations. On mobile the six workflow steps read from top to bottom. The animation respects reduced-motion settings.

The worked example uses the bundled Mysuru baselines and Moderate case. With those inputs, the simulator returns 26.15 °C, 718.74 mm, and 16.017% forest cover. The model applies user-defined assumptions for learning.

### Verify Environmental Data

1. Open [Environmental Data](http://localhost:5173/app/data) and select **Mysuru, Karnataka**. Compare the three baseline cards with the dataset table and follow the original source links.
2. Check that the forest-cover chart shows the 2017, 2019 and 2021 district assessments. The station climate normal spans 1981–2010 and appears as baseline values.
3. Export the CSV, then import the same file. The app reports that it matches existing records. Import a file with a missing header or invalid unit to see the validation message.
4. To test a new row, use the demonstration example below. It appears in the table with a **Demonstration** badge and does not change the curated baseline or appear in the chart.

### Run checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run preview
```

The production files are in `frontend/dist`. The local preview uses [port 4173](http://localhost:4173/) and requires the running API on port 8000. Stop the preview with Ctrl+C.

## Local configuration

Both apps read the root `.env`. `VITE_API_BASE_URL` is a browser-visible base URL with no endpoint suffix. `ECOSIM_CORS_ORIGINS` is a JSON array of exact frontend origins, including scheme and port. The defaults permit the Vite development and preview ports on localhost and 127.0.0.1. Restart both servers after changing the file. Keep credentials out of `VITE_` variables.

| Variable | Default or template value | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Public API origin, embedded at frontend build time |
| `ECOSIM_CORS_ORIGINS` | Localhost and 127.0.0.1 on ports 5173 and 4173 | Exact allowed browser origins |
| `ECOSIM_SCENARIO_DB_PATH` | `backend/data/local/scenarios.sqlite3` | Saved scenarios |
| `ECOSIM_GEOGRAPHY_DB_PATH` | `backend/data/local/geography.sqlite3` | Versioned geography catalog |
| `ECOSIM_ENVIRONMENT_DB_PATH` | `backend/data/local/environment.sqlite3` | Environmental observations and import log |
| `ECOSIM_BASELINE_AREA_PARTITIONS` | Unset | Optional reviewed area partition manifest |
| `ECOSIM_IMPORT_PATH` | `backend/data/local/imports.json` | Imported observations |

Local operation requires no hosting account or paid service. Relative override paths are resolved from the backend process's working directory.

See [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) for architecture and [DEVELOPMENT_PROGRESS.md](DEVELOPMENT_PROGRESS.md) for the phase checklist.

## Original Mysuru study sources

| Indicator | Bundled baseline | Basis |
| --- | --- | --- |
| Average annual temperature proxy | 24.65 °C | EcoSim midpoint of the IMD Mysuru station's published annual mean daily minimum (19.1 °C) and maximum (30.2 °C), 1981–2010 |
| Annual rainfall normal | 798.6 mm | IMD Mysuru station, mean annual total for 1981–2010 |
| Forest cover | 16.86% | Forest Survey of India, Mysuru district share of geographical area, 2021 assessment |

[IMD Mysuru climatological table](https://city.imd.gov.in/citywx/extreme/SEP/mysuru2.htm) · [FSI 2017 Karnataka assessment](https://fsi.nic.in/isfr2017/karnataka-isfr-2017.pdf) · [FSI 2019 Karnataka assessment](https://fsi.nic.in/isfr19/vol2/isfr-2019-vol-ii-karnataka.pdf#page=4) · [FSI 2021 Karnataka assessment, Table 13.12.3](https://fsi.nic.in/uploads/documents/application-attach_168.pdf)

The temperature figure is a proxy from published summary values. Station climatology and district forest cover use different geographical coverage and time periods. Forest cover years are assessment editions. The dashboard baseline uses the most recent bundled curated assessment for a given indicator.

### CSV format and local storage

The required headers are `region,indicator,value,unit,observation_period,source,data_quality,notes`. Optional headers are `source_url,scope`. Use UTF-8, a catalog region ID, the units `°C`, `mm` or `%` for `temperature`, `rainfall` or `forest_cover`, and `YYYY` or `YYYY-YYYY` for sourced observations. Notes may be blank. Demonstration records use `N/A` for observation period.

```csv
region,indicator,value,unit,observation_period,source,data_quality,notes
mysuru,temperature,25,°C,N/A,EcoSim demonstration,demonstration,Illustrative value
mysuru,rainfall,800,mm,N/A,EcoSim demonstration,demonstration,Illustrative value
mysuru,forest_cover,30,%,N/A,EcoSim demonstration,demonstration,Illustrative value
```

Uploads accept at most 1 MiB and 5,000 records. A file with an invalid row is rejected as a batch. Imports preserve curated rows and mark other source claims as unverified. The record key is region, indicator and period. Reimporting the same row has no effect. Changing a previously imported row updates that row.

Imports persist in `backend/data/local/imports.json`. Set `ECOSIM_IMPORT_PATH` in `.env` to use another file. This local implementation coordinates writes within one backend process. To add a region, extend `backend/data/regions.json` with an ID, name, state and country, then import its observations or add independently reviewed source records to `baselines.csv`.

| Method | API path | Result |
| --- | --- | --- |
| GET | `/api/regions` | Region catalog |
| GET | `/api/regions/{region}/baseline` | Selected baselines and all regional records |
| GET | `/api/regions/{region}/baseline.csv` | Regional CSV export |
| POST | `/api/datasets/import` | Imports a raw UTF-8 CSV body with `Content-Type: text/csv` |

## Simulation API and model limitations

Start the backend and open [FastAPI documentation](http://localhost:8000/docs).

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/simulations` | Run a scenario against the selected region’s baseline |
| GET | `/api/simulations/presets` | Retrieve the three illustrative assumption sets |

Example request body for the Mysuru baseline:

```json
{
  "region": "mysuru",
  "scenario_name": "Classroom exercise",
  "target_year": 2050,
  "temperature_change_c": "1.5",
  "rainfall_change_percent": "-10",
  "forest_cover_change_percent": "-15"
}
```

The API accepts decimal strings or JSON numbers for changes, up to 24 digits total and 12 decimal places. Use decimal strings when every input digit needs to survive JSON parsing. The target year is a four-digit JSON integer and acts as a scenario label. Decimal results are serialized as strings so clients can choose how to format them.

### Calculation methodology

| Indicator | Formula | Unit of signed absolute change |
| --- | --- | --- |
| Temperature | Baseline + change in degrees Celsius | °C |
| Rainfall | Baseline × (1 + relative change / 100) | mm |
| Forest cover | Baseline × (1 + relative change / 100) | Percentage points |

Absolute change is projected minus baseline. Relative change is absolute change divided by baseline, multiplied by 100. It is `null` when the reference is zero. A percentage change in a Celsius reading is only an arithmetic ratio because the Celsius zero is arbitrary.

The requested illustrative test uses 25 °C, 800 mm and 30% forest cover as inputs. The example changes yield 26.5 °C, 720 mm and 25.5% forest cover. The forest cover reduction is 4.5 percentage points, or 15% relative to its illustrative baseline. API calls for Mysuru use the loaded Mysuru records.

Calculations use Decimal with 64 significant digits of working precision and no intermediate display rounding. A nonterminating relative difference is rounded at that working precision. Rainfall and forest cover changes below −100% are rejected. A projected forest cover outside 0–100% is rejected rather than clipped.

The response includes the assumptions, results, formula version, and a copy of each baseline record with its value, source, quality, period and coverage. Each indicator is adjusted independently. The model does not estimate interactions, uncertainty, or how conditions evolve over time. Presets are illustrative assumptions.

API errors include `error.code`, `error.message` and an `error.issues` list. Unknown regions return 404, incomplete baselines 409, invalid requests or projections 422, and unavailable datasets 503. The reusable Python comparison service compares two results with the same baseline snapshot and calculates the candidate minus the reference. The simulator displays baseline-versus-projection charts for each indicator.
