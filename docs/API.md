# EcoSim API reference

Local base URL is `http://localhost:8000`. FastAPI serves [Swagger UI](http://localhost:8000/docs), [ReDoc](http://localhost:8000/redoc) and [OpenAPI JSON](http://localhost:8000/openapi.json).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Service reachability |
| GET | `/api/regions` | Study region catalog |
| GET | `/api/regions/{region}/baseline` | Selected baselines and all records for a region |
| GET | `/api/regions/{region}/baseline.csv` | Regional dataset download |
| POST | `/api/datasets/import` | Raw UTF-8 CSV body with `Content-Type: text/csv` |
| GET | `/api/simulations/presets` | Illustrative assumptions |
| POST | `/api/simulations` | Calculate a scenario and return its snapshot, results and insights |
| POST | `/api/simulations/comparison` | Compare chosen presets, a custom request or saved UUIDs |
| GET | `/api/scenarios` | List saved scenarios with search, filters and pagination |
| POST | `/api/scenarios` | Save a verified run. Returns 201. |
| GET | `/api/scenarios/{scenario_id}` | Retrieve a saved scenario |
| PATCH | `/api/scenarios/{scenario_id}` | Rename a scenario with `scenario_name` |
| POST | `/api/scenarios/{scenario_id}/duplicate` | Copy a stored snapshot. Returns 201. |
| DELETE | `/api/scenarios/{scenario_id}` | Delete a scenario. Returns 204. |
| GET | `/api/scenarios/{scenario_id}/reports/{format}` | Download `pdf`, `csv` or `json` from a saved snapshot |

Simulation request example:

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

Send decimal strings to preserve input precision. Decimal response fields are strings. Comparison accepts `region`, `scenarios` (any of `baseline`, `best`, `moderate`, `worst`, `custom`), optional `custom` simulation request and up to five `saved_ids`. At least one scenario or saved ID is required. Saved comparisons require compatible baseline snapshots.

To save, send a new UUID in `id`, the original simulation input in `request`, the returned `baseline_snapshot`, and `model_version` from the response's `model.version`. Reusing the ID for the same payload is safe. A changed model, baseline or conflicting payload returns 409. History filters include `search`, `region`, `year`, `sort` (`newest` or `oldest`), `limit` (1–100) and `offset`.

Simulation, history and report errors use an `error` object with `code`, `message` and `issues`. Dataset errors use FastAPI's `detail` field. Common statuses include 404 for missing resources, 409 for incompatible or incomplete baselines, 413 for oversized uploads, 415 for wrong import media type, 422 for validation, and 503 for unavailable data or storage.

See [the geographical catalog API](GEOGRAPHY.md#http-api) for nationwide administrative lists, location search and coverage statistics.

See the [environmental observation API](ENVIRONMENT.md#read-api-and-storage) for offline coverage and location observations.

For regional baseline lookup, period selection and substitute consent, see [Nationwide baseline selection](METHODOLOGY.md#using-the-api).

[Geographic and scenario comparison exports](COMPARISON.md#exports-and-api) accept the same verified comparison requests as the display endpoints.

## Nationwide analytics

| Endpoint | Result |
| --- | --- |
| `GET /api/analytics/overview` | Current geography snapshot, indexed and covered locations by official kind, counts of observations, assumptions and unavailable rows, latest source dates, most recent successful import and up to 20 observation revisions. |
| `GET /api/analytics/coverage` | Paginated coverage by `level` (`national`, `states`, `districts`, `cities`). Optional `q` matches a name, official code or canonical ID. `limit` is 1–100 and `offset` is zero-based. |
| `GET /api/analytics/coverage/{location_id}/sources` | Source series, available observation periods, quality and spatial footprint at an indexed location. |
| `GET /api/analytics/regions/{location_id}` | Regional metrics, separate historical and seasonal series, contextual indicators and saved-scenario filter IDs. |
| `GET /api/analytics/export/{format}` | CSV or JSON attachment with reviewed redistributable observations and attribution. Optional `location_id` restricts results to the exact catalog ID. |

Coverage reflects available values linked to the selected official ID in the nationwide observation store. Station and grid records count as linked observations. The regional metric cards require the appropriate area footprint. Legacy registered study baselines are displayed separately. Unknown IDs return HTTP 404. A known location without eligible export data returns an empty JSON array or CSV headers.
