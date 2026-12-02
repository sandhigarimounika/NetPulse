from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import device_router
from app.services.device_service import DeviceService


def create_app() -> FastAPI:
    app = FastAPI(title="Device API")
    app.include_router(device_router(DeviceService(InMemoryDeviceRepository())))
    return app


app = create_app()
