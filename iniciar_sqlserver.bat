@echo off
setlocal
cd /d "%~dp0"
set JASS_BACKEND=sqlserver
echo Iniciando con SQL Server. Asegure que el servicio MSSQL$SQLEXPRESS este iniciado
echo y que la base ProyectoFInalDB exista.
echo.
call iniciar.bat
