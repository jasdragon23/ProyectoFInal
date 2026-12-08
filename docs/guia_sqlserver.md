# Guía de SQL Server y SSMS

Esta guía describe el modo principal del proyecto: **SQL Server + SSMS**. La aplicación también puede correr con el modo demostración SQLite (ver `README.md`).

## 1. Requisitos

| Componente | Versión / nota |
|---|---|
| Windows | 10 u 11 |
| SQL Server | 2022 o superior (en este equipo: instancia `JASS`) |
| SQL Server Management Studio (SSMS) | Para administrar la base y ver los datos |
| ODBC Driver 18 for SQL Server | Necesario para `pyodbc` |
| Python | 3.12 o superior |
| `sqlcmd` | Opcional; viene con las herramientas de SQL Server |

SSMS se descarga gratis en <https://aka.ms/ssms>. Es un cliente: puede instalarse en la PC del profesor aunque SQL Server esté en otra PC.

## 2. Arrancar el servicio de SQL Server

En la PC donde está instalado SQL Server:

```powershell
Get-Service 'MSSQL$JASS'
Start-Service 'MSSQL$JASS'
```

También puedes usar `services.msc` → **SQL Server (JASS)** → Iniciar. Si aparece «Acceso denegado», abre PowerShell **como administrador**.

## 3. Habilitar TCP en el puerto 1433

En este equipo ya está configurado (puerto fijo **1433**, autenticación mixta). Para otra instalación:

1. SQL Server Configuration Manager → **SQL Server Network Configuration** → Protocols for la instancia.
2. **TCP/IP** → Enable.
3. Doble clic en TCP/IP → pestaña **IP Addresses** → **IPAll** → *TCP Port* = `1433`, *TCP Dynamic Ports* vacío.
4. Reinicia el servicio de SQL Server.

## 4. Crear la base y los objetos

Puedes hacerlo desde SSMS o con `sqlcmd`:

**SSMS**

1. Conéctate a `.\JASS` (autenticación de Windows) o a `192.168.1.100,1433` con `sa`.
2. Archivo → Abrir → Archivo… → `E:\ProyectoFInal\database\ProyectoFInal.sql`.
3. Ejecutar con **F5**.

**Consola**

```powershell
cd E:\ProyectoFInal
sqlcmd -S .\JASS -E -C -f 65001 -i database\ProyectoFInal.sql
```

El script es idempotente: elimina y vuelve a crear tablas, vistas, procedimientos, disparadores, secuencia, índices, claves, permisos y datos de prueba. Al final ejecuta el caso de aceptación, los planes, la verificación y las pruebas de ruptura.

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

Comprueba la carga:

```powershell
sqlcmd -S .\JASS -E -C -d ProyectoFInalDB -Q "SELECT COUNT(*) AS Ordenes FROM jass.Ordenes; SELECT COUNT(*) AS Repuestos FROM jass.Repuestos;"
```

## 5. Conectarse desde otra PC (por IP)

En SSMS de la otra PC:

| Campo | Valor |
|---|---|
| Server type | Database Engine |
| Server name | `192.168.1.100,1433` |
| Authentication | SQL Server Authentication |
| Login / Password | `sa` / `Jass2026!Sa` (administrador) |

También existe la cuenta de la aplicación: `jass_app` / `JassApp2026!`, pero tiene permisos limitados (no puede leer `Usuarios` ni las notas cifradas directamente).

> `192.168.1.100` es la IP de esta PC. Compruébala con `ipconfig`; si cambia, usa la nueva.

**Firewall**: debe permitir TCP 1433. En este equipo ya se creó la regla:

```powershell
New-NetFirewallRule -DisplayName "ProyectoFInal SQL 1433" -Direction Inbound -LocalPort 1433 -Protocol TCP -Action Allow
```

**Fuera de la red local**: reenvía el puerto 1433 en el router hacia esta PC o usa una VPN. No dejes el puerto abierto a internet sin VPN.

### Mantener estables la IP y el puerto

**Puerto 1433**: ya está fijo en la configuración de SQL Server (`IPAll` → TCP Port = 1433, TCP Dynamic Ports vacío). Compruébalo desde SSMS:

```sql
SELECT local_net_address, local_tcp_port
FROM sys.dm_exec_connections
WHERE session_id = @@SPID;
```

No cambies TCP/IP a puerto dinámico y evita iniciar otra instancia de SQL Server que quiera usar 1433.

**IP local** (`192.168.1.100`): por DHCP puede cambiar al reiniciar el router. Dos formas de fijarla:

1. **Reserva DHCP en el router (recomendada)**: entra a `http://192.168.1.1`, busca la MAC de la PC (`ipconfig /all`) y asígnale siempre la misma IP. No hay que tocar Windows.
2. **IP estática en Windows**: Configuración → Red e Internet → Ethernet → Asignación de IP → Manual:
   - IPv4: `192.168.1.100`
   - Máscara: `255.255.255.0`
   - Puerta de enlace: `192.168.1.1`
   - DNS: `8.8.8.8`, `8.8.4.4`

   Elige una IP fuera del rango DHCP del router para no chocar con otro equipo.

**IP pública** (si otra PC entra desde otra red): el proveedor puede cambiarla; usa un DNS dinámico (DuckDNS, No-IP) y reenvía el puerto 1433 en el router. Para la misma red local no hace falta.

