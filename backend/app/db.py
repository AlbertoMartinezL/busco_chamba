"""Almacenamiento de vacantes en SQLite."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import DB_PATH

ESTADOS = ("nueva", "me_interesa", "postulado", "descartada")

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id            TEXT PRIMARY KEY,          -- fuente:id_externo
    source        TEXT NOT NULL,
    title         TEXT NOT NULL,
    company       TEXT,
    location      TEXT,
    posted        TEXT,
    salary        TEXT,
    url           TEXT NOT NULL,
    apply_url     TEXT,
    description   TEXT,
    keyword       TEXT,
    fetched_at    TEXT NOT NULL,
    score         INTEGER,
    evaluation    TEXT,                      -- JSON con la evaluación de Claude
    cover_letter  TEXT,
    status        TEXT NOT NULL DEFAULT 'nueva',
    applied_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score);
"""


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init():
    with connect() as c:
        c.executescript(SCHEMA)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def upsert_job(job: dict) -> bool:
    """Inserta una vacante. Si ya existía, solo actualiza datos del anuncio
    (no toca evaluación ni estado). Devuelve True si era nueva."""
    with connect() as c:
        exists = c.execute("SELECT 1 FROM jobs WHERE id = ?", (job["id"],)).fetchone()
        if exists:
            c.execute(
                """UPDATE jobs SET title=?, company=?, location=?, posted=?, salary=?, url=?,
                   apply_url=?, description=COALESCE(?, description) WHERE id=?""",
                (job["title"], job.get("company"), job.get("location"), job.get("posted"),
                 job.get("salary"), job["url"], job.get("apply_url"), job.get("description"), job["id"]),
            )
            return False
        c.execute(
            """INSERT INTO jobs (id, source, title, company, location, posted, salary, url,
               apply_url, description, keyword, fetched_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (job["id"], job["source"], job["title"], job.get("company"), job.get("location"),
             job.get("posted"), job.get("salary"), job["url"], job.get("apply_url"),
             job.get("description"), job.get("keyword"), now()),
        )
        return True


def _row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["evaluation"] = json.loads(d["evaluation"]) if d["evaluation"] else None
    return d


def get_job(job_id: str) -> dict | None:
    with connect() as c:
        r = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _row(r) if r else None


def list_jobs(source: str | None = None, status: str | None = None,
              min_score: int | None = None, q: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM jobs WHERE 1=1", []
    if source:
        sql += " AND source = ?"; args.append(source)
    if status:
        sql += " AND status = ?"; args.append(status)
    if min_score is not None:
        sql += " AND score >= ?"; args.append(min_score)
    if q:
        sql += " AND (title LIKE ? OR company LIKE ? OR description LIKE ?)"
        args += [f"%{q}%"] * 3
    sql += " ORDER BY score IS NULL, score DESC, fetched_at DESC"
    with connect() as c:
        return [_row(r) for r in c.execute(sql, args).fetchall()]


def pending_evaluation(limit: int) -> list[dict]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM jobs WHERE score IS NULL AND status != 'descartada' "
            "ORDER BY fetched_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row(r) for r in rows]


def save_evaluation(job_id: str, evaluation: dict):
    with connect() as c:
        c.execute("UPDATE jobs SET score=?, evaluation=? WHERE id=?",
                  (evaluation["puntaje"], json.dumps(evaluation, ensure_ascii=False), job_id))


def save_cover_letter(job_id: str, letter: str):
    with connect() as c:
        c.execute("UPDATE jobs SET cover_letter=? WHERE id=?", (letter, job_id))


def set_status(job_id: str, status: str):
    if status not in ESTADOS:
        raise ValueError(f"Estado inválido: {status}")
    with connect() as c:
        c.execute("UPDATE jobs SET status=?, applied_at=? WHERE id=?",
                  (status, now() if status == "postulado" else None, job_id))


def stats() -> dict:
    with connect() as c:
        rows = c.execute("SELECT status, COUNT(*) n FROM jobs GROUP BY status").fetchall()
        evaluated = c.execute("SELECT COUNT(*) FROM jobs WHERE score IS NOT NULL").fetchone()[0]
        total = c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    return {"total": total, "evaluadas": evaluated, "por_estado": {r["status"]: r["n"] for r in rows}}
