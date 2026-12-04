import re
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker
import structlog

from app.db import models as db_models
from app.db.database import (
    DATABASE_URL,
    Base,
    SessionLocal,
    create_database_engine,
    engine as default_engine,
)
from app.logging_config import configure_logging
from app.routes.devices import device_router
from app.routes.analytics import analytics_router
from app.routes.auth import auth_router
from app.config import CORS_ORIGINS
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)


configure_logging()
logger = structlog.get_logger("netpulse")
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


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
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        structlog.contextvars.clear_contextvars()
        supplied_id = request.headers.get("X-Request-ID")
        request_id = supplied_id if supplied_id and REQUEST_ID_PATTERN.fullmatch(supplied_id) else uuid.uuid4().hex
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as exc:
            logger.exception(
                "unhandled_exception",
                exception_type=type(exc).__name__,
            )
            raise
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 3)
            route = request.scope.get("route")
            path_template = getattr(route, "path", None) or request.url.path
            logger.info(
                "request_completed",
                method=request.method,
                path=path_template,
                status_code=status_code,
                duration_ms=duration_ms,
            )
            structlog.contextvars.clear_contextvars()

    @app.exception_handler(DeviceAlreadyExistsError)
    async def duplicate_device(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
        logger.warning(
            "handled_domain_error",
            error_type="conflict",
            device_id=exc.device_id,
        )
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(DeviceNotFoundError)
    async def missing_device(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
        logger.warning(
            "handled_domain_error",
            error_type="not_found",
            device_id=exc.device_id,
        )
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    app.include_router(device_router())
    app.include_router(analytics_router())
    app.include_router(auth_router())
    return app


app = create_app()
