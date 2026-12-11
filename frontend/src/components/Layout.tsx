import { NavLink, useNavigate } from "react-router-dom";
import { clearAuth, getRole } from "../api";

const LINKS = [
  { to: "/", label: "Overview" },
  { to: "/patients", label: "Patients" },
  { to: "/matching", label: "Matching" },
  { to: "/analytics", label: "Analytics" },
  { to: "/donors", label: "Donors" },
];

export default function Layout({ children }: { children: React.ReactNode }) {
  const nav = useNavigate();
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-md bg-brand-600 text-white grid place-items-center font-bold">H</div>
            <span className="font-semibold">HemaLinkAI</span>
            <span className="text-xs text-muted ml-2 hidden sm:inline">
              Transfusion coordination intelligence · <b>synthetic demo</b>
            </span>
          </div>
          <nav className="flex items-center gap-1">
            {LINKS.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.to === "/"}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg text-sm ${isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"}`}>
                {l.label}
              </NavLink>
            ))}
            <span className="text-xs text-muted px-2">{getRole()}</span>
            <button className="btn-ghost" onClick={() => { clearAuth(); nav("/login"); }}>Sign out</button>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>
      <footer className="text-center text-xs text-muted py-4 border-t border-slate-200 bg-white">
        Decision-support prototype · AI does not authorise medical eligibility or approve blood units ·
        Final compatibility & approval by transfusion-medicine staff
      </footer>
    </div>
  );
}
