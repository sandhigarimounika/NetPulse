from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.db.models import AlertRow
from app.db.database import get_session


def test_analytics_endpoint_grouped_totals_and_empty_alerts(client: TestClient):
    payload = {
        "device_id": "RTR-ANALYTICS",
        "name": "Analytics Router",
        "device_type": "router",
        "ip_address": "192.0.2.80",
        "status": "online",
    }
    assert client.post("/devices", json=payload).status_code == 201

    response = client.get("/analytics/devices")
    assert response.status_code == 200
    data = response.json()
    assert data["total_devices"] >= 1
    assert data["online_devices"] >= 1
    assert data["device_types"]["router"]["online"] >= 1
    assert data["total_alerts"] == 0
    assert data["repeated_alert_devices"] == []
    assert data["latest_alerts"] == []


def test_analytics_joins_grouping_having_and_latest(database_url: str):
    from app.main import create_app

    with TestClient(create_app(database_url)) as client:
        for index, status in enumerate(("online", "offline"), start=1):
            assert client.post("/devices", json={
                "device_id": f"RTR-7{index}",
                "name": f"Analytics Router {index}",
                "device_type": "router",
                "ip_address": f"192.0.2.{70 + index}",
                "status": status,
            }).status_code == 201

        app = client.app
        factory = app.state.session_factory
        with factory() as session:
            now = datetime.now(timezone.utc)
            session.add_all([
                AlertRow(device_id="RTR-71", message="one", timestamp=now),
                AlertRow(device_id="RTR-71", message="two", timestamp=now),
                AlertRow(device_id="RTR-72", message="three", timestamp=now),
            ])
            session.commit()

        data = client.get("/analytics/devices").json()
        assert data["total_alerts"] == 3
        repeated = data["repeated_alert_devices"]
        assert repeated[0]["device_id"] == "RTR-71"
        assert repeated[0]["alert_count"] == 2
        assert data["repeated_alert_device_count"] == 1
        latest_by_id = {item["device_id"]: item for item in data["latest_alerts"]}
        assert set(latest_by_id) == {"RTR-71", "RTR-72"}
