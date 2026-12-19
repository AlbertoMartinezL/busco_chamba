import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, type FiltrosVacantes } from "../api";
import { useInfo } from "../App";
import { ESTADOS, FUENTES, RECOMENDACIONES, type Estado, type Vacante } from "../types";
import { Score, useToast } from "../ui";

export default function Vacantes() {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const { refresh: refreshInfo } = useInfo();
  const [filtros, setFiltros] = useState<FiltrosVacantes>(() => {
    const fuente = new URLSearchParams(window.location.search).get("fuente");
    return fuente ? { fuente } : {};
  });
  const [lista, setLista] = useState<Vacante[] | null>(null);
  const [evaluando, setEvaluando] = useState(false);

  const cargar = useCallback(() => {
    api.vacantes(filtros).then(setLista).catch((e) => toast(e.message));
  }, [filtros, toast]);

  useEffect(() => {
    const t = window.setTimeout(cargar, 200);
    return () => window.clearTimeout(t);
  }, [cargar]);

  const set = (k: keyof FiltrosVacantes) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setFiltros((f) => ({ ...f, [k]: e.target.value }));

  const [avance, setAvance] = useState("");

  const evaluarPendientes = async () => {
    setEvaluando(true);
    setAvance("Empezando…");
    try {
      const { tarea } = await api.evaluarPendientes(20);
      for (;;) {
        await new Promise((r) => setTimeout(r, 1000));
        const t = await api.tarea(tarea);
        const ultimo = t.mensajes[t.mensajes.length - 1] ?? "";
        const m = ultimo.match(/^Evaluada (\d+)\/(\d+)/);
        if (m) setAvance(`Evaluando ${m[1]} de ${m[2]}…`);
        if (t.estado !== "en_curso") {
          const n = t.resultado?.evaluadas ?? 0;
          if (t.estado === "error") toast(ultimo || "La evaluación falló.", 8000);
          else if (n === 0 && /^0 vacantes/.test(t.mensajes[0] ?? "")) toast("No hay vacantes pendientes: todas ya están evaluadas.", 6000);
          else if (n === 0) toast(ultimo || "No se pudo evaluar ninguna vacante.", 8000);
          else toast(`Listo: ${n} vacantes evaluadas. La lista ya está ordenada por puntaje.`, 6000);
          break;
        }
      }
      cargar();
      refreshInfo();
    } catch (e) {
      toast((e as Error).message, 8000);
    }
    setEvaluando(false);
    setAvance("");
  };

  const onChanged = () => { cargar(); refreshInfo(); };

  return (
    <div className="page">
      <div className="split">
        <section className="card">
          <div className="filters">
            <input className="full" type="text" placeholder="Filtrar por puesto, empresa o texto…" value={filtros.q ?? ""} onChange={set("q")} />
            <select value={filtros.fuente ?? ""} onChange={set("fuente")} aria-label="Plataforma">
              <option value="">Todas las plataformas</option>
              {Object.entries(FUENTES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <select value={filtros.estado ?? ""} onChange={set("estado")} aria-label="Estado">
              <option value="">Todos los estados</option>
              {Object.entries(ESTADOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <select value={filtros.min_puntaje ?? ""} onChange={set("min_puntaje")} aria-label="Puntaje mínimo">
              <option value="">Cualquier puntaje</option>
              <option value="85">85 o más</option>
              <option value="70">70 o más</option>
              <option value="55">55 o más</option>
            </select>
          </div>
          <div className="actions" style={{ marginTop: 0 }}>
            <button onClick={evaluarPendientes} disabled={evaluando}>
              {evaluando ? avance || "Evaluando…" : "Evaluar pendientes"}
            </button>
            {lista && <span className="hint">{lista.length} vacantes</span>}
          </div>
          {lista === null ? <div className="empty">Cargando…</div>
            : lista.length === 0 ? <div className="empty">No hay vacantes. Ve a «Buscar» para traer algunas.</div>
            : lista.map((j) => (
              <button key={j.id} className={`job ${j.id === id ? "sel" : ""}`} onClick={() => navigate(`/vacantes/${encodeURIComponent(j.id)}`)}>
                <Score value={j.score} />
                <div>
                  <div className="job-title">{j.title}</div>
                  <div className="job-sub">{j.company || "Empresa no indicada"}{j.location ? ` · ${j.location}` : ""}</div>
                  <div className="pills">
                    <span className="pill">{FUENTES[j.source] ?? j.source}</span>
                    <span className={`pill ${j.status}`}>{ESTADOS[j.status]}</span>
                    {j.salary && <span className="pill">{j.salary}</span>}
                    {j.posted && <span className="pill">{j.posted}</span>}
                  </div>
                </div>
              </button>
            ))}
        </section>

        <section className="card sticky">
          {id ? <Detalle id={id} onChanged={onChanged} />
            : <div className="empty">Elige una vacante para ver qué tan bien encaja con tu CV.</div>}
        </section>
      </div>
    </div>
  );
}

function Detalle({ id, onChanged }: { id: string; onChanged: () => void }) {
  const toast = useToast();
  const [j, setJ] = useState<Vacante | null>(null);
  const [carta, setCarta] = useState("");
  const [ocupado, setOcupado] = useState<"evaluar" | "carta" | null>(null);

  useEffect(() => {
    setJ(null);
    api.vacante(id).then((v) => { setJ(v); setCarta(v.cover_letter ?? ""); }).catch((e) => toast(e.message));
  }, [id, toast]);

  if (!j) return <div className="empty">Cargando…</div>;
  const ev = j.evaluation;

  const accion = async (tipo: "evaluar" | "carta") => {
    setOcupado(tipo);
    try {
      const v = tipo === "evaluar" ? await api.evaluar(j.id) : await api.carta(j.id);
      setJ(v); setCarta(v.cover_letter ?? ""); onChanged();
    } catch (e) {
      toast((e as Error).message, 8000);
    }
    setOcupado(null);
  };

  const cambiarEstado = async (estado: Estado) => {
    try {
      setJ(await api.estado(j.id, estado)); onChanged();
      toast(`Marcada como «${ESTADOS[estado]}».`);
    } catch (e) { toast((e as Error).message); }
  };

  const copiar = async (aviso = true) => {
    try { await navigator.clipboard.writeText(carta); if (aviso) toast("Carta copiada."); return true; }
    catch { toast("No se pudo copiar; selecciona el texto y cópialo a mano."); return false; }
  };

  const postular = async () => {
    const destino = j.apply_url || j.url;
    if (!/^https?:\/\//i.test(destino)) return toast("Esta vacante no tiene un enlace web válido.");
    const copiada = carta ? await copiar(false) : false;
    window.open(destino, "_blank", "noopener");
    toast(copiada ? "Carta copiada. Pégala en el formulario de la plataforma." : "Se abrió la vacante.", 6000);
    window.setTimeout(() => {
      if (j.status !== "postulado" && window.confirm("¿Terminaste de postularte? Marcar esta vacante como «Postulado».")) {
        cambiarEstado("postulado");
      }
    }, 1500);
  };

  return (
    <>
      <div className="detail-head">
        <Score value={j.score} />
        <div style={{ flex: 1 }}>
          <div className="detail-title">{j.title}</div>
          <div className="job-sub">{[j.company, j.location, j.salary].filter(Boolean).join(" · ")}</div>
          <a href={j.url} target="_blank" rel="noopener noreferrer">Ver anuncio en {FUENTES[j.source] ?? j.source}</a>
        </div>
      </div>

      <div className="actions">
        <button onClick={() => accion("evaluar")} disabled={!!ocupado}>
          {ocupado === "evaluar" ? "Comparando…" : ev ? "Volver a evaluar" : "Comparar con mi CV"}
        </button>
        <button onClick={() => accion("carta")} disabled={!!ocupado}>
          {ocupado === "carta" ? "Escribiendo…" : j.cover_letter ? "Rehacer carta" : "Escribir carta"}
        </button>
        <button className="primary" onClick={postular}>Abrir y postular</button>
        <select value={j.status} onChange={(e) => cambiarEstado(e.target.value as Estado)} style={{ width: "auto" }} aria-label="Estado">
          {Object.entries(ESTADOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {ev ? (
        <>
          <div className="section-h reco">{RECOMENDACIONES[ev.recomendacion]}</div>
          <p style={{ margin: "4px 0" }}>{ev.resumen}</p>
          <p className="hint">{ev.motor === "python" ? "Análisis con Python (sin IA): compara palabras y habilidades." : "Análisis con Claude."}</p>
          <Lista titulo="Lo que sí cubres" items={ev.coincidencias} />
          <Lista titulo="Lo que te falta" items={ev.brechas} />
          <Lista titulo="Ajustes al CV para esta vacante" items={ev.consejos_cv} />
          {ev.palabras_clave_faltantes.length > 0 && (
            <p className="hint">Palabras clave a reflejar en tu CV (solo si son ciertas): {ev.palabras_clave_faltantes.join(", ")}</p>
          )}
        </>
      ) : <p className="hint">Esta vacante aún no se compara con tu CV.</p>}

      <div className="section-h">Carta de presentación</div>
      {j.cover_letter ? (
        <>
          <textarea className="letter" value={carta} onChange={(e) => setCarta(e.target.value)} aria-label="Carta de presentación" />
          <div className="actions"><button onClick={() => copiar()}>Copiar carta</button></div>
        </>
      ) : <p className="hint">Aún no hay carta. Usa «Escribir carta».</p>}

      <div className="section-h">Descripción</div>
      <div className="desc">{j.description || "La plataforma no dio la descripción."}</div>
    </>
  );
}

function Lista({ titulo, items }: { titulo: string; items: string[] }) {
  return (
    <>
      <div className="section-h">{titulo}</div>
      {items.length ? <ul className="tight">{items.map((x, i) => <li key={i}>{x}</li>)}</ul> : <p className="hint">—</p>}
    </>
  );
}
