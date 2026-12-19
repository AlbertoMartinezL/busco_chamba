# Inicia busco_chamba en http://localhost:8000.
# La primera vez crea el entorno de Python e instala lo necesario (tarda 1-2 minutos).
# Solo hace falta Node.js si no viene el frontend compilado (carpeta frontend\dist)
# o si se usa -Compilar para volver a compilarlo después de cambiarlo.
# -Puerto 8001 lo inicia en otro puerto, por si el 8000 está ocupado.
param([switch]$Compilar, [int]$Puerto = 8000)

$ErrorActionPreference = "Stop"
$raiz = $PSScriptRoot

function Salir($mensaje) {
    Write-Host ""
    Write-Host $mensaje -ForegroundColor Red
    Write-Host ""
    Read-Host "Presiona Enter para cerrar"
    exit 1
}

# Python: "py" (lanzador de Windows) o "python".
$python = $null
foreach ($cand in @("py", "python")) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) {
        try {
            $v = & $cand -c "import sys; print(sys.version_info >= (3, 10))" 2>$null
            if ($v -eq "True") { $python = $cand; break }
        } catch {}
    }
}

Set-Location "$raiz\backend"
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    if (-not $python) {
        Salir "No encontré Python 3.10 o más nuevo. Instálalo desde https://www.python.org/downloads/ (marca 'Add python.exe to PATH') y vuelve a abrir busco_chamba."
    }
    Write-Host "Primera vez: preparando Python (1-2 minutos)..." -ForegroundColor Cyan
    & $python -m venv .venv
    & .\.venv\Scripts\python -m pip install --disable-pip-version-check -q -r requirements.txt
    if ($LASTEXITCODE -ne 0) { Remove-Item -Recurse -Force .venv; Salir "No se pudieron instalar las dependencias de Python. Revisa tu conexión a internet y vuelve a intentar." }
}
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

Set-Location "$raiz\frontend"
if ($Compilar -or -not (Test-Path "dist\index.html")) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Salir "Falta el frontend compilado y no encontré Node.js para compilarlo. Instala Node.js desde https://nodejs.org o pide el .zip ya compilado."
    }
    Write-Host "Compilando el frontend..." -ForegroundColor Cyan
    if (-not (Test-Path node_modules)) { npm install --no-fund --no-audit }
    npm run build
    if ($LASTEXITCODE -ne 0) { Salir "No se pudo compilar el frontend." }
}

Set-Location "$raiz\backend"
Write-Host ""
Write-Host "busco_chamba está corriendo en http://localhost:$Puerto" -ForegroundColor Green
Write-Host "Deja esta ventana abierta mientras lo usas. Para cerrarlo: Ctrl + C." -ForegroundColor Green
Write-Host ""
# Abre el navegador cuando el servidor ya responde.
if (-not $env:BUSCO_CHAMBA_SIN_NAVEGADOR) {
    Start-Job -ArgumentList $Puerto -ScriptBlock {
        param($p)
        for ($i = 0; $i -lt 60; $i++) {
            try { Invoke-WebRequest "http://127.0.0.1:$p/api/info" -UseBasicParsing -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep -Milliseconds 500 }
        }
        Start-Process "http://localhost:$p"
    } | Out-Null
}
& .\.venv\Scripts\python -m uvicorn app.main:app --port $Puerto
