import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Section } from "../components/UI";

export default function Patients() {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => { api.patients(50).then(setRows).catch(() => {}); }, []);
  return (
    <Section title="Patients (synthetic)">
      <table className="w-full">
        <thead><tr><th className="th">ID</th><th className="th">Blood group</th><th className="th">Region</th><th className="th">Age</th><th className="th"></th></tr></thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.patient_id}>
              <td className="td font-medium">{p.patient_id}</td>
              <td className="td">{p.blood_group}</td>
              <td className="td">{p.region}</td>
              <td className="td">{p.age_group}</td>
              <td className="td text-right"><Link className="btn-ghost" to={`/patients/${p.patient_id}`}>View →</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </Section>
  );
}
