"""Configuración de busco_chamba, leída de variables de entorno o del archivo .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _path(var: str, default: Path) -> Path:
    value = os.getenv(var)
    if not value:
        return default
    p = Path(value)
    return p if p.is_absolute() else (BASE_DIR / p).resolve()


CV_PATH = _path("CV_PATH", BASE_DIR / "data" / "cv.pdf")
DB_PATH = _path("DB_PATH", BASE_DIR / "data" / "busco_chamba.db")

# Quién analiza las vacantes y escribe las cartas:
#   auto    → Claude si hay clave de API o `ant auth login`; si no, Python (gratis)
#   python  → siempre Python, sin IA ni costo
#   claude  → siempre Claude
ANALISIS = os.getenv("ANALISIS", "auto").strip().lower()

MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
EVAL_EFFORT = os.getenv("EVAL_EFFORT", "low")
LETTER_EFFORT = os.getenv("LETTER_EFFORT", "medium")

# Preferencias que se le pasan a Claude junto con el CV (ciudad, sueldo, modalidad...).
PREFERENCIAS = os.getenv("PREFERENCIAS", "")

# Segundos entre peticiones a cada sitio, para no saturarlos.
DELAY_SECONDS = float(os.getenv("DELAY_SECONDS", "2"))

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
