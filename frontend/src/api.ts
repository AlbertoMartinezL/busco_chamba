import type { CVInfo, Dashboard, Estado, Info, Tarea, Vacante } from "./types";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isForm = init.body instanceof FormData;
  const r = await fetch(path, {
    ...init,
    headers: isForm ? init.headers : { "Content-Type": "application/json", ...init.headers },
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = (data as { detail?: unknown }).detail;
    throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d) : r.statusText);
  }
  return data as T;
}

const json = (body: unknown) => JSON.stringify(body);
const enc = encodeURIComponent;

export interface FiltrosVacantes {
  q?: string;
  fuente?: string;
  estado?: string;
  min_puntaje?: string;
}

export const api = {
  info: () => request<Info>("/api/info"),

  vacantes: (f: FiltrosVacantes) => {
    const p = new URLSearchParams(Object.entries(f).filter(([, v]) => v) as [string, string][]);
    return request<Vacante[]>(`/api/vacantes?${p}`);
  },
  vacante: (id: string) => request<Vacante>(`/api/vacantes/${enc(id)}`),
  evaluar: (id: string) => request<Vacante>(`/api/vacantes/${enc(id)}/evaluar`, { method: "POST" }),
  carta: (id: string) => request<Vacante>(`/api/vacantes/${enc(id)}/carta`, { method: "POST" }),
  estado: (id: string, estado: Estado) =>
    request<Vacante>(`/api/vacantes/${enc(id)}`, { method: "PATCH", body: json({ estado }) }),

  buscar: (body: { palabras: string; ubicacion: string | null; fuentes: string[]; paginas: number; evaluar: boolean }) =>
    request<{ tarea: string }>("/api/buscar", { method: "POST", body: json(body) }),
  evaluarPendientes: (limite = 20) =>
    request<{ tarea: string }>("/api/evaluar-pendientes", { method: "POST", body: json({ limite }) }),
  tarea: (id: string) => request<Tarea>(`/api/tareas/${id}`),

  importar: (body: { url: string; texto: string; titulo: string | null; empresa: string | null; ubicacion: string | null }) =>
    request<{ vacante: Vacante; aviso?: string }>("/api/vacantes/manual", { method: "POST", body: json(body) }),

  importarNavegador: (vacantes: unknown[], evaluar = true) =>
    request<{ recibidas: number; nuevas: number; actualizadas: number; tarea: string | null }>(
      "/api/vacantes/navegador", { method: "POST", body: json({ vacantes, evaluar }) }),

  cv: () => request<CVInfo>("/api/cv"),
  subirCV: (archivo: File) => {
    const fd = new FormData();
    fd.append("archivo", archivo);
    return request<CVInfo>("/api/cv", { method: "POST", body: fd });
  },
  quitarCV: () => request<CVInfo>("/api/cv", { method: "DELETE" }),
  cvArchivoUrl: "/api/cv/archivo",

  dashboard: (fuente?: string) => request<Dashboard>(`/api/dashboard${fuente ? `?fuente=${enc(fuente)}` : ""}`),
};
