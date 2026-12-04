from datetime import datetime

from pydantic import BaseModel


class DeviceStatusCount(BaseModel):
    online: int = 0
    offline: int = 0


class DeviceTypeAnalytics(BaseModel):
    router: DeviceStatusCount
    switch: DeviceStatusCount
    server: DeviceStatusCount


class RepeatedAlertDevice(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestAlert(BaseModel):
    device_id: str
    name: str
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    device_types: DeviceTypeAnalytics
    total_alerts: int
    repeated_alert_devices: list[RepeatedAlertDevice]
    repeated_alert_device_count: int
    latest_alerts: list[LatestAlert]
