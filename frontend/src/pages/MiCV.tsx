import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { useInfo } from "../App";
import type { CVInfo } from "../types";
import { useToast } from "../ui";

const ACEPTA = ".pdf,.txt,.md";

export default function MiCV() {
  const toast = useToast();
  const { refresh } = useInfo();
  const [cv, setCv] = useState<CVInfo | null>(null);
  const [over, setOver] = useState(false);
  const [subiendo, setSubiendo] = useState(false);
  const [vista, setVista] = useState<"archivo" | "texto">("archivo");
  const [version, setVersion] = useState(0);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => { api.cv().then(setCv).catch((e) => toast(e.message)); }, [toast]);

  const subir = async (file: File | undefined) => {
    if (!file) return;
    setSubiendo(true);
    try {
      const nuevo = await api.subirCV(file);
      setCv(nuevo); setVersion((v) => v + 1); refresh();
      toast(`CV actualizado: ${file.name}. Las próximas evaluaciones usarán este CV.`, 6000);
    } catch (e) {
      toast((e as Error).message, 8000);
    }
    setSubiendo(false);
    if (input.current) input.current.value = "";
  };

  const quitar = async () => {
    if (!window.confirm("¿Quitar el CV subido y volver al CV configurado en el archivo .env?")) return;
    try {
      setCv(await api.quitarCV()); setVersion((v) => v + 1); refresh();
      toast("Se volvió al CV por defecto.");
    } catch (e) { toast((e as Error).message); }
  };

  return (
    <div className="page">
      <h1 className="page-title">Mi CV</h1>
      <p className="page-sub">Cada vacante se compara contra este CV, y se usa para escribir tus cartas.</p>

      <div className="cv-grid">
        <div style={{ display: "grid", gap: 16 }}>
          <div
            className={`dropzone ${over ? "over" : ""}`}
            role="button"
            tabIndex={0}
            onClick={() => input.current?.click()}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); subir(e.dataTransfer.files[0]); }}
          >
            <strong>{subiendo ? "Subiendo…" : "Arrastra tu CV aquí"}</strong>
            <span className="hint">o haz clic para elegirlo · PDF, TXT o MD · máximo 5 MB</span>
            <input ref={input} type="file" accept={ACEPTA} hidden onChange={(e) => subir(e.target.files?.[0])} />
          </div>

          {cv && (
            <div className="card">
              <div className="card-title">CV en uso</div>
              {cv.ok ? (
                <>
                  <p style={{ margin: "8px 0 2px", fontWeight: 600 }}>{cv.archivo}</p>
                  <p className="hint" style={{ margin: 0 }}>
                    {cv.subido ? "Subido desde el panel" : "Configurado en el archivo .env"} · {cv.caracteres?.toLocaleString("es-MX")} caracteres de texto
                  </p>
                  <div className="actions">
                    <button type="button" onClick={() => window.open(api.cvArchivoUrl, "_blank", "noopener")}>Abrir archivo</button>
                    {cv.subido && <button className="danger" onClick={quitar}>Volver al CV por defecto</button>}
                  </div>
                </>
              ) : <p className="hint">{cv.error}</p>}
              <p className="hint">
                Si tu PDF es una imagen escaneada no tendrá texto: expórtalo como PDF con texto o súbelo como .txt.
              </p>
            </div>
          )}
        </div>

        <div className="card">
          <div className="tabs" role="tablist">
            <button role="tab" aria-selected={vista === "archivo"} className={vista === "archivo" ? "on" : ""} onClick={() => setVista("archivo")}>Vista del archivo</button>
            <button role="tab" aria-selected={vista === "texto"} className={vista === "texto" ? "on" : ""} onClick={() => setVista("texto")}>Texto que se analiza</button>
          </div>
          {!cv?.ok ? <div className="empty">Sube tu CV para verlo aquí.</div>
            : vista === "archivo"
              ? <iframe key={version} className="cv-frame" title="Vista previa del CV" src={`${api.cvArchivoUrl}?v=${version}`} />
              : <pre className="cv-text">{cv.texto}</pre>}
        </div>
      </div>
    </div>
  );
}
