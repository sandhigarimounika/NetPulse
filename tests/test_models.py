import pytest
from pydantic import ValidationError

from app.models import DeviceCreate, DeviceResponse, StatusUpdate


@pytest.mark.parametrize("device_type", ["router", "switch", "server"])
def test_device_response_preserves_registration(device_type):
    fields = {"device_id": "DEV-1", "name": "Core", "device_type": device_type, "ip_address": "192.0.2.1"}
    device = DeviceCreate(**fields)
    response = DeviceResponse(**device.model_dump())
    assert response.model_dump(mode="json") == {**fields, "status": "online"}


@pytest.mark.parametrize("override", [
    {"ip_address": "::1"}, {"ip_address": "192.0.2.256"},
    {"device_type": "printer"}, {"status": "unknown"},
])
def test_invalid_registration(override):
    fields = {"device_id": "DEV-1", "name": "Core", "device_type": "switch", "ip_address": "192.0.2.1"}
    with pytest.raises(ValidationError):
        DeviceCreate.model_validate(fields | override)


def test_status_update_requires_explicit_valid_status():
    assert StatusUpdate(status="offline").status == "offline"
    for fields in ({}, {"status": "unknown"}):
        with pytest.raises(ValidationError):
            StatusUpdate.model_validate(fields)
