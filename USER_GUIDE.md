# EcoSim user guide

Start EcoSim from the [README](README.md), then open [the landing page](http://localhost:5173/).

1. **Dashboard** shows nationwide counts and the selected region’s available metrics. Use **Browse locations** to choose India, a state, a district or a town. Duplicate names show their administrative path and catalog ID.
2. **Environmental Data** shows the record dates, coverage and source links. Export the current CSV to use as a template. Imported records are local and are labelled unverified unless they are explicitly marked as demonstrations. See the [dataset format](docs/DATASETS.md).
3. **Scenario Simulator** asks for a region, name, target year and three environmental changes. Select a preset or use the sliders and numeric fields. The live preview updates as you edit. Select an available baseline period and choose **Run Simulation** for the validated result. Missing indicators stay unavailable. A station, grid or district substitute requires your explicit acknowledgment.
4. Read baseline and projected values together. Forest cover can change by a relative percentage and by a different number of percentage points. Open **Compare Results** for charts and expand explanations to understand recommendations.
5. Select **Save Scenario** to store the completed run. In **Simulation History**, filter or sort saved runs, open details, rename or duplicate a run, and delete it with confirmation.
6. Use **Scenario Comparison** to compare runs or same-scale geographic locations. Check that units, periods and footprints match. The comparison can be exported as PDF or CSV.
7. In **Reports**, choose a saved scenario and download PDF, CSV or JSON. The PDF contains formulas, source records, results, insights and model limitations.
8. Use **About and Methodology** for the academic explanation. The theme toggle is in the header. On mobile, open the navigation drawer to move between pages.

The target year is a label. Use results to discuss the consequences of assumptions and treat the recommendations as educational prompts.

## Review nationwide data coverage

1. Open **Dashboard** to see live geographic counts and dataset freshness. Expand **Explore the India map preview** and select a state, or choose **Browse locations** to select India, a state, a district or a town.
2. Check the selected location’s metric cards, chart sources and footprints. At Bengaluru Urban, the rainfall and temperature series retain their station or grid scope. Expand **View exact chart values** to read the plotted numbers.
3. Open **Data Coverage** and choose a geographical level. Filter by location name or official code. Where observations exist, expand **Sources and observation periods** to see the available periods and original source links.
4. Use **Download CSV** or **Download JSON** to export the reviewed NASA POWER series.