## 6. Ver cómo cambian los datos en SSMS

1. En SSMS, abre `ProyectoFInalDB` → **Tables** → clic derecho en `jass.Ordenes` → **Select Top 1000 Rows**.
2. Haz una operación en la web (abre una orden, asigna un técnico, registra una reparación…).
3. En SSMS presiona **Execute** de nuevo (F5) y verás el cambio.

Consulta útil:

```sql
SELECT TOP 20 IdOrden, Folio, Estado, IdTecnico, DescripcionFalla, FechaCierre
FROM jass.Ordenes
ORDER BY IdOrden DESC;
```

Las bitácoras de lo que hizo la web están en `jass.AuditoriaOrdenes`, `jass.AuditoriaIntervenciones`, `jass.AuditoriaRepuestos` y `jass.Errores`.

## 7. Configurar la aplicación

Crea `E:\ProyectoFInal\.env` (o cópialo de `.env.example`):

```ini
JASS_BACKEND=sqlserver
JASS_SQLSERVER_DSN=DRIVER={ODBC Driver 18 for SQL Server};SERVER=192.168.1.100,1433;DATABASE=ProyectoFInalDB;UID=jass_app;PWD=JassApp2026!;TrustServerCertificate=yes;Encrypt=yes
JASS_HOST=0.0.0.0
JASS_PORT=5000
```

`JASS_HOST=0.0.0.0` permite que la web se abra desde otra PC; usa `127.0.0.1` si solo será local.

## 8. Arrancar

```powershell
cd E:\ProyectoFInal
iniciar.bat
```

o manualmente:

```powershell
.\.venv\Scripts\python.exe app.py
```

El indicador inferior izquierdo debe mostrar **SQL Server**. Si muestra **SQLite demo**, revisa `JASS_BACKEND` y el DSN.

## 9. Modelo de permisos

| Principal | Permisos |
|---|---|
| `jass_app` | Miembro de `jass_app_role`; conexión de la aplicación |
| `jass_app_role` | `SELECT` en vistas y catálogos, `EXECUTE` en el esquema `jass` |
| `jass_app_role` | `DENY SELECT` en `jass.Usuarios` y `jass.IntervencionesNotas` |
| `dbo` | Propietario de los objetos; los procedimientos acceden a las tablas mediante encadenamiento de propiedad |

El inicio de sesión usa `usp_ObtenerUsuario`; la lectura de notas usa `usp_LeerIntervencion`, que valida que el técnico sea el dueño de la orden.

## 10. Verificación, caso de aceptación y pruebas

Todo está al final del script único (secciones 14 a 17). Si lo ejecutaste completo, en la salida de SSMS verás:

- **Caso de aceptación**: `ROD-6205` queda en **1**, una orden `Cerrada` y otra `Asignada`, con el error 50013 en `jass.Errores`.
- **Planes de ejecución**: comparación antes/después del índice.
- **Verificación**: conteos, stock, notas cifradas, `DENSE_RANK`, `PIVOT`, etc.
- **Pruebas de ruptura**: todas deben salir **BLOQUEADO** y `Vulnerables = 0`.

Para repetir solo las pruebas, vuelve a ejecutar el script completo; es idempotente.

## 11. Reejecutar o reiniciar la base

```powershell
sqlcmd -S .\JASS -E -C -Q "ALTER DATABASE ProyectoFInalDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE ProyectoFInalDB;"
sqlcmd -S .\JASS -E -C -f 65001 -i database\ProyectoFInal.sql
```

## 12. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Acceso denegado` al iniciar el servicio | Cuenta sin permisos efectivos o UAC filtrado | Ejecutar como administrador real o usar otra cuenta con permisos |
| No aparece la instancia en SSMS | Servicio detenido o TCP deshabilitado | Iniciar el servicio y verificar TCP 1433 |
| `Data source name not found` | Falta ODBC Driver 18 | Instalar «ODBC Driver 18 for SQL Server» |
| `Login failed for user 'jass_app'` | Login no creado o contraseña distinta | Ejecutar el script como `sysadmin` |
| `The certificate chain was issued by an authority that is not trusted` | Certificado autofirmado | Mantener `TrustServerCertificate=yes` en el DSN |
| `Cannot open database "ProyectoFInalDB"` | Script no ejecutado o base eliminada | Volver a ejecutar `ProyectoFInal.sql` |
| `Permission was denied on the object 'Usuarios'` | Consulta directa no permitida | Usar los procedimientos (`usp_ObtenerUsuario`, `usp_ListarUsuarios`) |
| `Cannot find the symmetric key 'KeyJass'` | Base restaurada sin el certificado | Volver a ejecutar la sección de seguridad del script |
| Acentos incorrectos en `sqlcmd` | Página de códigos de consola | Usar `-f 65001` y archivos en UTF-8 |

## 13. Nota sobre la versión instalada

El proyecto tiene como objetivo **SQL Server 2022**. En este equipo está instalado SQL Server 2025 Developer (17.0) con la instancia `JASS`; el script usa sintaxis compatible con 2022 y funciona en ambas versiones. La base se creó y se ejecutaron todas las pruebas en vivo desde aquí.
