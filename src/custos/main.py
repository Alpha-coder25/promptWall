"""Application factory and ASGI entry point."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from custos.api.auth import AuthError, CsrfError, ForbiddenError
from custos.api.helpers import error_response
from custos.api.routes_admin import router as admin_router
from custos.api.routes_agents import router as agents_router
from custos.api.routes_alerts import router as alerts_router
from custos.api.routes_approvals import router as approvals_router
from custos.api.routes_auth import router as auth_router
from custos.api.routes_dashboard import router as dashboard_router
from custos.api.routes_gate import router as gate_router
from custos.api.routes_insights import router as insights_router
from custos.api.routes_proxy import router as proxy_router
from custos.api.routes_rules import router as rules_router
from custos.api.routes_tool_servers import router as tool_servers_router
from custos.api.routes_tools import router as tools_router
from custos.api.schemas import ApiError
from custos.core.config import Settings, get_settings
from custos.core.webhooks import deliver_pending
from custos.detection.taxonomy import load_taxonomy, seed_taxonomy
from custos.providers.base import CircuitBreaker
from custos.providers.openai_compat import OpenAICompatProvider
from custos.storage.db import Database
from custos.telemetry.logging import configure_logging, get_logger

logger = get_logger("custos.main")
VERSION = "0.1.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        db = Database(resolved.database_url)
        app.state.settings = resolved
        app.state.db = db
        if resolved.auto_create_schema:
            await db.create_schema()
        try:
            entries = load_taxonomy(resolved.taxonomy_path)
            async with db.session() as session:
                await seed_taxonomy(session, entries)
        except Exception as exc:
            logger.warning("taxonomy_seed_failed", error_type=type(exc).__name__)

        provider = OpenAICompatProvider(
            base_url=resolved.upstream_base_url,
            api_key=resolved.upstream_api_key.get_secret_value(),
            connect_timeout_seconds=resolved.upstream_connect_timeout_seconds,
            read_timeout_seconds=resolved.upstream_read_timeout_seconds,
            max_connections=resolved.upstream_max_connections,
            breaker=CircuitBreaker(
                resolved.circuit_breaker_failures, resolved.circuit_breaker_reset_seconds
            ),
        )
        app.state.provider = provider

        dispatch_task: asyncio.Task[None] | None = None
        if resolved.alert_webhook_url is not None:

            async def dispatch_loop() -> None:
                while True:
                    try:
                        async with db.session() as session:
                            await deliver_pending(session, resolved)
                            await session.commit()
                    except Exception as exc:  # noqa: BLE001 - the loop must survive
                        logger.warning("alert_dispatch_failed", error_type=type(exc).__name__)
                    await asyncio.sleep(resolved.alert_dispatch_interval_seconds)

            dispatch_task = asyncio.create_task(dispatch_loop())

        yield
        if dispatch_task is not None:
            dispatch_task.cancel()
            with suppress(asyncio.CancelledError):
                await dispatch_task
        await provider.aclose()
        await db.close()

    app = FastAPI(title="Custos", version=VERSION, lifespan=lifespan)

    @app.middleware("http")
    async def limit_request_body(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path == "/v1/chat/completions":
            header = request.headers.get("content-length")
            if header is not None:
                try:
                    length = int(header)
                except ValueError:
                    length = 0
                if length > resolved.max_request_bytes:
                    return error_response(
                        400,
                        f"Request body exceeds {resolved.max_request_bytes} bytes.",
                        "request_too_large",
                        "invalid_request_error",
                    )
        return await call_next(request)

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
        return error_response(exc.status_code, exc.message, exc.code, exc.error_type)

    @app.exception_handler(AuthError)
    async def auth_error_handler(request: Request, exc: AuthError) -> JSONResponse:
        # One generic response for missing, invalid and revoked credentials.
        return JSONResponse(
            {
                "error": {
                    "message": "Invalid credentials.",
                    "type": "authentication_error",
                    "code": "invalid_api_key",
                }
            },
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(ForbiddenError)
    async def forbidden_error_handler(request: Request, exc: ForbiddenError) -> JSONResponse:
        return error_response(403, str(exc), "forbidden_role", "permission_error")

    @app.exception_handler(CsrfError)
    async def csrf_error_handler(request: Request, exc: CsrfError) -> JSONResponse:
        return error_response(403, str(exc), "csrf_failed", "permission_error")

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Do not echo input values: they may contain message content.
        return error_response(
            400, "Request validation failed.", "invalid_request", "invalid_request_error"
        )

    app.include_router(proxy_router)
    app.include_router(auth_router)
    app.include_router(agents_router)
    app.include_router(approvals_router)
    app.include_router(gate_router)
    app.include_router(tools_router)
    app.include_router(admin_router)
    app.include_router(dashboard_router)
    app.include_router(insights_router)
    app.include_router(alerts_router)
    app.include_router(rules_router)
    app.include_router(tool_servers_router)

    @app.get("/live", include_in_schema=False)
    async def live_console() -> FileResponse:
        """A small read-only console for the local live demo."""
        from pathlib import Path

        return FileResponse(
            Path(__file__).resolve().parents[2] / "demo" / "console" / "live.html"
        )

    @app.get("/contact", include_in_schema=False)
    async def contact_page() -> FileResponse:
        """A public contact page for Bengal Digital Studio with a chat widget."""
        from pathlib import Path

        return FileResponse(
            Path(__file__).resolve().parents[2] / "demo" / "contact.html"
        )


    from pathlib import Path

    from fastapi.staticfiles import StaticFiles

    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=str(dist / "assets")), name="console-assets")

    @app.get("/console", include_in_schema=False)
    @app.get("/console/{path:path}", include_in_schema=False)
    async def react_console(path: str = "") -> FileResponse:
        """Serve the built React console, with an SPA fallback."""
        candidate = dist / path
        if path and candidate.is_file():
            cache_headers = {"Cache-Control": "public, max-age=31536000, immutable"}
            return FileResponse(candidate, headers=cache_headers)
        return FileResponse(
            dist / "index.html",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @app.get("/healthz")
    async def healthz(request: Request) -> JSONResponse:
        db: Database = request.app.state.db
        database_ok = True
        try:
            async with db.session() as session:
                await session.execute(text("SELECT 1"))
        except Exception:
            database_ok = False
        status = "ok" if database_ok else "degraded"
        return JSONResponse(
            {
                "status": status,
                "database": "ok" if database_ok else "unavailable",
                "version": VERSION,
            },
            status_code=200 if database_ok else 503,
        )

    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run("custos.main:app", host="0.0.0.0", port=8000)


__all__ = ["app", "create_app", "run"]
