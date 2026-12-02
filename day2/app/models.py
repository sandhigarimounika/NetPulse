from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DeviceStatus = Literal["online", "offline"]
DeviceType = Literal["router", "switch", "server"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{
            "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
            "ip_address": "192.168.10.1", "status": "online",
        }]},
    )

    device_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"


class DeviceResponse(DeviceCreate):
    pass


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: DeviceStatus


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime
