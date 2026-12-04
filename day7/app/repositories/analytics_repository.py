from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_totals(self) -> dict[str, int]:
        total = self._session.scalar(select(func.count()).select_from(DeviceRow)) or 0
        online = self._session.scalar(
            select(func.count()).select_from(DeviceRow).where(
                and_(DeviceRow.status == "online", or_(DeviceRow.device_id.is_not(None), True))
            )
        ) or 0
        offline = self._session.scalar(
            select(func.count()).select_from(DeviceRow).where(DeviceRow.status == "offline")
        ) or 0
        return {"total": total, "online": online, "offline": offline}

    def get_device_type_counts(self) -> dict[str, dict[str, int]]:
        counts = {
            "router": {"online": 0, "offline": 0},
            "switch": {"online": 0, "offline": 0},
            "server": {"online": 0, "offline": 0},
        }
        rows = self._session.execute(
            select(DeviceRow.device_type, DeviceRow.status, func.count())
            .where(
                or_(DeviceRow.device_type == "router",
                    DeviceRow.device_type == "switch",
                    DeviceRow.device_type == "server")
            )
            .group_by(DeviceRow.device_type, DeviceRow.status)
            .order_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        for device_type, status, count in rows:
            if device_type in counts and status in ("online", "offline"):
                counts[device_type][status] = count
        return counts

    def get_alert_total(self) -> int:
        return self._session.scalar(select(func.count()).select_from(AlertRow)) or 0

    def get_repeated_alert_devices(self) -> list[dict]:
        rows = self._session.execute(
            select(AlertRow.device_id, DeviceRow.name, func.count(AlertRow.id))
            .select_from(AlertRow)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id, isouter=False)
            .group_by(AlertRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), AlertRow.device_id)
        ).all()
        return [
            {"device_id": device_id, "name": name, "alert_count": count}
            for device_id, name, count in rows
        ]

    def get_latest_alerts(self) -> list[dict]:
        max_timestamp = (
            select(AlertRow.device_id, func.max(AlertRow.timestamp).label("latest"))
            .group_by(AlertRow.device_id)
            .subquery()
        )
        rows = self._session.execute(
            select(AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
            .select_from(AlertRow)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id, isouter=False)
            .join(
                max_timestamp,
                and_(
                    max_timestamp.c.device_id == AlertRow.device_id,
                    max_timestamp.c.latest == AlertRow.timestamp,
                ),
                isouter=False,
            )
            .order_by(AlertRow.timestamp.desc(), AlertRow.device_id)
        ).all()
        return [
            {"device_id": device_id, "name": name, "message": message, "timestamp": timestamp}
            for device_id, name, message, timestamp in rows
        ]
