from tempfile import TemporaryDirectory
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as directory:
        engine = create_engine(f"sqlite:///{Path(directory, 'crud-demo.db').as_posix()}")
        Base.metadata.create_all(bind=engine)

        with Session(engine) as session, session.begin():
            device = DeviceRow(
                device_id="DEMO-1",
                name="Demo Router",
                device_type="router",
                ip_address="192.0.2.10",
                status="online",
            )
            session.add(device)
            print("Create: added DEMO-1")

            device = session.get(DeviceRow, "DEMO-1")
            print(f"Read: found {device.name}")

            device.status = "offline"
            print(f"Update: changed status to {device.status}")

            session.delete(device)
            print("Delete: removed DEMO-1 with session.delete()")

        engine.dispose()


if __name__ == "__main__":
    main()
