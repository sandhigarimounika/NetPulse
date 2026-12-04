from __future__ import annotations

import structlog
from typing import Literal

from app import events
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger("netpulse")


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, data: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(data.device_id) is not None:
            raise DeviceAlreadyExistsError(data.device_id)
        device = DeviceResponse(**data.model_dump())
        self._repository.add_device(device)
        logger.info("device_registered", device_id=device.device_id)
        return device

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def list_filtered(
        self,
        *,
        status: Literal["online", "offline"] | None = None,
        device_type: Literal["router", "switch", "server"] | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = self._repository.list_devices()
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            needle = search.casefold()
            devices = [
                device
                for device in devices
                if needle in device.name.casefold()
                or needle in device.device_id.casefold()
                or needle in str(device.ip_address).casefold()
            ]
        devices.sort(key=lambda device: device.device_id)
        if limit is None and offset > 0:
            limit = 50
        if limit is None:
            return devices[offset:]
        return devices[offset:offset + limit]

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        counts = {"online": 0, "offline": 0}
        for device in devices:
            counts[device.status] += 1
        return DeviceSummary(
            total_devices=len(devices),
            online_count=counts["online"],
            offline_count=counts["offline"],
            device_types=sorted({device.device_type for device in devices}),
        )

    def get(self, device_id: str) -> DeviceResponse:
        return self.get_device(device_id)

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self._repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        logger.info("device_status_changed", device_id=device_id, status=status)
        if previous.status == "online" and updated.status == "offline":
            events.create_offline_alert(self._repository, device_id)
            logger.warning("offline_alert_created", device_id=device_id)
        return updated
