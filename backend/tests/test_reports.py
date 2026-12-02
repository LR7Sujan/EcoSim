import csv
import io
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.reports.pdf import build_pdf
from backend.app.scenario_schemas import SavedScenario


@pytest.fixture
def saved_run(tmp_path):
    with TestClient(create_app(Settings(
        import_path=tmp_path / "imports.json", scenario_db_path=tmp_path / "history.sqlite3",
    ))) as client:
        settings = {
            "region": "mysuru", "scenario_name": '=Report <field> & "rainfall", test', "target_year": 2050,
            "temperature_change_c": "1.5", "rainfall_change_percent": "-10", "forest_cover_change_percent": "-15",
        }
        simulation = client.post("/api/simulations", json=settings).json()
        data = client.post("/api/scenarios", json={
            "id": str(uuid4()), "request": settings, "baseline_snapshot": simulation["baseline_snapshot"],
            "model_version": simulation["model"]["version"],
        })
        assert data.status_code == 201
        yield client, data.json()


def download(client, saved, format):
    response = client.get(f"/api/scenarios/{saved['id']}/reports/{format}")
    assert response.status_code == 200
    assert response.headers["content-disposition"] == f'attachment; filename="ecosim-{saved["id"]}.{format}"'
    assert response.headers["cache-control"] == "no-store"
    return response


def test_json_report_exactly_matches_saved_record(saved_run):
    client, saved = saved_run
    response = download(client, saved, "json")
    assert response.headers["content-type"] == "application/json"
    data = response.json()
    assert data["scenario"] == saved
    assert data["scenario_type"] == "hypothetical_educational"
    assert datetime.fromisoformat(data["generated_at"]).tzinfo == UTC


def test_csv_fields_decimals_unicode_and_literal_cell(saved_run):
    client, saved = saved_run
    response = download(client, saved, "csv")
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"), newline="")))
    assert len(rows) == 3
    run = saved["simulation"]
    for row in rows:
        indicator = row["indicator"]
        source = run["baseline_snapshot"]["indicators"][indicator]
        result = run["results"][indicator]
        assert row["scenario_name"] == "'" + run["scenario_name"]
        assert row["target_year"] == "2050"
        assert row["baseline_value"] == source["value"]
        assert row["unit"] == result["unit"]
        assert row["projected_value"] == result["projected_value"]
        assert row["absolute_change"] == result["absolute_change"]
        assert row["relative_change_percent"] == result["relative_change_percent"]
        assert row["observation_period"] == source["observation_period"]
        assert row["dataset_source"] == source["source"]
        assert row["source_url"] == source["source_url"]
        assert row["assumption_value"] == run["assumptions"][row["assumption"]]


def test_pdf_content_and_page_numbers(saved_run):
    client, saved = saved_run
    response = download(client, saved, "pdf")
    assert response.headers["content-type"] == "application/pdf"
    pdf = PdfReader(io.BytesIO(response.content))
    pages = [page.extract_text() for page in pdf.pages]
    assert len(pages) == 2
    for index, page in enumerate(pages, 1):
        assert f"Page {index}" in page
        assert "EcoSim" in page
    text = "\n".join(pages)
    for phrase in (
        '=Report <field> & "rainfall", test', "Environmental Scenario Report", "Generated:",
        "Mysuru, Karnataka, India", "2050", "Hypothetical educational scenario", "1981-2010",
        "24.65", "26.15", "718.74", "14.331", "percentage points",
        "baseline rainfall × (1 + rainfall change percent / 100)",
        "Environmental implications", "Sustainability recommendations", "Water conservation",
        "Model limitations", "Conclusion",
    ):
        assert phrase in text


def test_pdf_labels_demonstration_and_zero_reference(saved_run):
    _, raw = saved_run
    saved = SavedScenario.model_validate(raw)
    run = saved.simulation
    run.baseline_snapshot.indicators["rainfall"] = run.baseline_snapshot.indicators["rainfall"].model_copy(update={
        "value": Decimal(0), "data_quality": "demonstration", "observation_period": "N/A",
    })
    run.results["rainfall"] = run.results["rainfall"].model_copy(update={
        "relative_change_percent": None, "projected_value": Decimal(0), "absolute_change": Decimal(0),
    })
    pdf = PdfReader(io.BytesIO(build_pdf(saved, datetime.now(UTC))))
    text = "\n".join(page.extract_text() for page in pdf.pages)
    assert "Illustrative /" in text and "demonstration" in text and "Unavailable" in text


def test_report_route_rejects_invalid_requests(saved_run):
    client, saved = saved_run
    assert client.get(f"/api/scenarios/{uuid4()}/reports/pdf").status_code == 404
    assert client.get("/api/scenarios/invalid/reports/pdf").status_code == 422
    assert client.get(f"/api/scenarios/{saved['id']}/reports/xml").status_code == 422
