from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import AppApiError, router
from app.config import get_settings
from app.database import init_db
from app.schemas import ErrorDetail, ErrorEnvelope

logger = logging.getLogger(__name__)

_ALLOWED_REDIRECT_SUFFIXES = (
    "crossref.org",
    "openalex.org",
    "arxiv.org",
    "semanticscholar.org",
    "doi.org",
)


async def _guard_redirect(response: httpx.Response) -> None:
    if response.is_redirect and "location" in response.headers:
        target = urlparse(str(response.next_request.url)) if response.next_request else urlparse(response.headers["location"])
        host = (target.hostname or "").lower()
        if target.scheme not in ("https", "http") or not any(
            host == suffix or host.endswith(f".{suffix}") for suffix in _ALLOWED_REDIRECT_SUFFIXES
        ):
            raise httpx.RequestError(f"Blocked redirect to untrusted host '{host}'.", request=response.request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    db_url = getattr(app.state, "database_url", None) or settings.resolved_database_url
    init_db(db_url)
    transport = getattr(app.state, "http_transport", None)
    hooks = {"response": [_guard_redirect]} if transport is None else None
    app.state.http_client = (
        httpx.AsyncClient(transport=transport, follow_redirects=True)
        if transport is not None
        else httpx.AsyncClient(follow_redirects=True, event_hooks=hooks)
    )
    try:
        yield
    finally:
        await app.state.http_client.aclose()


def create_app(
    http_transport: httpx.AsyncBaseTransport | None = None,
    database_url: str | None = None,
) -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="CiteGuard API",
        version="1.0.0",
        description="Evidence-first academic reference verification backend.",
        lifespan=lifespan,
    )
    if http_transport is not None:
        app.state.http_transport = http_transport
    if database_url is not None:
        app.state.database_url = database_url

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
        expose_headers=["Content-Disposition"],
    )

    @app.exception_handler(AppApiError)
    async def handle_app_api_error(_request: Request, exc: AppApiError) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(code=exc.code, message=exc.message, details=exc.details)
        )
        return JSONResponse(status_code=exc.status_code, content=envelope.model_dump(mode="json"))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="VALIDATION_ERROR",
                message="Request payload failed validation.",
                details={"errors": jsonable_encoder(exc.errors())},
            )
        )
        return JSONResponse(status_code=422, content=envelope.model_dump(mode="json"))

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail),
                details={},
            )
        )
        return JSONResponse(status_code=exc.status_code, content=envelope.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error: %s", type(exc).__name__)
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected backend error occurred.",
                details={},
            )
        )
        return JSONResponse(status_code=500, content=envelope.model_dump(mode="json"))

    app.include_router(router)
    return app


app = create_app()
