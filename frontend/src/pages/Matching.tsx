import { useEffect, useState } from "react";
import { api } from "../api";
import { Section, Tier } from "../components/UI";

export default function Matching() {
  const [patients, setPatients] = useState<any[]>([]);
  const [pid, setPid] = useState("");
  const [rec, setRec] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => { api.patients(50).then((r) => { setPatients(r); setPid(r[0]?.patient_id || ""); }); }, []);

  async function run() {
    setErr(""); setLoading(true); setRec(null);
    try {
      const req = await api.createRequest(pid);
      const r = await api.recommendations(req.request_id, 10);
      setRec(r);
    } catch (e: any) { setErr(e.message); } finally { setLoading(false); }
  }

  return (
    <div className="space-y-6">
      <Section title="Create request & get ranked donor recommendations"
        right={<button className="btn-primary" onClick={run} disabled={!pid || loading}>{loading ? "Matching…" : "Find donors"}</button>}>
        <div className="flex items-center gap-3">
          <select className="border rounded-lg px-3 py-2" value={pid} onChange={(e) => setPid(e.target.value)}>
            {patients.map((p) => <option key={p.patient_id} value={p.patient_id}>{p.patient_id} · {p.blood_group} · {p.region}</option>)}
          </select>
          {rec && <span className="text-sm text-muted">{rec.n_feasible} compatible, consenting, eligible donors</span>}
        </div>
        {err && <p className="text-sm text-rose-600 mt-2">{err}</p>}
      </Section>

      {rec && (
        <Section title={`Ranked candidates · recipient ${rec.blood_group}`}>
          <table className="w-full">
            <thead><tr>
              <th className="th">#</th><th className="th">Donor</th><th className="th">Group</th>
              <th className="th">Dist (km)</th><th className="th">Pred. response</th>
              <th className="th">Confidence</th><th className="th">Why</th>
            </tr></thead>
            <tbody>
              {rec.candidates?.map((c: any) => (
                <tr key={c.donor_id}>
                  <td className="td">{c.rank}</td>
                  <td className="td font-medium">{c.donor_id}</td>
                  <td className="td">{c.blood_group}</td>
                  <td className="td">{c.distance_km}</td>
                  <td className="td">{(c.predicted_response * 100).toFixed(0)}%</td>
                  <td className="td"><Tier t={c.tier} /></td>
                  <td className="td text-xs text-muted">{c.explanation?.join(" · ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-xs text-muted mt-3">{rec.note}</p>
        </Section>
      )}
    </div>
  );
}
