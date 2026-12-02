"""Verify the installed nationwide map against its production frontend and API."""
import argparse

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:5134")
    parser.add_argument("--chromium")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        with playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"]) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1050})
            page.set_default_timeout(45000)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(args.url + "/app/map")
            layer = page.locator("#india-map-layer")
            page.wait_for_function("""() => document.querySelectorAll('path.india-boundary:not([fill="#d0d6dc"])').length === 36""")
            with page.expect_response(lambda r: "/api/map-layers/annual_rainfall?" in r.url) as event:
                layer.select_option("annual_rainfall")
            rain = event.value.json()["values"]
            assert len(rain) == 811
            panel = page.locator(".india-map-information")
            panel.get_by_text("Annual rainfall", exact=False).wait_for()
            page.wait_for_function("""() => document.querySelectorAll('path.india-boundary:not([fill="#d0d6dc"])').length === 36""")
            legend = page.locator(".india-map-legend button")
            assert legend.count() == 4
            swatches = set(legend.locator("i").evaluate_all("(els) => els.map(el => el.style.backgroundColor)"))
            fills = set(page.locator("path.india-boundary").evaluate_all("""els => els.map(el => {
                const probe = document.createElement('i'); probe.style.color = el.getAttribute('fill')
                return probe.style.color
            })"""))
            assert fills <= swatches
            assert panel.get_by_role("link", name="Observation source").get_attribute("href") == rain["india"]["source_url"]
            page.locator("path.boundary-lgd-state-29").dispatch_event("click")
            page.locator("path.boundary-lgd-district-545").wait_for()
            page.locator("path.boundary-lgd-district-545").dispatch_event("click")
            panel.get_by_role("heading", name="Mysuru").wait_for()
            panel.get_by_text("Administrative polygon aggregate", exact=False).wait_for()
            panel.get_by_role("link", name="Run Simulation").click()
            page.get_by_role("heading", name="Scenario Simulator").wait_for()
            page.get_by_role("region", name="Study location").get_by_text("Mysuru", exact=True).wait_for()
            page.locator(".sim-preview").get_by_text("23.4123 °C", exact=True).wait_for()
            page.goto(args.url + "/app/map")
            page.get_by_role("button", name="Browse locations").click()
            page.get_by_role("button", name="Nationwide city search").click()
            page.get_by_role("searchbox", name="Search cities and towns").fill("Mysuru")
            page.get_by_role("button", name="census-town-803194").click()
            panel.get_by_text("Settlement grid-cell estimate", exact=False).wait_for()
            page.get_by_role("button", name="Reset map view").click()
            panel.get_by_role("heading", name="India", exact=True).wait_for()
            layer.select_option("tree_cover")
            page.wait_for_function("""() => document.querySelectorAll('path.india-boundary[fill="#d0d6dc"]').length === 36""")
            panel.get_by_text("No mapped observation", exact=True).wait_for()
            layer.select_option("aqi")
            page.wait_for_function("""() => document.querySelectorAll('.india-aqi-station').length === 358""")
            assert not errors, errors
            print("PASS: nationwide temperature and rainfall, legend colors, provenance, district drill-down, "
                  "simulator synchronization and preview, settlement estimates, missing styling, CPCB markers.")


if __name__ == "__main__":
    main()
