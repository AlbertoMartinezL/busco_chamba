# Arma busco_chamba.zip para compartir: con el frontend ya compilado (no necesita Node)
# y SIN tus datos: no incluye tu CV, tus vacantes (backend\data), tu .env ni el entorno de Python.
$ErrorActionPreference = "Stop"
$raiz = $PSScriptRoot

Set-Location "$raiz\frontend"
npm run build
if ($LASTEXITCODE -ne 0) { throw "No se pudo compilar el frontend." }

$tmp = Join-Path $env:TEMP "busco_chamba_paquete"
$dest = Join-Path $tmp "busco_chamba"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory -Force "$dest\backend", "$dest\frontend" | Out-Null

Copy-Item "$raiz\iniciar.ps1", "$raiz\iniciar.bat", "$raiz\README.md", "$raiz\INSTALACION.md" $dest
Copy-Item "$raiz\backend\requirements.txt", "$raiz\backend\.env.example" "$dest\backend"
Copy-Item -Recurse "$raiz\backend\app" "$dest\backend\app"
foreach ($f in "dist", "src") { Copy-Item -Recurse "$raiz\frontend\$f" "$dest\frontend\$f" }
foreach ($f in "index.html", "package.json", "package-lock.json", "tsconfig.json", "vite.config.ts") {
    Copy-Item "$raiz\frontend\$f" "$dest\frontend"
}
Get-ChildItem -Recurse -Directory -Filter "__pycache__" $dest | Remove-Item -Recurse -Force

$zip = Join-Path $raiz "busco_chamba.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $dest -DestinationPath $zip
Remove-Item -Recurse -Force $tmp
Write-Host "Listo: $zip" -ForegroundColor Green
