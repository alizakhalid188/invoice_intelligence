from __future__ import annotations

import io


INVOICE_CSV = (
    "vendor_name,invoice_number,invoice_date,due_date,amount,tax_amount,"
    "vendor_email,tax_number\n"
    "{vendor_name},{invoice_number},2026-11-01,2026-12-01,1000,150,"
    "{email},{tax_number}\n"
)

FEATURES = {
    "invoice_amount": 1500,
    "tax_rate": 0.15,
    "vendor_age_days": 400,
    "vendor_invoice_count": 8,
    "invoices_last_30_days": 1,
    "amount_deviation_ratio": 1.1,
    "payment_terms_days": 30,
    "days_until_due": 30,
    "is_weekend": 0,
}


def auth_headers(company: dict) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {company['access_token']}"
    }


def create_vendor(client, headers, **overrides) -> dict:
    payload = {
        "vendor_name": "Acme Supplies Ltd",
        "email": "accounts@acme.example",
        "tax_number": "TAX-ACME-1",
        "status": "active",
        "notes": "Approved supplier",
    }
    payload.update(overrides)

    response = client.post("/api/vendors", json=payload, headers=headers)

    assert response.status_code == 201, response.text

    return response.json()


def upload_invoice(
    client,
    headers,
    vendor_name: str,
    invoice_number: str,
    email: str = "",
    tax_number: str = "",
) -> dict:
    csv = INVOICE_CSV.format(
        vendor_name=vendor_name,
        invoice_number=invoice_number,
        email=email,
        tax_number=tax_number,
    )

    response = client.post(
        "/api/invoices/upload",
        files={"file": ("invoices.csv", io.BytesIO(csv.encode()), "text/csv")},
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()["data"]


def test_vendor_endpoints_require_authentication(client):
    assert client.get("/api/vendors").status_code == 401
    assert client.post(
        "/api/vendors",
        json={"vendor_name": "Acme Supplies"},
    ).status_code == 401


def test_create_list_and_filter_vendors(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    vendor = create_vendor(client, headers)

    assert vendor["vendor_name"] == "Acme Supplies Ltd"
    assert vendor["status"] == "active"
    assert vendor["tax_number"] == "TAX-ACME-1"

    create_vendor(
        client,
        headers,
        vendor_name="Budget Parts",
        email="sales@budget.example",
        tax_number="TAX-BUDGET-2",
        status="blocked",
    )

    listing = client.get("/api/vendors", headers=headers).json()

    assert listing["total"] == 2
    assert listing["status_counts"] == {
        "active": 1,
        "inactive": 0,
        "blocked": 1,
    }

    filtered = client.get(
        "/api/vendors",
        params={"status": "blocked"},
        headers=headers,
    ).json()

    assert filtered["total"] == 1
    assert filtered["items"][0]["vendor_name"] == "Budget Parts"

    searched = client.get(
        "/api/vendors",
        params={"search": "acme"},
        headers=headers,
    ).json()

    assert searched["total"] == 1
    assert searched["items"][0]["vendor_name"] == "Acme Supplies Ltd"


def test_duplicate_vendor_names_and_tax_numbers_are_rejected(
    client,
    onboarded_company,
):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers)

    duplicate_name = client.post(
        "/api/vendors",
        json={"vendor_name": "  acme supplies ltd  "},
        headers=headers,
    )

    assert duplicate_name.status_code == 409

    duplicate_tax = client.post(
        "/api/vendors",
        json={
            "vendor_name": "Acme Trading",
            "tax_number": " tax-acme-1 ",
        },
        headers=headers,
    )

    assert duplicate_tax.status_code == 409


def test_verify_vendor_by_name_tax_number_and_email(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    vendor = create_vendor(client, headers)

    by_name = client.get(
        "/api/vendors/verify",
        params={"vendor_name": "acme supplies ltd"},
        headers=headers,
    ).json()

    assert by_name["registered"] is True
    assert by_name["is_trusted"] is True
    assert by_name["matched_on"] == "name"
    assert by_name["vendor"]["id"] == vendor["id"]
    assert by_name["indicators"] == []

    by_tax = client.get(
        "/api/vendors/verify",
        params={"tax_number": "tax-acme-1"},
        headers=headers,
    ).json()

    assert by_tax["registered"] is True
    assert by_tax["matched_on"] == "tax_number"
    assert by_tax["indicators"] == []

    by_email = client.get(
        "/api/vendors/verify",
        params={"email": "ACCOUNTS@ACME.EXAMPLE"},
        headers=headers,
    ).json()

    assert by_email["registered"] is True
    assert by_email["matched_on"] == "email"

    unknown = client.get(
        "/api/vendors/verify",
        params={"vendor_name": "Unknown Supplier"},
        headers=headers,
    ).json()

    assert unknown["registered"] is False
    assert unknown["is_trusted"] is False
    assert unknown["vendor"] is None
    assert unknown["indicators"] == ["Vendor is not registered"]


def test_verify_requires_an_identifier(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    response = client.get("/api/vendors/verify", headers=headers)

    assert response.status_code == 400


def test_mismatched_name_still_matches_by_tax_number(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers)

    result = client.get(
        "/api/vendors/verify",
        params={
            "vendor_name": "Acme Holdings",
            "tax_number": "TAX-ACME-1",
        },
        headers=headers,
    ).json()

    assert result["registered"] is True
    assert result["matched_on"] == "tax_number"
    assert "Vendor name does not match registered record" in result["indicators"]


def test_blocked_vendor_adds_indicator(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers, status="blocked")

    result = client.get(
        "/api/vendors/verify",
        params={"vendor_name": "Acme Supplies Ltd"},
        headers=headers,
    ).json()

    assert result["registered"] is True
    assert result["is_trusted"] is False
    assert result["status"] == "blocked"
    assert "Vendor is blocked" in result["indicators"]


def test_update_and_delete_vendor(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    vendor = create_vendor(client, headers)

    updated = client.patch(
        f"/api/vendors/{vendor['id']}",
        json={"status": "inactive", "notes": "On hold"},
        headers=headers,
    )

    assert updated.status_code == 200
    assert updated.json()["status"] == "inactive"
    assert updated.json()["notes"] == "On hold"

    deleted = client.delete(
        f"/api/vendors/{vendor['id']}",
        headers=headers,
    )

    assert deleted.status_code == 204
    assert client.get(
        f"/api/vendors/{vendor['id']}",
        headers=headers,
    ).status_code == 404


def test_invoice_upload_flags_unregistered_vendor(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    result = upload_invoice(
        client,
        headers,
        vendor_name="Ghost Vendor",
        invoice_number="INV-GHOST-1",
    )

    prediction = result["predictions"][0]

    assert prediction["vendor_registered"] is False
    assert "Vendor is not registered" in prediction["risk_indicators"]
    assert result["registered_vendor_count"] == 0
    assert result["unregistered_vendor_count"] == 1

    listing = client.get("/api/invoices", headers=headers).json()
    invoice = next(
        item
        for item in listing["items"]
        if item["invoice_number"] == "INV-GHOST-1"
    )

    assert invoice["vendor_registered"] is False


def test_invoice_upload_accepts_registered_vendor(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers)

    result = upload_invoice(
        client,
        headers,
        vendor_name="Acme Supplies Ltd",
        invoice_number="INV-ACME-100",
        email="accounts@acme.example",
        tax_number="TAX-ACME-1",
    )

    prediction = result["predictions"][0]

    assert prediction["vendor_registered"] is True
    assert prediction["vendor_status"] == "active"
    assert prediction["vendor_matched_on"] == "name"
    assert "Vendor is not registered" not in prediction["risk_indicators"]


def test_audit_queue_includes_unregistered_vendor_invoice(
    client,
    onboarded_company,
):
    headers = auth_headers(onboarded_company)

    result = upload_invoice(
        client,
        headers,
        vendor_name="Ghost Vendor",
        invoice_number="INV-GHOST-AUDIT",
    )

    prediction = result["predictions"][0]

    # The model alone sees a low-risk invoice; only the vendor check flags it.
    assert prediction["risk_level"] == "Low"
    assert "Vendor is not registered" in prediction["risk_indicators"]

    queue = client.get("/api/audit-reviews", headers=headers).json()

    assert queue["total"] == 1
    assert queue["stats"]["needs_review"] == 1

    item = queue["items"][0]

    assert item["invoice"]["invoice_number"] == "INV-GHOST-AUDIT"
    assert item["invoice"]["risk_level"] == "Low"
    assert item["invoice"]["vendor_registered"] is False
    assert "Vendor is not registered" in item["invoice"]["risk_indicators"]


def test_audit_queue_includes_blocked_vendor_invoice(
    client,
    onboarded_company,
):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers, status="blocked")

    upload_invoice(
        client,
        headers,
        vendor_name="Acme Supplies Ltd",
        invoice_number="INV-BLOCKED-AUDIT",
        email="accounts@acme.example",
        tax_number="TAX-ACME-1",
    )

    queue = client.get("/api/audit-reviews", headers=headers).json()

    assert queue["total"] == 1

    item = queue["items"][0]

    assert item["invoice"]["risk_level"] == "Low"
    assert item["invoice"]["vendor_registered"] is True
    assert "Vendor is blocked" in item["invoice"]["risk_indicators"]


def test_audit_queue_excludes_trusted_vendor_invoice(
    client,
    onboarded_company,
):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers)

    upload_invoice(
        client,
        headers,
        vendor_name="Acme Supplies Ltd",
        invoice_number="INV-ACME-AUDIT",
        email="accounts@acme.example",
        tax_number="TAX-ACME-1",
    )

    queue = client.get("/api/audit-reviews", headers=headers).json()

    assert queue["total"] == 0


def test_prediction_endpoint_checks_vendor_registry(client, onboarded_company):
    headers = auth_headers(onboarded_company)

    create_vendor(client, headers)

    known = client.post(
        "/api/predictions/predict",
        json={**FEATURES, "vendor_name": "Acme Supplies Ltd"},
        headers=headers,
    )

    assert known.status_code == 200
    known_data = known.json()["data"]

    assert known_data["vendor_verification"]["registered"] is True
    assert known_data["vendor_verification"]["is_trusted"] is True

    unknown = client.post(
        "/api/predictions/predict",
        json={**FEATURES, "vendor_name": "Unknown Supplier"},
        headers=headers,
    )

    assert unknown.status_code == 200
    unknown_data = unknown.json()["data"]

    assert unknown_data["vendor_verification"]["registered"] is False
    assert "Vendor is not registered" in unknown_data["risk_indicators"]


def test_prediction_endpoint_requires_authentication(client):
    response = client.post(
        "/api/predictions/predict",
        json={**FEATURES, "vendor_name": "Acme Supplies Ltd"},
    )

    assert response.status_code == 401


def test_vendor_registry_is_isolated_per_company(
    client,
    onboarded_company,
    second_company,
):
    acme_headers = auth_headers(onboarded_company)
    beta_headers = auth_headers(second_company)

    create_vendor(client, acme_headers)

    verification = client.get(
        "/api/vendors/verify",
        params={"vendor_name": "Acme Supplies Ltd"},
        headers=beta_headers,
    ).json()

    assert verification["registered"] is False

    listing = client.get("/api/vendors", headers=beta_headers).json()
    assert listing["total"] == 0


def test_invoices_are_isolated_per_company(
    client,
    onboarded_company,
    second_company,
):
    acme_headers = auth_headers(onboarded_company)
    beta_headers = auth_headers(second_company)

    upload_invoice(
        client,
        acme_headers,
        vendor_name="Ghost Vendor",
        invoice_number="INV-SHARED-1",
    )

    acme_listing = client.get("/api/invoices", headers=acme_headers).json()
    beta_listing = client.get("/api/invoices", headers=beta_headers).json()

    assert acme_listing["total"] == 1
    assert beta_listing["total"] == 0

    # Duplicate detection is per company, so the second tenant can store the
    # same vendor/invoice-number pair in its own book.
    result = upload_invoice(
        client,
        beta_headers,
        vendor_name="Ghost Vendor",
        invoice_number="INV-SHARED-1",
    )

    assert result["imported"] == 1
