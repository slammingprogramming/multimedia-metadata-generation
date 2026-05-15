from __future__ import annotations

from fastapi import APIRouter, Depends

from mmmeta.api.deps import get_context, require_auth
from mmmeta.api.services.assets import search_assets
from mmmeta.core.application import AppContext
from mmmeta.schemas.api import SearchRequest, SearchResult

router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(require_auth)])


@router.post("", response_model=list[SearchResult])
async def search(request: SearchRequest, context: AppContext = Depends(get_context)) -> list[SearchResult]:
    results = await search_assets(
        context.session_factory,
        request.query,
        media_type=request.media_type,
        limit=request.limit,
    )
    if request.semantic:
        vectors = await context.providers.embeddings([request.query], preferred="heuristic")
        vector_results = await context.vector_store.search(vectors[0], limit=request.limit)
        for result in vector_results:
            results.append(
                {
                    "asset_id": result["asset_id"] or "",
                    "path": result["reference_id"],
                    "score": result["score"],
                    "snippet": result["content"],
                    "metadata": {"reference_type": result["reference_type"]},
                }
            )
    deduped: dict[str, SearchResult] = {}
    for result in results:
        deduped[str(result["asset_id"])] = SearchResult.model_validate(result)
    return list(deduped.values())[: request.limit]
