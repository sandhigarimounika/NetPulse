import pytest
from pydantic import ValidationError

from app.models import DeviceCreate, StatusUpdate


def test_valid_device():
    device = DeviceCreate.model_validate({
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    })
    assert device.status == "online"


@pytest.mark.parametrize("address", ["192.168.10.999", "not-an-ip"])
def test_invalid_ipv4(address):
    with pytest.raises(ValidationError):
        DeviceCreate.model_validate({
            "device_id": "RTR-101",
            "name": "Router",
            "device_type": "router",
            "ip_address": address,
        })


def test_status_update():
    assert StatusUpdate.model_validate({"status": "offline"}).status == "offline"
