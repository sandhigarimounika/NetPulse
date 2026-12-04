from datetime import datetime, timezone

from app.models import AlertResponse, DeviceCreate, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository


def test_in_memory_repository():
    repository = InMemoryDeviceRepository()
    data = DeviceCreate.model_validate({
        "device_id": "RTR-101",
        "name": "Router",
        "device_type": "router",
        "ip_address": "192.0.2.1",
    })
    device = DeviceResponse(**data.model_dump())
    repository.add_device(device)
    assert repository.get_device("RTR-101") == device
    assert repository.update_status("RTR-101", "offline").status == "offline"
    repository.save_alert(AlertResponse(
        device_id="RTR-101",
        message="Device RTR-101 went offline.",
        timestamp=datetime.now(timezone.utc),
    ))
    assert len(repository.list_alerts()) == 1
