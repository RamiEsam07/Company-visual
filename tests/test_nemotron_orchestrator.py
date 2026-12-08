"""Nemotron orchestration tests; live NIM is optional and never required for CI."""
from types import SimpleNamespace
from fastapi.testclient import TestClient

from api.app import app
from modules.ai.orchestrator import ERPOrchestrator


class FakeNemotron:
    config = SimpleNamespace(model="fake-nemotron")

    def decide(self, *, system_prompt, user_prompt, tools):
        call = SimpleNamespace(
            function=SimpleNamespace(
                name="create_invoice_from_purchase_order",
                arguments='{"purchase_order_id": 1}',
            )
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(tool_calls=[call]))])

    def summarize_tool_result(self, **kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="تم إنشاء الفاتورة."))])


def test_nemotron_orchestrator_executes_invoice_tool_with_rbac(monkeypatch):
    import modules.ai.router as ai_router

    client = TestClient(app)
    slug = "nemotron-test-company"
    email = "nemotron-owner@example.com"
    client.post("/erp/companies/", json={"name": "Nemotron Test", "slug": slug})
    client.post("/erp/auth/register", json={"email": email, "password": "StrongPass123", "company_slug": slug})
    token = client.post("/erp/auth/login", json={"email": email, "password": "StrongPass123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    supplier_id = client.post("/erp/suppliers/", json={"name": "Test Supplier"}, headers=headers).json()["id"]
    po_id = client.post(
        "/erp/purchase-orders/",
        json={"supplier_id": supplier_id, "lines": [{"product_name": "Item", "quantity": 2, "unit_price": 25}]},
        headers=headers,
    ).json()["id"]
    for status in ("confirmed", "received"):
        client.post(f"/erp/purchase-orders/{po_id}/transition", json={"new_status": status}, headers=headers)

    fake = FakeNemotron()
    monkeypatch.setattr(ai_router, "orchestrator", ERPOrchestrator(provider=fake))
    fake.decide = lambda **kwargs: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(tool_calls=[SimpleNamespace(
            function=SimpleNamespace(name="create_invoice_from_purchase_order", arguments=f'{{"purchase_order_id": {po_id}}}')
        )]))]
    )

    response = client.post("/erp/ai/execute", json={"message": "أنشئ فاتورة لأمر الشراء المستلم"}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "nemotron"
    assert body["tool"] == "create_invoice_from_purchase_order"
    assert body["result"]["amount"] == "50.00"
    assert body["summary"] == "تم إنشاء الفاتورة."
