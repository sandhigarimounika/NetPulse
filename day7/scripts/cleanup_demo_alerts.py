import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import AlertRow


def main() -> None:
    deleted = 0
    with SessionLocal() as session:
        demo_alerts = session.scalars(
            select(AlertRow).where(AlertRow.message.startswith("DEMO:"))
        ).all()
        deleted = len(demo_alerts)
        for alert in demo_alerts:
            session.delete(alert)
        session.commit()
    print(f"Deleted demo alerts: {deleted}")


if __name__ == "__main__":
    main()
