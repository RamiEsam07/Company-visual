"""Integration checks for the first real ERP/Virtual Office merge slice."""
import uuid

from fastapi.testclient import TestClient

from api.app import app


def test_erp_is_mounted_without_breaking_virtual_office(tmp_path, monkeypatch):
    # The ERP module keeps its own persistence boundary for this migration slice.
    monkeypatch.chdir(tmp_path)
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/tasks").status_code == 200
    assert client.get("/company/state").status_code == 200

    suffix = uuid.uuid4().hex[:10]
    slug = f"modular-test-{suffix}"
    email = f"owner-{suffix}@example.com"
    company = client.post(
        "/erp/companies/", json={"name": "Modular Test", "slug": slug}
    )
    assert company.status_code == 200

    registered = client.post(
        "/erp/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
            "company_slug": slug,
        },
    )
    assert registered.status_code == 200

    login = client.post(
        "/erp/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    product = client.post(
        "/erp/products/",
        json={"name": "Demo", "unit": "piece", "default_price": 10},
        headers=headers,
    )
    assert product.status_code == 200
    assert product.json()["name"] == "Demo"
