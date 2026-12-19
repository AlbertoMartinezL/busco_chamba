/**
 * Gráficas ligeras en HTML/CSS. Reglas: una sola escala, marcas delgadas con
 * esquinas de 4px en el extremo del dato, texto en tintas de texto (nunca en el
 * color de la serie), tooltip con mouse y teclado, y tabla de respaldo.
 */
import type { ReactNode } from "react";
import { useTipProps } from "./ui";

const fmt = (n: number) => n.toLocaleString("es-MX");

function niceMax(max: number): { top: number; step: number } {
  if (max <= 0) return { top: 4, step: 1 };
  const raw = max / 4;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * pow).find((s) => s >= raw) ?? raw;
  const s = Math.max(1, step);
  return { top: Math.ceil(max / s) * s, step: s };
}

export function ChartCard({ title, sub, children, table }: {
  title: string; sub?: string; children: ReactNode; table?: { head: string[]; rows: (string | number)[][] };
}) {
  return (
    <div className="card">
      <div className="card-title">{title}</div>
      {sub && <div className="card-sub">{sub}</div>}
      {children}
      {table && table.rows.length > 0 && (
        <details className="table-toggle">
          <summary>Ver tabla</summary>
          <table className="dtable">
            <thead><tr>{table.head.map((h, i) => <th key={h} className={i > 0 ? "num" : ""}>{h}</th>)}</tr></thead>
            <tbody>
              {table.rows.map((r, i) => (
                <tr key={i}>{r.map((c, j) => <td key={j} className={j > 0 ? "num" : ""}>{typeof c === "number" ? fmt(c) : c}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty" style={{ padding: "28px 8px" }}>{children}</div>;
}

/** Barras horizontales de una sola serie; el valor va en la punta. */
export function HBars({ data, unit }: { data: { label: string; value: number }[]; unit: string }) {
  const tip = useTipProps();
  const max = Math.max(1, ...data.map((d) => d.value));
  return (
    <div className="hbars">
      {data.map((d) => (
        <div className="hbar" key={d.label} {...tip(`${d.label}: ${fmt(d.value)} ${unit}`)}>
          <span className="hbar-label" title={d.label}>{d.label}</span>
          <span className="hbar-track">
            <span className="hbar-area">
              {d.value > 0 && <span className="hbar-bar" style={{ width: `${(d.value / max) * 100}%` }} />}
              <span className="hbar-val" style={{ left: `${(d.value / max) * 100}%` }}>{fmt(d.value)}</span>
            </span>
          </span>
        </div>
      ))}
    </div>
  );
}

/** Columnas de una sola serie (histograma) con líneas guía. */
export function Columns({ data, unit }: { data: { label: string; value: number }[]; unit: string }) {
  const tip = useTipProps();
  const { top, step } = niceMax(Math.max(0, ...data.map((d) => d.value)));
  const ticks: number[] = [];
  for (let t = step; t <= top; t += step) ticks.push(t);
  return (
    <>
      <div className="cols">
        <div className="cols-grid" aria-hidden>
          {ticks.map((t) => (
            <div key={t} className="cols-gridline" style={{ bottom: `${(t / top) * 100}%` }}><span>{fmt(t)}</span></div>
          ))}
          <div className="cols-base"><span style={{ position: "absolute", left: -34, width: 28, textAlign: "right", top: -8, fontSize: 11, color: "var(--muted)" }}>0</span></div>
        </div>
        <div className="cols-bars">
          {data.map((d) => (
            <div className="col" key={d.label} {...tip(`${d.label}: ${fmt(d.value)} ${unit}`)}>
              {d.value > 0 && <span className="col-val" style={{ bottom: `calc(${(d.value / top) * 100}% + 3px)` }}>{fmt(d.value)}</span>}
              {d.value > 0 && <span className="col-bar" style={{ height: `${(d.value / top) * 100}%` }} />}
            </div>
          ))}
        </div>
      </div>
      <div className="cols-x" aria-hidden>{data.map((d) => <span key={d.label}>{d.label}</span>)}</div>
    </>
  );
}

/** Barra segmentada alta: un total partido en hasta 3 partes, con leyenda. */
export function SegmentedBar({ data }: { data: { label: string; value: number; color: string }[] }) {
  const tip = useTipProps();
  const total = data.reduce((s, d) => s + d.value, 0);
  if (!total) return null;
  return (
    <>
      <div className="segbar" role="img" aria-label={data.map((d) => `${d.label}: ${d.value}`).join(", ")}>
        {data.filter((d) => d.value > 0).map((d) => {
          const pct = Math.round((d.value / total) * 100);
          return (
            <div key={d.label} className="seg" style={{ flex: d.value, background: d.color }}
                 {...tip(`${d.label}: ${fmt(d.value)} (${pct}%)`)}>
              {pct >= 12 ? `${pct}%` : ""}
            </div>
          );
        })}
      </div>
      <div className="legend">
        {data.map((d) => (
          <span key={d.label}><i className="swatch" style={{ background: d.color }} />{d.label}</span>
        ))}
      </div>
    </>
  );
}

export function Tile({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="card">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value}</div>
      {note && <div className="tile-note">{note}</div>}
    </div>
  );
}
