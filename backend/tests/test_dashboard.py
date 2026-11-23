def test_me_requires_authentication(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_dashboard_requires_authentication(client):
    response = client.get("/api/dashboard/overview")

    assert response.status_code == 401


def test_dashboard_returns_company_and_empty_stats(client, onboarded_company):
    token = onboarded_company["access_token"]

    response = client.get(
        "/api/dashboard/overview",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    body = response.json()

    # Identity comes from the database, not from client-supplied values.
    assert body["company"]["email"] == "finance@acme.example"
    assert body["company"]["company_name"] == "Acme Finance Ltd"

    assert body["total_invoices"] == 0
    assert body["total_amount"] == 0
    assert body["pending_invoices"] == 0
    assert body["overdue_invoices"] == 0
    assert body["company_review_count"] == 0
    assert body["last_review_at"] is None

    levels = {item["level"]: item["count"] for item in body["risk_distribution"]}
    assert levels == {"Low": 0, "Medium": 0, "High": 0}


def test_dashboard_ignores_client_supplied_identity(client, onboarded_company):
    token = onboarded_company["access_token"]

    response = client.get(
        "/api/dashboard/overview",
        params={"company_id": 999, "email": "admin@example.com", "name": "Fake"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["company"]["email"] == "finance@acme.example"
