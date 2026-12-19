"""API de busco_chamba. En producción también sirve el frontend React compilado."""
import logging
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import cv, dashboard, db, matcher
from .config import BASE_DIR, MODEL
from .cv import CVInvalido, CVNotFound
from .scrapers import AUTOMATICAS, SiteBlocked
from .scrapers.manual import build_job

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("busco_chamba")

FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"

app = FastAPI(title="busco_chamba")
# El servidor de desarrollo de Vite corre en otro puerto.
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
db.init()

# Tareas largas (búsquedas y evaluaciones en lote) corren en segundo plano;
# el panel consulta su avance en /api/tareas/{id}.
_tareas: dict[str, dict] = {}
_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=2)


def _nueva_tarea(tipo: str) -> str:
    tid = uuid.uuid4().hex[:8]
    with _lock:
        _tareas[tid] = {"id": tid, "tipo": tipo, "estado": "en_curso", "mensajes": [], "resultado": None}
    return tid


def _log_tarea(tid: str, msg: str):
    log.info("[%s] %s", tid, msg)
    with _lock:
        _tareas[tid]["mensajes"].append(msg)


def _fin_tarea(tid: str, resultado: dict, estado: str = "terminada"):
    with _lock:
        _tareas[tid].update(estado=estado, resultado=resultado)


# ---------- Modelos de entrada ----------

class BusquedaIn(BaseModel):
    palabras: str = Field(min_length=2)
    ubicacion: str | None = None
    fuentes: list[str] = ["computrabajo", "linkedin"]
    paginas: int = Field(default=1, ge=1, le=5)
    evaluar: bool = True


class ManualIn(BaseModel):
    url: str = Field(min_length=8)
    texto: str = Field(min_length=30)
    titulo: str | None = None
    empresa: str | None = None
    ubicacion: str | None = None
    evaluar: bool = True

    @field_validator("url")
    @classmethod
    def _solo_web(cls, v: str) -> str:
        v = v.strip()
        if not v.lower().startswith(("http://", "https://")):
            raise ValueError("El enlace de la vacante debe empezar con http:// o https://")
        return v


class VacanteNavegador(BaseModel):
    url: str = Field(min_length=8, max_length=500)
    titulo: str | None = Field(default=None, max_length=300)
    empresa: str | None = Field(default=None, max_length=200)
    ubicacion: str | None = Field(default=None, max_length=200)
    sueldo: str | None = Field(default=None, max_length=200)
    publicada: str | None = Field(default=None, max_length=100)
    texto: str = Field(default="", max_length=30000)

    @field_validator("url")
    @classmethod
    def _solo_web(cls, v: str) -> str:
        v = v.strip()
        if not v.lower().startswith(("http://", "https://")):
            raise ValueError("El enlace de la vacante debe empezar con http:// o https://")
        return v


class NavegadorIn(BaseModel):
    """Vacantes que el botón del navegador leyó de la página que el usuario tiene abierta."""
    vacantes: list[VacanteNavegador] = Field(min_length=1, max_length=200)
    evaluar: bool = True


class EstadoIn(BaseModel):
    estado: str


class LoteIn(BaseModel):
    limite: int = Field(default=20, ge=1, le=100)


# ---------- Lógica en segundo plano ----------

def _evaluar_ids(tid: str, ids: list[str]) -> int:
    ok = 0
    for i, job_id in enumerate(ids, 1):
        job = db.get_job(job_id)
        try:
            ev = matcher.evaluar(job)
            db.save_evaluation(job_id, ev)
            ok += 1
            _log_tarea(tid, f"Evaluada {i}/{len(ids)}: {job['title']} → {ev['puntaje']}")
        except (matcher.MatchError, CVNotFound) as e:
            _log_tarea(tid, f"No se pudo evaluar «{job['title']}»: {e}")
            if isinstance(e, CVNotFound) or "credenciales" in str(e) or "límite" in str(e):
                break  # no tiene caso seguir con las demás
    return ok


