"""Utilidades comunes: cliente HTTP con pausas entre peticiones y reintentos ante 429."""
import logging
import re
import time
import unicodedata

import httpx

from ..config import DELAY_SECONDS, USER_AGENT

log = logging.getLogger("busco_chamba.scrapers")


class SiteBlocked(Exception):
    """El sitio rechazó la petición (Cloudflare, captcha, etc.)."""


class PoliteClient:
    """Cliente que espera entre peticiones y reintenta con espera creciente cuando
    el sitio responde 429 (demasiadas peticiones)."""

    def __init__(self, delay: float = DELAY_SECONDS, retries: int = 4):
        self.delay = delay
        self.retries = retries
        self._last = 0.0
        self.http = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "es-MX,es;q=0.9"},
            follow_redirects=True,
            timeout=30,
        )

    def get(self, url: str, **kw) -> httpx.Response:
        for attempt in range(self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            r = self.http.get(url, **kw)
            if r.status_code == 429 and attempt < self.retries:
                backoff = self.delay * 4 * (attempt + 1)
                log.info("429 en %s, reintento en %.0fs", url, backoff)
                time.sleep(backoff)
                continue
            if r.status_code == 403 or "Just a moment..." in r.text[:2000]:
                raise SiteBlocked(f"{url} bloqueó la petición ({r.status_code})")
            r.raise_for_status()
            return r
        r.raise_for_status()
        return r

    def close(self):
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def clean(text: str | None) -> str | None:
    if text is None:
        return None
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip() or None
