import asyncio
from datetime import timedelta

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


@pytest.fixture
def router():
    return DeviceCreate.model_validate({
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    })


def test_registration(service, router):
    stored = service.register(router)
    assert stored.device_id == "RTR-101"
    assert service.get("RTR-101") == stored
    assert service.list() == [stored]


def test_summary(service, router):
    service.register(router)
    service.register(router.model_copy(update={"device_id": "SW-102", "device_type": "switch"}))
    service.update_status("RTR-101", "offline")
    assert service.get_device_summary().model_dump() == {
        "total_devices": 2,
        "online_count": 1,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_duplicate_and_missing(service, router):
    service.register(router)
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(router)
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")


def test_alert_only_on_online_to_offline(service, router):
    service.register(router)
    service.update_status("RTR-101", "offline")
    alert, = service.list_alerts()
    assert alert.device_id == "RTR-101"
    assert alert.timestamp.utcoffset() == timedelta(0)
    service.update_status("RTR-101", "offline")
    assert service.list_alerts() == [alert]
    service.update_status("RTR-101", "online")
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 2


def test_initial_offline_registration(service, router):
    service.register(router.model_copy(update={"status": "offline"}))
    assert service.list_alerts() == []


def test_simulated_probe():
    assert asyncio.run(simulate_device_probe("RTR-101")) == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