def _buscar(tid: str, req: BusquedaIn):
    nuevas_ids, total = [], 0
    for fuente in req.fuentes:
        fn = AUTOMATICAS.get(fuente)
        if not fn:
            _log_tarea(tid, f"{fuente}: no se puede leer automáticamente; importa sus vacantes a mano.")
            continue
        _log_tarea(tid, f"{fuente}: buscando «{req.palabras}»...")
        try:
            jobs = fn(req.palabras, req.ubicacion, pages=req.paginas)
        except SiteBlocked as e:
            _log_tarea(tid, f"{fuente}: el sitio bloqueó la búsqueda ({e}).")
            continue
        except Exception as e:
            log.exception("Fallo en %s", fuente)
            _log_tarea(tid, f"{fuente}: error inesperado: {e}")
            continue
        for job in jobs:
            total += 1
            if db.upsert_job(job):
                nuevas_ids.append(job["id"])
        _log_tarea(tid, f"{fuente}: {len(jobs)} vacantes encontradas.")
    _log_tarea(tid, f"{len(nuevas_ids)} vacantes nuevas de {total}.")
    evaluadas = 0
    if req.evaluar and nuevas_ids:
        _log_tarea(tid, "Comparando las vacantes nuevas con tu CV...")
        evaluadas = _evaluar_ids(tid, nuevas_ids)
    _fin_tarea(tid, {"encontradas": total, "nuevas": len(nuevas_ids), "evaluadas": evaluadas})


def _lote(tid: str, limite: int):
    # Con Python es gratis e instantáneo: se evalúan todas las pendientes.
    ids = [j["id"] for j in db.pending_evaluation(100000 if matcher.motor() == "python" else limite)]
    _log_tarea(tid, f"{len(ids)} vacantes por evaluar.")
    _fin_tarea(tid, {"evaluadas": _evaluar_ids(tid, ids)})


def _envolver(fn, tid, *args):
    try:
        fn(tid, *args)
    except Exception as e:
        log.exception("Tarea %s falló", tid)
        _log_tarea(tid, f"Error: {e}")
        _fin_tarea(tid, {}, estado="error")


# ---------- Rutas ----------

def _cv_info(preview: int = 400) -> dict:
    p = cv.active_path()
    base = {"archivo": p.name, "ruta": str(p), "subido": cv.is_uploaded(), "tipo": p.suffix.lower().lstrip(".")}
    try:
        texto = cv.cv_text()
        return {**base, "ok": True, "caracteres": len(texto), "texto": texto[:preview] if preview else texto}
    except CVNotFound as e:
        return {**base, "ok": False, "error": str(e)}


@app.get("/api/info")
def info():
    return {"cv": _cv_info(), "modelo": MODEL, "motor": matcher.motor(), "fuentes_auto": list(AUTOMATICAS),
            "estados": db.ESTADOS, **db.stats()}


@app.get("/api/cv")
def cv_detalle():
    return _cv_info(preview=0)


@app.post("/api/cv")
async def cv_subir(archivo: UploadFile = File(...)):
    try:
        cv.save_upload(archivo.filename or "", await archivo.read())
    except CVInvalido as e:
        raise HTTPException(400, str(e))
    return _cv_info(preview=0)


@app.delete("/api/cv")
def cv_quitar():
    cv.remove_upload()
    return _cv_info(preview=0)


@app.get("/api/cv/archivo")
def cv_archivo():
    p = cv.active_path()
    if not p.exists():
        raise HTTPException(404, "No hay CV")
    media = {".pdf": "application/pdf"}.get(p.suffix.lower(), "text/plain; charset=utf-8")
    return FileResponse(p, media_type=media, content_disposition_type="inline")


@app.get("/api/dashboard")
def ver_dashboard(fuente: str | None = None):
    return dashboard.construir(fuente)


@app.post("/api/buscar")
def buscar(req: BusquedaIn):
    tid = _nueva_tarea("busqueda")
    _pool.submit(_envolver, _buscar, tid, req)
    return {"tarea": tid}


