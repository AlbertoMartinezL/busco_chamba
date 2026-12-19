"""LinkedIn: solo vacantes públicas (las que se ven sin iniciar sesión).
Nunca usa tu cuenta. LinkedIn limita mucho la frecuencia, por eso va despacio."""
import re
import unicodedata
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from .base import PoliteClient, clean, log

LIST_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETAIL_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"
PAGE_SIZE = 10

# Filtro de antigüedad de LinkedIn (f_TPR): segundos desde la publicación.
ANTIGUEDAD = {"dia": "r86400", "semana": "r604800", "mes": "r2592000"}


def _sin_acentos(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def _parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    jobs = []
    for card in soup.select("div.base-card"):
        urn = card.get("data-entity-urn", "")
        m = re.search(r"(\d+)$", urn)
        link = card.select_one("a.base-card__full-link")
        title = card.select_one(".base-search-card__title")
        if not (m and link and title):
            continue
        company = card.select_one(".base-search-card__subtitle")
        location = card.select_one(".job-search-card__location")
        posted = card.select_one("time")
        salary = card.select_one(".job-search-card__salary-info")
        url = link["href"].split("?")[0]
        jobs.append({
            "id": f"linkedin:{m.group(1)}",
            "ext_id": m.group(1),
            "source": "linkedin",
            "title": clean(title.get_text(" ", strip=True)),
            "company": clean(company.get_text(" ", strip=True)) if company else None,
            "location": clean(location.get_text(" ", strip=True)) if location else None,
            "posted": (posted.get("datetime") or clean(posted.get_text())) if posted else None,
            "salary": clean(salary.get_text(" ", strip=True)) if salary else None,
            "url": url,
            "apply_url": url,
        })
    return jobs


def _parse_detail(html: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    body = soup.select_one("div.show-more-less-html__markup")
    if not body:
        return None
    parts = [body.get_text("\n", strip=True)]
    criteria = [c.get_text(": ", strip=True) for c in soup.select("li.description__job-criteria-item")]
    if criteria:
        parts.append("\n".join(criteria))
    return clean("\n\n".join(parts))


def search(keyword: str, location: str | None = "México", pages: int = 1,
           antiguedad: str = "semana", client: PoliteClient | None = None,
           with_details: bool = True) -> list[dict]:
    own = client is None
    client = client or PoliteClient(delay=4)
    try:
        found: dict[str, dict] = {}
        for page in range(pages):
            # LinkedIn ignora la ubicación si lleva acentos ("México" no filtra, "Mexico" sí).
            params = {"keywords": keyword, "location": _sin_acentos(location or "Mexico"),
                      "start": page * PAGE_SIZE, "sortBy": "DD"}
            if antiguedad in ANTIGUEDAD:
                params["f_TPR"] = ANTIGUEDAD[antiguedad]
            items = _parse_list(client.get(f"{LIST_URL}?{urlencode(params)}").text)
            if not items:
                break
            for it in items:
                found.setdefault(it["id"], it)
        if with_details:
            for job in found.values():
                try:
                    job["description"] = _parse_detail(client.get(DETAIL_URL.format(id=job["ext_id"])).text)
                except Exception as e:
                    log.warning("LinkedIn: sin detalle para %s (%s)", job["url"], e)
        for job in found.values():
            job.pop("ext_id", None)
            job["keyword"] = keyword
        return list(found.values())
    finally:
        if own:
            client.close()
