"""CV del candidato: lectura a texto plano (PDF, TXT o Markdown) y subida desde el panel.

El CV subido desde el panel (data/cv_subido.*) tiene prioridad sobre CV_PATH del .env."""
import io
import logging
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader

from .config import BASE_DIR, CV_PATH

# pypdf avisa de tablas de fuentes mal formadas que no afectan el texto extraído.
logging.getLogger("pypdf").setLevel(logging.ERROR)

UPLOAD_DIR = BASE_DIR / "data"
UPLOAD_STEM = "cv_subido"
EXTENSIONES = {".pdf", ".txt", ".md"}
MAX_BYTES = 5 * 1024 * 1024


class CVNotFound(Exception):
    pass


class CVInvalido(Exception):
    pass


def _uploaded() -> Path | None:
    for ext in EXTENSIONES:
        p = UPLOAD_DIR / f"{UPLOAD_STEM}{ext}"
        if p.exists():
            return p
    return None


def active_path() -> Path:
    return _uploaded() or CV_PATH


def is_uploaded() -> bool:
    return _uploaded() is not None


def _extract(data: bytes, suffix: str) -> str:
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    else:
        text = data.decode("utf-8", errors="replace")
    return "\n".join(line.rstrip() for line in text.splitlines()).strip()


@lru_cache(maxsize=4)
def _read(path: str, mtime: float) -> str:
    p = Path(path)
    text = _extract(p.read_bytes(), p.suffix.lower())
    if not text:
        raise CVNotFound(f"No se pudo extraer texto del CV en {p}. Si es un PDF escaneado, usa un .txt o .md.")
    return text


def cv_text() -> str:
    p = active_path()
    if not p.exists():
        raise CVNotFound(f"No encontré tu CV. Súbelo desde el panel o configura CV_PATH en el archivo .env ({p}).")
    return _read(str(p), p.stat().st_mtime)


def save_upload(filename: str, data: bytes) -> Path:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in EXTENSIONES:
        raise CVInvalido("Formato no soportado. Sube tu CV en PDF, TXT o MD.")
    if len(data) > MAX_BYTES:
        raise CVInvalido("El archivo pesa más de 5 MB.")
    try:
        text = _extract(data, suffix)
    except Exception as e:
        raise CVInvalido(f"No se pudo leer el archivo: {e}") from e
    if len(text) < 100:
        raise CVInvalido("No se pudo extraer texto del CV. Si es un PDF escaneado (imagen), "
                         "expórtalo como PDF con texto o súbelo como .txt.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    remove_upload()
    dest = UPLOAD_DIR / f"{UPLOAD_STEM}{suffix}"
    dest.write_bytes(data)
    return dest


def remove_upload() -> bool:
    removed = False
    for ext in EXTENSIONES:
        p = UPLOAD_DIR / f"{UPLOAD_STEM}{ext}"
        if p.exists():
            p.unlink()
            removed = True
    return removed
