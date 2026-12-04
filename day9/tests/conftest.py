import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.db.database import Base
from app.db.models import UserRow
from app.security import create_access_token, hash_password
from datetime import datetime, timezone


@pytest.fixture
def database_url(tmp_path):
    return f"sqlite:///{(tmp_path / 'netpulse.db').as_posix()}"


@pytest.fixture
def client(database_url):
    app = create_app(database_url)
    with TestClient(app) as test_client:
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
        test_client.headers["Authorization"] = (
            "Bearer " + create_access_token("admin", "admin")
        )
        yield test_client
