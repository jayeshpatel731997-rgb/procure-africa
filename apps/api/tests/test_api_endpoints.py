from fastapi.testclient import TestClient

from app.main import app


SUPPLIER_SUMMARY_KEYS = {
    "id",
    "company_name",
    "industry_category",
    "location",
    "years_in_operation",
    "profile_completeness",
    "latest_risk_score",
    "latest_risk_category",
}
SUPPLIER_DETAIL_KEYS = SUPPLIER_SUMMARY_KEYS | {
    "documents",
    "platform_activity",
    "public_information",
}
RISK_REPORT_KEYS = {
    "id",
    "supplier_id",
    "created_at",
    "risk_score",
    "risk_category",
    "score_breakdown",
    "key_risk_indicators",
    "positive_factors",
    "explanation",
    "recommendation",
    "ai_summary",
    "evidence",
}
DOCUMENT_KEYS = {
    "id",
    "document_type",
    "file_name",
    "storage_uri",
    "issued_date",
    "expiry_date",
    "text_content",
    "extracted_supplier_name",
    "processing_status",
    "extraction_status",
}


def test_supplier_list_detail_risk_check_and_latest_report_work():
    with TestClient(app) as client:
        suppliers_response = client.get("/suppliers")
        assert suppliers_response.status_code == 200
        suppliers = suppliers_response.json()
        assert len(suppliers) == 3
        assert set(suppliers[0]) == SUPPLIER_SUMMARY_KEYS

        first_supplier_id = suppliers[0]["id"]
        detail_response = client.get(f"/suppliers/{first_supplier_id}")
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert set(detail) == SUPPLIER_DETAIL_KEYS
        assert set(detail["documents"][0]) == DOCUMENT_KEYS
        assert detail["company_name"]
        assert detail["documents"]
        assert detail["platform_activity"]
        assert detail["public_information"]

        report_response = client.post(f"/suppliers/{first_supplier_id}/risk-check")
        assert report_response.status_code == 200
        report = report_response.json()
        assert set(report) == RISK_REPORT_KEYS
        assert report["risk_score"] >= 0
        assert report["risk_category"] in {"Low", "Medium", "High"}
        assert "score_breakdown" in report
        assert "ai_summary" in report
        assert report["recommendation"]

        latest_response = client.get(f"/suppliers/{first_supplier_id}/risk-report/latest")
        assert latest_response.status_code == 200
        assert set(latest_response.json()) == RISK_REPORT_KEYS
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


def test_repeated_startup_keeps_supplier_ids_and_existing_reports():
    with TestClient(app) as client:
        suppliers_before = client.get("/suppliers").json()
        supplier_id = suppliers_before[0]["id"]
        report_id = client.post(f"/suppliers/{supplier_id}/risk-check").json()["id"]

    with TestClient(app) as client:
        suppliers_after = client.get("/suppliers").json()
        latest_report = client.get(f"/suppliers/{supplier_id}/risk-report/latest")

    assert [item["id"] for item in suppliers_after] == [item["id"] for item in suppliers_before]
    assert latest_report.status_code == 200
    assert latest_report.json()["id"] == report_id


def test_v1_not_found_errors_remain_stable():
    with TestClient(app) as client:
        detail = client.get("/suppliers/999999")
        risk_check = client.post("/suppliers/999999/risk-check")
        latest = client.get("/suppliers/999999/risk-report/latest")

    assert detail.status_code == 404
    assert detail.json() == {"detail": "Supplier not found"}
    assert risk_check.status_code == 404
    assert risk_check.json() == {"detail": "Supplier not found"}
    assert latest.status_code == 404
    assert latest.json() == {"detail": "No risk report found for supplier"}
