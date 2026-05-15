import { useEffect, useState } from "react";
import StatCard from "../components/StatCard";
import { getJson } from "../lib/api";

type Health = {
  status: string;
  database: string;
  queue_depth: number;
};

type Asset = {
  id: string;
  path: string;
  media_type: string;
  status: string;
};

type Job = {
  id: string;
  pipeline_name: string;
  status: string;
};

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);

  useEffect(() => {
    void Promise.all([
      getJson<Health>("/health").then(setHealth),
      getJson<Asset[]>("/assets").then(setAssets),
      getJson<Job[]>("/jobs").then(setJobs)
    ]);
  }, []);

  return (
    <main className="min-h-screen p-6 md:p-10">
      <section className="mx-auto max-w-6xl">
        <div className="mb-8 flex flex-col gap-3">
          <div className="text-xs uppercase tracking-[0.4em] text-sea">Multimedia Metadata Platform</div>
          <h1 className="font-display text-5xl text-ink md:text-6xl">MMMeta Operations Console</h1>
          <p className="max-w-2xl text-lg text-ink/70">
            Local-first ingestion, normalization, semantic enrichment, and search for large multimedia archives.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <StatCard label="Status" value={health?.status ?? "loading"} />
          <StatCard label="Queue Depth" value={health?.queue_depth ?? 0} />
          <StatCard label="Assets" value={assets.length} />
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
          <section className="panel">
            <h2 className="font-display text-3xl text-ink">Asset Browser</h2>
            <div className="mt-4 space-y-3">
              {assets.map((asset) => (
                <div key={asset.id} className="rounded-xl border border-black/10 bg-sand/40 p-4">
                  <div className="text-sm uppercase tracking-[0.25em] text-sea">{asset.media_type}</div>
                  <div className="mt-2 text-sm text-ink/90">{asset.path}</div>
                  <div className="mt-1 text-xs text-ink/60">status: {asset.status}</div>
                </div>
              ))}
              {assets.length === 0 && <div className="text-ink/60">No assets ingested yet.</div>}
            </div>
          </section>

          <section className="panel">
            <h2 className="font-display text-3xl text-ink">Recent Jobs</h2>
            <div className="mt-4 space-y-3">
              {jobs.map((job) => (
                <div key={job.id} className="rounded-xl border border-black/10 bg-white/70 p-4">
                  <div className="text-sm uppercase tracking-[0.25em] text-rust">{job.status}</div>
                  <div className="mt-2 text-ink">{job.pipeline_name}</div>
                  <div className="text-xs text-ink/50">{job.id}</div>
                </div>
              ))}
              {jobs.length === 0 && <div className="text-ink/60">No jobs yet.</div>}
            </div>
          </section>
        </div>
      </section>
    </main>
  );
}
