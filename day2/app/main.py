from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import device_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


def create_app() -> FastAPI:
    app = FastAPI(title="Device API")

    @app.exception_handler(DeviceAlreadyExistsError)
    async def duplicate_device(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(DeviceNotFoundError)
    async def missing_device(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    app.include_router(device_router(DeviceService(InMemoryDeviceRepository())))
    return app


app = create_app()
