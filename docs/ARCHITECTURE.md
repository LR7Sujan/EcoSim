# System architecture

```mermaid
flowchart LR
    Browser["React workspace"] -->|"JSON requests and downloads"| API["FastAPI routes"]
    API --> Engine["Decimal engine and insight rules"]
    API --> Data["Dataset store · CSV and JSON"]
    API --> History["Scenario store · SQLite"]
    API --> Reports["ReportLab, CSV and JSON"]
    Reports -->|"Read saved snapshot"| History
```

| Responsibility | Implementation |
| --- | --- |
| Routing and navigation | `frontend/src/Routes.tsx` and `WorkspaceShell.tsx` |
| API origin | `frontend/src/lib/api.ts` reads the Vite build-time environment |
| HTTP and CORS | `backend/app/main.py` registers FastAPI routes and applies exact origin settings |
| Dataset validation | `datasets.py` uses CSV parsing, Pandas numeric conversion and typed records |
| Calculation and insights | `simulation.py`, `comparison.py` and `interpretation.py` |
| Saved results | `scenario_store.py` uses parameterized SQLite queries |
| Exports | `backend/app/reports/` renders from the saved payload |

The simulator preview provides local feedback. The API response supplies authoritative calculated results. The backend revalidates a run at save time, then persists its assumptions, results, dataset snapshot and model version. Reopening a run or downloading a report uses the stored payload. Imported observations are written to a separate JSON file. See [deployment storage settings](../DEPLOYMENT_GUIDE.md) for hosted environments.
