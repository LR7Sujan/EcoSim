# Simulation methodology

EcoSim calculates hypothetical outcomes from a snapshot of the selected region. The legacy study uses `baseline-adjustment-v1`, and the nationwide resolver uses `baseline-adjustment-v2`. The target year is a scenario label.

| Indicator | Formula | Unit of signed absolute change |
| --- | --- | --- |
| Temperature | Baseline + change in degrees Celsius | °C |
| Rainfall | Baseline × (1 + relative change / 100) | mm |
| Forest cover | Baseline × (1 + relative change / 100) | Percentage points |

Absolute change is projected minus baseline. Relative change is absolute change divided by baseline, multiplied by 100. It is `null` when the reference is zero. A percentage change in a Celsius reading is only an arithmetic ratio because the Celsius zero is arbitrary.

The requested illustrative test uses 25 °C, 800 mm and 30% forest cover as inputs. The example changes yield 26.5 °C, 720 mm and 25.5% forest cover. The forest cover reduction is 4.5 percentage points, or 15% relative to its illustrative baseline. API calls for Mysuru use the loaded Mysuru records.

Calculations use Decimal with 64 significant digits of working precision and no intermediate display rounding. A nonterminating relative difference is rounded at that working precision. Rainfall and forest cover changes below −100% are rejected. A projected forest cover outside 0–100% is rejected rather than clipped.

The response includes the assumptions, results, formula version, and a copy of each baseline record with its value, source, quality, period and coverage. Each indicator is adjusted independently. The model does not estimate interactions, uncertainty, or how conditions evolve over time. Presets are illustrative assumptions.

## Worked Mysuru example

| Indicator | Baseline | Assumption | Result |
| --- | --- | --- | --- |
| Temperature proxy | 24.65 °C | +1.5 °C | 26.15 °C |
| Annual rainfall normal | 798.6 mm | −10% | 718.74 mm |
| Forest cover | 16.86% | −15% | 14.331% |

Forest cover changes by −2.529 percentage points. The sustainability interpretation uses the direction of calculated changes to select conditional text and suggestions. It supplies no probability, confidence interval or risk score. EcoSim has no scientific validation for climate forecasting.

## Nationwide baseline selection

Model `baseline-adjustment-v2` preserves the three original formulas. The target year and name label a user-defined hypothetical scenario. AQI, population density and other indicators remain contextual observations.

- Select India, a state or union territory, a district, or a Census town or urban body. The engine joins observations by the official location ID and retains the geography catalog version.
- Selecting an observation period restricts every indicator to that exact year or normal period. The recommended setting selects records per indicator from their published periods. At equal quality, it prefers 1991–2020 for climate and the latest ending year otherwise. Annual rainfall is an annual total or normal. Monthly rainfall, daily extrema, and forest area are outside the simulation formulas.
- Only usable observations with compatible units, bounds and evidence enter regional simulations. Area records must match the target footprint. A point measurement linked to a district stays a point. Imported unverified, demonstration and user-assumption values do not qualify as regional observations. An exact city observation must cover the city, and a country observation must cover the national footprint.
- When some indicators lack a usable baseline, the engine returns only the available outcomes and lists what was omitted. A run needs at least one available indicator. Recommendations use only the calculated indicators.
- The simulator may offer a documented district or gridded series for a city. The user chooses one series and acknowledges its scope. A substitute can fill missing inputs for the requested period and cannot replace an exact-footprint observation. It keeps its origin, method, spatial resolution and source in the saved snapshot. Selecting a new source or period clears acknowledgment.

The original Mysuru mixed-scope study remains available as the named legacy baseline under model v1. Its station climate values and district forest cover are identified separately. The district-only mode excludes station data unless the user selects and acknowledges it.

### Area-weighted aggregation

The optional reviewed partition manifest enables aggregation from a complete set of non-overlapping, coverage-matched administrative children. Provide its path via `ECOSIM_BASELINE_AREA_PARTITIONS`. Each JSON record must specify `location_id`, `catalog_version`, `source_url`, `reviewed_complete_nonoverlapping: true`, and a `membership` mapping child IDs to positive areas in km². Use official, reviewed areas whose footprint matches the underlying environmental indicator. The engine rejects incomplete mappings and combines only one source series and period at a time.

The engine calculates the sum of each observation multiplied by its area, divided by total area. For forest percentages, this yields the share of the combined area if every member uses the same definition and denominator. For temperature and rainfall normals, use only area-representative observations with comparable periods. A district station average or city point is ineligible. The run records each input area, value and source. No reviewed partition manifest is bundled. The national forest result uses the published FSI national assessment.

### Using the API

- `GET /api/simulations/baselines/{region}?period=2021` lists periods, available and missing indicators, and eligible substitute series. Omit the query for recommendations.
- `POST /api/simulations` accepts `baseline_options` with an optional `period` and `substitute` ID. Submit `acknowledge_substitute: true` to use a substitute.
- Saved runs retain the exact record values, official IDs, chosen period, substitute acknowledgment, provenance and model version. CSV and PDF exports include calculated indicators. The PDF identifies excluded indicators and acknowledged substitutes, and JSON preserves the entire snapshot.

Bundled coverage remains uneven. India and all states and union territories have forest-cover inputs. Mysuru has the original full study baseline. Bengaluru supplies a station or grid-point alternative, and Mysuru can supply district forest cover for a city exercise if explicitly accepted. These observations support hypothetical calculations and have no scientific validation as future climate projections.
