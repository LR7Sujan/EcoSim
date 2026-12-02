# EcoSim deployment guide

For a classroom demonstration, use the local setup in [README.md](README.md). It includes SQLite and the bundled datasets and needs no hosting account. The configurations below prepare optional hosting. Activate them only after approving publication and any charges.

## Prepare the GitHub repository

1. Run the checks in the README. Review the staged file list with `git status --short` and `git diff --cached --stat`.
2. Include source, lockfile, docs, curated datasets, `.env.example`, `frontend/vercel.json` and `render.yaml`. Exclude the real `.env`, virtual environments, dependencies, build outputs, local database and imported observations. The supplied `.gitignore` covers the default paths. Keep custom storage paths out of Git as well.
3. Choose repository visibility and confirm third-party data reuse terms and attribution before publication. No project license is specified in this package. Choose a license before granting reuse rights for your code.
4. After approval, connect the repository to the chosen providers. The application needs no provider token in its frontend code.

## Backend on Render

Use the repository-root Blueprint `render.yaml`, or set up a Python Web Service manually with these values.

| Setting | Value |
| --- | --- |
| Root directory | Repository root |
| Python | 3.12.14 |
| Build | `python -m pip install -r backend/requirements.txt` |
| Start | `python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT --workers 1` |
| Health path | `/api/health` |
| Persistent disk | Mount at `/var/data`. The Blueprint requests 1 GB on Starter. |
| `ECOSIM_SCENARIO_DB_PATH` | `/var/data/scenarios.sqlite3` |
| `ECOSIM_GEOGRAPHY_DB_PATH` | `/var/data/geography.sqlite3` |
| `ECOSIM_ENVIRONMENT_DB_PATH` | `/var/data/environment.sqlite3` |
| `ECOSIM_IMPORT_PATH` | `/var/data/imports.json` |
| `ECOSIM_CORS_ORIGINS` | JSON array such as `["https://your-ecosim.vercel.app"]`. Use the real origin with no trailing slash. |

The Blueprint provisions a billable service and persistent disk. Review pricing before applying it. Render preserves writes under the disk mount across redeploys. An ephemeral service can run a disposable demo, but history and imports can disappear when the service restarts or redeploys. The same Uvicorn command works on a compatible Python host with a writable mounted volume. Use one instance and one worker with the current JSON import store.

For backups, use SQLite's backup facility or stop the service cleanly before copying the database. Copy `imports.json` separately. Store backups outside the service and verify restoration into a separate directory. Default local records stay under `backend/data/local/`.

The API is designed for a trusted local environment. CORS limits cross-origin browser access and provides no authentication. Anyone who can reach a public API can call the scenario and dataset write endpoints directly. For remote use, keep both surfaces behind an access boundary that covers the API, or treat the instance as a disposable demo with public test data. Never upload private datasets or personal records to a public demo.

[Render FastAPI setup](https://render.com/docs/deploy-fastapi) · [Render persistent disks](https://render.com/docs/disks)

## Frontend on Vercel

1. Import the GitHub repository and set **Root Directory** to `frontend`. Use the Vite preset, Node.js 22.x or 24.x, `npm ci` for installation, `npm run build` for the build, and `dist` as output.
2. Set `VITE_API_BASE_URL` to the backend HTTPS origin, for example `https://your-ecosim-api.onrender.com`. This value is public and embedded when the frontend builds. Rebuild after changing it.
3. Add the final Vercel origin to the backend CORS array and restart the backend as needed. Add preview origins individually if you intend to use them. If you need to deploy the backend before the frontend URL is assigned, start with `[]` and then update the array when you know the URL.
4. Keep `frontend/vercel.json` with the frontend. Its rewrites let a direct visit or refresh at `/app/simulator` and other workspace paths reach React Router.

[Vercel Vite and SPA configuration](https://vercel.com/docs/frameworks/frontend/vite)

## Full-stack on Vercel (Frontend + FastAPI)

EcoSim can also deploy both surfaces on Vercel using two linked projects from the same repository:

1. **Backend (`ecosim-backend`, Root Directory `.`)**: Uses [`api/index.py`](api/index.py), root [`requirements.txt`](requirements.txt), [`vercel.json`](vercel.json), and [`.vercelignore`](.vercelignore). When `VERCEL=1`, [`backend/app/config.py`](backend/app/config.py) initializes `geography.sqlite3` and `environment.sqlite3` from bundled JSON/JSONL seeds into `/tmp/ecosim/`. For persistent saved scenarios across cold starts, set `ECOSIM_DATABASE_URL` (or `DATABASE_URL` / `POSTGRES_URL`) to a managed PostgreSQL database and run `python -m backend.scripts.migrate_postgres`. Set `ECOSIM_ADMIN_TOKEN` to protect `POST /api/datasets/import` and configure `ECOSIM_CORS_ORIGINS` / `ECOSIM_CORS_ORIGIN_REGEX` for the frontend origin.
2. **Frontend (`ecosim`, Root Directory `frontend`)**: Uses [`frontend/vercel.json`](frontend/vercel.json) with `VITE_API_BASE_URL` set to the deployed `ecosim-backend` HTTPS origin.

> [!NOTE]
> Without `ECOSIM_DATABASE_URL`, saved scenarios and CSV imports on Vercel use `/tmp/ecosim/` and are **ephemeral** across serverless cold starts.

## Validate after an approved deployment

Check the API health URL and browser connection, then refresh a direct workspace link. Run the [demo](docs/DEMO.md), download a PDF and confirm the saved scenario reopens. Restart or redeploy the backend with the same volume and check that the scenario and a test import remain available. These provider-specific checks require a live deployment.

## Geography snapshot storage

The bundled geography snapshot initializes its own SQLite catalog on first access. Set `ECOSIM_GEOGRAPHY_DB_PATH` to a path on the persistent disk to retain manually imported geography versions. The supplied Render configuration uses `/var/data/geography.sqlite3`. Include that file in backups if you have imported additional versions.

## Nationwide data operations

The included geography, observation and map snapshots support local use without access to source providers. Keep the geography and observation databases on the persistent volume so imported versions and import history survive redeployment. Back up both SQLite catalogs, scenario history and the separate baseline import JSON before updating. Rebuild the frontend if you regenerate its map assets.

Use the [staged import and update workflow](docs/NATIONWIDE_RELEASE.md#storage-and-update-workflow) to verify new data before applying it to a classroom or hosted instance. Confirm search, coverage counts, missing-value states and a saved report after each update. The supplied PowerShell setup remains the local startup path. Phase 23 verification used local services.
