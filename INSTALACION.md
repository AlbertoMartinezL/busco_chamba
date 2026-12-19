# Instalar y usar busco_chamba

busco_chamba junta vacantes de Computrabajo, LinkedIn y OCC, las compara con tu CV y te ayuda a postularte. Corre en tu propia computadora: tu CV y tus vacantes no salen de ella.

Esta guía es para Windows 10 u 11. Toma unos 10 minutos la primera vez.

---

## 1. Instala Python (una sola vez)

busco_chamba necesita **Python 3.10 o más nuevo**.

1. Entra a https://www.python.org/downloads/ y pulsa el botón amarillo **Download Python**.
2. Abre el instalador que se descargó.
3. **Importante:** en la primera pantalla marca la casilla **«Add python.exe to PATH»** (abajo).
4. Pulsa **Install Now** y espera a que termine.

¿Ya tienes Python? Abre PowerShell y escribe `python --version`. Si dice 3.10 o más, sáltate este paso.

## 2. Descarga busco_chamba

1. Guarda el archivo **busco_chamba.zip** que te compartieron, por ejemplo en tu Escritorio.
2. Clic derecho sobre él → **Extraer todo…** → **Extraer**.
3. Queda una carpeta **busco_chamba**. Ábrela.

> Si lo descargas de GitHub en lugar del .zip, necesitas además **Node.js** (https://nodejs.org, versión LTS) para compilar la página la primera vez.

## 3. Inicia busco_chamba

1. Dentro de la carpeta **busco_chamba**, da **doble clic en `iniciar.bat`**.
2. Si Windows muestra «Windows protegió tu PC», pulsa **Más información** → **Ejecutar de todas formas**.
3. La primera vez tarda 1-2 minutos: instala lo que necesita (requiere internet).
4. Se abre solo tu navegador en **http://localhost:8000**.

**Deja abierta la ventana negra** mientras uses busco_chamba. Para cerrarlo, ciérrala o presiona **Ctrl + C** en ella. La próxima vez solo das doble clic en `iniciar.bat` otra vez; arranca en segundos.

> Desde PowerShell también puedes iniciarlo así, estando dentro de la carpeta busco_chamba:
> `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1`

## 4. Primer uso

1. **Sube tu CV:** pestaña **Mi CV** → arrastra tu archivo (PDF, Word guardado como PDF, TXT o MD).
2. **Busca vacantes:** pestaña **Buscar** → escribe el puesto (y si quieres la ciudad) → **Buscar**. Trae vacantes de Computrabajo y LinkedIn y las compara con tu CV.
3. **Agrega OCC (opcional):** en **Buscar**, sección «OCC en un clic»:
   1. Muestra la barra de favoritos de tu navegador con **Ctrl + Shift + B**.
   2. Arrastra el botón azul **→ busco_chamba** a esa barra.
   3. Entra a occ.com.mx, haz tu búsqueda y pulsa **→ busco_chamba** en la barra.
4. **Revisa:** pestaña **Vacantes** → están ordenadas por puntaje. Al abrir una ves qué cubres, qué te falta y consejos para tu CV.
5. **Postúlate:** en la vacante pulsa **Escribir carta** → revísala → **Abrir y postular**. La carta se copia sola; pégala en el formulario de la plataforma y envía tú la postulación.

Para postularte necesitas tu sesión iniciada en cada plataforma. Inicia sesión una vez en tu navegador (marca «Recordarme») y usa busco_chamba en ese mismo navegador.

## 5. Análisis con Python o con Claude

Sin configurar nada, el análisis lo hace **Python**: gratis, al instante y sin internet. Compara las palabras y habilidades de cada vacante con tu CV.

Si quieres un análisis más fino (entiende contexto y sinónimos) y cartas escritas a la medida, puedes usar **Claude**. Cuesta unos centavos de dólar por vacante:

1. Crea una cuenta y una clave en https://platform.claude.com/settings/keys (la cuenta necesita saldo).
2. En la carpeta `busco_chamba\backend`, abre el archivo `.env` con el Bloc de notas.
3. Cambia la línea `# ANTHROPIC_API_KEY=sk-ant-...` por `ANTHROPIC_API_KEY=tu-clave` (sin el `#`) y guarda.
4. Cierra busco_chamba y vuelve a iniciarlo.

En la barra de arriba verás **Análisis: Claude**. Para volver a Python, borra la clave o pon `ANALISIS=python` en el mismo archivo.

**No compartas tu clave** con nadie ni la pegues en chats.

## 6. Problemas comunes

| Lo que pasa | Qué hacer |
|---|---|
| «No encontré Python 3.10 o más nuevo» | Instala Python (paso 1) marcando «Add python.exe to PATH». Si ya lo instalaste, reinicia la computadora. |
| «No se pudieron instalar las dependencias» | Revisa tu internet y vuelve a dar doble clic en `iniciar.bat`. |
| La ventana negra se cierra de inmediato | Abre PowerShell en la carpeta busco_chamba y ejecuta `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1` para ver el error. |
| «address already in use» o el puerto 8000 está ocupado | Ya hay un busco_chamba abierto (busca la otra ventana negra) o usa otro puerto: `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 -Puerto 8001` y entra a http://localhost:8001. |
| La página dice «No hay conexión con el backend» | La ventana negra está cerrada: vuelve a iniciar busco_chamba. |
| «Method Not Allowed» o algo nuevo no aparece | Cierra busco_chamba, vuelve a iniciarlo y recarga la página con **F5**. |
| El botón de OCC no hace nada | Bórralo de la barra de favoritos y vuelve a arrastrarlo desde **Buscar** (después de una actualización el marcador viejo no sirve). Púlsalo estando en occ.com.mx, no en busco_chamba. |
| El botón de OCC no abre la pestaña nueva | Permite las ventanas emergentes de occ.com.mx en tu navegador. |
| OCC o Indeed «bloquean» la búsqueda automática | Es normal: esas páginas no dejan entrar programas. Para OCC usa el botón; para Indeed, «Importar» en **Buscar**. |

## 7. Para quien comparte busco_chamba (desarrolladores)

- Generar el .zip para compartir (con la página ya compilada y **sin tus datos**: ni CV, ni vacantes, ni `.env`):
  ```powershell
  .\empaquetar.ps1
  ```
- Volver a compilar la página después de cambiar el frontend: `.\iniciar.ps1 -Compilar`.
- Modo desarrollo con recarga en vivo (dos terminales):
  ```powershell
  cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
  cd frontend; npm install; npm run dev     # http://localhost:5173
  ```
- Configuración opcional: `backend\.env` (ver `backend\.env.example`).
