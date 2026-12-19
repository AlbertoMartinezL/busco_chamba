import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api";
import type { Info } from "./types";
import Vacantes from "./pages/Vacantes";
import Buscar from "./pages/Buscar";
import DashboardPage from "./pages/Dashboard";
import MiCV from "./pages/MiCV";
import Importar from "./pages/Importar";
import Ayuda from "./pages/Ayuda";

interface InfoCtx { info: Info | null; refresh: () => void }
const Ctx = createContext<InfoCtx>({ info: null, refresh: () => {} });
export const useInfo = () => useContext(Ctx);

export default function App() {
  const [info, setInfo] = useState<Info | null>(null);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(() => {
    api.info().then((i) => { setInfo(i); setError(null); })
      .catch(() => setError("No hay conexión con el backend (¿está corriendo en el puerto 8000?)"));
  }, []);
  useEffect(refresh, [refresh]);

  return (
    <Ctx.Provider value={{ info, refresh }}>
      <header className="topbar">
        <span className="brand">busco_chamba</span>
        <nav className="nav">
          <NavLink to="/vacantes">Vacantes</NavLink>
          <NavLink to="/buscar">Buscar</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
          <NavLink to="/cv">Mi CV</NavLink>
          <NavLink to="/ayuda">Ayuda</NavLink>
        </nav>
        <div className="meta">
          {error && <span className="err">{error}</span>}
          {info && (
            <>
              {info.cv.ok
                ? <span>CV: {info.cv.archivo}{info.cv.subido ? " (subido)" : ""}</span>
                : <NavLink to="/cv" className="err">Falta tu CV</NavLink>}
              <span title={info.motor === "python" ? "Sin clave de Claude: el análisis lo hace Python, gratis." : "Análisis con Claude."}>
                Análisis: {info.motor === "python" ? "Python" : "Claude"}
              </span>
              <span>{info.total} vacantes · {info.evaluadas} evaluadas · {info.por_estado.postulado ?? 0} postulaciones</span>
            </>
          )}
        </div>
      </header>
      <Routes>
        <Route path="/" element={<Navigate to="/vacantes" replace />} />
        <Route path="/vacantes" element={<Vacantes />} />
        <Route path="/vacantes/:id" element={<Vacantes />} />
        <Route path="/buscar" element={<Buscar />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/cv" element={<MiCV />} />
        <Route path="/importar" element={<Importar />} />
        <Route path="/ayuda" element={<Ayuda />} />
        <Route path="*" element={<Navigate to="/vacantes" replace />} />
      </Routes>
    </Ctx.Provider>
  );
}
