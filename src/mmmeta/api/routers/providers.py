from __future__ import annotations

from fastapi import APIRouter, Depends

from mmmeta.api.deps import get_context, require_auth
from mmmeta.core.application import AppContext
from mmmeta.schemas.api import ProviderPayload, ProviderResponse

router = APIRouter(prefix="/providers", tags=["providers"], dependencies=[Depends(require_auth)])


@router.get("")
async def list_provider_names(context: AppContext = Depends(get_context)) -> list[str]:
    return context.providers.names()


@router.post("/chat", response_model=ProviderResponse)
async def provider_chat(payload: ProviderPayload, context: AppContext = Depends(get_context)) -> ProviderResponse:
    result = await context.providers.chat_with_fallback(
        payload.prompt,
        preferred=payload.provider_name,
        metadata=payload.metadata,
    )
    return ProviderResponse(
        provider_name=str(result["provider_name"]),
        model_name=str(result["model_name"]),
        content=str(result["content"]),
        usage=result.get("usage", {}),
    )

