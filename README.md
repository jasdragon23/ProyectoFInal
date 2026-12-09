# ProyectoFInal · Industrias Jass

Sistema de mantenimiento industrial hecho con **Flask** y **SQL Server**, para la materia de Gestión de Bases de Datos.

La documentación completa está en **[docs/Documentacion_Sistema_Mantenimiento.pdf](docs/Documentacion_Sistema_Mantenimiento.pdf)**.

## Ejecutar

1. En SSMS, abrir `database\ProyectoFInal.sql` y ejecutarlo con F5.
2. Configurar `.env` con la conexión (ver `.env.example`).
3. Ejecutar `iniciar.bat` y abrir <http://127.0.0.1:5000>.

## Estructura

| Ruta | Contenido |
|---|---|
| `app.py` | Backend único de Flask |
| `app/` | Plantillas Jinja2 y archivos estáticos (Tabler local) |
| `database/ProyectoFInal.sql` | Script único de SQL Server con esquema, objetos, seguridad, datos y pruebas |
| `database/sections/` | Partes del script para regenerarlo |
| `tools/` | Pruebas automáticas y generador del informe |
| `docs/` | Informe técnico en Word |
| `requirements.txt` | Dependencias de Python |
| `iniciar.bat` / `iniciar.ps1` | Arranque de la aplicación |

Repositorio: <https://github.com/jasdragon23/ProyectoFInal>
