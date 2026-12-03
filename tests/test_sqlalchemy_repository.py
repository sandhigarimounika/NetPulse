from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from starlette.requests import Request

from app.db.database import Base, create_database_engine, get_session
from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def session_factory(tmp_path) -> sessionmaker[Session]:
    database_url = f"sqlite:///{(tmp_path / 'repository.db').as_posix()}"
    engine = create_database_engine(database_url)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


def make_device() -> DeviceResponse:
    return DeviceResponse(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.0.2.1",
        status="online",
    )


def test_device_changes_persist_across_sessions(session_factory: sessionmaker[Session]):
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        repository.add_device(make_device())
        session.commit()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        assert repository.get_device("RTR-101") == make_device()
        updated = repository.update_status("RTR-101", "offline")
        assert updated is not None and updated.status == "offline"
        session.commit()

    with session_factory() as session:
        persisted = session.get(DeviceRow, "RTR-101")
        assert persisted is not None and persisted.status == "offline"


def test_status_and_alert_roll_back_together(session_factory: sessionmaker[Session]):
    with session_factory() as session:
        SQLAlchemyDeviceRepository(session).add_device(make_device())
        session.commit()

    app = FastAPI()
    app.state.session_factory = session_factory
    request = Request({"type": "http", "app": app})
    dependency = get_session(request)
    session = next(dependency)
    repository = SQLAlchemyDeviceRepository(session)
    repository.update_status("RTR-101", "offline")
    repository.save_alert(AlertResponse(
        device_id="RTR-101",
        message="Device RTR-101 went offline.",
        timestamp=datetime.now(timezone.utc),
    ))
    with pytest.raises(RuntimeError, match="injected failure"):
        dependency.throw(RuntimeError("injected failure"))

    with session_factory() as verification_session:
        device = verification_session.get(DeviceRow, "RTR-101")
        alerts = verification_session.scalars(select(AlertRow)).all()
        assert device is not None and device.status == "online"
        assert alerts == []
