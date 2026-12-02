import asyncio
from datetime import timedelta

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


@pytest.fixture
def router():
    return DeviceCreate.model_validate({
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.168.10.1",
    })


def test_registration(service, router):
    stored = service.register(router)
    assert stored.device_id == "RTR-101"
    assert service.get("RTR-101") == stored
    assert service.list() == [stored]


def test_empty_summary(service):
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0, "device_types": [],
    }


def test_summary_counts_current_status_and_sorts_unique_types(service, router):
    service.register(router.model_copy(update={"device_id": "SW-102", "device_type": "switch"}))
    service.register(router)
    service.register(router.model_copy(update={"device_id": "RTR-103"}))
    service.update_status(router.device_id, "offline")
    assert service.get_device_summary().model_dump() == {
        "total_devices": 3, "online_count": 2, "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_simulated_probe():
    assert asyncio.run(simulate_device_probe("RTR-101")) == {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    }


def test_duplicate_registration(service, router):
    original = service.register(router)
    router.name = "Replacement"
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(router)
    assert service.get("RTR-101") == original


def test_missing_device(service):
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing", "offline")
    assert service.list_alerts() == []


def test_initial_offline_registration(service, router):
    router.status = "offline"
    service.register(router)
    assert service.list_alerts() == []


def test_alert_only_on_each_online_to_offline_transition(service, router):
    service.register(router)
    assert service.update_status("RTR-101", "offline").status == "offline"
    alert, = service.list_alerts()
    assert alert.device_id == "RTR-101" and "offline" in alert.message
    assert alert.timestamp.utcoffset() == timedelta(0)
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "online")
    assert service.list_alerts() == [alert]
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 2
