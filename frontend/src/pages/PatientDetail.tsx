import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceArea } from "recharts";
import { api } from "../api";
import { Section, Stat, Tier } from "../components/UI";

export default function PatientDetail() {
  const { id = "" } = useParams();
  const [p, setP] = useState<any>(null);
  const [fc, setFc] = useState<any>(null);
  useEffect(() => {
    api.patient(id).then(setP).catch(() => {});
    api.forecast(id).then(setFc).catch(() => {});
  }, [id]);

  const series = (p?.transfusions || []).map((t: any, i: number) => ({
    i, date: t.date, hb: t.hb_pre,
  }));

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Patient {id}</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="Blood group" value={p?.blood_group || "—"} />
        <Stat label="Region" value={p?.region || "—"} />
        <Stat label="Transfusions" value={p?.transfusions?.length ?? "—"} />
        <Stat label="Forecast tier" value={<Tier t={fc?.tier} />} />
      </div>

      <Section title="Predicted next transfusion window">
        {fc?.available ? (
          <div className="grid md:grid-cols-3 gap-4">
            <Stat label="Days to next (est.)" value={fc.predicted_days_to_next}
                  sub={`window ${fc.window_low_days}–${fc.window_high_days} d`} />
            <Stat label="Expected date" value={fc.expected_date} sub={`±${fc.uncertainty_days} d (model)`} />
            <Stat label="Confidence" value={<Tier t={fc.tier} />} sub="validated thresholds" />
          </div>
        ) : (
          <p className="text-sm text-amber-700">
            Insufficient history for a reliable forecast — the system defers to human review
            ({fc?.n_events ?? 0} events). This is intended behaviour, not a failure.
          </p>
        )}
        <p className="text-xs text-muted mt-3">
          {fc?.disclaimer || "Decision support only; the clinical team determines transfusion timing."}
        </p>
      </Section>

      <Section title="Pre-transfusion haemoglobin history (synthetic)">
        <div className="h-64">
          <ResponsiveContainer>
            <LineChart data={series}>
              <XAxis dataKey="date" hide />
              <YAxis domain={[6, 14]} width={30} />
              <Tooltip />
              <Line type="monotone" dataKey="hb" stroke="#2250b4" dot={false} strokeWidth={2} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-muted">Missing Hb values (gaps) reflect realistic incomplete records.</p>
      </Section>
    </div>
  );
}
