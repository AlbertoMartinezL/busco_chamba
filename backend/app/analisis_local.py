"""Análisis de vacantes solo con Python, sin IA ni costo.

Funciona con el CV de cualquier persona y vacantes de cualquier área:
- De cada vacante saca sus palabras importantes con TF-IDF: las que la vacante
  repite y las demás vacantes guardadas no (así "agrónomo" pesa y "empresa" no).
- Busca esas palabras en el CV (también en plural o con otra terminación).
- Reconoce además herramientas con varios nombres gracias al catálogo HABILIDADES
  ("Power BI" = "PowerBI", "GCP" = "Google Cloud", "SAP", "Excel", "CONTPAQi"...).
- Mide qué tanto se parece el nombre del puesto a lo que dice el CV.

Devuelve la misma evaluación que Claude (puntaje, recomendación, coincidencias,
brechas, consejos) y redacta la carta con una plantilla que solo usa datos del CV.
No entiende contexto como un modelo: si un sinónimo no está ni en el CV ni en
el catálogo, no lo relaciona.
"""
import math
import re
import unicodedata
from collections import Counter

from .cv import cv_text

# Nombre que se muestra → sinónimos (ya en minúsculas y sin acentos).
HABILIDADES: dict[str, list[str]] = {
    "Python": ["python"],
    "SQL": ["sql", "t-sql", "pl/sql", "plsql", "consultas sql"],
    "PySpark": ["pyspark"],
    "Spark": ["spark", "apache spark", "pyspark"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Matplotlib": ["matplotlib", "seaborn"],
    "Web scraping": ["web scraping", "scraping", "scrapy", "beautifulsoup"],
    "Bash": ["bash", "shell scripting", "shell script"],
    "Vertica": ["vertica"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "SQL Server": ["sql server", "mssql"],
    "Oracle": ["oracle"],
    "MongoDB": ["mongodb", "mongo"],
    "BigQuery": ["bigquery", "big query"],
    "Snowflake": ["snowflake"],
    "Databricks": ["databricks"],
    "Redshift": ["redshift"],
    "AWS": ["aws", "amazon web services", "aws rds", "s3", "glue", "lambda"],
    "GCP": ["gcp", "google cloud", "cloud storage", "dataflow"],
    "Azure": ["azure", "data factory", "synapse"],
    "Control-M": ["control-m", "control m", "controlm"],
    "Airflow": ["airflow"],
    "dbt": ["dbt"],
    "Kafka": ["kafka"],
    "Hadoop": ["hadoop", "hive", "hdfs"],
    "ETL / ELT": ["etl", "elt", "etls", "pipelines de datos", "pipeline de datos", "data pipelines", "pipelines"],
    "Big Data": ["big data"],
    "Data Warehouse": ["data warehouse", "datawarehouse", "almacen de datos", "data lake", "datalake", "lakehouse"],
    "Modelado de datos": ["modelado de datos", "data modeling", "modelo dimensional", "esquema estrella"],
    "Procedimientos almacenados": ["procedimientos almacenados", "stored procedures", "store procedures"],
    "Calidad de datos": ["calidad de datos", "data quality", "gobierno de datos", "data governance"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Looker": ["looker", "data studio"],
    "Excel": ["excel"],
    "SAS": ["sas", "sas enterprise"],
    "Git": ["git", "github", "gitlab", "bitbucket"],
    "Linux": ["linux", "unix", "gnu/linux"],
    "Docker": ["docker", "contenedores"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "CI/CD": ["ci/cd", "integracion continua", "jenkins", "github actions"],
    "Machine Learning": ["machine learning", "aprendizaje automatico", "scikit-learn", "sklearn"],
    "Deep Learning": ["deep learning", "tensorflow", "pytorch", "redes neuronales"],
    "Estadística": ["estadistica", "statistics"],
    "Inteligencia artificial": ["inteligencia artificial", "genai", "ia generativa", "llm", "llms", "claude", "chatgpt", "openai"],
    "APIs": ["api rest", "apis", "rest api", "fastapi", "flask"],
    "Java": ["java"],
    "Scala": ["scala"],
    "JavaScript": ["javascript", "typescript", "node.js", "nodejs"],
    "Jupyter": ["jupyter", "notebooks"],
    "Scrum / Ágil": ["scrum", "agile", "metodologias agiles", "kanban"],
    "Jira": ["jira"],
    "Inglés": ["ingles", "english", "bilingue"],
    "SAP": ["sap"],
    # Otras áreas: herramientas con varios nombres.
    "Office": ["office", "paqueteria office", "microsoft office", "word", "powerpoint", "outlook"],
    "CONTPAQi": ["contpaq", "contpaqi", "aspel", "coi", "noi"],
    "Contabilidad": ["contabilidad", "contable", "contador", "conciliaciones", "conciliacion bancaria"],
    "Facturación / CFDI": ["facturacion", "cfdi", "timbrado"],
    "Nómina": ["nomina", "nominas", "imss", "infonavit"],
    "Impuestos": ["impuestos", "fiscal", "declaraciones", "sat"],
    "Ventas": ["ventas", "venta consultiva", "prospeccion", "cierre de ventas", "comercial"],
    "CRM": ["crm", "salesforce", "hubspot", "zoho"],
    "Atención a clientes": ["atencion a clientes", "atencion al cliente", "servicio al cliente", "call center", "contact center"],
    "Recursos humanos": ["recursos humanos", "reclutamiento", "seleccion de personal", "rrhh"],
    "Logística": ["logistica", "almacen", "inventarios", "cadena de suministro", "supply chain"],
    "AutoCAD": ["autocad", "solidworks", "revit"],
    "Marketing digital": ["marketing digital", "redes sociales", "seo", "google ads", "meta ads", "community manager"],
    "Diseño": ["photoshop", "illustrator", "figma", "adobe"],
    "Licencia de manejo": ["licencia de manejo", "licencia de conducir", "licencia vigente"],
}

STOP = set("""de la que el en y a los del se las por un para con no una su al lo como mas pero sus le ya o este si
porque esta entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos uno les ni
contra otros ese eso ante ellos e esto mi antes algunos que unos yo otro otras otra tanto esa estos mucho quienes
nada muchos cual poco ella estar estas algunas algo nosotros tu te ti tus ellas nosotras vosotros usted ustedes
experiencia empresa vacante puesto trabajo empleo buscamos requisitos ofrecemos conocimientos conocimiento manejo
mensual sueldo prestaciones ley hoy hace dias dia ciudad mexico años anos nivel area zona horario lunes viernes
the and for with you our are will your from this that have has ser sera seras contar indispensable deseable
importante mejor equipo grupo jr sr junior senior trainee lider jefe gerente coordinador encargado auxiliar
asistente ejecutivo especialista responsable practicante becario tiempo completo medio hibrido remoto presencial
oficina desarrollo crecimiento capacitacion pagada superiores vales despensa seguro gastos medicos mayores
vacaciones aguinaldo bono bonos comisiones ingresos semana fines descanso turno mixto matutino vespertino
oportunidad unete buscando somos ofrece ofrecemos requiere requieres requerimos funciones actividades
responsabilidades perfil candidato candidata interesados interesadas enviar postulate cv minimo minima
preferentemente indispensable deseable lugar trabajo planta contrato indeterminado semestral anual
aptitudes habilidades construyendo construir buscamos manejar manejo dominio conocer saber capacidad
excelente solido solida fuerte buen buena altamente proactivo proactiva actitud ganas aprender""".split())

# Palabras que no dicen nada del puesto en sí.
_GENERICAS = {"empresa", "puesto", "vacante", "persona", "personal", "trabajo", "empleo", "area", "nivel"}


def _norm(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _patron(sinonimo: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9])" + re.escape(sinonimo) + r"(?![a-z0-9])")


_PATRONES = {nombre: [_patron(s) for s in sins] for nombre, sins in HABILIDADES.items()}


def habilidades_en(texto: str) -> set[str]:
    t = _norm(texto)
    return {nombre for nombre, pats in _PATRONES.items() if any(p.search(t) for p in pats)}


def _tokens(texto: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9+#]{2,}", _norm(texto))
            if w not in STOP and w not in _GENERICAS and not w.isdigit()]


def _raiz(w: str) -> str:
    """Raíz simple para que coincidan plural/singular y género (contable/contables, ingeniero/ingeniera)."""
    for suf in ("aciones", "acion", "mente", "es", "os", "as", "s", "o", "a", "e"):
        if len(w) - len(suf) >= 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


# ---------- Frecuencia de cada palabra entre todas las vacantes guardadas (IDF) ----------

_idf_cache: dict = {"clave": None, "idf": {}, "n": 1}


def _idf() -> tuple[dict[str, float], int]:
    from . import db  # import aquí: db no depende de este módulo
    jobs = db.list_jobs()
    clave = (len(jobs), max((j.get("fetched_at") or "" for j in jobs), default=""))
    if _idf_cache["clave"] != clave:
        df: Counter = Counter()
        for j in jobs:
            df.update({_raiz(w) for w in _tokens(f"{j.get('title') or ''} {j.get('description') or ''}")})
        n = max(1, len(jobs))
        _idf_cache.update(clave=clave, n=n,
                          idf={w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()})
    return _idf_cache["idf"], _idf_cache["n"]


def _peso(raiz: str, idf: dict, n: int) -> float:
    return idf.get(raiz, math.log(n + 1) + 1)  # palabra nueva: tan rara como puede ser


def _coseno(a: dict, b: dict) -> float:
    num = sum(v * b[k] for k, v in a.items() if k in b)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def _anios_cv(cv: str) -> int | None:
    m = re.search(r"(?:mas de|over|more than)?\s*(\d{1,2})\+?\s*(?:anos|years)\s+(?:de\s+)?(?:experiencia|experience)", _norm(cv))
    return int(m.group(1)) if m else None


def _anios_pedidos(texto: str) -> int | None:
    m = re.search(r"(\d{1,2})\s*\+?\s*(?:a|-)?\s*\d{0,2}\s*(?:anos|years)\s*(?:de\s+)?(?:experiencia|experience)", _norm(texto))
    return int(m.group(1)) if m and 0 < int(m.group(1)) < 20 else None


def _lista(nombres) -> str:
    nombres = list(nombres)
    if len(nombres) <= 1:
        return "".join(nombres)
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def evaluar(job: dict) -> dict:
    cv = cv_text()
    idf, n = _idf()
    titulo = job.get("title") or ""
    desc = job.get("description") or ""

    raices_cv = Counter(_raiz(w) for w in _tokens(cv))
    hab_cv = habilidades_en(cv)

    # 1. Palabras clave de la vacante (TF-IDF, el título pesa el triple).
    tf: Counter = Counter()
    forma: dict[str, str] = {}
    for w in _tokens(titulo) * 3 + _tokens(desc):
        r = _raiz(w)
        tf[r] += 1
        forma.setdefault(r, w)
    vec_vac = {r: c * _peso(r, idf, n) for r, c in tf.items()}
    # Solo palabras que distinguen a esta vacante (no las que salen en casi todas).
    distintivas = {r: v for r, v in vec_vac.items() if _peso(r, idf, n) > 1.6}
    clave = sorted(distintivas, key=distintivas.get, reverse=True)[:12]

    # 2. Herramientas del catálogo (con sinónimos).
    hab_vac = habilidades_en(f"{titulo}\n{desc}")
    tiene_hab = sorted(hab_vac & hab_cv)
    faltan_hab = sorted(hab_vac - hab_cv)
    # Palabras clave que ya cubre una herramienta del catálogo no se cuentan dos veces.
    cubiertas = {_raiz(w) for h in hab_vac for s in HABILIDADES[h] for w in _tokens(s)}
    clave = [r for r in clave if r not in cubiertas and len(forma[r]) >= 5]
    tiene_kw = [r for r in clave if r in raices_cv]
    faltan_kw = [r for r in clave if r not in raices_cv]

    # Cobertura: peso de lo que el CV sí tiene entre el peso de todo lo pedido.
    w_hab = 2.5 * (math.log(n + 1) + 1) / 2  # una herramienta pesa como una palabra muy distintiva
    total = w_hab * len(hab_vac) + sum(distintivas[r] / max(1, tf[r]) for r in clave)
    logrado = w_hab * len(tiene_hab) + sum(distintivas[r] / max(1, tf[r]) for r in tiene_kw)
    cobertura = logrado / total if total else 0.0

    # 3. ¿El nombre del puesto se parece a lo que dice el CV? Pesa más la palabra rara:
    #    en "Ingeniero agrónomo" cuenta mucho más "agrónomo" que "ingeniero".
    rt = {_raiz(w) for w in _tokens(titulo)}
    rt_total = sum(_peso(r, idf, n) for r in rt)
    titulo_rel = (sum(_peso(r, idf, n) for r in rt if r in raices_cv) / rt_total) if rt_total else 0.0
    if habilidades_en(titulo) & hab_cv:
        titulo_rel = max(titulo_rel, 0.8)

    # 4. Parecido general entre los dos textos.
    vec_cv = {r: c * _peso(r, idf, n) for r, c in raices_cv.items()}
    similitud = min(1.0, _coseno(vec_cv, vec_vac) / 0.2)

    puntaje = 100 * (0.40 * cobertura + 0.40 * titulo_rel + 0.20 * similitud)

    brechas = [f"{h}: la vacante lo menciona y tu CV no" for h in faltan_hab]
    brechas += [f"«{forma[r]}»: aparece en la vacante y no en tu CV" for r in faltan_kw[:5]]
    anios_cv, anios_vac = _anios_cv(cv), _anios_pedidos(desc)
    if anios_cv is not None and anios_vac is not None and anios_vac > anios_cv + 1:
        puntaje -= 10
        brechas.insert(0, f"Piden {anios_vac} años de experiencia y tu CV indica {anios_cv}")
    puntaje = max(0, min(100, round(puntaje)))

    coincidencias = [f"{h}: aparece en tu CV" for h in tiene_hab]
    coincidencias += [f"«{forma[r]}»: lo pide la vacante y está en tu CV" for r in tiene_kw[:6]]

    if titulo_rel < 0.25 and cobertura < 0.25:
        resumen = "El puesto y lo que pide casi no aparecen en tu CV; parece de otra área."
    else:
        resumen = f"Tu CV cubre cerca del {round(cobertura * 100)} % de lo que destaca la vacante"
        resumen += (f", incluyendo {_lista(tiene_hab[:4])}." if tiene_hab else ".")
        if faltan_hab:
            resumen += f" Le faltan {_lista(faltan_hab[:4])}."
        if titulo_rel >= 0.6:
            resumen += " El nombre del puesto encaja con tu perfil."
    if len(desc) < 400:
        resumen += (" Solo se tiene el resumen del listado: abre la vacante y vuelve a importarla para un "
                    "análisis con la descripción completa.")

    consejos = []
    if tiene_hab:
        consejos.append(f"Pon al inicio de tu resumen profesional {_lista(tiene_hab[:3])}, que es lo que pide esta vacante.")
    consejos += [f"Si tienes experiencia con {h}, agrégala a tu CV con un ejemplo concreto." for h in faltan_hab[:3]]
    if not faltan_hab and faltan_kw:
        consejos.append(f"Si es cierto, usa en tu CV palabras de la vacante como {_lista(forma[r] for r in faltan_kw[:3])}.")

    recomendacion = "postular" if puntaje >= 70 else "postular_con_ajustes" if puntaje >= 50 else "no_postular"
    return {
        "puntaje": puntaje,
        "recomendacion": recomendacion,
        "resumen": resumen,
        "coincidencias": coincidencias,
        "brechas": brechas,
        "palabras_clave_faltantes": faltan_hab + [forma[r] for r in faltan_kw[:5]],
        "consejos_cv": consejos,
        "motor": "python",
    }


def _datos_cv(cv: str) -> tuple[str, str]:
    lineas = [ln.strip() for ln in cv.splitlines() if ln.strip()]
    nombre = lineas[0].title() if lineas else ""
    perfil = lineas[1] if len(lineas) > 1 and len(lineas[1]) < 60 else ""
    return nombre, perfil


def _logro(cv: str, habilidades: list[str]) -> str | None:
    """Una frase del CV que menciona alguna habilidad pedida; de preferencia un logro en pasado
    ("Desarrollé...", "Implementé...")."""
    texto = " ".join(ln.strip() for ln in cv.splitlines() if ln.strip())
    frases = [f.strip(" •▪●-–\uf0b7\uf0a7") for f in re.split(r"(?<=[.!?])\s+|[•▪●\uf0b7\uf0a7]", texto)]
    frases = [f for f in frases if 50 < len(f) < 350 and ":" not in f[:40] and f[:1].isupper()]
    logros = [f for f in frases if re.match(r"\w+[éí]\b", f)]
    for grupo in (logros, frases):
        for h in habilidades:
            for f in grupo:
                if any(p.search(_norm(f)) for p in _PATRONES[h]):
                    return f
    return None


def carta(job: dict) -> str:
    cv = cv_text()
    ev = job.get("evaluation") or evaluar(job)
    # Solo herramientas del catálogo: las palabras sueltas no sirven para una carta.
    tiene = [c.split(":")[0] for c in ev.get("coincidencias", [])
             if c.split(":")[0] in HABILIDADES and c.split(":")[0] not in ("Inglés", "Licencia de manejo")]
    faltan = [h for h in ev.get("palabras_clave_faltantes", []) if h in HABILIDADES]
    nombre, perfil = _datos_cv(cv)
    anios = _anios_cv(cv)
    empresa = job.get("company")
    if not empresa or "confidencial" in empresa.lower() or empresa.strip().lower() == "empresa":
        empresa = None

    p1 = f"Me interesa la vacante de {job.get('title')}" + (f" en {empresa}" if empresa else "") + "."
    quien = f"Soy {perfil}" if perfil else "Cuento con experiencia en el área"
    if anios:
        mas = "más de " if re.search(r"(mas de|more than|over)\s*" + str(anios), _norm(cv)) else ""
        quien += f" con {mas}{anios} años de experiencia"
    p1 += " " + quien + "."
    if tiene:
        p1 += (f" Veo que el puesto pide {_lista(tiene[:3])}, "
               + ("algo con lo que trabajo de forma cotidiana." if len(tiene) == 1
                  else "herramientas con las que trabajo de forma cotidiana."))

    logro = _logro(cv, tiene)
    p2 = (f"Un ejemplo de mi trabajo: {logro[0].lower() + logro[1:] if logro else ''}".rstrip(" .") + "."
          if logro else "En mis proyectos me he enfocado en entregar soluciones confiables y bien documentadas.")

    p3 = ""
    if faltan:
        p3 = (f"También vi que mencionan {_lista(faltan[:2])}. No lo incluyo en mi CV, pero tengo la base "
              "técnica para aprenderlo rápido y aplicarlo en el puesto.")

    cierre = "Me gustaría platicar sobre cómo puedo aportar al equipo. Quedo pendiente de su respuesta."
    partes = [("Hola, equipo de " + empresa + ":") if empresa else "Hola:", p1, p2, p3, cierre, "Saludos,\n" + nombre]
    return "\n\n".join(p for p in partes if p)
