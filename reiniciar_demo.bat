@echo off
setlocal
cd /d "%~dp0"
echo Se eliminara la base demo y sus datos.
echo Las llaves locales se conservan para no perder el cifrado existente.
echo.
if exist "data\jass_demo.db" del /q "data\jass_demo.db"
echo Base demo reiniciada. Ejecute iniciar.bat para recrearla con datos de prueba.
pause
