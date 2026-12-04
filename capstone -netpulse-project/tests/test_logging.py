import json

from fastapi.testclient import TestClient

from app.logging_config import configure_logging, redact_sensitive_fields
from app.main import create_app


def test_redaction_masks_fake_sensitive_fields():
    event = {
        "event": "redaction_demo",
        "token": "DEMO-DO-NOT-USE",
        "device_id": "RTR-TEST",
    }
    rendered = redact_sensitive_fields(None, "info", event)
    assert rendered["token"] == "***"
    assert rendered["device_id"] == "RTR-TEST"
    assert "DEMO-DO-NOT-USE" not in json.dumps(rendered)


def test_structured_request_tracing(database_url: str, caplog):
    configure_logging()
    app = create_app(database_url)
    from app.db.database import Base
    from app.db.models import UserRow
    from app.security import create_access_token, hash_password
    from datetime import datetime, timezone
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
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + create_access_token("admin", "admin")
        response = client.post("/devices", json={
            "device_id": "RTR-401",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.0.2.41",
            "status": "online",
        }, headers={"X-Request-ID": "lab-trace-401"})
        assert response.status_code == 201
        patch = client.patch(
            "/devices/RTR-401/status",
            json={"status": "offline"},
            headers={"X-Request-ID": "lab-trace-401"},
        )
        assert patch.status_code == 200
        repeated = client.patch(
            "/devices/RTR-401/status",
            json={"status": "offline"},
            headers={"X-Request-ID": "lab-trace-401"},
        )
        assert repeated.status_code == 200

    captured = caplog.text
    assert "DEMO-DO-NOT-USE" not in captured
    assert "lab-trace-401" in captured
    assert "device_status_changed" in captured
    assert "offline_alert_created" in captured
    assert "request_completed" in captured
