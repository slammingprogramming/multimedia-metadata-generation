from __future__ import annotations

import asyncio
from typing import cast

from mmmeta.core.application import AppContext
from mmmeta.pipelines.builtins import create_builtin_registry
from mmmeta.pipelines.graph import StageCallable
from mmmeta.workers.queue import PersistentQueue


class WorkerService:
    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.registry = create_builtin_registry()
        for name, stage in context.plugins.registration.stages.items():
            self.registry.register_stage(name, cast(StageCallable, stage))
        for name, stages in context.plugins.registration.pipelines.items():
            self.registry.register_pipeline(name, "Plugin pipeline", list(stages))
        self.queue = PersistentQueue(context, self.registry)

    async def run_once(self) -> bool:
        job = await self.queue.run_next()
        return job is not None

    async def run_forever(self) -> None:
        while True:
            processed = await self.run_once()
            if not processed:
                await asyncio.sleep(self.context.settings.queue.poll_interval_seconds)
