from __future__ import annotations

from fastapi import APIRouter, Depends

from mmmeta.api.deps import get_context
from mmmeta.api.services.jobs import get_queue_depth
from mmmeta.core.application import AppContext
from mmmeta.schemas.api import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(context: AppContext = Depends(get_context)) -> HealthResponse:
    queue_depth = await get_queue_depth(context.session_factory)
    return HealthResponse(status="ok", database=context.settings.database_url, queue_depth=queue_depth)

