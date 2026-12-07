@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual en %~dp0.venv ...
    python -m venv .venv
    if errorlevel 1 goto error
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto error
)

if not exist "data" mkdir data
echo.
echo Industrias Jass - Sistema de mantenimiento industrial
echo Direccion: http://127.0.0.1:5000
echo.
start "" "http://127.0.0.1:5000"
".venv\Scripts\python.exe" app.py
goto :eof

:error
echo.
echo No fue posible preparar el entorno. Verifique Python 3.12 y la conexion a internet.
pause
