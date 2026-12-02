# India geographical catalog

The Environmental Data page includes an India directory with national coverage counts and paginated search. The geography catalog uses a separate SQLite file at `backend/data/local/geography.sqlite3`. It initializes from the bundled snapshot on first use. The existing simulation region IDs, environmental observations and saved scenario snapshots remain compatible.

## Source layers

| Layer | Publisher and reference | Vintage |
| --- | --- | --- |
| States, union territories, districts, urban local bodies and urban coverage | [Ministry of Panchayati Raj Local Government Directory](https://lgdirectory.gov.in/), obtained from a [dated archive of official LGD exports](https://ramseraph.github.io/opendata/lgd/) | 28 November 2026 extraction |
| Census geography and statutory town codes | [Office of the Registrar General and Census Commissioner, PC11_TV_DIR](https://censusindia.gov.in/nada/index.php/catalog/42648) | 2011 Census. Catalog entry dated 29 June 2022. |

LGD urban local bodies are governing entities. They can cover multiple districts and can overlap Census settlements. The records remain independently discoverable by source-qualified IDs, so their counts cannot be summed into a count of unique settlements.

Historic district and town memberships retain their Census vintage. A district listing includes historical towns only where LGD provides an unambiguous Census district code match. Such a code match identifies a related district, without asserting that boundaries are identical. Urban-body membership uses LGD's coverage records and can list the same body under several districts. Missing links remain missing. Names are indexed alongside source aliases. The snapshot currently contains no verified coordinates.

## Import and version history

Run from the repository root. In Windows PowerShell, use `.\.venv\Scripts\python.exe` in place of `python`.

```text
python -m pip install -r backend/requirements-geography.txt
python -m backend.scripts.fetch_geography ./geography-input
python -m backend.scripts.import_geography --lgd ./geography-input --census ./geography-input/census-codes.xlsx --snapshot ./india-new.json
python -m backend.scripts.import_geography --snapshot ./india-new.json --database backend/data/local/geography.sqlite3
```

The fetch uses the archive's latest manifest, so a future fetch can differ from the bundled snapshot. The build checks LGD artifact checksums and row counts. The normalized snapshot includes its input metadata and fingerprint. Reimporting identical data under the same version is a no-op. Reusing a version ID with different contents is rejected. A successful new import activates that snapshot atomically and retains earlier snapshots. The catalog schema is migrated using SQLite's schema version. Keep raw downloads, generated snapshots under review, and local database files out of Git unless you intend to publish them.

## HTTP API

Paths are relative to `/api/geography`. Use optional `version` to read a specific imported snapshot. Paginated lists return `version`, `total`, and `items`. Use `limit` (1–100) and `offset` to browse.

| Path | Contents |
| --- | --- |
| `GET /states` | All states and union territories |
| `GET /states/{state_id}/districts` | Current districts under a state or union territory |
| `GET /districts/{district_id}/cities` | Urban bodies with official coverage and related historical towns |
| `GET /search?q=mys` | Case-insensitive name or alias prefix search, or an exact qualified ID |
| `GET /locations/{location_id}` | Place details, source ID, aliases, dated administrative relationships, and optional coordinates |
| `GET /coverage` | Counts by kind, data sources, snapshot version and missing-data statistics |

The `india` country record supports national geography coverage reporting. National environmental scenarios require a separately sourced baseline. Phase 16 retains the existing Mysuru environmental baseline and does not use it for other locations.

### Snapshot accounting

The LGD archive contains 28 states, 8 union territories, 790 districts and 5,050 urban local bodies. The 2011 Census code directory contains 640 historical districts and 7,931 distinct town codes, including 4,041 statutory towns and 3,890 Census town codes. Census town designations appear on 3,894 source rows. Four codes repeat on split-place rows, leaving 3,890 unique Census town codes. The importer merges those rows by code and retains distinct reported district memberships. Census towns are identified by the directory's `(CT)` designation in the village code range. The catalog retains historical memberships and does not assign a current district when the crosswalk is ambiguous or absent.

The LGD snapshot includes 26 urban bodies linked to multiple districts. It contains 12 urban bodies without a usable district coverage link and 62 raw coverage rows whose codes do not resolve to entities in the paired LGD tables. There are 152 current districts without an unambiguous Census district crosswalk. No coordinates were supplied for the bundled locations. Coverage and source dates are exposed by the API.

## Shared study location

Use **Browse locations** in Dashboard, Simulator, Environmental Data, Comparison or Reports. Select India directly, browse a state or union territory and then a district, or search cities nationwide. Choose **Use [location]** at a state or district to select that level without drilling down. Recent places and favorites are stored in this browser. Clear selection removes the active place while keeping shortcuts.

Search and dependent menus request 15 results per page. City suggestions include parent names and stable IDs to distinguish duplicate places. The picker shows catalog observations independently of simulation availability. The nationwide simulator supports partial baselines and explicitly acknowledged regional substitutes. The original registered study can supply a complete baseline. New baseline sets can use their official geography IDs in `backend/data/regions.json` and `backend/data/baselines.csv`. The bundled Mysuru district maps to the existing `mysuru` scenario key. India and other locations remain browseable while their simulation baselines are incomplete.

Comparison and Reports default to the shared location. Direct links to saved scenarios still open the referenced results. Choosing a different study location on those pages clears the link override. The availability endpoint `GET /api/geography/locations/{location_id}/availability` reports the scenario region ID, missing baseline inputs and observation count. Search accepts optional `scope=states` or `scope=cities`.
