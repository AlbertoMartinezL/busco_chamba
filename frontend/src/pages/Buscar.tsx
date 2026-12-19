import { useEffect, useRef, useState } from "react";
import { codigoBotonOCC } from "../occBoton";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { useInfo } from "../App";
import { useToast } from "../ui";

const AUTO = [
  { id: "computrabajo", nombre: "Computrabajo" },
  { id: "linkedin", nombre: "LinkedIn" },
];

export default function Buscar() {
  const toast = useToast();
  const navigate = useNavigate();
  const { refresh, info } = useInfo();
  const [palabras, setPalabras] = useState("");
  const [ubicacion, setUbicacion] = useState("");
  const [fuentes, setFuentes] = useState<string[]>(AUTO.map((f) => f.id));
  const [paginas, setPaginas] = useState(1);
  const [evaluar, setEvaluar] = useState(true);
  const [log, setLog] = useState<string[]>([]);
  const [corriendo, setCorriendo] = useState(false);
  const [terminado, setTerminado] = useState(false);

  const toggle = (id: string) => setFuentes((f) => (f.includes(id) ? f.filter((x) => x !== id) : [...f, id]));

  const buscar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fuentes.length) return toast("Elige al menos una plataforma.");
    setCorriendo(true); setTerminado(false); setLog(["Iniciando…"]);
    try {
      const { tarea } = await api.buscar({ palabras: palabras.trim(), ubicacion: ubicacion.trim() || null, fuentes, paginas, evaluar });
      for (;;) {
        await new Promise((r) => setTimeout(r, 2000));
        const t = await api.tarea(tarea);
        setLog(t.mensajes);
        if (t.estado !== "en_curso") break;
      }
      setTerminado(true);
      refresh();
    } catch (err) {
      toast((err as Error).message);
    }
    setCorriendo(false);
  };

  return (
    <div className="page" style={{ maxWidth: 1100 }}>
      <h1 className="page-title">Buscar vacantes</h1>
      <p className="page-sub">Trae vacantes nuevas y compáralas con tu CV.</p>

      <div className="split">
        <form className="card" onSubmit={buscar}>
          <div className="card-title">Búsqueda automática</div>
          <label className="f" htmlFor="palabras">Puesto o palabras clave</label>
          <input id="palabras" type="text" required minLength={2} placeholder="data engineer, analista de datos…"
                 value={palabras} onChange={(e) => setPalabras(e.target.value)} />
          <label className="f" htmlFor="ubic">Ubicación (opcional)</label>
          <input id="ubic" type="text" placeholder="Guadalajara, Ciudad de México…" value={ubicacion} onChange={(e) => setUbicacion(e.target.value)} />
          <label className="f">Plataformas</label>
          <div className="checks">
            {AUTO.map((f) => (
              <label key={f.id}><input type="checkbox" checked={fuentes.includes(f.id)} onChange={() => toggle(f.id)} /> {f.nombre}</label>
            ))}
          </div>
          <div className="row">
            <div>
              <label className="f" htmlFor="pag">Páginas por plataforma</label>
              <input id="pag" type="number" min={1} max={5} value={paginas} onChange={(e) => setPaginas(Math.min(5, Math.max(1, +e.target.value || 1)))} />
            </div>
            <div className="checks" style={{ paddingBottom: 9 }}>
              <label><input type="checkbox" checked={evaluar} onChange={(e) => setEvaluar(e.target.checked)} /> Comparar con mi CV</label>
            </div>
          </div>
          <p className="hint">
            {info?.motor === "claude"
              ? "Cada vacante nueva se compara con tu CV usando Claude (unos centavos por vacante)."
              : "Cada vacante nueva se compara con tu CV con Python, gratis y al instante."}
            Computrabajo trae ~20 por página y LinkedIn ~10; LinkedIn va despacio para no ser bloqueado.
          </p>
          <div className="actions">
            <button className="primary" disabled={corriendo}>{corriendo ? "Buscando…" : "Buscar"}</button>
            {terminado && <button type="button" onClick={() => navigate("/vacantes")}>Ver vacantes</button>}
          </div>
          {log.length > 0 && <div className="log" aria-live="polite">{log.join("\n")}</div>}
        </form>

        <div>
          <BotonOCC />
          <Importar />
        </div>
      </div>
    </div>
  );
}

