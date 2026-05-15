from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from mmmeta.core.config import Settings, load_settings
from mmmeta.core.logging import configure_logging
from mmmeta.db.session import create_engine, create_session_factory, init_db
from mmmeta.plugins.registry import PluginRegistry
from mmmeta.providers.heuristic import HeuristicProvider
from mmmeta.providers.manager import ProviderManager
from mmmeta.schemas.providers import ProviderConfig
from mmmeta.storage.artifacts import LocalArtifactStore
from mmmeta.vectorstores.sqlite import SQLiteVectorStore
from mmmeta.workers.events import EventBus


@dataclass(slots=True)
class AppContext:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    artifact_store: LocalArtifactStore
    vector_store: SQLiteVectorStore
    plugins: PluginRegistry
    providers: ProviderManager
    events: EventBus = field(default_factory=EventBus)

    @classmethod
    async def create(cls, config_path: str | Path | None = None) -> AppContext:
        configure_logging()
        settings = load_settings(config_path)
        engine = create_engine(settings)
        session_factory = create_session_factory(engine)
        await init_db(engine)
        plugins = PluginRegistry()
        plugins.discover(settings.plugin_paths)
        providers = ProviderManager(
            [
                ProviderConfig(
                    name="heuristic",
                    kind="offline",
                    base_url="offline://heuristic",
                    model="heuristic-v1",
                    enabled=True,
                    priority=0,
                )
            ]
        )
        providers.providers["heuristic"] = HeuristicProvider(
            ProviderConfig(
                name="heuristic",
                kind="offline",
                base_url="offline://heuristic",
                model="heuristic-v1",
                enabled=True,
                priority=0,
            )
        )
        return cls(
            settings=settings,
            engine=engine,
            session_factory=session_factory,
            artifact_store=LocalArtifactStore(settings.storage.artifact_root),
            vector_store=SQLiteVectorStore(session_factory),
            plugins=plugins,
            providers=providers,
        )

