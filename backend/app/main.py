from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from starlette.datastructures import Headers

from app.ai.assistant import RateLimit
from app.ai.openai_compatible import OpenAICompatible
from app.ai.provider import AIProvider
from app.catalogue.query import ProductQuery, listing_rows
from app.config import Settings
from app.database import make_engine, session_factory
from app.dependencies import DB, demo_only
from app.errors import ApiError, language, response
from app.models import CatalogRecord, SavedPlan
from app.routers import business, consumer, market
from app.services.discovery import location_provider


class RequestLimits:
    def __init__(self, app, maximum: int = 16_384):
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        if path.startswith("/api/v1/"):
            original_send = send

            async def no_store(event):
                if event["type"] == "http.response.start":
                    event["headers"] = [*event.get("headers", []), (b"cache-control", b"no-store")]
                await original_send(event)

            send = no_store

        if scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            body.extend(event.get("body", b""))
            if len(body) > self.maximum:
                headers = Headers(scope=scope)
                locale = "en" if headers.get("accept-language", "").lower().startswith("en") else "es"
                await response("too_large", 413, locale)(scope, receive, send)
                return
            if not event.get("more_body"):
                break
        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


def create_app(settings: Settings | None = None, provider: AIProvider | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        engine = make_engine(settings.db_url) if settings.db_url else None
        application.state.session_factory = session_factory(engine) if engine else None
        active_provider = provider or (OpenAICompatible(settings) if settings.ai_configured else None)
        application.state.provider = active_provider
        try:
            yield
        finally:
            if active_provider:
                await active_provider.close()
            if engine:
                engine.dispose()

    application = FastAPI(title="CicloLocal Demo API", version="1.4.0", lifespan=lifespan)
    application.state.settings = settings
    application.state.location_provider = location_provider(settings.location_provider)
    application.state.ai_limit = RateLimit()
    application.state.market_question_limit = RateLimit(120)
    application.add_middleware(RequestLimits)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Accept-Language"],
    )

    @application.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError):
        return response(error.code, error.status, language(request))

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _error: RequestValidationError):
        return response("invalid_input", 422, language(request))

    @application.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, _error: SQLAlchemyError):
        return response("unavailable", 503, language(request))

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready")
    def ready(db: DB) -> dict[str, str]:
        db.execute(select(SavedPlan.id).limit(1))
        if not db.scalar(select(CatalogRecord.id).where(CatalogRecord.kind == "region").limit(1)):
            raise ApiError("unavailable", 503)
        if not any("demo" in row[4].allowed_uses for row in db.execute(listing_rows(ProductQuery()))):
            raise ApiError("unavailable", 503)
        return {"status": "ready"}

    for router in (consumer.router, business.router, market.router):
        application.include_router(router, prefix="/api/v1", dependencies=[Depends(demo_only)])
    return application


app = create_app()
