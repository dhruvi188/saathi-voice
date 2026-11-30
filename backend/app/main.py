import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import models
from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import engine
from app.core.errors import SaathiError
from app.core.observability import RequestLogMiddleware, configure_logging
from app.core.security import BodySizeLimitMiddleware, SecurityHeadersMiddleware, SessionCookieMiddleware

logger = logging.getLogger("saathi.app")


async def handle_saathi_error(request: Request, exc: SaathiError) -> JSONResponse:
    return JSONResponse({"detail": exc.message}, status_code=exc.status_code)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    models.Base.metadata.create_all(bind=engine)
    app = FastAPI(
        title="Ayushman Saathi API",
        description="Voice-first healthcare journey companion for Indian families.",
        version="0.3.0",
    )
    app.add_middleware(SessionCookieMiddleware, secure=settings.cookie_secure)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_request_bytes)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLogMiddleware)
    app.add_exception_handler(SaathiError, handle_saathi_error)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "service": "ayushman-saathi-api"}

    @app.get("/ready")
    def ready() -> JSONResponse:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.warning("readiness check failed: database unavailable")
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ready"})

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
