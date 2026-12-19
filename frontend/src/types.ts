export type Estado = "nueva" | "me_interesa" | "postulado" | "descartada";
export type Recomendacion = "postular" | "postular_con_ajustes" | "no_postular";

export interface Evaluacion {
  puntaje: number;
  recomendacion: Recomendacion;
  resumen: string;
  coincidencias: string[];
  brechas: string[];
  palabras_clave_faltantes: string[];
  consejos_cv: string[];
  motor?: "python" | "claude";
}

export interface Vacante {
  id: string;
  source: string;
  title: string;
  company: string | null;
  location: string | null;
  posted: string | null;
  salary: string | null;
  url: string;
  apply_url: string | null;
  description: string | null;
  keyword: string | null;
  fetched_at: string;
  score: number | null;
  evaluation: Evaluacion | null;
  cover_letter: string | null;
  status: Estado;
  applied_at: string | null;
}

export interface CVInfo {
  archivo: string;
  ruta: string;
  subido: boolean;
  tipo: string;
  ok: boolean;
  caracteres?: number;
  texto?: string;
  error?: string;
}

export interface Info {
  cv: CVInfo;
  modelo: string;
  motor: "python" | "claude";
  fuentes_auto: string[];
  total: number;
  evaluadas: number;
  por_estado: Partial<Record<Estado, number>>;
}

export interface Tarea {
  id: string;
  tipo: string;
  estado: "en_curso" | "terminada" | "error";
  mensajes: string[];
  resultado: Record<string, number> | null;
}

export interface Dashboard {
  totales: {
    vacantes: number;
    evaluadas: number;
    puntaje_promedio: number | null;
    buenas: number;
    postulaciones: number;
    sueldo_mediana: number | null;
    con_sueldo: number;
  };
  por_fuente: { fuente: string; n: number }[];
  embudo: { estado: Estado; n: number }[];
  hist_puntaje: { rango: string; n: number }[];
  recomendacion: { reco: Recomendacion; n: number }[];
  hist_sueldo: { rango: string; n: number }[];
  faltantes: { termino: string; n: number }[];
  mejores: { id: string; title: string; company: string | null; source: string; score: number }[];
}

export const ESTADOS: Record<Estado, string> = {
  nueva: "Nueva",
  me_interesa: "Me interesa",
  postulado: "Postulado",
  descartada: "Descartada",
};

export const RECOMENDACIONES: Record<Recomendacion, string> = {
  postular: "Postular",
  postular_con_ajustes: "Postular con ajustes",
  no_postular: "No postular",
};

export const FUENTES: Record<string, string> = {
  computrabajo: "Computrabajo",
  linkedin: "LinkedIn",
  occ: "OCC Mundial",
  indeed: "Indeed",
  otro: "Otro sitio",
};
