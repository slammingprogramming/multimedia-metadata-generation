from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from mmmeta.api.routers import assets, health, jobs, metrics, providers, search
from mmmeta.core.application import AppContext
from mmmeta.security.auth import RateLimiter
from mmmeta.workers.service import WorkerService


def create_app(config_path: str | Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        context = await AppContext.create(config_path)
        app.state.context = context
        app.state.rate_limiter = RateLimiter(context.settings.security.rate_limit_per_minute)
        app.state.worker = WorkerService(context)
        yield
        await context.engine.dispose()

    app = FastAPI(title="MMMeta", version="0.1.0", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(metrics.router)
    app.include_router(assets.router)
    app.include_router(jobs.router)
    app.include_router(search.router)
    app.include_router(providers.router)
    return app
