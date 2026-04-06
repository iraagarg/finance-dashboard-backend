from datetime import date


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_login_success(client):
    r = client.post("/auth/login", json={"email": "admin@test.com", "password": "password12345"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password(client):
    r = client.post("/auth/login", json={"email": "admin@test.com", "password": "wrong"})
    assert r.status_code == 401


def test_inactive_user_cannot_login(client):
    r = client.post(
        "/auth/login",
        json={"email": "inactive@test.com", "password": "password12345"},
    )
    assert r.status_code == 403


def test_validation_error(client):
    r = client.post("/auth/login", json={"email": "not-an-email", "password": "x"})
    assert r.status_code == 422
    assert r.json()["message"] == "Request validation failed"


def test_records_forbidden_viewer(client):
    r = client.post("/auth/login", json={"email": "viewer@test.com", "password": "password12345"})
    token = r.json()["access_token"]
    r2 = client.get("/records", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 403


def test_crud_record_admin(client):
    r = client.post("/auth/login", json={"email": "admin@test.com", "password": "password12345"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = client.post(
        "/records",
        headers=h,
        json={
            "amount": 42.5,
            "type": "expense",
            "category": "Office",
            "record_date": str(date.today()),
            "notes": "Paper",
        },
    )
    assert r2.status_code == 201
    rid = r2.json()["id"]
    r3 = client.get("/dashboard/summary", headers=h)
    assert r3.status_code == 200
    assert r3.json()["record_count"] == 1
    r4 = client.patch(
        f"/records/{rid}",
        headers=h,
        json={"amount": 50.0},
    )
    assert r4.status_code == 200
    assert r4.json()["amount"] == 50.0
    r5 = client.delete(f"/records/{rid}", headers=h)
    assert r5.status_code == 204
    r6 = client.get("/records", headers=h)
    assert r6.json() == []


def test_negative_amount_rejected(client):
    r = client.post("/auth/login", json={"email": "admin@test.com", "password": "password12345"})
    token = r.json()["access_token"]
    r2 = client.post(
        "/records",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "amount": -1,
            "type": "expense",
            "category": "x",
            "record_date": str(date.today()),
        },
    )
    assert r2.status_code == 422


def test_analyst_read_only_records(client):
    r = client.post("/auth/login", json={"email": "analyst@test.com", "password": "password12345"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/records", headers=h).status_code == 200
    assert (
        client.post(
            "/records",
            headers=h,
            json={
                "amount": 10.0,
                "type": "income",
                "category": "x",
                "record_date": str(date.today()),
            },
        ).status_code
        == 403
    )
    assert client.patch("/records/1", headers=h, json={"amount": 50.0}).status_code == 403
    assert client.delete("/records/1", headers=h).status_code == 403


def test_viewer_dashboard_ok_records_forbidden(client):
    r = client.post("/auth/login", json={"email": "viewer@test.com", "password": "password12345"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/dashboard/summary", headers=h).status_code == 200
    assert client.get("/dashboard/recent", headers=h).status_code == 200
    assert client.get("/records", headers=h).status_code == 403


def test_non_admin_cannot_manage_users(client):
    for email in ("analyst@test.com", "viewer@test.com"):
        r = client.post("/auth/login", json={"email": email, "password": "password12345"})
        h = {"Authorization": f"Bearer {r.json()['access_token']}"}
        assert client.get("/users", headers=h).status_code == 403
