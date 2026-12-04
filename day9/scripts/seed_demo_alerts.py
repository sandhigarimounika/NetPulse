import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = [
    ("RTR-106", "DEMO: Chennai edge router link degraded.", "2026-12-04T08:00:00"),
    ("RTR-106", "DEMO: Chennai edge router packet loss restored.", "2026-12-04T08:05:00"),
    ("RTR-107", "DEMO: Chennai backup router offline.", "2026-12-04T08:10:00"),
    ("DEMO-Branch-Switch-03", "DEMO: Branch switch is offline.", "2026-12-04T08:15:00"),
]


def main() -> None:
    base = Path(__file__).resolve().parents[1]
    backup_dir = base / "docs" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    source_db = base / "netpulse.db"
    backup_db = backup_dir / "netpulse.before-hands-on-7.db"

    if source_db.exists() and not backup_db.exists():
        shutil.copy2(source_db, backup_db)

    Base.metadata.create_all(bind=engine)
    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for device_id, message, timestamp_text in DEMO_ALERTS:
            device = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == device_id)
            )
            if device is None:
                skipped += 1
                continue

            timestamp = datetime.fromisoformat(timestamp_text)
            existing = session.scalar(
                select(AlertRow).where(
                    AlertRow.device_id == device_id,
                    AlertRow.message == message,
                    AlertRow.timestamp == timestamp,
                )
            )
            if existing is not None:
                skipped += 1
                continue

            session.add(AlertRow(
                device_id=device_id,
                message=message,
                timestamp=timestamp,
            ))
            inserted += 1

        session.commit()

    print(f"Backup: {backup_db}")
    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
