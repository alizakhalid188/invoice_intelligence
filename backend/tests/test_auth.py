def test_onboard_persists_company_and_returns_token(client):
    response = client.post(
        "/api/auth/onboard",
        json={
            "company_name": "Northwind Traders",
            "contact_name": "Maria Auditor",
            "email": "Maria@Example.com",
            "password": "Password123",
            "industry": "Retail",
            "country": "Kenya",
            "registration_number": "REG-123",
            "tax_number": "TAX-123",
        }
    )

    assert response.status_code == 201

    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    company = body["company"]
    assert company["company_name"] == "Northwind Traders"
    assert company["contact_name"] == "Maria Auditor"
    assert company["email"] == "maria@example.com"
    assert company["industry"] == "Retail"
    assert company["status"] == "active"
    assert company["slug"] == "northwind-traders"


def test_onboard_rejects_duplicate_email(client, onboarded_company):
    response = client.post(
        "/api/auth/onboard",
        json={
            "company_name": "Another Company",
            "contact_name": "Another Person",
            "email": "FINANCE@ACME.EXAMPLE",
            "password": "Password123",
        }
    )

    assert response.status_code == 409


def test_onboard_rejects_weak_password(client):
    response = client.post(
        "/api/auth/onboard",
        json={
            "company_name": "Weak Password Co",
            "contact_name": "Weak Password",
            "email": "weak@example.com",
            "password": "onlyletters",
        }
    )

    assert response.status_code == 422


def test_onboard_requires_company_name(client):
    response = client.post(
        "/api/auth/onboard",
        json={
            "company_name": " ",
            "contact_name": "No Name",
            "email": "noname@example.com",
            "password": "Password123",
        }
    )

    assert response.status_code == 422


def test_login_succeeds_and_me_returns_company(client, onboarded_company):
    login = client.post(
        "/api/auth/login",
        json={"email": "finance@acme.example", "password": "Password123"}
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert me.status_code == 200
    assert me.json()["email"] == "finance@acme.example"
    assert me.json()["company_name"] == "Acme Finance Ltd"
    assert me.json()["contact_name"] == "Alex Auditor"


def test_login_rejects_wrong_password(client, onboarded_company):
    response = client.post(
        "/api/auth/login",
        json={"email": "finance@acme.example", "password": "WrongPass123"}
    )

    assert response.status_code == 401
