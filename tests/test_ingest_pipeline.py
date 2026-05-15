from __future__ import annotations

from pathlib import Path

from mmmeta.api.services.assets import ingest_paths, list_assets
from mmmeta.api.services.jobs import enqueue_job
from mmmeta.schemas.jobs import JobCreate
from mmmeta.workers.service import WorkerService


async def test_ingest_and_process(app_context: object, tmp_path: Path) -> None:
    subtitle = tmp_path / "clip.srt"
    subtitle.write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nmetadata test\n",
        encoding="utf-8",
    )
    assets = await ingest_paths(app_context, [str(tmp_path)])
    assert len(assets) == 1
    await enqueue_job(app_context.session_factory, JobCreate(pipeline_name="default", payload={"asset_id": assets[0].id}))
    worker = WorkerService(app_context)
    await worker.run_once()
    stored = await list_assets(app_context.session_factory)
    assert stored[0].normalized_metadata["textual"]["transcript"] == "metadata test"

