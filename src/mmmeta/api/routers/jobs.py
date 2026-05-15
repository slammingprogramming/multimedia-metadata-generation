from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from mmmeta.api.deps import get_context, require_auth
from mmmeta.api.services.jobs import cancel_job, get_job, list_jobs
from mmmeta.core.application import AppContext
from mmmeta.schemas.jobs import JobRead

router = APIRouter(prefix="/jobs", tags=["jobs"], dependencies=[Depends(require_auth)])


@router.get("", response_model=list[JobRead])
async def get_jobs(context: AppContext = Depends(get_context)) -> list[JobRead]:
    jobs = await list_jobs(context.session_factory)
    return [JobRead.model_validate(job, from_attributes=True) for job in jobs]


@router.get("/{job_id}", response_model=JobRead | None)
async def get_job_route(job_id: str, context: AppContext = Depends(get_context)) -> JobRead | None:
    job = await get_job(context.session_factory, job_id)
    return JobRead.model_validate(job, from_attributes=True) if job else None


@router.post("/{job_id}/cancel", response_model=JobRead | None)
async def cancel(job_id: str, context: AppContext = Depends(get_context)) -> JobRead | None:
    job = await cancel_job(context.session_factory, job_id)
    return JobRead.model_validate(job, from_attributes=True) if job else None


@router.websocket("/stream")
async def stream_jobs(websocket: WebSocket) -> None:
    await websocket.accept()
    context: AppContext = websocket.app.state.context
    queue = context.events.subscribe()
    try:
        while True:
            payload = await asyncio.wait_for(queue.get(), timeout=30)
            await websocket.send_json(payload)
    except (TimeoutError, WebSocketDisconnect):
        context.events.unsubscribe(queue)
        await websocket.close()

