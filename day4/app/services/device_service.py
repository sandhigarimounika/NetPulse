import structlog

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
