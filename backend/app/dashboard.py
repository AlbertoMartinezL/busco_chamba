"""Agregados para el dashboard."""
import re
import statistics
import unicodedata
from collections import Counter

from . import db

BINS_PUNTAJE = [(0, 39), (40, 54), (55, 69), (70, 84), (85, 100)]
BINS_SUELDO = [(0, 15000), (15000, 25000), (25000, 35000), (35000, 50000), (50000, 70000), (70000, None)]
ORDEN_EMBUDO = ["nueva", "me_interesa", "postulado", "descartada"]
ORDEN_RECO = ["postular", "postular_con_ajustes", "no_postular"]

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _norm(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def sueldo_mensual_mxn(texto: str | None) -> float | None:
    """Convierte textos como «$ 45,000.00 (Mensual)» o «MXN 30,000.00/mes - 40,000.00/mes»
    a pesos mensuales. Devuelve None si no hay cifra o la moneda no es MXN."""
    if not texto:
        return None
    t = _norm(texto)
    if any(m in t for m in ("usd", "us$", "eur", "€")):
        return None
    nums = [float(n.replace(",", "")) for n in _NUM.findall(t)]
    nums = [n for n in nums if n >= 100]
    if not nums:
        return None
    valor = sum(nums[:2]) / len(nums[:2])  # rango -> punto medio
    if any(k in t for k in ("anual", "/ano", "/yr", "year", "al ano")):
        valor /= 12
    elif any(k in t for k in ("hora", "/hr", "/h ")):
        valor *= 160
    elif any(k in t for k in ("diario", "/dia", "por dia")):
        valor *= 22
    elif any(k in t for k in ("semanal", "/semana")):
        valor *= 4.33
    elif any(k in t for k in ("quincenal", "/quincena")):
        valor *= 2
    return valor if 3000 <= valor <= 500000 else None


def _canon(term: str) -> str:
    return re.sub(r"\s+", " ", term.strip().strip(".").lower())


def construir(fuente: str | None = None) -> dict:
    jobs = db.list_jobs(source=fuente)
    evaluadas = [j for j in jobs if j["score"] is not None]

    por_fuente = Counter(j["source"] for j in jobs)
    por_estado = Counter(j["status"] for j in jobs)

    puntajes = [j["score"] for j in evaluadas]
    hist_puntaje = [{"rango": f"{a}–{b}", "n": sum(a <= s <= b for s in puntajes)} for a, b in BINS_PUNTAJE]

    reco = Counter(j["evaluation"]["recomendacion"] for j in evaluadas if j["evaluation"])

    sueldos = [s for s in (sueldo_mensual_mxn(j["salary"]) for j in jobs) if s]
    hist_sueldo = []
    for a, b in BINS_SUELDO:
        etiqueta = f"{a // 1000}k–{b // 1000}k" if b else f"{a // 1000}k o más"
        hist_sueldo.append({"rango": etiqueta,
                            "n": sum(a <= s < b if b else s >= a for s in sueldos)})

    # Palabras clave que más se repiten como faltantes en tus evaluaciones.
    faltantes: Counter = Counter()
    nombres: dict[str, str] = {}
    for j in evaluadas:
        vistos = set()
        for term in (j["evaluation"] or {}).get("palabras_clave_faltantes", []):
            k = _canon(term)
            if k and k not in vistos:
                vistos.add(k)
                faltantes[k] += 1
                nombres.setdefault(k, term.strip())

    mejores = sorted(evaluadas, key=lambda j: j["score"], reverse=True)[:5]

    return {
        "totales": {
            "vacantes": len(jobs),
            "evaluadas": len(evaluadas),
            "puntaje_promedio": round(statistics.mean(puntajes)) if puntajes else None,
            "buenas": sum(s >= 70 for s in puntajes),
            "postulaciones": por_estado.get("postulado", 0),
            "sueldo_mediana": round(statistics.median(sueldos)) if sueldos else None,
            "con_sueldo": len(sueldos),
        },
        "por_fuente": [{"fuente": k, "n": v} for k, v in por_fuente.most_common()],
        "embudo": [{"estado": e, "n": por_estado.get(e, 0)} for e in ORDEN_EMBUDO],
        "hist_puntaje": hist_puntaje,
        "recomendacion": [{"reco": r, "n": reco.get(r, 0)} for r in ORDEN_RECO],
        "hist_sueldo": hist_sueldo,
        "faltantes": [{"termino": nombres[k], "n": n} for k, n in faltantes.most_common(12)],
        "mejores": [{"id": j["id"], "title": j["title"], "company": j["company"],
                     "source": j["source"], "score": j["score"]} for j in mejores],
    }
