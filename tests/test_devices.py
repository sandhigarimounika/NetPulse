from fastapi.testclient import TestClient

from app.main import create_app


def test_registered_device_is_visible():
    with TestClient(create_app()) as client:
        response = client.post("/devices", json={
            "device_id": "RTR-101", "name": " Router ", "device_type": "router", "ip_address": "192.0.2.1",
        })
        assert response.status_code == 201
        device = response.json()
        assert device["name"] == "Router"
        assert client.get(f"/devices/{device['device_id']}").json() == device
        assert client.get("/devices").json() == [device]


def test_blank_name_is_not_stored():
    with TestClient(create_app()) as client:
        response = client.post("/devices", json={
            "device_id": "RTR-101", "name": "  ", "device_type": "router", "ip_address": "192.0.2.1",
        })
        assert response.status_code == 422
        assert client.get("/devices").json() == []


def test_unknown_device_returns_not_found():
    with TestClient(create_app()) as client:
        assert client.get("/devices/unknown").status_code == 404


def test_registration_requires_device_id():
    with TestClient(create_app()) as client:
        response = client.post("/devices", json={
            "name": "Router", "device_type": "router", "ip_address": "192.0.2.1",
        })
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["body", "device_id"]
