# Guía de instalación y ejecución con SQL Server 2022

Esta guía describe la puesta en marcha del modo oficial. La aplicación también funciona sin SQL Server con el modo demostración SQLite (ver `README.md`).

## 1. Requisitos

| Componente | Versión / nota |
|---|---|
| Windows | 10 u 11 |
| SQL Server | 2022 Developer, Standard o Express (instancia `SQLEXPRESS` por defecto) |
| ODBC Driver 18 for SQL Server | Necesario para `pyodbc` |
| Python | 3.12 o superior |
| `sqlcmd` | Opcional, para ejecutar el script desde consola |

Verifique la instancia:

```powershell
Get-Service 'MSSQL$SQLEXPRESS'
sqlcmd -S .\SQLEXPRESS -E -C -Q "SELECT @@VERSION"
```

## 2. Iniciar el servicio

Abra **PowerShell como administrador**:

```powershell
Start-Service 'MSSQL$SQLEXPRESS'
Get-Service 'MSSQL$SQLEXPRESS'
```

También puede usar `services.msc` y buscar **SQL Server (SQLEXPRESS)**.

> Si aparece «Acceso denegado» incluso como administrador, la cuenta está limitada por políticas locales (por ejemplo, un grupo Administradores filtrado por UAC). En ese caso ejecute la instancia desde una cuenta con permisos efectivos o use el modo demostración SQLite.

## 3. Crear la base de datos y los objetos

Desde una consola con permisos de `sysadmin`:

```powershell
cd E:\ProyectoFInal
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -i database\ProyectoFInal.sql
```

El script es idempotente en lo esencial: elimina y vuelve a crear tablas, vistas, procedimientos, disparadores, secuencia, índices, claves y datos de prueba. La base `ProyectoFInalDB` se crea si no existe.

También puede abrir `database\ProyectoFInal.sql` en SQL Server Management Studio (SSMS) y ejecutarlo completo con `F5`.

### Qué crea el script

| Grupo | Objetos |
|---|---|
| Base y esquema | `ProyectoFInalDB`, esquema `jass`, recovery simple |
| Tablas | 13 (7 entidades del caso + usuarios + notas + 3 auditorías + errores) |
| Vistas | 8 (`vw_OrdenesDetalle`, `vw_EquiposDetalle`, `vw_Repuestos`, `vw_RankingEquipos`, `vw_TecnicosDetalle`, `vw_Intervenciones`, `vw_Auditoria`, `vw_Errores`) |
| Procedimientos | 18 (catálogos, usuarios, órdenes, notas, tablero y reportes) |
| Disparadores | 6 (auditoría, estado del equipo, cierre documentado) |
| Secuencia | `jass.seqFolio` para folios `OT-AAAA-000001` |
| Seguridad | Master key, certificado `CertJass`, clave AES-256 `KeyJass`, rol `jass_app_role` y login `jass_app` |
| Datos | 4 áreas, 12 equipos, 6 técnicos, 8 usuarios, 10 repuestos, 15 órdenes cerradas y 5 activas |

Compruebe la carga:

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -d ProyectoFInalDB -Q "SELECT COUNT(*) AS Ordenes FROM jass.Ordenes; SELECT COUNT(*) AS Repuestos FROM jass.Repuestos;"
```

## 4. Configurar la aplicación

Cree `E:\ProyectoFInal\.env` a partir de `.env.example` y ajuste:

```ini
JASS_BACKEND=sqlserver
JASS_SQLSERVER_DSN=DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\SQLEXPRESS;DATABASE=ProyectoFInalDB;UID=jass_app;PWD=JassApp2026!;TrustServerCertificate=yes;Encrypt=yes
JASS_HOST=127.0.0.1
JASS_PORT=5000
```

El script crea el login `jass_app` con contraseña `JassApp2026!`. **Cámbiela en producción** y actualice el DSN.

Si prefiere no crear `.env`, defina la variable antes de arrancar:

```powershell
$env:JASS_BACKEND = "sqlserver"
$env:JASS_SQLSERVER_DSN = "DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\SQLEXPRESS;DATABASE=ProyectoFInalDB;UID=jass_app;PWD=JassApp2026!;TrustServerCertificate=yes;Encrypt=yes"
```

## 5. Arrancar

```powershell
cd E:\ProyectoFInal
.\iniciar_sqlserver.bat
```

o manualmente:

```powershell
.\.venv\Scripts\python.exe app.py
```

El indicador inferior izquierdo debe mostrar **SQL Server** con punto verde. Si muestra **SQLite demo**, revise `JASS_BACKEND` y el DSN.

## 6. Verificación y evidencias

Con la base cargada:

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -d ProyectoFInalDB -i database\ProyectoFInal.sql
```

El script imprime:

