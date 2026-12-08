"""اختبارات تكامل لمسارات FastAPI وملفات لوحة المتابعة."""

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

import api.app as api_module
from core.office import VirtualOffice


@pytest.fixture(autouse=True)
def isolated_office(monkeypatch):
    monkeypatch.setattr(api_module, "office", VirtualOffice())


@pytest.mark.asyncio
async def test_health_and_dashboard_routes():
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        health = await client.get("/health")
        root = await client.get("/")
        hq = await client.get("/virtual-hq")
        favicon = await client.get("/dashboard/favicon.svg")
        world = await client.get("/dashboard/office-world.js")
        portrait = await client.get("/dashboard/assets/ceo-profile.png")
        three_core = await client.get("/dashboard/vendor/three/build/three.module.js")
        orbit_controls = await client.get("/dashboard/vendor/three/examples/jsm/controls/OrbitControls.js")
        gltf_loader = await client.get("/dashboard/vendor/three/examples/jsm/loaders/GLTFLoader.js")
        skeleton_utils = await client.get("/dashboard/vendor/three/examples/jsm/utils/SkeletonUtils.js")
        geometry_utils = await client.get("/dashboard/vendor/three/examples/jsm/utils/BufferGeometryUtils.js")
        three_license = await client.get("/dashboard/vendor/three/LICENSE")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "zeroone", "auth_required": False}
    assert "ZEROONE" in root.text
    assert "/dashboard/assets/ceo-profile.png" in root.text
    assert hq.status_code == 200
    assert "3d.js" in hq.text
    assert "/dashboard/vendor/three/build/three.module.js" in hq.text
    assert "https://unpkg.com/three" not in hq.text
    assert favicon.status_code == 200 and "<svg" in favicon.text
    assert world.status_code == 200 and "buildOffice" in world.text
    assert portrait.status_code == 200 and portrait.headers["content-type"].startswith("image/png")
    assert all(response.status_code == 200 for response in (three_core, orbit_controls, gltf_loader, skeleton_utils, geometry_utils))
    assert three_license.status_code == 200 and "MIT License" in three_license.text


@pytest.mark.asyncio
async def test_create_task_list_and_get_task():
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        response = await client.post("/tasks", json={"title": "  تحليل منتج جديد  ", "brief": "وصف واضح للمطلوب", "created_by": "owner-1"})
        assert response.status_code == 200
        task = response.json()
        listed = await client.get("/tasks")
        fetched = await client.get(f"/tasks/{task['id']}")
    assert task["title"] == "تحليل منتج جديد"
    assert task["created_by"] == "owner-1"
    assert listed.status_code == 200 and len(listed.json()) == 1
    assert fetched.status_code == 200 and fetched.json()["id"] == task["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"title": "", "brief": "وصف"},
    {"title": "   ", "brief": "وصف"},
    {"title": "عنوان", "brief": "  "},
    {"title": "x" * 161, "brief": "وصف"},
])
async def test_create_task_rejects_invalid_input(payload):
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        response = await client.post("/tasks", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_unknown_task_uses_real_404():
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        response = await client.get("/tasks/not-found")
    assert response.status_code == 404
    assert response.json()["detail"] == "task_not_found"


@pytest.mark.asyncio
async def test_company_state_reports_backend_data():
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        before = await client.get("/company/state")
        await client.post("/tasks", json={"title": "حملة تسويقية", "brief": "إنشاء خطة محتوى"})
        after = await client.get("/company/state")
    state = after.json()
    assert before.json()["company"]["truth_source"] == "backend"
    assert len(state["employees"]) == 6
    ceo = next(employee for employee in state["employees"] if employee["id"] == "ceo")
    assert ceo["role"] == "ceo"
    assert ceo["current_task"] == "لا توجد مهمة وكيل مخصصة"
    assert state["metrics"]["completed_tasks"] == 1
    assert state["tasks"][-1]["status"] == "done"


def test_websocket_receives_live_task_events():
    with TestClient(api_module.app) as client:
        with client.websocket_connect("/ws/live") as websocket:
            response = client.post("/tasks", json={"title": "مهمة بث حي", "brief": "اختبار WebSocket"})
            assert response.status_code == 200
            event = websocket.receive_json()
    assert event["kind"] == "created"
    assert event["task_id"] == response.json()["id"]


@pytest.mark.asyncio
async def test_task_response_carries_plan_and_idle_employees_have_no_assignment():
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        created = await client.post("/tasks", json={"title": "تصميم موقع جديد", "brief": "واجهة تفاعلية"})
        state = (await client.get("/company/state")).json()
    plan = created.json()["plan"]
    assert [step["role"] for step in plan] == ["designer", "developer", "qa_reviewer"]
    assert all(step["reason"] and step["objective"] and step["deliverable"] for step in plan)
    # المهمة اكتملت، فلا موظف يحمل تكليفًا نشطًا ولا طابورًا
    assert all(e["assignment"] is None and e["queued_tasks"] == 0 for e in state["employees"])


@pytest.mark.asyncio
async def test_api_key_is_required_when_configured(monkeypatch):
    monkeypatch.setattr(api_module, "API_KEY", "secret-key")
    async with AsyncClient(transport=ASGITransport(app=api_module.app), base_url="http://test") as client:
        body = {"title": "تصميم شعار", "brief": "ألوان"}
        assert (await client.post("/tasks", json=body)).status_code == 401
        assert (await client.post("/tasks", json=body, headers={"X-API-Key": "wrong"})).status_code == 401
        assert (await client.post("/tasks", json=body, headers={"X-API-Key": "secret-key"})).status_code == 200
        assert (await client.get("/health")).json()["auth_required"] is True
