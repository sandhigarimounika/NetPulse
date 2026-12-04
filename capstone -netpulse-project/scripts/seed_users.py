import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

base_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base_dir))
load_dotenv(base_dir / ".env")

from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


USERS = (
    ("admin", "DEMO_ADMIN_PASSWORD", "admin"),
    ("viewer", "DEMO_VIEWER_PASSWORD", "viewer"),
)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for username, password_env, role in USERS:
            password = os.getenv(password_env)
            if not password:
                print(f"Missing local environment value: {password_env}")
                skipped += 1
                continue
            if len(password) < 12:
                print(f"{password_env} must be at least 12 characters")
                skipped += 1
                continue

            existing = session.scalar(
                select(UserRow).where(UserRow.username == username)
            )
            if existing is not None:
                skipped += 1
                continue

            session.add(UserRow(
                username=username,
                hashed_password=hash_password(password),
                role=role,
                is_active=True,
                created_at=datetime.now(timezone.utc),
            ))
            inserted += 1

        session.commit()

    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
