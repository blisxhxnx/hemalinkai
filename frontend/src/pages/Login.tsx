import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api";

export default function Login() {
  const [u, setU] = useState("admin");
  const [p, setP] = useState("admin123");
  const [err, setErr] = useState("");
  const nav = useNavigate();

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    try {
      const r = await api.login(u, p);
      setToken(r.access_token);
      localStorage.setItem("hl_role", r.role);
      nav("/");
    } catch (e: any) { setErr(e.message || "Login failed"); }
  }

  return (
    <div className="min-h-screen grid place-items-center bg-slate-100 p-4">
      <form onSubmit={submit} className="card w-full max-w-sm">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-8 h-8 rounded-md bg-brand-600 text-white grid place-items-center font-bold">H</div>
          <div>
            <div className="font-semibold">HemaLinkAI</div>
            <div className="text-xs text-muted">Transfusion coordination intelligence</div>
          </div>
        </div>
        <label className="text-sm">Username</label>
        <input className="w-full border rounded-lg px-3 py-2 mb-3 mt-1" value={u} onChange={(e) => setU(e.target.value)} />
        <label className="text-sm">Password</label>
        <input type="password" className="w-full border rounded-lg px-3 py-2 mb-4 mt-1" value={p} onChange={(e) => setP(e.target.value)} />
        {err && <div className="text-sm text-rose-600 mb-3">{err}</div>}
        <button className="btn-primary w-full justify-center">Sign in</button>
        <div className="text-xs text-muted mt-3">
          Demo (synthetic): <b>admin/admin123</b>, clinician/clinic123
        </div>
      </form>
    </div>
  );
}
