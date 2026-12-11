import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { getToken } from "./api";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import Patients from "./pages/Patients";
import PatientDetail from "./pages/PatientDetail";
import Matching from "./pages/Matching";
import Analytics from "./pages/Analytics";
import Donors from "./pages/Donors";

function Guard({ children }: { children: React.ReactNode }) {
  const loc = useLocation();
  if (!getToken()) return <Navigate to="/login" state={{ from: loc }} replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Guard><Overview /></Guard>} />
      <Route path="/patients" element={<Guard><Patients /></Guard>} />
      <Route path="/patients/:id" element={<Guard><PatientDetail /></Guard>} />
      <Route path="/matching" element={<Guard><Matching /></Guard>} />
      <Route path="/analytics" element={<Guard><Analytics /></Guard>} />
      <Route path="/donors" element={<Guard><Donors /></Guard>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
