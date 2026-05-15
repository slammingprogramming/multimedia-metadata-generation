from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from mmmeta.core.application import AppContext
from mmmeta.models.entities import Job

StageCallable = Callable[[AppContext, Job], Awaitable[dict[str, object]]]


@dataclass(slots=True)
class PipelineDefinition:
    name: str
    stages: list[str]
    description: str


@dataclass(slots=True)
class PipelineRegistry:
    stages: dict[str, StageCallable] = field(default_factory=dict)
    pipelines: dict[str, PipelineDefinition] = field(default_factory=dict)

    def register_stage(self, name: str, func: StageCallable) -> None:
        self.stages[name] = func

    def register_pipeline(self, name: str, description: str, stages: list[str]) -> None:
        self.pipelines[name] = PipelineDefinition(name=name, description=description, stages=stages)

    async def run(self, context: AppContext, job: Job) -> dict[str, object]:
        pipeline = self.pipelines[job.pipeline_name]
        result: dict[str, object] = {}
        for stage_name in pipeline.stages:
            stage_result = await self.stages[stage_name](context, job)
            result[stage_name] = stage_result
        return result
