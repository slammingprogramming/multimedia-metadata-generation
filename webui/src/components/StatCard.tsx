type StatCardProps = {
  label: string;
  value: string | number;
};

export default function StatCard({ label, value }: StatCardProps) {
  return (
    <div className="panel">
      <div className="text-xs uppercase tracking-[0.35em] text-ink/60">{label}</div>
      <div className="mt-3 font-display text-4xl text-rust">{value}</div>
    </div>
  );
}

