from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from mmmeta.api.app import create_app
from mmmeta.api.services.assets import ingest_paths, list_assets, search_assets
from mmmeta.api.services.jobs import enqueue_job, get_queue_depth, list_jobs
from mmmeta.core.application import AppContext
from mmmeta.exporters.formats import (
    export_csv,
    export_json,
    export_markdown,
    export_ndjson,
    export_parquet,
    export_sqlite,
)
from mmmeta.pipelines.builtins import create_builtin_registry
from mmmeta.schemas.jobs import JobCreate
from mmmeta.workers.service import WorkerService

app = typer.Typer(help="MMMeta production CLI")
api_app = typer.Typer(help="API management")
app.add_typer(api_app, name="api")
console = Console()


async def _context(config: str | None = None) -> AppContext:
    return await AppContext.create(config)


@app.command()
def ingest(path: list[str], recursive: bool = True, enqueue: bool = True, config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        assets = await ingest_paths(context, path, recursive=recursive)
        if enqueue:
            for asset in assets:
                await enqueue_job(context.session_factory, JobCreate(pipeline_name="default", payload={"asset_id": asset.id}))
        console.print(f"Ingested {len(assets)} assets")
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def process(run: bool = typer.Option(True, "--run/--no-run"), config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        worker = WorkerService(context)
        if run:
            while await worker.run_once():
                continue
        console.print("Queue drained")
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def watch(path: str, config: str | None = None) -> None:
    from watchdog.events import FileSystemEvent, FileSystemEventHandler
    from watchdog.observers import Observer

    class Handler(FileSystemEventHandler):
        def __init__(self, ctx: AppContext) -> None:
            self.ctx = ctx

        def on_created(self, event: FileSystemEvent) -> None:
            if event.is_directory:
                return
            asyncio.run(ingest_paths(self.ctx, [str(event.src_path)], recursive=False))

    async def _run() -> None:
        context = await _context(config)
        observer = Observer()
        observer.schedule(Handler(context), path, recursive=True)
        observer.start()
        console.print(f"Watching {path}")
        try:
            while True:
                await asyncio.sleep(1)
        finally:
            observer.stop()
            observer.join()
            await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def search(query: str, semantic: bool = False, config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        results = await search_assets(context.session_factory, query, limit=20)
        if semantic:
            vectors = await context.providers.embeddings([query], preferred="heuristic")
            results.extend(await context.vector_store.search(vectors[0], limit=20))
        console.print_json(json.dumps(results, default=str))
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def export(format: str = "json", output: str = "./data/exports/export.json", config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        assets = await list_assets(context.session_factory, limit=1000)
        rows = [dict(asset.normalized_metadata or {"path": asset.path, "asset_id": asset.id}) for asset in assets]
        out = Path(output)
        out.parent.mkdir(parents=True, exist_ok=True)
        if format == "json":
            export_json(out, rows)
        elif format == "ndjson":
            export_ndjson(out, rows)
        elif format == "csv":
            export_csv(out, rows)
        elif format == "markdown":
            export_markdown(out, rows)
        elif format == "sqlite":
            export_sqlite(out, rows)
        elif format == "parquet":
            export_parquet(out, rows)
        else:
            raise typer.BadParameter(f"Unsupported format: {format}")
        console.print(f"Exported {len(rows)} assets to {out}")
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def validate(path: str) -> None:
    from mmmeta.extractors.subtitles import parse_subtitle_file
    from mmmeta.schemas.metadata import NormalizedAssetMetadata

    file_path = Path(path)
    if file_path.suffix.lower() in {".srt", ".vtt", ".ass"}:
        result = parse_subtitle_file(file_path)
        console.print_json(json.dumps(result.metadata, default=str))
    elif file_path.suffix.lower() == ".json":
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        model = NormalizedAssetMetadata.model_validate(payload)
        console.print_json(model.model_dump_json(indent=2))
    else:
        raise typer.BadParameter("Only subtitle files and normalized JSON are supported by validate")


@app.command()
def providers(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        table = Table(title="Providers")
        table.add_column("Name")
        for name in context.providers.names():
            table.add_row(name)
        console.print(table)
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def pipelines() -> None:
    registry = create_builtin_registry()
    table = Table(title="Pipelines")
    table.add_column("Name")
    table.add_column("Stages")
    for pipeline in registry.pipelines.values():
        table.add_row(pipeline.name, ", ".join(pipeline.stages))
    console.print(table)


@app.command()
def jobs(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        queued = await get_queue_depth(context.session_factory)
        rows = await list_jobs(context.session_factory)
        table = Table(title=f"Jobs (queue depth: {queued})")
        table.add_column("ID")
        table.add_column("Pipeline")
        table.add_column("Status")
        for job in rows:
            table.add_row(job.id, job.pipeline_name, job.status)
        console.print(table)
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def embeddings(query: str, config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        vectors = await context.providers.embeddings([query], preferred="heuristic")
        results = await context.vector_store.search(vectors[0], limit=10)
        console.print_json(json.dumps(results, default=str))
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def subtitles(path: str) -> None:
    from mmmeta.extractors.subtitles import parse_subtitle_file

    result = parse_subtitle_file(Path(path))
    console.print_json(json.dumps(result.metadata, default=str))


@app.command()
def summarize(path: str, config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        summary = await context.providers.chat_with_fallback(Path(path).read_text(encoding="utf-8"), preferred="heuristic")
        console.print(summary["content"])
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def transcribe(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    console.print(text[:1000])


@app.command()
def analyze(path: str) -> None:
    from mmmeta.extractors.audio import parse_audio
    from mmmeta.extractors.image import parse_image
    from mmmeta.extractors.video import parse_video

    file_path = Path(path)
    if file_path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
        payload = parse_image(file_path).metadata
    elif file_path.suffix.lower() in {".wav", ".mp3", ".flac", ".m4a"}:
        payload = parse_audio(file_path).metadata
    else:
        payload = parse_video(file_path).metadata
    console.print_json(json.dumps(payload, default=str))


@app.command()
def config(show: bool = True, config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        if show:
            console.print_json(context.settings.model_dump_json(indent=2))
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def migrate(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        await context.engine.dispose()
        console.print("Database initialized")

    asyncio.run(_run())


@app.command()
def stats(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        assets = await list_assets(context.session_factory)
        media_types: dict[str, int] = {}
        for asset in assets:
            media_types[asset.media_type] = media_types.get(asset.media_type, 0) + 1
        console.print_json(json.dumps({"asset_count": len(assets), "media_types": media_types}))
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def dedupe(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        assets = await list_assets(context.session_factory, limit=5000)
        by_hash: dict[str, list[str]] = {}
        for asset in assets:
            by_hash.setdefault(asset.sha256, []).append(asset.path)
        duplicates = {key: value for key, value in by_hash.items() if len(value) > 1}
        console.print_json(json.dumps(duplicates, default=str))
        await context.engine.dispose()

    asyncio.run(_run())


@app.command()
def benchmark(config: str | None = None) -> None:
    async def _run() -> None:
        context = await _context(config)
        worker = WorkerService(context)
        await worker.run_once()
        console.print("Benchmark run complete")
        await context.engine.dispose()

    asyncio.run(_run())


@api_app.command("serve")
def serve(host: str = "127.0.0.1", port: int = 8080) -> None:
    uvicorn.run(create_app(), host=host, port=port)
