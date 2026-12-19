import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useInfo } from "../App";
import type { VacanteOCC } from "../occBoton";

// Recibe las vacantes que el botón de OCC dejó en el fragmento (#) de la URL.
// El fragmento nunca viaja a ningún servidor: solo lo lee esta página.
export default function Importar() {
  const { refresh } = useInfo();
  const [estado, setEstado] = useState<"leyendo" | "guardando" | "listo" | "error">("leyendo");
  const [vacantes, setVacantes] = useState<VacanteOCC[]>([]);
  const [resumen, setResumen] = useState("");
  const [log, setLog] = useState<string[]>([]);
  const hecho = useRef(false);

  useEffect(() => {
    if (hecho.current) return;
    hecho.current = true;
    let lista: VacanteOCC[];
    try {
      lista = JSON.parse(decodeURIComponent(window.location.hash.slice(1)));
      if (!Array.isArray(lista) || !lista.length) throw new Error();
    } catch {
      setEstado("error");
      setResumen("No llegaron vacantes. Abre esta página con el botón «→ busco_chamba» desde OCC.");
      return;
    }
    history.replaceState(null, "", window.location.pathname); // que recargar no repita la importación
    setVacantes(lista);
    setEstado("guardando");
    (async () => {
      try {
        const r = await api.importarNavegador(lista);
        setResumen(`${r.recibidas} vacantes recibidas de OCC: ${r.nuevas} nuevas, ${r.actualizadas} ya estaban.`);
        setEstado("listo");
        refresh();
        if (r.tarea) {
          for (;;) {
            await new Promise((ok) => setTimeout(ok, 2000));
            const t = await api.tarea(r.tarea);
            setLog(t.mensajes);
            if (t.estado !== "en_curso") break;
          }
          refresh();
        }
      } catch (err) {
        setEstado("error");
        setResumen((err as Error).message);
      }
    })();
  }, [refresh]);

  return (
    <div className="page" style={{ maxWidth: 900 }}>
      <h1 className="page-title">Importar de OCC</h1>
      <p className="page-sub">{estado === "guardando" ? "Guardando vacantes…" : resumen}</p>
      {estado !== "leyendo" && estado !== "error" && (
        <div className="card">
          <div className="actions" style={{ marginTop: 0, marginBottom: 12 }}>
            <Link to="/vacantes?fuente=occ"><button className="primary">Ver vacantes de OCC</button></Link>
          </div>
          {log.length > 0 && <pre className="log">{log.join("\n")}</pre>}
          <ul className="lista-import">
            {vacantes.map((v) => (
              <li key={v.url}>
                <strong>{v.titulo || "Sin título"}</strong>
                <span className="hint">{[v.empresa, v.ubicacion, v.sueldo].filter(Boolean).join(" · ")}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {estado === "error" && <p><Link to="/buscar">Ir a Buscar</Link></p>}
    </div>
  );
}
