import { useEffect, useState } from "react";
import { api } from "../api";
import { Stat, Section } from "../components/UI";

export default function Overview() {
  const [health, setHealth] = useState<any>(null);
  const [exp, setExp] = useState<any>(null);
  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    api.experiments().then(setExp).catch(() => {});
  }, []);
  const h = exp?.summary || {};
  const verdict = (v: any) => (v?.supported === true ? "✅ supported" : v?.supported === false ? "❌ not supported" : "—");
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Project overview</h1>
        <p className="text-sm text-muted mt-1 max-w-3xl">
          Uncertainty-aware, temporally evolving patient–donor intelligence for proactive donor
          mobilization in transfusion-dependent thalassemia. Results below are from real executed
          experiments on a synthetic simulation plus the real UCI donor benchmark — decision-support only.
        </p>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="ML service" value={health?.ml_ready ? "Ready" : "Loading"} sub={`v${health?.model_version || "?"}`} />
        <Stat label="Forecast MAE (RF)" value={h?.H1_forecasting?.best_ml_mae?.toFixed?.(2) ?? "—"} sub={`baseline ${h?.H1_forecasting?.best_baseline_mae?.toFixed?.(2) ?? "—"}`} />
        <Stat label="Willingness lift" value={h?.H2_willingness ? `${(h.H2_willingness.prob_greedy_success * 100).toFixed(0)}%` : "—"} sub={`vs nearest ${(h?.H2_willingness?.greedy_nearest_success * 100).toFixed?.(0) ?? "—"}%`} />
        <Stat label="Fairness (Jain)" value={h?.H4_fairness?.fair_jain?.toFixed?.(2) ?? "—"} sub={`efficiency-only ${h?.H4_fairness?.eff_jain?.toFixed?.(2) ?? "—"}`} />
      </div>
      <Section title="Research hypotheses (from executed experiments)">
        <table className="w-full">
          <thead><tr><th className="th">Hypothesis</th><th className="th">Outcome</th></tr></thead>
          <tbody>
            <tr><td className="td">H1 · Longitudinal forecasting beats interval baselines</td><td className="td">{verdict(h?.H1_forecasting)}</td></tr>
            <tr><td className="td">H2 · Willingness-aware ranking beats nearest-donor</td><td className="td">{verdict(h?.H2_willingness)}</td></tr>
            <tr><td className="td">H3 · Temporal graph beats non-graph (link prediction)</td><td className="td">{h?.H3_graph?.temporal_beats_nongraph ? "➖ marginal" : "—"}</td></tr>
            <tr><td className="td">H4 · Fair allocation reduces donor over-concentration</td><td className="td">{verdict(h?.H4_fairness)}</td></tr>
            <tr><td className="td">H5 · Selective prediction lowers risk (abstention)</td><td className="td">{verdict(h?.H5_uncertainty)}</td></tr>
            <tr><td className="td">H6 · Robust to 30% missing records vs baseline</td><td className="td">{verdict(h?.H6_robustness)}</td></tr>
          </tbody>
        </table>
        {!exp?.summary && <p className="text-sm text-muted mt-2">Run <code>scripts/run_experiments.py</code> to populate results.</p>}
      </Section>
      <Section title="Integrations">
        <div className="flex flex-wrap gap-2 text-sm">
          {health?.integrations && Object.entries(health.integrations).map(([k, v]: any) => (
            <span key={k} className="badge bg-slate-100 text-slate-600">{k}: {v}</span>
          ))}
        </div>
      </Section>
    </div>
  );
}
