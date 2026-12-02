from datetime import datetime, timezone

from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository


def test_device_changes_only_through_repository():
    repo = InMemoryDeviceRepository()
    device_id = "RTR-101"
    device = DeviceResponse(
        device_id=device_id, name="Core", device_type="router", ip_address="192.0.2.1"
    )
    repo.add_device(device)
    device.name = "Changed input"
    repo.list_devices()[0].name = "Changed listing"
    fetched = repo.get_device(device_id)
    assert fetched is not None and fetched.name == "Core"
    fetched.name = "Changed lookup"

    updated = repo.update_status(device_id, "offline")
    assert updated is not None and updated.name == "Core" and updated.status == "offline"
    updated.status = "online"
    assert repo.list_devices()[0].status == "offline"
    assert repo.update_status("unknown", "offline") is None
    assert InMemoryDeviceRepository().list_devices() == []


def test_alert_history_is_detached_from_inputs_and_results():
    repo = InMemoryDeviceRepository()
    alert = AlertResponse(device_id="RTR-101", message="Offline", timestamp=datetime.now(timezone.utc))
    repo.save_alert(alert)
    alert.message = "Offline again"
    repo.save_alert(alert)
    history = repo.list_alerts()
    history[0].message = "Changed listing"
    history.clear()
    assert [item.message for item in repo.list_alerts()] == ["Offline", "Offline again"]
    assert InMemoryDeviceRepository().list_alerts() == []
