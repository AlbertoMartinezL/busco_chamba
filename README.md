# busco_chamba

Buscador de vacantes que junta ofertas de varias plataformas, las compara con tu CV (con Python, gratis, o con Claude si tienes clave) y te ayuda a postularte: escribe una carta de presentación, la copia al portapapeles y abre el formulario de la plataforma. **La postulación final la envías tú**; busco_chamba no inicia sesión en ninguna plataforma ni guarda contraseñas.

- **Backend:** FastAPI (Python), SQLite, BeautifulSoup, pypdf y el SDK de Anthropic.
- **Frontend:** React 18 + Vite + TypeScript + react-router.

## Plataformas

| Plataforma | Cómo entra | Notas |
|---|---|---|
| Computrabajo | Búsqueda automática | Lee la página pública de resultados y el detalle de cada vacante. |
| LinkedIn | Búsqueda automática | Solo vacantes públicas, sin tu cuenta. Va despacio (4 s entre peticiones) porque LinkedIn limita la frecuencia. Filtra las publicadas en la última semana. |
| OCC Mundial | Botón del navegador | Usa un reto de Cloudflare contra programas automáticos, así que busco_chamba no se conecta a OCC. Arrastra el botón «→ busco_chamba» (página Buscar) a tu barra de favoritos y púlsalo en una búsqueda o vacante de OCC: tu navegador lee la página y la manda a busco_chamba. |
| Indeed | Importación manual | Igual que OCC. |

## Puesta en marcha

> **Guía paso a paso para instalar y usar (también para quien no programa): [INSTALACION.md](INSTALACION.md).** En la app, pestaña **Ayuda**.

1. **Doble clic en `iniciar.bat`** (o `.\iniciar.ps1` en PowerShell). La primera vez prepara Python e instala lo necesario (1-2 minutos) y abre http://localhost:8000. Deja la ventana abierta mientras lo usas.
   Necesita **Python 3.10 o más nuevo** ([python.org](https://www.python.org/downloads/), marca «Add python.exe to PATH»). Node.js solo hace falta si no viene compilado el frontend o si usas `-Compilar` después de cambiarlo. `-Puerto 8001` lo inicia en otro puerto.
2. **Sube tu CV** en «Mi CV» (PDF, TXT o MD).
3. **Busca vacantes** en «Buscar» e instala el botón de OCC.

### Quién analiza las vacantes

| `ANALISIS` en `backend/.env` | Qué hace |
|---|---|
| `auto` (predeterminado) | Claude si hay `ANTHROPIC_API_KEY` o un `ant auth login`; si no, Python. |
| `python` | Siempre Python: gratis, al instante y sin internet. Compara palabras y habilidades (TF-IDF contra las demás vacantes guardadas y un catálogo de sinónimos en `analisis_local.py`); sirve para CVs de cualquier área. La carta sale de una plantilla con datos del CV. |
| `claude` | Siempre Claude: entiende contexto y sinónimos y escribe cartas a la medida. Cuesta unos centavos por vacante. |

### Compartir con amigos

```powershell
.\empaquetar.ps1
```

Crea `busco_chamba.zip` con el frontend ya compilado (no necesitan Node) y **sin tus datos**: no lleva tu CV, tus vacantes (`backend/data`), tu `.env` ni el entorno de Python. Cada quien lo descomprime, da doble clic en `iniciar.bat` y sube su propio CV; todo se guarda en su computadora.

### Desarrollo

Dos terminales:

```powershell
# Backend (puerto 8000)
cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000

# Frontend con recarga en vivo (puerto 5173, pasa /api al backend)
cd frontend; npm run dev
```

## Páginas

- **Vacantes:** lista ordenada por puntaje con filtros. En el detalle: evaluación (qué cubres, qué te falta, ajustes al CV), carta de presentación editable, «Abrir y postular» y estado (Nueva, Me interesa, Postulado, Descartada).
- **Buscar:** búsqueda automática con avance en vivo e importación manual para OCC, Indeed u otros sitios.
- **Dashboard:** indicadores, distribución de puntajes, recomendación, vacantes por plataforma, avance de postulaciones, sueldo mensual publicado y habilidades que más te faltan. Cada gráfica tiene «Ver tabla».
- **Mi CV:** arrastra tu CV para subirlo; muestra el archivo y el texto exacto que se analiza.

## Costo

Con Python no cuesta nada. Con Claude, cada evaluación y cada carta es una petición (`claude-opus-5-5`). El CV se marca para la caché de prompts, así que las evaluaciones seguidas lo reutilizan. Puedes desactivar «Comparar con mi CV» al buscar y evaluar después solo las vacantes que te interesen.

## Estructura

```
backend/
  app/
    main.py          API FastAPI, tareas en segundo plano; sirve frontend/dist
    matcher.py       Elige quién evalúa; evaluación y cartas con la API de Claude
    analisis_local.py  Evaluación y cartas solo con Python (TF-IDF + catálogo de habilidades)
    cv.py            CV: lectura (PDF/TXT/MD) y subida
    dashboard.py     Agregados del dashboard (incluye normalizar sueldos)
    db.py            SQLite (backend/data/busco_chamba.db)
    scrapers/        computrabajo.py, linkedin.py, manual.py
  .env.example
  requirements.txt
frontend/
  src/
    pages/           Vacantes, Buscar, Dashboard, MiCV
    charts.tsx       Gráficas (barras, columnas, barra segmentada, indicadores)
    api.ts, types.ts, ui.tsx, styles.css
iniciar.ps1
```

Si una plataforma cambia el diseño de su página, el lector correspondiente en `backend/app/scrapers/` es lo único que hay que ajustar.
