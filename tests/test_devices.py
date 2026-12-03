from fastapi.testclient import TestClient

from app.main import create_app


def test_registered_device_is_visible(client: TestClient):
    response = client.post("/devices", json={
        "device_id": "RTR-101", "name": " Router ", "device_type": "router", "ip_address": "192.0.2.1",
    })
    assert response.status_code == 201
    device = response.json()
    assert device["name"] == "Router"
    assert client.get(f"/devices/{device['device_id']}").json() == device
    assert client.get("/devices").json() == [device]


def test_blank_name_is_not_stored(client: TestClient):
    response = client.post("/devices", json={
        "device_id": "RTR-101", "name": "  ", "device_type": "router", "ip_address": "192.0.2.1",
    })
    assert response.status_code == 422
    assert client.get("/devices").json() == []


def test_unknown_device_returns_not_found(client: TestClient):
    assert client.get("/devices/unknown").status_code == 404


def test_registration_requires_device_id(client: TestClient):
    response = client.post("/devices", json={
        "name": "Router", "device_type": "router", "ip_address": "192.0.2.1",
    })
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "device_id"]


def test_database_endpoints_preserve_alert_and_probe_behavior(client: TestClient):
    payload = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.0.2.1", "status": "online",
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json={
        **payload, "device_id": "SW-102", "name": "Floor Switch",
        "device_type": "switch", "ip_address": "192.0.2.2",
    }).status_code == 201

    assert client.get("/devices/summary").json() == {
        "total_devices": 2, "online_count": 2, "offline_count": 0,
        "device_types": ["router", "switch"],
    }
    for _ in range(2):
        response = client.patch(
            "/devices/RTR-101/status",
            json={"status": "offline"},
        )
        assert response.status_code == 200
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    }
    assert client.get("/devices/RTR-101").json()["status"] == "offline"
    assert client.get("/alerts").json() == alerts
    assert client.get("/health").json() == {"status": "ok"}


def test_duplicate_and_missing_device_responses(client: TestClient):
    payload = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.0.2.1",
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json=payload).status_code == 409
    assert client.patch(
        "/devices/missing/status",
        json={"status": "offline"},
    ).status_code == 404


def test_devices_and_alerts_survive_application_restart(database_url: str):
    with TestClient(create_app(database_url)) as first_client:
        assert first_client.post("/devices", json={
            "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
            "ip_address": "192.0.2.1",
        }).status_code == 201
        assert first_client.patch(
            "/devices/RTR-101/status",
            json={"status": "offline"},
        ).status_code == 200
        first_alerts = first_client.get("/alerts").json()

    with TestClient(create_app(database_url)) as restarted_client:
        assert restarted_client.get("/devices/RTR-101").json()["status"] == "offline"
        assert restarted_client.get("/alerts").json() == first_alerts
