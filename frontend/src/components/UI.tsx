export function Tier({ t }: { t?: string }) {
  const cls = t === "high" ? "badge-high" : t === "moderate" ? "badge-moderate" : "badge-insufficient";
  return <span className={cls}>{t || "n/a"}</span>;
}

export function Stat({ label, value, sub }: { label: string; value: any; sub?: string }) {
  return (
    <div className="card">
      <div className="text-xs uppercase tracking-wide text-muted">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}</div>
      {sub && <div className="text-xs text-muted mt-1">{sub}</div>}
    </div>
  );
}

export function Section({ title, children, right }: any) {
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-3">
        <h2 className="font-semibold">{title}</h2>
        {right}
      </div>
      {children}
    </div>
  );
}
