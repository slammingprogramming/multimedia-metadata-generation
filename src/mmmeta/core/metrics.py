from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

job_counter = Counter("mmmeta_jobs_total", "Total jobs processed", ["kind", "status"])
job_runtime = Histogram("mmmeta_job_runtime_seconds", "Job runtime", ["kind"])
queue_depth = Gauge("mmmeta_queue_depth", "Pending job count")
asset_counter = Counter("mmmeta_assets_total", "Assets ingested", ["media_type"])
provider_requests = Counter("mmmeta_provider_requests_total", "Provider requests", ["provider", "status"])