1. Conteo de tablas.
2. Órdenes por estado.
3. Stock y estado de repuestos.
4. Notas cifradas y descifrado mediante `usp_LeerIntervencion`.
5. Ranking con `DENSE_RANK`.
6. Cierres con `PIVOT` por área y mes.
7. Fallas por área.
8. Equipos recurrentes.
9. Tablero.
10. Auditoría reciente.
11. Errores registrados.

Para guardar la salida:

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -d ProyectoFInalDB -i database\ProyectoFInal.sql -o docs\evidencias\verificacion_sql.txt
```

### Caso de aceptación

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -d ProyectoFInalDB -i database\ProyectoFInal.sql
```

Resultado esperado:

| Consulta | Resultado |
|---|---|
| `StockFinal` de `ROD-6205` | `1` |
| Segunda operación | Error 50013 «Stock insuficiente…» |
| Orden A | `Cerrada` con `FechaCierre` |
| Orden B | `Asignada` (sin cierre parcial) |
| `jass.Errores` | Registro de la segunda operación |

El script abre dos órdenes, las asigna a **Lidia** y **Alejandro**, cierra la primera y captura el error de la segunda. Para observar el bloqueo real entre dos sesiones, abra dos ventanas de SSMS y ejecute los cierres al mismo tiempo; la cláusula `UPDLOCK` de `usp_CerrarOrden` serializa el acceso. La prueba automatizada `tools/smoke_test.py` hace exactamente eso con dos hilos concurrentes.

### Planes de ejecución

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -d ProyectoFInalDB -i database\ProyectoFInal.sql
```

El script elimina `IX_Ordenes_Estado_Apertura`, muestra el plan con `SET SHOWPLAN_TEXT ON`, vuelve a crear el índice y muestra el plan nuevo. En SSMS también puede activar **Include Actual Execution Plan** y comparar el `Index Scan` con el `Index Seek`.

## 7. Modelo de permisos

| Principal | Permisos |
|---|---|
| `jass_app` | Miembro de `jass_app_role`; conexión de la aplicación |
| `jass_app_role` | `SELECT` en vistas y catálogos, `EXECUTE` en el esquema `jass` |
| `jass_app_role` | `DENY SELECT` en `jass.Usuarios` y `jass.IntervencionesNotas` |
| `dbo` | Propietario de los objetos; los procedimientos acceden a las tablas mediante encadenamiento de propiedad |

El inicio de sesión usa `usp_ObtenerUsuario`; la lectura de notas usa `usp_LeerIntervencion`, que valida que el técnico sea el dueño de la orden. La aplicación nunca consulta las notas cifradas de forma directa.

## 8. Reejecutar o reiniciar la base

El script `ProyectoFInal.sql` elimina y recrea los objetos del esquema `jass` y vuelve a insertar los datos de prueba. Si desea una base completamente nueva:

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -Q "ALTER DATABASE ProyectoFInalDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE ProyectoFInalDB;"
sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -i database\ProyectoFInal.sql
```

## 9. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Acceso denegado` al iniciar el servicio | Cuenta sin permisos efectivos o UAC filtrado | Ejecutar como administrador real o usar otra cuenta con permisos |
| «No se puede abrir el servicio MSSQL$SQLEXPRESS» | Servicio detenido o política local | Iniciar desde `services.msc` o usar el modo demo |
| `Data source name not found` | Falta ODBC Driver 18 | Instalar «ODBC Driver 18 for SQL Server» |
| `Login failed for user 'jass_app'` | Login no creado o contraseña distinta | Ejecutar el script como `sysadmin` o crear el login manualmente |
| `The certificate chain was issued by an authority that is not trusted` | Certificado autofirmado | Mantener `TrustServerCertificate=yes` en el DSN |
| `Cannot open database "ProyectoFInalDB"` | Script no ejecutado o base eliminada | Volver a ejecutar `ProyectoFInal.sql` |
| `Permission was denied on the object 'Usuarios'` | Consulta directa no permitida | Usar los procedimientos (`usp_ObtenerUsuario`, `usp_ListarUsuarios`) |
| `Cannot find the symmetric key 'KeyJass'` | Base restaurada sin el certificado | Volver a ejecutar la sección de seguridad del script o restaurar la master key |
| Acentos incorrectos en `sqlcmd` | Página de códigos de consola | Usar `-f 65001` y guardar los archivos en UTF-8 |

## 10. Nota sobre la versión instalada

El proyecto tiene como objetivo **SQL Server 2022**. En el equipo de desarrollo se encontró SQL Server 2025 Developer (17.0.1000.7) con la instancia `SQLEXPRESS`; el script usa sintaxis compatible con 2022 y también funciona en 2025. La validación en vivo quedó bloqueada por permisos del servicio, por lo que se entrega:

- el script oficial validado de forma estática,
- el caso de aceptación y las consultas de evidencia,
- el modo SQLite ejecutable que replica las reglas,
- y las pruebas automatizadas del backend.
