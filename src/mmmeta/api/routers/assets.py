from __future__ import annotations

from fastapi import APIRouter, Depends

from mmmeta.api.deps import get_context, require_auth
from mmmeta.api.services.assets import ingest_paths, list_assets
from mmmeta.api.services.jobs import enqueue_job
from mmmeta.core.application import AppContext
from mmmeta.schemas.api import AssetRead, IngestRequest
from mmmeta.schemas.jobs import JobCreate, JobRead

router = APIRouter(prefix="/assets", tags=["assets"], dependencies=[Depends(require_auth)])


@router.get("", response_model=list[AssetRead])
async def get_assets(context: AppContext = Depends(get_context)) -> list[AssetRead]:
    assets = await list_assets(context.session_factory)
    return [
        AssetRead(
            id=asset.id,
            path=asset.path,
            sha256=asset.sha256,
            mime_type=asset.mime_type,
            media_type=asset.media_type,
            size_bytes=asset.size_bytes,
            status=asset.status,
            normalized_metadata=asset.normalized_metadata or {},
        )
        for asset in assets
    ]


@router.post("/ingest", response_model=list[JobRead])
async def ingest(request: IngestRequest, context: AppContext = Depends(get_context)) -> list[JobRead]:
    assets = await ingest_paths(context, request.paths, recursive=request.recursive)
    if not request.enqueue:
        return []
    jobs = []
    for asset in assets:
        job = await enqueue_job(
            context.session_factory,
            JobCreate(pipeline_name="default", payload={"asset_id": asset.id}),
        )
        jobs.append(JobRead.model_validate(job, from_attributes=True))
    return jobs

