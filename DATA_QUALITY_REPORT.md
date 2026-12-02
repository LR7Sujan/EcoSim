# EcoSim Phase 34 — Data quality and remaining gaps

## Installed database inventory

| Database | Size (bytes) | Stored units |
| --- | ---: | --- |
| Geography | 1,043,775,488 | 705,296 active location records across all kinds, plus earlier snapshot data |
| Environmental observations | 4,183,539,712 | 874,121 records, of which 874,100 pass the availability rule |
| Spatial statistics | 1,094,275,072 | 1,767,498 rows, including 1,738,478 numeric values and 29,020 null values |
| Population and land use | 6,864,896 | 16,153 source/region records |
| Air quality | 147,865,600 | 623 station identities and 358 plotted stations, plus station archives, bulletins and modeled PM2.5 |

Environmental, spatial and population tables overlap. Their totals describe physical database contents and must not be added as a count of independent observations. Air-quality station days pack multiple hourly readings, and one pollutant row can hold several measurements.

The CPCB archive contains 562,878 station-days and 12,473,485 valid hourly AQI readings. It has 299,906 published city bulletin rows and 360,487 archived station-pollutant timestamps. The source logged 34 conflicting city/day keys excluded from the bulletin import. Consult the inventory for source-specific nulls, dates and pollutant counts.

## Findings and dispositions

| Finding | Impact |
| --- | --- |
| 19 current district IDs lack matching district polygons | 771 of 790 districts have gridded climate and national land-cover results. A national state map can be complete while individual district or town records remain uncovered. |
| Settlement coordinates and municipal boundaries are sparse | Climate hits cover 164 of 7,931 Census towns. Only three reviewed municipal footprints have WorldCover results. City percentages use the LGD urban-body register as a proxy. |
| Forest assessment gaps | Any-period forest cover is available for 738 of 790 current district IDs. Some historic assessment footprints cannot be applied to new administrative districts. |
| Three Census PCA town IDs are absent from the selected location-code catalog | Spatial records for `census-town-573956`, `census-town-585551`, and `census-town-593976` remain in source storage and are excluded from geographic coverage. |
| Distinct administrative and historical names | The selected catalog retains Port Blair. The official current name Sri Vijaya Puram is documented, but search did not find this alias in the active snapshot. Duplicate names such as Hyderabad and Rajgarh require parent context. [Official rename notice](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2054647&lang=2&reg=3) |
| Station measurements and modeled concentrations have different footprints | AQI and pollutant markers indicate actual monitored sites. SatPM is an annual estimate for 33 state/UT footprints. Observed station coverage varies by pollutant and is limited across towns. |
| Missing or conditional datasets | ERA5-Land and live CPCB ingestion require provider credentials. No verified Bhuvan numerical export is installed. The newest staged LGD candidate still needs boundary review. |

The sync manifest retains the earlier failed POWER write under concurrent verification and the successful replacement run. The audit encountered a related cold-start locking issue while integrity verification was reading the environmental database. The Phase 34 fix lets a worker with an already seeded database initialize using reads alone. Fresh databases still use transactional seed initialization. A regression test holds an independent writer reservation while a second application instance reads the catalog.
