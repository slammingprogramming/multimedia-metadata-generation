from __future__ import annotations

from pathlib import Path

from mmmeta.api.services.assets import ingest_paths, search_assets
from mmmeta.api.services.jobs import enqueue_job
from mmmeta.schemas.jobs import JobCreate
from mmmeta.workers.service import WorkerService


async def test_search_returns_ingested_asset(app_context: object, tmp_path: Path) -> None:
    subtitle = tmp_path / "searchable.srt"
    subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\narchive discovery\n", encoding="utf-8")
    assets = await ingest_paths(app_context, [str(tmp_path)])
    await enqueue_job(app_context.session_factory, JobCreate(pipeline_name="default", payload={"asset_id": assets[0].id}))
    worker = WorkerService(app_context)
    await worker.run_once()
    results = await search_assets(app_context.session_factory, "archive")
    assert results
    assert results[0]["asset_id"] == assets[0].id

