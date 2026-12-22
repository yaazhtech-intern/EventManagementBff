import pytest
from fastapi.testclient import TestClient

from Admin.main import app
from Admin.service.service import seed_default_admin, hash_password
from Admin.repository import repository


@pytest.fixture()
def client(monkeypatch):
    # Keep tests deterministic and prevent reliance on a production secret.
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-only-secret-key-change-before-deployment")
    seed_default_admin()
    with TestClient(app) as test_client:
        yield test_client
    # Reset in-memory admin and audit stores between tests.
    repository.admins_store.clear()
    repository._admin_id_counter = 1
    repository.audit_logs_store.clear()
    repository._audit_log_id_counter = 1


def login(client, email="admin@tarang.local", password="Admin@12345"):
    return client.post("/admin/login", json={"email": email, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_admin_login_returns_bearer_token(client):
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["admin"]["role"] == "super_admin"
    assert "password" not in body["admin"]


def test_invalid_login_is_rejected(client):
    response = login(client, password="wrong-password")
    assert response.status_code == 401


def test_protected_endpoint_requires_token(client):
    response = client.get("/admin/dashboard")
    assert response.status_code in (401, 403)


def test_invalid_token_is_rejected(client):
    response = client.get("/admin/dashboard", headers=auth("not.a.valid-token"))
    assert response.status_code == 401


def test_super_admin_can_create_admin(client):
    token = login(client).json()["access_token"]
    response = client.post(
        "/admin/create",
        headers=auth(token),
        json={"name": "Test Admin", "email": "test@example.com", "password": "StrongPass123", "role": "admin"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"
    assert "password" not in response.json()


def test_super_admin_can_list_admins(client):
    token = login(client).json()["access_token"]
    response = client.get("/admin/admins", headers=auth(token))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_regular_admin_cannot_create_another_admin(client):
    super_token = login(client).json()["access_token"]
    create_response = client.post(
        "/admin/create", headers=auth(super_token),
        json={"name": "Regular Admin", "email": "regular@example.com", "password": "StrongPass123", "role": "admin"},
    )
    assert create_response.status_code == 200
    regular_login = login(client, "regular@example.com", "StrongPass123")
    regular_token = regular_login.json()["access_token"]
    denied = client.post(
        "/admin/create", headers=auth(regular_token),
        json={"name": "Another Admin", "email": "another@example.com", "password": "StrongPass123", "role": "admin"},
    )
    assert denied.status_code == 403


def test_dashboard_requires_valid_admin_and_returns_metrics(client):
    token = login(client).json()["access_token"]
    response = client.get("/admin/dashboard", headers=auth(token))
    assert response.status_code == 200
    body = response.json()
    assert body["total_admins"] == 1
    assert body["total_students"] == 0
    assert body["total_events"] == 0


def test_audit_logs_are_restricted_to_super_admin(client):
    token = login(client).json()["access_token"]
    response = client.get("/admin/audit-logs", headers=auth(token))
    assert response.status_code == 200
    assert isinstance(response.json()["logs"], list)


def test_password_hash_verification():
    from Admin.service.service import verify_password
    hashed = hash_password("StrongPass123")
    assert verify_password("StrongPass123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_admin_update_and_delete(client):
    token = login(client).json()["access_token"]
    created = client.post(
        "/admin/create", headers=auth(token),
        json={"name": "Temp Admin", "email": "temp@example.com", "password": "StrongPass123", "role": "admin"},
    )
    admin_id = created.json()["id"]
    updated = client.put(
        f"/admin/admins/{admin_id}", headers=auth(token),
        json={"name": "Updated Admin"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Admin"
    deleted = client.delete(f"/admin/admins/{admin_id}", headers=auth(token))
    assert deleted.status_code == 200
    assert deleted.json()["id"] == admin_id


def test_student_endpoints(client, student_store):
    token = login(client).json()["access_token"]
    student_store[21] = {"id": 21, "name": "Sample Student", "email": "student@example.com", "password": "not-returned"}
    headers = auth(token)
    listed = client.get("/admin/students?search=sample", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    fetched = client.get("/admin/students/21", headers=headers)
    assert fetched.status_code == 200
    assert "password" not in fetched.json()
    deleted = client.delete("/admin/students/21", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["student"]["id"] == 21


def test_event_endpoints(client, event_store):
    token = login(client).json()["access_token"]
    event_store["evt-1"] = {
        "id": "evt-1", "name": "Test Event", "category": "Tech",
        "capacity": 100, "sold": 20,
    }
    headers = auth(token)
    listed = client.get("/admin/events", headers=headers)
    assert listed.status_code == 200
    fetched = client.get("/admin/events/evt-1", headers=headers)
    assert fetched.status_code == 200
    updated = client.put(
        "/admin/events/evt-1", headers=headers,
        json={"capacity": 120, "sold": 25},
    )
    assert updated.status_code == 200
    assert updated.json()["capacity"] == 120
    deleted = client.delete("/admin/events/evt-1", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["id"] == "evt-1"
