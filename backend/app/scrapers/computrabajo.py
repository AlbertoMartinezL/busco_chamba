"""Computrabajo México (mx.computrabajo.com): páginas públicas de búsqueda."""
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import PoliteClient, clean, log, slugify

BASE = "https://mx.computrabajo.com"


def _search_url(keyword: str, location: str | None, page: int) -> str:
    path = f"/trabajo-de-{slugify(keyword)}"
    if location:
        path += f"-en-{slugify(location)}"
    return f"{BASE}{path}" + (f"?p={page}" if page > 1 else "")


def _parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    jobs = []
    for art in soup.select("article.box_offer"):
        link = art.select_one("h2 a.js-o-link")
        if not link:
            continue
        ext_id = art.get("data-id") or art.get("id")
        company = art.select_one("[offer-grid-article-company-url]")
        paragraphs = art.select("p.fs16")
        location = paragraphs[1].get_text(" ", strip=True) if len(paragraphs) > 1 else None
        posted = art.select_one("p.fs13")
        url = urljoin(BASE, link["href"].split("#")[0])
        jobs.append({
            "id": f"computrabajo:{ext_id}",
            "source": "computrabajo",
            "title": clean(link.get_text(" ", strip=True)),
            "company": clean(company.get_text(" ", strip=True)) if company else None,
            "location": clean(location),
            "posted": clean(posted.get_text(" ", strip=True)) if posted else None,
            "url": url,
            # El enlace «Postular» de la lista (candidato.mx.computrabajo.com/candidate/apply)
            # da 404 si se abre directo; la página de la oferta tiene el botón «Postularme».
            "apply_url": url,
        })
    return jobs


def _parse_detail(html: str) -> tuple[str | None, str | None]:
    soup = BeautifulSoup(html, "lxml")
    box = soup.select_one("div[div-link='oferta']")
    if not box:
        return None, None
    salary = None
    tags = box.select("span.tag")
    if tags:
        salary = clean(tags[0].get_text(" ", strip=True))
    return clean(box.get_text("\n", strip=True)), salary


def search(keyword: str, location: str | None = None, pages: int = 1,
           client: PoliteClient | None = None, with_details: bool = True) -> list[dict]:
    own = client is None
    client = client or PoliteClient()
    try:
        found: dict[str, dict] = {}
        for page in range(1, pages + 1):
            items = _parse_list(client.get(_search_url(keyword, location, page)).text)
            if not items:
                break
            for it in items:
                found.setdefault(it["id"], it)
        if with_details:
            for job in found.values():
                try:
                    job["description"], job["salary"] = _parse_detail(client.get(job["url"]).text)
                except Exception as e:  # una vacante fallida no detiene la búsqueda
                    log.warning("Computrabajo: sin detalle para %s (%s)", job["url"], e)
        for job in found.values():
            job["keyword"] = keyword
        return list(found.values())
    finally:
        if own:
            client.close()
