import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from "react";

// ---------- Avisos ----------
const ToastCtx = createContext<(msg: string, ms?: number) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

// ---------- Tooltip compartido para las gráficas ----------
interface Tip { x: number; y: number; text: string }
interface TipApi { show: (el: Element, text: string) => void; hide: () => void }
const TipCtx = createContext<TipApi>({ show: () => {}, hide: () => {} });
export const useTooltip = () => useContext(TipCtx);

/** Props para que un elemento muestre el tooltip con mouse y con teclado. */
export function useTipProps() {
  const tip = useTooltip();
  return (text: string) => ({
    tabIndex: 0,
    "aria-label": text,
    onMouseEnter: (e: React.MouseEvent) => tip.show(e.currentTarget, text),
    onMouseLeave: tip.hide,
    onFocus: (e: React.FocusEvent) => tip.show(e.currentTarget, text),
    onBlur: tip.hide,
  });
}

export function UIProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<string | null>(null);
  const timer = useRef<number>();
  const showToast = useCallback((msg: string, ms = 4000) => {
    setToast(msg);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setToast(null), ms);
  }, []);

  const [tip, setTip] = useState<Tip | null>(null);
  const tipApi = useRef<TipApi>({
    show: (el, text) => {
      const r = el.getBoundingClientRect();
      setTip({ x: r.left + r.width / 2, y: r.top, text });
    },
    hide: () => setTip(null),
  }).current;

  return (
    <ToastCtx.Provider value={showToast}>
      <TipCtx.Provider value={tipApi}>
        {children}
        {tip && <div className="tooltip" style={{ left: tip.x, top: tip.y }} role="tooltip">{tip.text}</div>}
        {toast && <div className="toast" role="status">{toast}</div>}
      </TipCtx.Provider>
    </ToastCtx.Provider>
  );
}

// ---------- Puntaje ----------
export function Score({ value }: { value: number | null }) {
  const cls = value == null ? "none" : value >= 70 ? "hi" : value >= 55 ? "mid" : "lo";
  const label = value == null ? "Sin evaluar" : `Puntaje ${value} de 100`;
  return <div className={`score ${cls}`} title={label} aria-label={label}>{value ?? "—"}</div>;
}
