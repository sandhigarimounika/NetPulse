from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker

from app.db import models as db_models
from app.db.database import (
    DATABASE_URL,
    Base,
    SessionLocal,
    create_database_engine,
    engine as default_engine,
)
from app.routes.devices import device_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)


def create_app(database_url: str = DATABASE_URL) -> FastAPI:
    if database_url == DATABASE_URL:
        database_engine = default_engine
        session_factory = SessionLocal
    else:
        database_engine = create_database_engine(database_url)
        session_factory = sessionmaker(
            bind=database_engine,
            autoflush=False,
            expire_on_commit=False,
        )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(bind=database_engine)
        try:
            yield
        finally:
            database_engine.dispose()

    app = FastAPI(title="Device API", lifespan=lifespan)
    app.state.session_factory = session_factory

    @app.exception_handler(DeviceAlreadyExistsError)
    async def duplicate_device(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(DeviceNotFoundError)
    async def missing_device(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    app.include_router(device_router())
    return app


app = create_app()
