from typing import Literal

from fastapi import APIRouter, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.services.device_service import DeviceService
from app.services.probe import ProbeResult, simulate_device_probe


def device_router(service: DeviceService) -> APIRouter:
    router = APIRouter()
    not_found = {404: {"description": "Device not found"}}

    @router.post("/devices", tags=["devices"], status_code=status.HTTP_201_CREATED,
                 responses={409: {"description": "Device ID already registered"}})
    async def create_device(data: DeviceCreate) -> DeviceResponse:
        return service.register(data)

    @router.get("/devices", tags=["devices"])
    async def list_devices() -> list[DeviceResponse]:
        return service.list()

    @router.get("/devices/summary", tags=["devices"])
    async def device_summary() -> DeviceSummary:
        return service.get_device_summary()

    @router.get("/devices/{device_id}", tags=["devices"], responses=not_found)
    async def get_device(device_id: str) -> DeviceResponse:
        return service.get_device(device_id)

    @router.get("/devices/{device_id}/probe", tags=["devices"], responses=not_found)
    async def probe_device(device_id: str) -> ProbeResult:
        device = service.get_device(device_id)
        return await simulate_device_probe(device.device_id)

    @router.patch("/devices/{device_id}/status", tags=["devices"], responses=not_found)
    async def update_status(device_id: str, data: StatusUpdate) -> DeviceResponse:
        return service.update_status(device_id, data.status)

    @router.get("/alerts", tags=["alerts"])
    async def list_alerts() -> list[AlertResponse]:
        return service.list_alerts()

    @router.get("/health", tags=["health"])
    async def health() -> dict[str, Literal["ok"]]:
        return {"status": "ok"}

    return router
