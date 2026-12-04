import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow


DEVICE_ROWS = [
    ("DEMO-Cisco-Core-Router-01", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("DEMO-Branch-Router-02", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("DEMO-Office-Router-03", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("DEMO-Edge-Router-04", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("DEMO-Lab-Router-05", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("DEMO-Cisco-Edge-Switch-01", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("DEMO-Floor-Switch-02", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("DEMO-Branch-Switch-03", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("DEMO-Lab-Switch-04", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("DEMO-Access-Switch-05", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("DEMO-App-Server-01", "App-Server-01", "server", "172.16.60.31", "online"),
    ("DEMO-Database-Server-02", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("DEMO-Backup-Server-03", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("DEMO-File-Server-04", "File-Server-04", "server", "172.16.60.34", "online"),
    ("DEMO-Monitoring-Server-05", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for device_id, name, device_type, ip_address, status in DEVICE_ROWS:
            existing_by_name = session.scalar(
                select(DeviceRow).where(DeviceRow.name == name)
            )
            existing_by_ip = session.scalar(
                select(DeviceRow).where(DeviceRow.ip_address == ip_address)
            )
            if existing_by_name is not None or existing_by_ip is not None:
                skipped += 1
                continue

            session.add(DeviceRow(
                device_id=device_id,
                name=name,
                device_type=device_type,
                ip_address=ip_address,
                status=status,
            ))
            inserted += 1

        session.commit()

    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
