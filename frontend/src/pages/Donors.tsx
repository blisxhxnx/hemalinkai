import { useEffect, useState } from "react";
import { api } from "../api";
import { Section } from "../components/UI";

export default function Donors() {
  const [rows, setRows] = useState<any[]>([]);
  const [err, setErr] = useState("");
  useEffect(() => { api.donors(60).then(setRows).catch((e) => setErr(e.message)); }, []);
  return (
    <Section title="Donors (synthetic) — consent & availability">
      {err && <p className="text-sm text-rose-600">{err} (requires bank/admin role)</p>}
      <table className="w-full">
        <thead><tr>
          <th className="th">ID</th><th className="th">Group</th><th className="th">Region</th>
          <th className="th">Opt-in</th><th className="th">Consent</th><th className="th">Prior donations</th>
        </tr></thead>
        <tbody>
          {rows.map((d) => (
            <tr key={d.donor_id}>
              <td className="td font-medium">{d.donor_id}</td>
              <td className="td">{d.blood_group}</td>
              <td className="td">{d.region}</td>
              <td className="td">{d.opt_in ? "✓" : "—"}</td>
              <td className="td">{d.consent ? "✓" : "—"}</td>
              <td className="td">{d.n_prior_donations}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-xs text-muted mt-3">
        Donors who have not opted in / consented never receive requests. Medical eligibility is
        determined by blood-bank staff, never by the model.
      </p>
    </Section>
  );
}
