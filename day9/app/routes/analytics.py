from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models_analytics import DeviceAnalytics
from app.repositories.analytics_repository import AnalyticsRepository
from app.auth import get_current_user


def analytics_router() -> APIRouter:
    router = APIRouter()

    @router.get("/analytics/devices", tags=["analytics"])
    def get_device_analytics(
        session: Session = Depends(get_session),
        _: object = Depends(get_current_user),
    ) -> DeviceAnalytics:
        repository = AnalyticsRepository(session)
        totals = repository.get_device_totals()
        repeated = repository.get_repeated_alert_devices()
        return DeviceAnalytics(
            total_devices=totals["total"],
            online_devices=totals["online"],
            offline_devices=totals["offline"],
            device_types=repository.get_device_type_counts(),
            total_alerts=repository.get_alert_total(),
            repeated_alert_devices=repeated,
            repeated_alert_device_count=len(repeated),
            latest_alerts=repository.get_latest_alerts(),
        )

    return router
