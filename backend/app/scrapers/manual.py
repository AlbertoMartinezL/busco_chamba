"""Vacantes importadas a mano (OCC, Indeed u otro sitio que bloquee la lectura automática).
Pegas el enlace y el texto del anuncio; no se hace ninguna petición al sitio."""
import hashlib
from urllib.parse import urlparse

from .base import clean

SITIOS = {
    "occ.com.mx": "occ",
    "indeed.com": "indeed",
    "linkedin.com": "linkedin",
    "computrabajo.com": "computrabajo",
}


def detect_source(url: str) -> str:
    host = urlparse(url).netloc.lower()
    for domain, name in SITIOS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return "otro"


def build_job(url: str, text: str, title: str | None = None,
              company: str | None = None, location: str | None = None) -> dict:
    text = clean(text) or ""
    if not title:
        title = next((ln.strip() for ln in text.splitlines() if ln.strip()), "Vacante sin título")[:150]
    source = detect_source(url)
    digest = hashlib.sha1(url.strip().encode()).hexdigest()[:16]
    return {
        "id": f"{source}:{digest}",
        "source": source,
        "title": title,
        "company": company,
        "location": location,
        "url": url.strip(),
        "apply_url": url.strip(),
        "description": text,
        "keyword": "importada",
    }
