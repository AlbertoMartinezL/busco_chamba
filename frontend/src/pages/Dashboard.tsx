import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { ChartCard, Columns, Empty, HBars, SegmentedBar, Tile } from "../charts";
import { ESTADOS, FUENTES, RECOMENDACIONES, type Dashboard } from "../types";
import { Score, useToast } from "../ui";

const RECO_COLOR = {
  postular: "var(--series-1)",
  postular_con_ajustes: "var(--series-2)",
  no_postular: "var(--series-3)",
} as const;

const mxn = (n: number) => n.toLocaleString("es-MX", { style: "currency", currency: "MXN", maximumFractionDigits: 0 });

export default function DashboardPage() {
  const toast = useToast();
  const [fuente, setFuente] = useState("");
  const [d, setD] = useState<Dashboard | null>(null);

  useEffect(() => {
    api.dashboard(fuente || undefined).then(setD).catch((e) => toast(e.message));
  }, [fuente, toast]);

  if (!d) return <div className="page"><div className="empty">Cargando…</div></div>;
  const t = d.totales;
  const sinEval = t.evaluadas === 0;
  const recoTotal = d.recomendacion.reduce((s, r) => s + r.n, 0);
  const sueldoTotal = d.hist_sueldo.reduce((s, r) => s + r.n, 0);

  return (
    <div className="page">
      <h1 className="page-title">Dashboard</h1>
      <p className="page-sub">Cómo va tu búsqueda: qué encuentras, qué tan bien encajas y qué te falta.</p>

      <div className="dash-filters">
        <select value={fuente} onChange={(e) => setFuente(e.target.value)} aria-label="Plataforma">
          <option value="">Todas las plataformas</option>
          {Object.entries(FUENTES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      <div className="tiles">
        <Tile label="Vacantes" value={t.vacantes.toLocaleString("es-MX")} />
        <Tile label="Evaluadas con tu CV" value={t.evaluadas.toLocaleString("es-MX")}
              note={t.vacantes ? `${Math.round((t.evaluadas / t.vacantes) * 100)}% del total` : undefined} />
        <Tile label="Puntaje promedio" value={t.puntaje_promedio != null ? `${t.puntaje_promedio}` : "—"} note="de 100" />
        <Tile label="Buenas coincidencias" value={t.buenas.toLocaleString("es-MX")} note="puntaje de 70 o más" />
        <Tile label="Postulaciones" value={t.postulaciones.toLocaleString("es-MX")} />
        <Tile label="Sueldo mensual mediano" value={t.sueldo_mediana != null ? mxn(t.sueldo_mediana) : "—"}
              note={`${t.con_sueldo} vacantes con sueldo publicado`} />
      </div>

      {t.vacantes === 0 ? (
        <div className="card"><Empty>Aún no hay vacantes. <Link to="/buscar">Haz una búsqueda</Link> para ver tus gráficas.</Empty></div>
      ) : (
        <div className="charts">
          <ChartCard title="Distribución de puntajes" sub="Cuántas vacantes caen en cada rango de compatibilidad con tu CV"
                     table={{ head: ["Puntaje", "Vacantes"], rows: d.hist_puntaje.map((r) => [r.rango, r.n]) }}>
            {sinEval ? <Empty>Ninguna vacante evaluada todavía.</Empty>
              : <Columns unit="vacantes" data={d.hist_puntaje.map((r) => ({ label: r.rango, value: r.n }))} />}
          </ChartCard>

          <ChartCard title="Recomendación" sub={`Sobre ${recoTotal} vacantes evaluadas`}
                     table={{ head: ["Recomendación", "Vacantes"], rows: d.recomendacion.map((r) => [RECOMENDACIONES[r.reco], r.n]) }}>
            {recoTotal === 0 ? <Empty>Ninguna vacante evaluada todavía.</Empty> : (
              <SegmentedBar data={d.recomendacion.map((r) => ({ label: RECOMENDACIONES[r.reco], value: r.n, color: RECO_COLOR[r.reco] }))} />
            )}
          </ChartCard>

          <ChartCard title="Vacantes por plataforma"
                     table={{ head: ["Plataforma", "Vacantes"], rows: d.por_fuente.map((r) => [FUENTES[r.fuente] ?? r.fuente, r.n]) }}>
            <HBars unit="vacantes" data={d.por_fuente.map((r) => ({ label: FUENTES[r.fuente] ?? r.fuente, value: r.n }))} />
          </ChartCard>

          <ChartCard title="Avance de postulaciones" sub="Vacantes en cada estado"
                     table={{ head: ["Estado", "Vacantes"], rows: d.embudo.map((r) => [ESTADOS[r.estado], r.n]) }}>
            <HBars unit="vacantes" data={d.embudo.map((r) => ({ label: ESTADOS[r.estado], value: r.n }))} />
          </ChartCard>

          <ChartCard title="Sueldo mensual publicado (MXN)"
                     sub={`${sueldoTotal} vacantes con sueldo; rangos convertidos a su punto medio mensual`}
                     table={{ head: ["Rango mensual", "Vacantes"], rows: d.hist_sueldo.map((r) => [r.rango, r.n]) }}>
            {sueldoTotal === 0 ? <Empty>Ninguna vacante publicó sueldo en pesos.</Empty>
              : <Columns unit="vacantes" data={d.hist_sueldo.map((r) => ({ label: r.rango, value: r.n }))} />}
          </ChartCard>

          <ChartCard title="Habilidades que más te piden y no aparecen en tu CV"
                     sub="En cuántas vacantes evaluadas aparece cada palabra clave faltante"
                     table={{ head: ["Palabra clave", "Vacantes"], rows: d.faltantes.map((r) => [r.termino, r.n]) }}>
            {d.faltantes.length === 0 ? <Empty>Aparecerán cuando evalúes vacantes.</Empty>
              : <HBars unit="vacantes" data={d.faltantes.map((r) => ({ label: r.termino, value: r.n }))} />}
          </ChartCard>

          <ChartCard title="Mejores coincidencias">
            {d.mejores.length === 0 ? <Empty>Aparecerán cuando evalúes vacantes.</Empty> : (
              <div className="best">
                {d.mejores.map((m) => (
                  <Link key={m.id} to={`/vacantes/${encodeURIComponent(m.id)}`}>
                    <Score value={m.score} />
                    <span>
                      <div className="job-title">{m.title}</div>
                      <div className="job-sub">{m.company ?? "Empresa no indicada"} · {FUENTES[m.source] ?? m.source}</div>
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </ChartCard>
        </div>
      )}
    </div>
  );
}