function BotonOCC() {
  const toast = useToast();
  const enlace = useRef<HTMLAnchorElement>(null);
  // React no permite href="javascript:…" en JSX; se asigna directo al elemento.
  useEffect(() => { enlace.current?.setAttribute("href", codigoBotonOCC(window.location.origin)); }, []);
  return (
    <div className="card boton-occ">
      <div className="card-title">OCC en un clic</div>
      <p className="hint">
        OCC no deja que un programa lea sus páginas, pero tu navegador sí puede. Este botón lee las vacantes
        que estás viendo en OCC y las trae aquí. busco_chamba no se conecta a OCC, así que no hay bloqueo.
      </p>
      <ol className="pasos">
        <li>Muestra la barra de favoritos: <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>B</kbd>.</li>
        <li>Arrastra este botón a la barra:{" "}
          <a ref={enlace} className="bookmarklet" draggable
             onClick={(e) => { e.preventDefault(); toast("Arrástralo a tu barra de favoritos; no se usa desde aquí.", 6000); }}>
            → busco_chamba
          </a>
        </li>
        <li>En occ.com.mx haz tu búsqueda (o abre una vacante) y pulsa <b>→ busco_chamba</b> en la barra.</li>
        <li>Se abre una pestaña con las vacantes guardadas y comparadas con tu CV.</li>
      </ol>
      <p className="hint">En una página de resultados trae todas las de esa página; dentro de una vacante trae su descripción completa.</p>
    </div>
  );
}

function Importar() {
  const toast = useToast();
  const navigate = useNavigate();
  const { refresh } = useInfo();
  const [f, setF] = useState({ url: "", titulo: "", empresa: "", ubicacion: "", texto: "" });
  const [enviando, setEnviando] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setF({ ...f, [k]: e.target.value });

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    try {
      const r = await api.importar({ url: f.url.trim(), texto: f.texto, titulo: f.titulo.trim() || null,
                                     empresa: f.empresa.trim() || null, ubicacion: f.ubicacion.trim() || null });
      toast(r.aviso ?? "Vacante importada.", r.aviso ? 8000 : 4000);
      refresh();
      navigate(`/vacantes/${encodeURIComponent(r.vacante.id)}`);
    } catch (err) {
      toast((err as Error).message, 8000);
    }
    setEnviando(false);
  };

  return (
    <form className="card" onSubmit={enviar}>
      <div className="card-title">Importar de OCC, Indeed u otro sitio</div>
      <p className="hint">
        OCC e Indeed bloquean la lectura automática. Abre la vacante en tu navegador y pega aquí su enlace y el texto del anuncio.
      </p>
      <label className="f" htmlFor="murl">Enlace de la vacante</label>
      <input id="murl" type="text" required placeholder="https://www.occ.com.mx/empleo/oferta/…" value={f.url} onChange={set("url")} />
      <div className="row">
        <div><label className="f" htmlFor="mt">Puesto</label><input id="mt" type="text" value={f.titulo} onChange={set("titulo")} /></div>
        <div><label className="f" htmlFor="me">Empresa</label><input id="me" type="text" value={f.empresa} onChange={set("empresa")} /></div>
      </div>
      <label className="f" htmlFor="mu">Ubicación</label>
      <input id="mu" type="text" value={f.ubicacion} onChange={set("ubicacion")} />
      <label className="f" htmlFor="mtx">Texto del anuncio</label>
      <textarea id="mtx" required minLength={30} placeholder="Pega aquí la descripción completa…" value={f.texto} onChange={set("texto")} />
      <div className="actions"><button className="primary" disabled={enviando}>{enviando ? "Evaluando…" : "Importar y evaluar"}</button></div>
    </form>
  );
}
