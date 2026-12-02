# EcoSim Phase 34 — Verify or reproduce the installed datasets

Use the Phase 33 checkout with its Phase 25–32 data assets. Preserve the existing databases before replacing any snapshot. The Phase 34 package contains audit artifacts and scripts.

1. Install the normal backend and frontend dependencies. Data rebuilds also need the geography, forest, climate, population and air-quality requirements. See [DATA_SYNCHRONIZATION.md](DATA_SYNCHRONIZATION.md).
2. Use the dated manifest and known geography snapshot. The active snapshot uses 2026-11-30 LGD and Census 2011. To audit it, keep `backend/data/local/india-phase25.json.gz` alongside the databases. A fresh LGD download can pick up a newer directory and is a different reproduction.
3. For inputs missing from the local cache, use the source-specific download commands in the synchronization guide. Keep `DATASET_MANIFEST.json` with the cache to check expected hashes. The baseline period is 1991–2020. Phase 32 extended only the POWER average temperature series through 2025.
4. Run the read-only audits after the imports and map refresh have completed.

```bash
python -m backend.scripts.sync_data verify
python -m backend.scripts.audit_nationwide nationwide-audit.json
python -m backend.scripts.audit_nationwide_api
python -m pytest -q
npm --prefix frontend run build
```

For browser verification, run FastAPI on port 8134 and a production frontend built with `VITE_API_BASE_URL=http://127.0.0.1:8134` on port 5134. Include the frontend origin in the local CORS configuration. With Playwright and Chromium installed, run `python -m backend.scripts.audit_map_browser`. The test reads the installed nationwide data. Use a temporary scenario database for the test server.

ERA5-Land requires a Copernicus account, accepted terms and a configured CDS token. The live CPCB refresh requires a local `ECOSIM_CPCB_API_KEY`. Some Bhuvan outputs require approval. Keep credentials and downloaded data outside version control.
