$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creando entorno virtual..."
    python -m venv .venv
    & ".venv\Scripts\python.exe" -m pip install --upgrade pip
    & ".venv\Scripts\python.exe" -m pip install -r requirements.txt
}

New-Item -ItemType Directory -Force data | Out-Null
Write-Host ""
Write-Host "Industrias Jass - Sistema de mantenimiento industrial"
Write-Host "Direccion: http://127.0.0.1:5000"
Write-Host ""
Start-Process "http://127.0.0.1:5000"
& ".venv\Scripts\python.exe" app.py
