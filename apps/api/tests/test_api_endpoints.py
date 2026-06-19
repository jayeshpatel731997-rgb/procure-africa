from fastapi.testclient import TestClient

from app.main import app


def test_supplier_list_detail_risk_check_and_latest_report_work():
    with TestClient(app) as client:
        suppliers_response = client.get("/suppliers")
        assert suppliers_response.status_code == 200
        suppliers = suppliers_response.json()
        assert len(suppliers) == 3

        first_supplier_id = suppliers[0]["id"]
        detail_response = client.get(f"/suppliers/{first_supplier_id}")
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert detail["company_name"]
        assert detail["documents"]
        assert detail["platform_activity"]
        assert detail["public_information"]

        report_response = client.post(f"/suppliers/{first_supplier_id}/risk-check")
        assert report_response.status_code == 200
        report = report_response.json()
        assert report["risk_score"] >= 0
        assert report["risk_category"] in {"Low", "Medium", "High"}
        assert "score_breakdown" in report
        assert "ai_summary" in report
        assert report["recommendation"]

        latest_response = client.get(f"/suppliers/{first_supplier_id}/risk-report/latest")
        assert latest_response.status_code == 200
        assert latest_response.json()["id"] == report["id"]


def test_seeded_demo_suppliers_have_realistic_distinct_score_ranges():
    expected_ranges = {
        "Kopano Industrial Supplies": ("Low", range(10, 21)),
        "Moyo Facilities Group": ("Medium", range(45, 66)),
        "Naledi Rapid Logistics": ("High", range(80, 91)),
    }

    with TestClient(app) as client:
        suppliers = client.get("/suppliers").json()
        observed = {}
        for supplier in suppliers:
            report = client.post(f"/suppliers/{supplier['id']}/risk-check").json()
            observed[supplier["company_name"]] = (report["risk_category"], report["risk_score"])

    assert set(observed) == set(expected_ranges)
    for supplier_name, (expected_category, expected_score_range) in expected_ranges.items():
        category, score = observed[supplier_name]
        assert category == expected_category
        assert score in expected_score_range
