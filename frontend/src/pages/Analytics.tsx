import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend, CartesianGrid } from "recharts";
import { api } from "../api";
import { Section } from "../components/UI";

export default function Analytics() {
  const [exp, setExp] = useState<any>(null);
  const [match, setMatch] = useState<any>(null);
  useEffect(() => {
    api.experiments().then(setExp).catch(() => {});
    api.matchingAnalytics().then(setMatch).catch(() => {});
  }, []);

  const fc = (exp?.forecasting || []).map((r: any) => ({ model: r.model, MAE: +(+r.mae_mean).toFixed(2) }));
  const uci = (exp?.donor_uci || []).map((r: any) => ({ model: r.model, "ROC-AUC": +(+r.roc_auc_mean).toFixed(3), "PR-AUC": +(+r.pr_auc_mean).toFixed(3) }));
  const strat = match ? Object.entries(match).map(([k, v]: any) => ({
    strategy: k, success: +(v.success_rate).toFixed(3), fairness: +(v.jain_fairness).toFixed(3),
  })) : [];

  return (
    <div className="space-y-6">
      <Section title="Forecasting — MAE by model (lower is better)">
        <Chart data={fc} x="model" bars={[["MAE", "#2250b4"]]} />
        <p className="text-xs text-muted">Real executed results; ML models vs interval baselines.</p>
      </Section>
      <Section title="Donor-return prediction — REAL UCI benchmark">
        <Chart data={uci} x="model" bars={[["ROC-AUC", "#2250b4"], ["PR-AUC", "#059669"]]} />
      </Section>
      <Section title="Allocation strategies — success vs fairness (Jain)">
        <Chart data={strat} x="strategy" bars={[["success", "#2250b4"], ["fairness", "#d97706"]]} />
        <p className="text-xs text-muted">
          Fairness-aware allocation raises Jain's index (less over-dependence on few donors) at a
          small success cost — the trade-off is explicit, not hidden.
        </p>
      </Section>
      {!exp?.forecasting && <p className="text-sm text-muted">Run <code>scripts/run_experiments.py</code> to populate analytics.</p>}
    </div>
  );
}

function Chart({ data, x, bars }: { data: any[]; x: string; bars: [string, string][] }) {
  return (
    <div className="h-64">
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
          <XAxis dataKey={x} /><YAxis width={40} /><Tooltip /><Legend />
          {bars.map(([k, c]) => <Bar key={k} dataKey={k} fill={c} isAnimationActive={false} />)}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
