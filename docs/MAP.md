# India Environmental Map

Open **India Environmental Map** in the workspace sidebar. Use the shared **Browse locations** picker for search or click a state to load its districts. Select a shape or point to view its value, unit, observation period and source where available. Use the layer selector to change indicators. **Reset map view** returns to India. Map selections update the shared study location, including when you open Environmental Data.

## Boundary and point sources

- The current administrative view is based on LGD/BharatMaps government data from the [Indian Administrative Boundaries states release](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/states) and [districts release](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/districts). The releases date to December 2023. The derivative archive declares [CC0 1.0](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md). Credit goes to BharatMaps, LGD, DataMeet and RamSeraph. EcoSim joins the source boundary codes to its newer LGD catalog, keeps matched features and simplifies the geometry. The resulting shapes are approximate source-vintage boundaries.
- The population layer uses [DataMeet's Census 2011 district layer](https://github.com/datameet/maps/tree/master/Districts/Census_2011), based on published administrative sources including the Census of India Administrative Atlas. The project distributes the source under [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/). EcoSim simplifies the shapes and keeps only Census district codes with matching names. The historical boundary layer is distinct from current district boundaries.
- City markers use [Natural Earth 1:10m Populated Places v5.1.2](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/) under its [public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/). EcoSim matches names and states to the Census directory and leaves ambiguous points out.

## Indicators and gaps

- Forest fill compares the ISFR 2021 assessment. All 36 states and union territories have values. The available Mysuru district assessment uses its district-level source. Other unmatched district values stay neutral.
- Temperature and rainfall show the Bengaluru NASA POWER grid point for the 1991–2020 period. They never fill an entire district with that point's value.
- Density uses published Census 2011 values and matched historical footprints. Unmatched areas stay neutral. India-level summaries appear in the information panel.
- Air quality is currently unavailable in the bundled observation catalog. The availability layer counts usable catalog and curated baseline records associated with a location and does not measure geographic completeness.

## Local delivery

Leaflet draws bundled vector shapes with no external tile service. The map continues to show local boundaries if the environmental API is unavailable. The initial India outline is about 212 kB uncompressed. Current district files load one state at a time, and the historical layer loads only when selected. City markers appear from zoom level 6, with at most 48 in the viewport. Source files and online map tiles are outside the release archive.

Regenerate the map assets with `python -m backend.scripts.build_map_assets --catalog backend/data/geography/india.json --states LGD_States.geojsonl --districts LGD_Districts.geojsonl --cities ne_10m_populated_places_simple.geojson --census 2011_Dist.shp --output frontend/public/maps`. The generator uses Shapely and pyshp, which are optional maintainer dependencies. The Census .dbf file must accompany the .shp file. The running application does not need those Python packages.

The bundled snapshot contains 36 state/UT shapes, 771 current district matches, 619 Census-era district matches and 164 city points. The current geography catalog has 790 districts, so 19 lack matched boundaries in this map snapshot. The historical geography catalog has 640 districts, so 21 lack matched Census-era shapes.
