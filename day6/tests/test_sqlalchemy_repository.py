from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db import models as db_models
from app.models import DeviceCreate, DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def test_sqlalchemy_repository(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as session:
        repository = SQLAlchemyDeviceRepository(session)
        data = DeviceCreate.model_validate({
            "device_id": "RTR-101",
            "name": "Router",
            "device_type": "router",
            "ip_address": "192.0.2.1",
        })
        repository.add_device(DeviceResponse(**data.model_dump()))
        session.commit()
        assert repository.get_device("RTR-101").device_id == "RTR-101"