@app.post("/api/evaluar-pendientes")
def evaluar_pendientes(req: LoteIn):
    tid = _nueva_tarea("evaluacion")
    _pool.submit(_envolver, _lote, tid, req.limite)
    return {"tarea": tid}


@app.get("/api/tareas/{tid}")
def tarea(tid: str):
    with _lock:
        t = _tareas.get(tid)
        if not t:
            raise HTTPException(404, "Tarea no encontrada")
        return {**t, "mensajes": list(t["mensajes"])}


@app.get("/api/vacantes")
def vacantes(fuente: str | None = None, estado: str | None = None,
             min_puntaje: int | None = None, q: str | None = None):
    return db.list_jobs(fuente, estado, min_puntaje, q)


@app.get("/api/vacantes/{job_id}")
def vacante(job_id: str):
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(404, "Vacante no encontrada")
    return job


@app.post("/api/vacantes/manual")
def importar(req: ManualIn):
    job = build_job(req.url, req.texto, req.titulo, req.empresa, req.ubicacion)
    db.upsert_job(job)
    if req.evaluar:
        try:
            db.save_evaluation(job["id"], matcher.evaluar(db.get_job(job["id"])))
        except (matcher.MatchError, CVNotFound) as e:
            return {"vacante": db.get_job(job["id"]), "aviso": str(e)}
    return {"vacante": db.get_job(job["id"])}


@app.post("/api/vacantes/navegador")
def importar_navegador(req: NavegadorIn):
    nuevas, actualizadas = [], 0
    for v in req.vacantes:
        job = build_job(v.url, v.texto or v.titulo or "", v.titulo, v.empresa, v.ubicacion)
        job.update(salary=v.sueldo, posted=v.publicada, keyword="navegador")
        previa = db.get_job(job["id"])
        # La tarjeta del listado trae menos texto que la página de la vacante:
        # no se sustituye una descripción más completa por una más corta.
        if previa:
            if len(previa.get("description") or "") > len(job["description"] or ""):
                job["description"] = None
            for k in ("company", "location", "salary", "posted"):
                job[k] = job.get(k) or previa.get(k)
        if db.upsert_job(job):
            nuevas.append(job["id"])
        else:
            actualizadas += 1
    tid = None
    if req.evaluar and nuevas:
        tid = _nueva_tarea("evaluacion")
        _pool.submit(_envolver, _evaluar_nuevas, tid, nuevas)
    return {"recibidas": len(req.vacantes), "nuevas": len(nuevas), "actualizadas": actualizadas, "tarea": tid}


def _evaluar_nuevas(tid: str, ids: list[str]):
    _log_tarea(tid, f"Comparando {len(ids)} vacantes nuevas con tu CV...")
    _fin_tarea(tid, {"evaluadas": _evaluar_ids(tid, ids)})


@app.post("/api/vacantes/{job_id}/evaluar")
def evaluar(job_id: str):
    job = vacante(job_id)
    try:
        db.save_evaluation(job_id, matcher.evaluar(job))
    except (matcher.MatchError, CVNotFound) as e:
        raise HTTPException(502, str(e))
    return db.get_job(job_id)


@app.post("/api/vacantes/{job_id}/carta")
def generar_carta(job_id: str):
    job = vacante(job_id)
    try:
        db.save_cover_letter(job_id, matcher.carta(job))
    except (matcher.MatchError, CVNotFound) as e:
        raise HTTPException(502, str(e))
    return db.get_job(job_id)


@app.patch("/api/vacantes/{job_id}")
def cambiar_estado(job_id: str, req: EstadoIn):
    vacante(job_id)
    try:
        db.set_status(job_id, req.estado)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return db.get_job(job_id)


# ---------- Frontend React compilado (npm run build) ----------

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def spa(ruta: str):
        if ruta.startswith("api/"):
            raise HTTPException(404, "Ruta no encontrada")
        archivo = (FRONTEND_DIST / ruta).resolve()
        if ruta and archivo.is_file() and FRONTEND_DIST.resolve() in archivo.parents:
            return FileResponse(archivo)
        return FileResponse(FRONTEND_DIST / "index.html")
