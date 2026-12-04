from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.models import UserRow
from app.security import create_access_token, hash_password
from app.db.models import UserRow


def add_user(app, username: str, role: str, password: str, active: bool = True) -> None:
    with app.state.session_factory() as session:
        session.add(UserRow(
            username=username,
            hashed_password=hash_password(password),
            role=role,
            is_active=active,
            created_at=datetime.now(timezone.utc),
        ))
        session.commit()


def test_login_profile_missing_and_viewer_permissions(client: TestClient):
    app = client.app
    add_user(app, "viewer", "viewer", "Viewer-Demo-Password-123")

    login = client.post("/auth/login", json={
        "username": "viewer",
        "password": "Viewer-Demo-Password-123",
    })
    assert login.status_code == 200
    viewer_token = login.json()["access_token"]

    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {viewer_token}"})
    assert profile.status_code == 200
    assert profile.json()["username"] == "viewer"
    assert profile.json()["role"] == "viewer"
    assert "hashed_password" not in profile.json()

    assert client.post("/devices", json={
        "device_id": "RTR-FORBIDDEN",
        "name": "Forbidden Router",
        "device_type": "router",
        "ip_address": "192.0.2.90",
    }, headers={"Authorization": f"Bearer {viewer_token}"}).status_code == 403

    original = dict(client.headers)
    client.headers.pop("Authorization", None)
    assert client.get("/devices").status_code == 401
    client.headers.update(original)


def test_seed_style_duplicate_is_skipped(client: TestClient):
    app = client.app
    with app.state.session_factory() as session:
        from sqlalchemy import select
        matches = session.scalars(
            select(UserRow).where(UserRow.username == "admin")
        ).all()
        assert len(matches) == 1


def test_invalid_malformed_and_expired_tokens(client: TestClient):
    assert client.get("/devices", headers={
        "Authorization": "Bearer not-a-token"
    }).status_code == 401

    expired = jwt.encode(
        {
            "sub": "admin",
            "role": "admin",
            "iat": datetime.now(timezone.utc) - timedelta(minutes=60),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=30),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/devices", headers={
        "Authorization": f"Bearer {expired}"
    }).status_code == 401

    tampered = create_access_token("admin", "admin")[:-1] + "x"
    assert client.get("/devices", headers={
        "Authorization": f"Bearer {tampered}"
    }).status_code == 401


def test_security_headers_and_cors(client: TestClient):
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    cors = client.options(
        "/devices",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors.status_code == 200
    assert "127.0.0.1:5173" in cors.headers["access-control-allow-origin"]
