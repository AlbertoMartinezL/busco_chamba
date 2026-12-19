"""Compara vacantes contra el CV y redacta cartas de presentación con Claude."""
import json
import os
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from . import analisis_local
from .config import ANALISIS, EVAL_EFFORT, LETTER_EFFORT, MODEL, PREFERENCIAS
from .cv import cv_text

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class MatchError(Exception):
    """Error presentable al usuario (credenciales, límite de uso, rechazo...)."""


class Evaluacion(BaseModel):
    puntaje: int = Field(ge=0, le=100)
    recomendacion: Literal["postular", "postular_con_ajustes", "no_postular"]
    resumen: str
    coincidencias: list[str]
    brechas: list[str]
    palabras_clave_faltantes: list[str]
    consejos_cv: list[str]


EVAL_SCHEMA = {
    "type": "object",
    "properties": {
        "puntaje": {"type": "integer", "description": "0-100: qué tan bien encaja el candidato con la vacante"},
        "recomendacion": {"type": "string", "enum": ["postular", "postular_con_ajustes", "no_postular"]},
        "resumen": {"type": "string", "description": "2-3 frases explicando el puntaje"},
        "coincidencias": {"type": "array", "items": {"type": "string"},
                          "description": "Requisitos de la vacante que el CV sí cubre, con evidencia concreta"},
        "brechas": {"type": "array", "items": {"type": "string"},
                    "description": "Requisitos que el CV no demuestra"},
        "palabras_clave_faltantes": {"type": "array", "items": {"type": "string"},
                                     "description": "Términos de la vacante que conviene reflejar en el CV si son ciertos"},
        "consejos_cv": {"type": "array", "items": {"type": "string"},
                        "description": "Ajustes concretos al CV para esta vacante, sin inventar experiencia"},
    },
    "required": ["puntaje", "recomendacion", "resumen", "coincidencias", "brechas",
                 "palabras_clave_faltantes", "consejos_cv"],
    "additionalProperties": False,
}

SYSTEM_EVAL = """Eres un reclutador técnico con experiencia en México y Latinoamérica. Evalúas qué tan bien encaja un candidato con una vacante, con honestidad: ni inflas el puntaje ni lo castigas por requisitos marcados como deseables.

Escala del puntaje:
- 85-100: cumple casi todos los requisitos obligatorios y varios deseables.
- 70-84: cumple los obligatorios principales; le faltan detalles que puede cubrir.
- 50-69: cumple una parte; postular es una apuesta razonable si la vacante interesa.
- 0-49: le faltan requisitos centrales (años de experiencia, tecnología principal, idioma, ubicación).

Toma en cuenta la seniority, la ubicación y la modalidad si el candidato dio preferencias. Si la descripción de la vacante está incompleta, evalúa con lo que hay y dilo en el resumen. Escribe todo en español."""

SYSTEM_CARTA = """Redactas cartas de presentación breves para postulaciones de trabajo, en nombre del candidato y en primera persona.

La carta:
- Mide entre 150 y 230 palabras, en 3 o 4 párrafos, sin encabezados ni datos de contacto.
- Está en el idioma en que está escrita la vacante.
- Conecta 2 o 3 logros o habilidades reales del CV con lo que pide la vacante, con detalles concretos (tecnologías, proyectos, resultados).
- Solo usa hechos que estén en el CV. Si falta un requisito, no lo inventes ni lo menciones como si se tuviera; si aplica, muestra disposición a aprenderlo.
- Suena natural y directa, sin frases de relleno como "me dirijo a ustedes" o "soy una persona proactiva".
- Termina con una frase de cierre y el nombre del candidato tal como aparece en el CV.

Responde solo con el texto de la carta."""

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    # Toma las credenciales de ANTHROPIC_API_KEY o de `ant auth login`.
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def _cv_block() -> list[dict]:
    text = f"<cv>\n{cv_text()}\n</cv>"
    if PREFERENCIAS:
        text += f"\n\n<preferencias_del_candidato>\n{PREFERENCIAS}\n</preferencias_del_candidato>"
    # El CV es igual en todas las peticiones: se marca para la caché de prompts.
    return [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]


