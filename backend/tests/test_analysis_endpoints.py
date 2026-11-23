from __future__ import annotations

import io


INVOICE_CSV = (
    "vendor_name,invoice_number,invoice_date,due_date,amount,tax_amount,"
    "vendor_email,tax_number\n"
    "{vendor_name},{invoice_number},2026-11-01,2026-12-01,{amount},150,"
    "{email},{tax_number}\n"
)


def auth_headers(company: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {company['access_token']}"}


def upload_invoice(
    client,
    headers,
    vendor_name: str,
    invoice_number: str,
    amount: float = 9_500_000,
) -> dict:
    csv = INVOICE_CSV.format(
        vendor_name=vendor_name,
        invoice_number=invoice_number,
        amount=amount,
        email="",
        tax_number="",
    )

    response = client.post(
        "/api/invoices/upload",
        files={"file": ("audit.csv", io.BytesIO(csv.encode()), "text/csv")},
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()["data"]


def test_analysis_endpoints_require_authentication(client):
    assert client.get("/api/models/performance").status_code == 401
    assert client.get("/api/risk/analysis").status_code == 401
    assert client.get("/api/notifications").status_code == 401
    assert client.get("/api/audit-reviews").status_code == 401


def test_model_performance_reports_recorded_accuracy(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    upload_invoice(client, headers, "Risky Vendor", "INV-RISK-1")

    response = client.get("/api/models/performance", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["primary_model"] == "logistic_regression"
    assert len(body["models"]) == 2

    logistic = next(
        model for model in body["models"]
        if model["key"] == "logistic_regression"
    )

    assert logistic["status"] == "available"
    assert logistic["metrics"]["accuracy"] is not None
    assert 0 <= logistic["metrics"]["accuracy"] <= 1
    assert logistic["metrics"]["test_rows"] > 0

    # Live usage is computed from this company's invoices, not from training.
    assert body["live"]["total_scored_invoices"] == 1


def test_risk_analysis_aggregates_invoices(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    upload_invoice(client, headers, "Risky Vendor", "INV-RISK-2")

    response = client.get("/api/risk/analysis", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["total_invoices"] == 1
    assert body["scored_invoices"] == 1
    assert len(body["distribution"]) == 3
    assert len(body["trend"]) == 6
    assert len(body["top_invoices"]) == 1


def test_audit_queue_and_decision_flow(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    upload_invoice(client, headers, "Risky Vendor", "INV-RISK-3")

    queue = client.get("/api/audit-reviews", headers=headers)

    assert queue.status_code == 200, queue.text

    body = queue.json()

    assert body["total"] == 1
    assert body["stats"]["needs_review"] == 1

    item = body["items"][0]

    decision = client.post(
        "/api/audit-reviews",
        json={
            "invoice_id": item["invoice"]["id"],
            "decision": "rejected",
            "comments": "Duplicate payment confirmed.",
        },
        headers=headers,
    )

    assert decision.status_code == 200, decision.text
    assert decision.json()["decision"] == "rejected"

    reviewed = client.get(
        "/api/audit-reviews",
        params={"status": "reviewed"},
        headers=headers,
    ).json()

    assert reviewed["total"] == 1
    assert reviewed["items"][0]["review"]["decision"] == "rejected"
    assert reviewed["stats"]["rejected"] == 1

    history = client.get("/api/audit-reviews/history", headers=headers).json()
    assert history["total"] == 1

    performance = client.get(
        "/api/models/performance",
        headers=headers,
    ).json()

    # The human verdict is now ground truth for live accuracy.
    assert performance["live"]["resolved_reviews"] == 1
    assert performance["live"]["audit_accuracy"] in (0.0, 1.0)


def test_audit_review_rejects_invoice_from_another_company(
    client,
    onboarded_company,
    second_company,
):
    acme_headers = auth_headers(onboarded_company)
    beta_headers = auth_headers(second_company)

    upload = upload_invoice(client, acme_headers, "Risky Vendor", "INV-RISK-4")
    invoice_id = upload["predictions"][0]["invoice_id"]

    response = client.post(
        "/api/audit-reviews",
        json={"invoice_id": invoice_id, "decision": "approved"},
        headers=beta_headers,
    )

    assert response.status_code == 404


def test_invoice_search_matches_vendor_and_invoice_number(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    upload_invoice(client, headers, "Orion Components", "INV-ORION-1")
    upload_invoice(client, headers, "Polar Supplies", "INV-POLAR-2")

    by_vendor = client.get(
        "/api/invoices",
        params={"search": "orion"},
        headers=headers,
    ).json()

    assert by_vendor["total"] == 1
    assert by_vendor["items"][0]["vendor_name"] == "Orion Components"

    by_number = client.get(
        "/api/invoices",
        params={"search": "POLAR-2"},
        headers=headers,
    ).json()

    assert by_number["total"] == 1
    assert by_number["items"][0]["invoice_number"] == "INV-POLAR-2"


def test_notifications_feed_uses_live_data(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    upload_invoice(client, headers, "Ghost Vendor", "INV-RISK-5")

    response = client.get("/api/notifications", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["total"] >= 1
    assert any(
        item["type"] in {"audit", "vendor", "overdue", "model", "system"}
        for item in body["items"]
    )
    assert any(
        item["id"] == "unregistered-vendors"
        for item in body["items"]
    )
