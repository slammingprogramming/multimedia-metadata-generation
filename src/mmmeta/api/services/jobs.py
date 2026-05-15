from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from mmmeta.core.metrics import queue_depth
from mmmeta.core.utils import utcnow
from mmmeta.models.entities import Job, JobEvent
from mmmeta.schemas.jobs import JobCreate


async def enqueue_job(session_factory: async_sessionmaker[AsyncSession], payload: JobCreate) -> Job:
    async with session_factory() as session:
        job = Job(
            kind=payload.kind,
            pipeline_name=payload.pipeline_name,
            priority=payload.priority,
            payload_json=payload.payload,
            max_retries=payload.max_retries,
            scheduled_at=utcnow(),
        )
        session.add(job)
        await session.flush()
        session.add(
            JobEvent(
                job_id=job.id,
                event_type="queued",
                level="info",
                message=f"Job {job.id} queued",
                payload_json={"pipeline_name": payload.pipeline_name},
            )
        )
        await session.commit()
        queue_depth.set(await get_queue_depth(session_factory))
        return job


async def get_queue_depth(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        return int(
            (
                await session.execute(
                    select(func.count()).select_from(Job).where(Job.status.in_(["queued", "retrying"]))
                )
            ).scalar_one()
        )


async def list_jobs(session_factory: async_sessionmaker[AsyncSession], limit: int = 100) -> list[Job]:
    async with session_factory() as session:
        result = await session.execute(select(Job).order_by(Job.created_at.desc()).limit(limit))
        return list(result.scalars().all())


async def get_job(session_factory: async_sessionmaker[AsyncSession], job_id: str) -> Job | None:
    async with session_factory() as session:
        return (await session.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()


async def cancel_job(session_factory: async_sessionmaker[AsyncSession], job_id: str) -> Job | None:
    async with session_factory() as session:
        job = (await session.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
        if job is None:
            return None
        job.cancel_requested = True
        session.add(JobEvent(job_id=job.id, event_type="cancel_requested", level="warning", message="Cancellation requested"))
        await session.commit()
        return job

