from fastapi.testclient import TestClient

from app.main import create_app


def test_registered_device_is_visible(client: TestClient):
    response = client.post("/devices", json={
        "device_id": "RTR-101",
        "name": " Router ",
        "device_type": "router",
        "ip_address": "192.0.2.1",
    })
    assert response.status_code == 201
    device = response.json()
    assert device["name"] == "Router"
    assert client.get("/devices/RTR-101").json() == device
    assert client.get("/devices").json() == [device]


def test_unknown_and_duplicate_responses(client: TestClient):
    payload = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.0.2.1",
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json=payload).status_code == 409
    assert client.get("/devices/unknown").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404


def test_database_endpoints_preserve_alert_and_probe_behavior(client: TestClient):
    payload = {
        "device_id": "RTR-401",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.0.2.41",
        "status": "online",
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json={
        "device_id": "SW-402",
        "name": "Floor Switch",
        "device_type": "switch",
        "ip_address": "192.0.2.42",
        "status": "online",
    }).status_code == 201
    assert client.get("/devices/summary").json() == {
        "total_devices": 2,
        "online_count": 2,
        "offline_count": 0,
        "device_types": ["router", "switch"],
    }
    for _ in range(2):
        response = client.patch(
            "/devices/RTR-401/status",
            json={"status": "offline"},
        )
        assert response.status_code == 200
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-401"
    assert client.get("/devices/RTR-401/probe").json() == {
        "device_id": "RTR-401",
        "reachable": True,
        "simulated": True,
    }
    assert client.get("/alerts").json() == alerts
    assert client.get("/health").json() == {"status": "ok"}


def test_request_id_headers_and_invalid_header(client: TestClient):
    generated = client.get("/health")
    assert generated.status_code == 200
    assert 1 <= len(generated.headers["X-Request-ID"]) <= 64

    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-401"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-401"

    invalid = client.get("/health", headers={"X-Request-ID": "bad header!"})
    assert invalid.headers["X-Request-ID"] != "bad header!"


def test_device_list_filters_sorting_and_pagination(client: TestClient):
    for index in range(1, 8):
        payload = {
            "device_id": f"RTR-{800-index}",
            "name": f"Cisco Router {index}",
            "device_type": "router",
            "ip_address": f"192.0.2.{index}",
            "status": "offline" if index % 2 == 0 else "online",
        }
        assert client.post("/devices", json=payload).status_code == 201

    offline = client.get("/devices", params={"status": "offline"}).json()
    assert offline
    assert all(device["status"] == "offline" for device in offline)
    assert [device["device_id"] for device in offline] == sorted(
        device["device_id"] for device in offline
    )

    searched = client.get("/devices", params={"search": "Cisco"}).json()
    assert len(searched) == 7

    page = client.get("/devices", params={"limit": 2, "offset": 2}).json()
    assert len(page) == 2
    assert client.get("/devices", params={"limit": 0}).status_code == 422
    assert client.get("/devices", params={"limit": 101}).status_code == 422
    assert client.get("/devices", params={"offset": -1}).status_code == 422


def test_combined_search_status_and_device_type(client: TestClient):
    devices = [
        ("RTR-CHENNAI", "Chennai-Edge-Router", "router", "192.168.80.10", "online"),
        ("RTR-MUMBAI", "Mumbai-Core-Router", "router", "192.168.80.11", "offline"),
        ("SW-CHENNAI", "Chennai-Core-Switch", "switch", "192.168.80.12", "online"),
    ]
    for device_id, name, device_type, ip_address, status in devices:
        response = client.post("/devices", json={
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "ip_address": ip_address,
            "status": status,
        })
        assert response.status_code == 201

    combined = client.get("/devices", params={
        "search": "Chennai",
        "status": "online",
        "device_type": "router",
    }).json()
    assert [device["device_id"] for device in combined] == ["RTR-CHENNAI"]

    ip_search = client.get("/devices", params={"search": "192.168.80.12"}).json()
    assert [device["device_id"] for device in ip_search] == ["SW-CHENNAI"]
    assert client.get("/devices", params={"search": "NoSuchDevice"}).json() == []


def test_devices_and_alerts_survive_application_restart(database_url: str):
    from app.db.database import Base
    from app.db.models import UserRow
    from app.security import create_access_token, hash_password
    from datetime import datetime, timezone

    app = create_app(database_url)
    Base.metadata.create_all(bind=app.state.session_factory.kw["bind"])
    with app.state.session_factory() as session:
        session.add(UserRow(
            username="admin",
            hashed_password=hash_password("Admin-Demo-Password-123"),
            role="admin",
            is_active=True,
            created_at=datetime.now(timezone.utc),
        ))
        session.commit()
    token = "Bearer " + create_access_token("admin", "admin")

    with TestClient(app) as first_client:
        first_client.headers["Authorization"] = token
        assert first_client.post("/devices", json={
            "device_id": "RTR-401",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.0.2.41",
        }).status_code == 201
        assert first_client.patch(
            "/devices/RTR-401/status",
            json={"status": "offline"},
        ).status_code == 200
        first_alerts = first_client.get("/alerts").json()
    with TestClient(create_app(database_url)) as restarted_client:
        restarted_client.headers["Authorization"] = token
        assert restarted_client.get("/devices/RTR-401").json()["status"] == "offline"
        assert restarted_client.get("/alerts").json() == first_alerts
