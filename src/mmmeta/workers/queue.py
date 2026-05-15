from __future__ import annotations

from sqlalchemy import select

from mmmeta.core.application import AppContext
from mmmeta.core.metrics import job_counter, job_runtime, queue_depth
from mmmeta.core.utils import utcnow
from mmmeta.models.entities import Job, JobEvent
from mmmeta.pipelines.graph import PipelineRegistry


class PersistentQueue:
    def __init__(self, context: AppContext, registry: PipelineRegistry) -> None:
        self.context = context
        self.registry = registry

    async def run_next(self) -> Job | None:
        async with self.context.session_factory() as session:
            job = (
                await session.execute(
                    select(Job)
                    .where(Job.status.in_(["queued", "retrying"]))
                    .order_by(Job.priority.asc(), Job.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if job is None:
                queue_depth.set(0)
                return None
            if job.cancel_requested:
                job.status = "cancelled"
                await session.commit()
                return job
            job.status = "running"
            job.started_at = utcnow()
            session.add(JobEvent(job_id=job.id, event_type="started", level="info", message="Job started"))
            await session.commit()

        timer = job_runtime.labels(kind=job.kind).time()
        with timer:
            try:
                result = await self.registry.run(self.context, job)
                async with self.context.session_factory() as session:
                    db_job = (await session.execute(select(Job).where(Job.id == job.id))).scalar_one()
                    db_job.status = "completed"
                    db_job.result_json = result
                    db_job.finished_at = utcnow()
                    session.add(JobEvent(job_id=db_job.id, event_type="completed", level="info", message="Job completed", payload_json=result))
                    await session.commit()
                    await self.context.events.publish({"job_id": db_job.id, "status": db_job.status, "result": result})
                    job_counter.labels(kind=db_job.kind, status="completed").inc()
                    return db_job
            except Exception as exc:
                async with self.context.session_factory() as session:
                    db_job = (await session.execute(select(Job).where(Job.id == job.id))).scalar_one()
                    db_job.retry_count += 1
                    db_job.error_text = str(exc)
                    db_job.finished_at = utcnow()
                    db_job.status = "retrying" if db_job.retry_count < db_job.max_retries else "failed"
                    session.add(
                        JobEvent(
                            job_id=db_job.id,
                            event_type="failed",
                            level="error",
                            message=str(exc),
                            payload_json={"retry_count": db_job.retry_count},
                        )
                    )
                    await session.commit()
                    await self.context.events.publish({"job_id": db_job.id, "status": db_job.status, "error": str(exc)})
                    job_counter.labels(kind=db_job.kind, status=db_job.status).inc()
                    return db_job
