# Dataset documentation

The bundled catalog and observations are in [regions.json](../backend/data/regions.json) and [baselines.csv](../backend/data/baselines.csv).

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

## Selection and charting

The engine gives verified and derived records the highest priority, followed by unverified and demonstration records. Within a quality rank it prefers the latest ending year. The application charts only comparable verified annual records for the same unit and geographic coverage when at least two distinct years exist. A climatological normal is a single baseline record.

See the [API reference](API.md) for import and export routes.
