from typing import Literal

from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


def device_router(service: DeviceService) -> APIRouter:
    router = APIRouter()
    not_found = {404: {"description": "Device not found"}}

    @router.post("/devices", tags=["devices"], status_code=status.HTTP_201_CREATED,
                 responses={409: {"description": "Device ID already registered"}})
    async def create_device(data: DeviceCreate) -> DeviceResponse:
        try:
            return service.register(data)
        except DeviceAlreadyExistsError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/devices", tags=["devices"])
    async def list_devices() -> list[DeviceResponse]:
        return service.list()

    @router.get("/devices/{device_id}", tags=["devices"], responses=not_found)
    async def get_device(device_id: str) -> DeviceResponse:
        try:
            return service.get(device_id)
        except DeviceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.patch("/devices/{device_id}/status", tags=["devices"], responses=not_found)
    async def update_status(device_id: str, data: StatusUpdate) -> DeviceResponse:
        try:
            return service.update_status(device_id, data.status)
        except DeviceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/alerts", tags=["alerts"])
    async def list_alerts() -> list[AlertResponse]:
        return service.list_alerts()

    @router.get("/health", tags=["health"])
    async def health() -> dict[str, Literal["ok"]]:
        return {"status": "ok"}

    return router
