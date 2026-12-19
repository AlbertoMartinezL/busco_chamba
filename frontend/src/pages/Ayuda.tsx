import { Link } from "react-router-dom";
import { useInfo } from "../App";

// Misma guía que INSTALACION.md, más el estado actual de esta instalación.
export default function Ayuda() {
  const { info } = useInfo();
  const puerto = window.location.port || "80";

  const estado: { ok: boolean; texto: React.ReactNode }[] = [
    { ok: !!info, texto: info ? `busco_chamba está corriendo (puerto ${puerto})` : "No hay conexión con el servidor: inicia busco_chamba" },
    {
      ok: !!info?.cv.ok,
      texto: info?.cv.ok
        ? <>CV cargado: {info.cv.archivo}</>
        : <>Falta tu CV: súbelo en <Link to="/cv">Mi CV</Link></>,
    },
    {
      ok: true,
      texto: info?.motor === "claude"
        ? "Análisis con Claude (usa tu clave de API)"
        : "Análisis con Python: gratis y sin internet (puedes activar Claude, ver abajo)",
    },
    {
      ok: (info?.total ?? 0) > 0,
      texto: (info?.total ?? 0) > 0
        ? `${info?.total} vacantes guardadas, ${info?.evaluadas} evaluadas`
        : <>Todavía no hay vacantes: busca en <Link to="/buscar">Buscar</Link></>,
    },
  ];

  return (
    <div className="page ayuda" style={{ maxWidth: 900 }}>
      <h1 className="page-title">Ayuda</h1>
      <p className="page-sub">Cómo instalar, iniciar y usar busco_chamba. La misma guía está en el archivo INSTALACION.md.</p>

      <section className="card">
        <div className="card-title">Estado de esta instalación</div>
        <ul className="estado">
          {estado.map((e, i) => (
            <li key={i}><span className={e.ok ? "ok" : "pend"} aria-hidden>{e.ok ? "✓" : "!"}</span>{e.texto}</li>
          ))}
        </ul>
      </section>

      <section className="card">
        <div className="card-title">1. Instala Python (una sola vez)</div>
        <ol>
          <li>Entra a <a href="https://www.python.org/downloads/" target="_blank" rel="noreferrer">python.org/downloads</a> y pulsa <b>Download Python</b> (3.10 o más nuevo).</li>
          <li>Abre el instalador y <b>marca la casilla «Add python.exe to PATH»</b> en la primera pantalla.</li>
          <li>Pulsa <b>Install Now</b>.</li>
        </ol>
        <p className="hint">¿Ya lo tienes? En PowerShell escribe <code>python --version</code>: debe decir 3.10 o más.</p>
      </section>

      <section className="card">
        <div className="card-title">2. Descarga e inicia busco_chamba</div>
        <ol>
          <li>Guarda <b>busco_chamba.zip</b> → clic derecho → <b>Extraer todo…</b></li>
          <li>Abre la carpeta <b>busco_chamba</b> y da <b>doble clic en <code>iniciar.bat</code></b>.
            Si Windows avisa «Windows protegió tu PC»: <b>Más información</b> → <b>Ejecutar de todas formas</b>.</li>
          <li>La primera vez tarda 1-2 minutos (instala lo necesario; requiere internet). Luego se abre <code>http://localhost:8000</code>.</li>
          <li><b>Deja abierta la ventana negra</b> mientras lo usas. Para cerrarlo: ciérrala o <kbd>Ctrl</kbd> + <kbd>C</kbd>.</li>
        </ol>
        <p className="hint">Desde PowerShell, dentro de la carpeta: <code>powershell -ExecutionPolicy Bypass -File .\iniciar.ps1</code> (agrega <code>-Puerto 8001</code> si el 8000 está ocupado).</p>
      </section>

      <section className="card">
        <div className="card-title">3. Úsalo</div>
        <ol>
          <li><Link to="/cv">Mi CV</Link>: arrastra tu CV (PDF, TXT o MD).</li>
          <li><Link to="/buscar">Buscar</Link>: escribe el puesto y la ciudad → <b>Buscar</b> (Computrabajo y LinkedIn).</li>
          <li>OCC: en <Link to="/buscar">Buscar</Link> arrastra el botón <b>→ busco_chamba</b> a tu barra de favoritos (<kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>B</kbd>) y púlsalo estando en occ.com.mx.</li>
          <li><Link to="/vacantes">Vacantes</Link>: ordenadas por puntaje; <b>Evaluar pendientes</b> compara las que falten.</li>
          <li>En una vacante: <b>Escribir carta</b> → <b>Abrir y postular</b>. La carta se copia sola; pégala y envía tú la postulación.</li>
        </ol>
        <p className="hint">Para postularte, inicia sesión una vez en cada plataforma en tu navegador (marca «Recordarme») y usa busco_chamba en ese mismo navegador.</p>
      </section>

      <section className="card">
        <div className="card-title">4. Análisis con Claude (opcional)</div>
        <p>Python ya funciona sin configurar nada. Claude entiende contexto y escribe cartas a la medida; cuesta unos centavos de dólar por vacante.</p>
        <ol>
          <li>Crea una clave en <a href="https://platform.claude.com/settings/keys" target="_blank" rel="noreferrer">platform.claude.com/settings/keys</a> (la cuenta necesita saldo).</li>
          <li>Abre <code>busco_chamba\backend\.env</code> con el Bloc de notas.</li>
          <li>Cambia <code># ANTHROPIC_API_KEY=sk-ant-...</code> por <code>ANTHROPIC_API_KEY=tu-clave</code> (sin <code>#</code>) y guarda.</li>
          <li>Cierra y vuelve a iniciar busco_chamba. Arriba dirá <b>Análisis: Claude</b>.</li>
        </ol>
        <p className="hint">No compartas tu clave ni la pegues en chats. Para volver a Python: borra la clave o pon <code>ANALISIS=python</code>.</p>
      </section>

      <section className="card">
        <div className="card-title">Problemas comunes</div>
        <table className="tabla-ayuda">
          <thead><tr><th>Lo que pasa</th><th>Qué hacer</th></tr></thead>
          <tbody>
            <tr><td>«No encontré Python 3.10 o más nuevo»</td><td>Instala Python marcando «Add python.exe to PATH»; si ya lo hiciste, reinicia la computadora.</td></tr>
            <tr><td>La ventana negra se cierra de inmediato</td><td>En PowerShell, dentro de la carpeta: <code>powershell -ExecutionPolicy Bypass -File .\iniciar.ps1</code> para ver el error.</td></tr>
            <tr><td>Puerto 8000 ocupado («address already in use»)</td><td>Cierra la otra ventana de busco_chamba o inicia con <code>-Puerto 8001</code>.</td></tr>
            <tr><td>«No hay conexión con el backend»</td><td>La ventana negra está cerrada: vuelve a iniciar busco_chamba.</td></tr>
            <tr><td>«Method Not Allowed» o no aparece algo nuevo</td><td>Cierra y vuelve a iniciar busco_chamba, y recarga con <kbd>F5</kbd>.</td></tr>
            <tr><td>El botón de OCC no hace nada</td><td>Bórralo de favoritos y vuelve a arrastrarlo desde Buscar. Púlsalo en occ.com.mx, no aquí.</td></tr>
            <tr><td>OCC no abre la pestaña nueva</td><td>Permite las ventanas emergentes de occ.com.mx.</td></tr>
            <tr><td>OCC o Indeed bloquean la búsqueda automática</td><td>Es normal. OCC: usa el botón. Indeed: «Importar» en Buscar.</td></tr>
          </tbody>
        </table>
      </section>

      <section className="card">
        <div className="card-title">Para quien lo comparte</div>
        <ul>
          <li><code>.\empaquetar.ps1</code> crea <b>busco_chamba.zip</b> con la página ya compilada y <b>sin tus datos</b> (ni CV, ni vacantes, ni <code>.env</code>).</li>
          <li><code>.\iniciar.ps1 -Compilar</code> vuelve a compilar la página después de cambiar el frontend (necesita Node.js).</li>
        </ul>
      </section>
    </div>
  );
}