def _job_text(job: dict) -> str:
    lines = [f"Puesto: {job['title']}"]
    for key, label in (("company", "Empresa"), ("location", "Ubicación"),
                       ("salary", "Sueldo"), ("posted", "Publicada"), ("source", "Plataforma")):
        if job.get(key):
            lines.append(f"{label}: {job[key]}")
    lines.append("")
    lines.append(job.get("description") or "(La plataforma no dio la descripción completa; solo se conoce el título.)")
    return "<vacante>\n" + "\n".join(lines) + "\n</vacante>"


def _call(system: str, user_text: str, effort: str, max_tokens: int, schema: dict | None = None):
    output_config: dict = {"effort": effort}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    try:
        response = client().beta.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            output_config=output_config,
            messages=[{"role": "user", "content": _cv_block() + [{"type": "text", "text": user_text}]}],
        )
    except anthropic.AuthenticationError as e:
        raise MatchError("Claude rechazó las credenciales. Ejecuta `ant auth login` o define "
                         "ANTHROPIC_API_KEY en el archivo .env.") from e
    except anthropic.PermissionDeniedError as e:
        raise MatchError(f"Tu cuenta no tiene permiso para usar {MODEL}: {e.message}") from e
    except anthropic.RateLimitError as e:
        raise MatchError("Se alcanzó el límite de uso de la API de Claude. Espera un momento e intenta de nuevo.") from e
    except anthropic.BadRequestError as e:
        raise MatchError(f"Petición inválida a Claude: {e.message}") from e
    except anthropic.APIStatusError as e:
        raise MatchError(f"Error de la API de Claude ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise MatchError("No se pudo conectar con la API de Claude. Revisa tu conexión a internet.") from e
    except TypeError as e:
        # Sin credenciales configuradas el SDK lanza TypeError al armar la petición.
        if "authentication" not in str(e):
            raise
        raise MatchError("No hay credenciales de Claude. Ejecuta `ant auth login` o define "
                         "ANTHROPIC_API_KEY en el archivo .env.") from e

    if response.stop_reason == "refusal":
        raise MatchError("Claude declinó procesar esta vacante.")
    if response.stop_reason == "max_tokens":
        raise MatchError("La respuesta de Claude se cortó por longitud. Intenta de nuevo.")
    return "".join(b.text for b in response.content if b.type == "text")


def _hay_credenciales() -> bool:
    """Si hay una clave de API o un inicio de sesión de `ant auth login` en esta computadora."""
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN") or os.getenv("ANTHROPIC_PROFILE"):
        return True
    dirs = [Path(os.getenv("ANTHROPIC_CONFIG_DIR", "")), Path(os.getenv("APPDATA", "")) / "Anthropic",
            Path.home() / ".config" / "anthropic"]
    return any(str(d) not in ("", ".") and (d / "credentials").is_dir() and any((d / "credentials").iterdir())
               for d in dirs)


def motor() -> str:
    """'claude' o 'python', según ANALISIS (auto, claude o python) y las credenciales."""
    if ANALISIS in ("python", "claude"):
        return ANALISIS
    return "claude" if _hay_credenciales() else "python"


def evaluar(job: dict) -> dict:
    if motor() == "python":
        return analisis_local.evaluar(job)
    return {**_evaluar_claude(job), "motor": "claude"}


def carta(job: dict) -> str:
    if motor() == "python":
        return analisis_local.carta(job)
    return _carta_claude(job)


def _evaluar_claude(job: dict) -> dict:
    raw = _call(SYSTEM_EVAL, _job_text(job) + "\n\nEvalúa qué tan bien encaja el candidato con esta vacante.",
                effort=EVAL_EFFORT, max_tokens=8000, schema=EVAL_SCHEMA)
    try:
        return Evaluacion.model_validate(json.loads(raw)).model_dump()
    except ValueError as e:
        raise MatchError("Claude devolvió una evaluación con formato inesperado.") from e


def _carta_claude(job: dict) -> str:
    extra = ""
    ev = job.get("evaluation")
    if ev:
        extra = ("\n\nEvaluación previa (úsala para elegir qué destacar):\n"
                 f"Coincidencias: {'; '.join(ev.get('coincidencias', []))}\n"
                 f"Brechas: {'; '.join(ev.get('brechas', []))}")
    return _call(SYSTEM_CARTA, _job_text(job) + extra + "\n\nEscribe la carta de presentación para esta vacante.",
                 effort=LETTER_EFFORT, max_tokens=8000).strip()
