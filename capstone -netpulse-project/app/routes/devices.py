from typing import Literal

import structlog
from fastapi import APIRouter, Depends, Query, status
from starlette.concurrency import run_in_threadpool

from app.dependencies import get_device_service
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.services.device_service import DeviceService
from app.auth import get_current_user, require_admin
from app.db.models import UserRow
from app.services.probe import ProbeResult, simulate_device_probe


logger = structlog.get_logger("netpulse")


def device_router() -> APIRouter:
    router = APIRouter()
    not_found = {404: {"description": "Device not found"}}

    @router.post("/devices", tags=["devices"], status_code=status.HTTP_201_CREATED,
                 responses={409: {"description": "Device ID already registered"}})
    def create_device(
        data: DeviceCreate,
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(require_admin),
    ) -> DeviceResponse:
        logger.info("device_registration_requested", device_id=data.device_id)
        return service.register(data)

    @router.get("/devices", tags=["devices"])
    def list_devices(
        status: Literal["online", "offline"] | None = None,
        device_type: Literal["router", "switch", "server"] | None = None,
        search: str | None = None,
        limit: int | None = Query(default=None, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(get_current_user),
    ) -> list[DeviceResponse]:
        return service.list_filtered(
            status=status,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset,
        )

    @router.get("/devices/summary", tags=["devices"])
    def device_summary(
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(get_current_user),
    ) -> DeviceSummary:
        return service.get_device_summary()

    @router.get("/devices/{device_id}", tags=["devices"], responses=not_found)
    def get_device(
        device_id: str,
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(get_current_user),
    ) -> DeviceResponse:
        return service.get_device(device_id)

    @router.get("/devices/{device_id}/probe", tags=["devices"], responses=not_found)
    async def probe_device(
        device_id: str,
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(get_current_user),
    ) -> ProbeResult:
        device = await run_in_threadpool(service.get_device, device_id)
        return await simulate_device_probe(device.device_id)

    @router.patch("/devices/{device_id}/status", tags=["devices"], responses=not_found)
    def update_status(
        device_id: str,
        data: StatusUpdate,
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(require_admin),
    ) -> DeviceResponse:
        return service.update_status(device_id, data.status)

    @router.get("/alerts", tags=["alerts"])
    def list_alerts(
        service: DeviceService = Depends(get_device_service),
        _: UserRow = Depends(get_current_user),
    ) -> list[AlertResponse]:
        return service.list_alerts()

    @router.get("/health", tags=["health"])
    async def health() -> dict[str, Literal["ok"]]:
        return {"status": "ok"}

    return router
