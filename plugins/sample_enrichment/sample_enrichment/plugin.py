from __future__ import annotations

from mmmeta.plugins.sdk import PluginRegistration


async def sample_stage(context: object, job: object) -> dict[str, object]:
    return {"plugin": "sample-enrichment", "job_id": job.id}


def register_plugin(registration: PluginRegistration) -> None:
    registration.stages["sample_enrichment"] = sample_stage
    registration.pipelines["sample_enrichment"] = ["sample_enrichment"]

