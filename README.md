# ProyectoFInal · Industrias Jass

Sistema de mantenimiento industrial para **Industrias Jass**. Cubre el ciclo completo de una orden de trabajo: apertura, asignación a un técnico activo, documentación de la intervención, consumo de repuestos y cierre, con auditoría, cifrado y control de acceso por perfil.

El proyecto entrega **una aplicación Flask**, un **frontend Tabler** adaptado y un **script único para SQL Server 2022** que se ejecuta desde **SSMS** o `sqlcmd`. Incluye además un modo demostración con SQLite que replica las reglas de negocio y permite ejecutar todo sin instalar SQL Server.

## Inicio rápido con SQL Server y SSMS

Requisitos: SQL Server (2022 o superior), SQL Server Management Studio (SSMS), Python 3.12 o superior y el driver **ODBC Driver 18 for SQL Server**.

### 1. Crear la base (en la PC donde está SQL Server)

```bat
cd /d E:\ProyectoFInal
sqlcmd -S .\JASS -E -C -f 65001 -i database\ProyectoFInal.sql
```

El script es único e idempotente: crea `ProyectoFInalDB`, el esquema `jass`, tablas, vistas, procedimientos, disparadores, seguridad, datos de prueba y al final corre el caso de aceptación, los planes, la verificación y las pruebas de ruptura.

### 2. Configurar `.env`

```ini
JASS_BACKEND=sqlserver
JASS_SQLSERVER_DSN=DRIVER={ODBC Driver 18 for SQL Server};SERVER=192.168.1.100,1433;DATABASE=ProyectoFInalDB;UID=jass_app;PWD=JassApp2026!;TrustServerCertificate=yes;Encrypt=yes
JASS_HOST=0.0.0.0
JASS_PORT=5000
```

Cambia `192.168.1.100` por la IP de la PC donde corre SQL Server.

### 3. Arrancar la aplicación

```bat
cd /d E:\ProyectoFInal
iniciar.bat
```

El arranque crea el entorno virtual si no existe, instala las dependencias, abre el navegador en `http://127.0.0.1:5000` y levanta la aplicación. También se puede iniciar manualmente:

```bat
E:\ProyectoFInal\.venv\Scripts\python.exe E:\ProyectoFInal\app.py
```

### 4. Ver los cambios en SSMS (desde otra PC)

1. Abre **SSMS** en la otra PC.
2. Conéctate con:
   - **Server type:** Database Engine
   - **Server name:** `192.168.1.100,1433` (IP de la PC servidor, puerto 1433)
   - **Authentication:** SQL Server Authentication
   - **Login:** `sa` · **Password:** `Jass2026!Sa`
3. Abre la base `ProyectoFInalDB` → `Tables` → `jass.Ordenes` → clic derecho → **Select Top 1000 Rows**.
4. Haz una operación en la página web (abre una orden, asígnala, etc.) y refresca la consulta en SSMS para ver el cambio.

También puedes usar la cuenta de la aplicación (`jass_app` / `JassApp2026!`), pero tiene permisos limitados: no puede leer `Usuarios` ni las notas cifradas.

### 5. Red y firewall

- En la PC servidor debe existir una regla de entrada para **TCP 1433** (en este equipo ya se creó).
- Ambas PC deben estar en la misma red (Wi-Fi/LAN). Si están en redes distintas, usa VPN o reenvía el puerto **1433** en el router.
- La IP local de esta PC es **192.168.1.100** (compruébala con `ipconfig`; puede cambiar).
- Por seguridad, no expongas el puerto 1433 a internet abierta sin una VPN: es una base con credenciales de demostración.

### Modo demostración con SQLite (opcional)

Si no hay SQL Server disponible, el sistema puede correr con SQLite:

```bat
set JASS_BACKEND=sqlite
iniciar.bat
```

### Cuentas de acceso

Las credenciales de demostración se entregan por separado: no se muestran en la pantalla de inicio ni quedan escritas en el repositorio. El técnico entra con su ID (`TEC-000`), no con un alias como `tecnico1`; administrador y supervisor entran con su correo. Desde la misma pantalla de inicio se puede **crear una cuenta** si el usuario aún no existe en el sistema.

### Llevar el proyecto a otra computadora

**Desde GitHub**

1. Suba el proyecto al repositorio. `.gitignore` ya excluye `.venv/`, `data/*.db`, `data/.secret_key`, `data/.notas.key` y `.env`.
2. En la otra PC instale Git y Python 3.12 o superior.
3. Clone y ejecute:

   ```bat
   git clone <url-del-repositorio> ProyectoFInal
   cd ProyectoFInal
   iniciar.bat
   ```

**Desde una USB**

1. Copie la carpeta completa del proyecto en la USB, salvo `.venv\` (el entorno virtual guarda rutas absolutas de esta PC y no se puede reutilizar en otra).
2. En la otra PC instale Python 3.12 o superior y el **ODBC Driver 18 for SQL Server**, conecte la USB y copie la carpeta al disco local (por ejemplo `E:\ProyectoFInal`).
3. Ajuste `.env` con la IP de la PC donde corre SQL Server.
4. Ejecute `iniciar.bat`: crea el entorno virtual, instala `requirements.txt` y abre `http://127.0.0.1:5000`.

La copia lista para USB (`E:\ProyectoFInal_USB`) ya incluye su `.venv` y un `.env` apuntando al SQL Server de esta PC por IP. En la otra PC también puedes abrir **SSMS** y conectarte a esa misma IP para ver la base en vivo (ver [`docs/guia_sqlserver.md`](docs/guia_sqlserver.md)).

### Permisos por perfil

| Perfil | Puede hacer |
|---|---|
| Administrador | Catálogos (áreas, equipos, técnicos, repuestos), usuarios y permisos, órdenes, reportes, auditoría y **consulta de todas las tablas de la base de datos** |
| Supervisor | Abrir y priorizar órdenes, asignar técnicos, documentar intervenciones, cerrar órdenes, catálogos de consulta, reportes y auditoría |
| Técnico | Ver solo sus órdenes asignadas, reportar fallas, documentar intervenciones, consumir repuestos al cerrar y consultar existencias de repuestos |

La interfaz se adapta a cada rol: el técnico entra directo a **Mis órdenes** (sin pantalla de Inicio) y desde ahí solo tiene **Reportar falla** y **Repuestos** (consulta); el supervisor ve la operación, reportes y auditoría; el administrador agrega usuarios y el editor SQL. El técnico reporta fallas como órdenes `Abierta` para que el supervisor las asigne, pero no puede asignarse trabajo, administrar usuarios ni ver órdenes de otros. Si intenta una operación no permitida recibe **HTTP 403** o una redirección con mensaje, según la ruta.

## Funcionalidad

- **Órdenes de trabajo** con folio generado por secuencia (`OT-AAAA-000001`), prioridad Baja/Media/Alta y flujo `Abierta → Asignada → Cerrada`.
- **Asignación** únicamente a técnicos activos; un equipo no puede tener dos órdenes activas.
- **Cierre documentado**: exige diagnóstico e intervención; descuenta repuestos en una transacción y revierte todo si el stock no alcanza.
- **Inventario** con stock mínimo, consumo histórico y alerta de reposición.
- **Historial de equipos** con todas sus órdenes, fallas y cierres.
- **Reportes**: fallas por área, PIVOT de cierres por área y mes, ranking de equipos con `DENSE_RANK` y equipos recurrentes a 90 días.
- **Auditoría** por entidad (órdenes, intervenciones, notas y repuestos) y **registro de errores** de base de datos.
- **Cifrado**: contraseñas con hash PBKDF2 de Werkzeug; notas técnicas cifradas con AES-256 en SQL Server (clave simétrica y certificado) y con Fernet en el modo demo.
- **Vistas por rol**: menú, tablero y acciones distintos para administrador, supervisor y técnico; las rutas fuera del rol responden HTTP 403.
- **Explorador de base de datos** (`/base-datos`): el administrador consulta todas las tablas en una interfaz sencilla, sin escribir consultas; las cuentas de los empleados se ven en `usuarios` (hash enmascarado) y se administran desde Usuarios.
- **Interfaz** responsiva basada en Tabler, con gráficas SVG estáticas, sin dependencias de compilación ni conexión a internet.

## Caso de aceptación

Con existencia inicial **3** del repuesto `ROD-6205`, dos técnicos cierran simultáneamente órdenes distintas consumiendo **2** unidades cada uno:

1. La primera transacción bloquea la fila con `UPDLOCK`, descuenta 2 y confirma: stock = 1.
2. La segunda espera el bloqueo, encuentra stock insuficiente, revierte **toda** su transacción, registra el error y no deja consumos ni cierre a medias.
3. Resultado final: **stock = 1**, una orden cerrada, la otra sigue `Asignada`.

El caso está automatizado en `tools/smoke_test.py` y en `database/ProyectoFInal.sql`. La prueba local terminó con **40 de 40 comprobaciones correctas**.

## Detalle del modo SQL Server

El script `database/ProyectoFInal.sql` crea la base `ProyectoFInalDB`, el esquema `jass`, 13 tablas, 8 vistas, 18 procedimientos, 6 disparadores, la secuencia de folios, índices, permisos y datos de prueba. En este equipo se ejecuta sobre la instancia `JASS` (SQL Server) y se administra con **SSMS**.

```bat
sqlcmd -S .\JASS -E -C -f 65001 -i E:\ProyectoFInal\database\ProyectoFInal.sql
```

La guía completa (requisitos, SSMS, conexión por IP, verificación, planes de ejecución y solución de problemas) está en [`docs/guia_sqlserver.md`](docs/guia_sqlserver.md).

## Estructura del proyecto

```text
E:\ProyectoFInal\
├─ app.py                     Backend único: configuración, demo SQLite, adaptador SQL Server y rutas Flask
├─ app\
│  ├─ templates\              Vistas Jinja2 (login, registro, tablero, órdenes, catálogos, reportes, auditoría, base de datos)
│  └─ static\                 CSS propio, JS y Tabler local
├─ database\
│  ├─ ProyectoFInal.sql       Script único para SQL Server 2022 (incluye caso de aceptación, planes, verificación y pruebas de ruptura al final)
│  └─ sections\               Fuentes modulares del script (01 a 12)
├─ docs\
│  ├─ informe_tecnico.md      Informe del proyecto
│  ├─ diccionario_datos.md    Diccionario de datos y objetos
│  ├─ guia_sqlserver.md       Instalación y ejecución con SQL Server
│  ├─ evidencias.md           Capturas y resultados de pruebas
│  ├─ pruebas_profesor.md     Guía de ataques contra la base y cuentas
│  ├─ evidencias\             Capturas de la aplicación
│  └─ uml\                    Diagramas UML en PNG, SVG y fuente PlantUML
├─ tools\
│  ├─ smoke_test.py           Pruebas funcionales, permisos y concurrencia
│  ├─ pruebas_ruptura.py      Ataques de ruptura en el modo demo (32/32)
│  ├─ verificar_script_sql.py Verificación estática del script SQL
│  └─ build\                  Partes del backend usadas para generar app.py
├─ data\                      Base demo, claves locales (se crean al ejecutar)
├─ requirements.txt
├─ iniciar.bat / iniciar.ps1
└─ iniciar_sqlserver.bat
```

## Pruebas

```bat
.venv\Scripts\python.exe tools\smoke_test.py
.venv\Scripts\python.exe tools\pruebas_ruptura.py
.venv\Scripts\python.exe tools\verificar_script_sql.py
```

`smoke_test.py` valida inicio de sesión, rechazo de credenciales, apertura y asignación, cifrado y descifrado de notas, permisos del técnico, stock insuficiente, cantidades negativas, caso de aceptación con dos clientes concurrentes, auditoría, cierre sin intervención y reportes. `pruebas_ruptura.py` intenta saltarse las reglas sin usar la página: alias `tecnico1`, cierre directo sin intervención, stock negativo, consumo 0, estado inválido, doble orden activa, cierre tras cerrar sesión y botón Atrás. Resultado: **32 de 32 bloqueadas**. `verificar_script_sql.py` comprueba que el script SQL contenga todos los objetos y reglas exigidos. La guía para el profesor está en [`docs/pruebas_profesor.md`](docs/pruebas_profesor.md).

## Documentación

- [Informe técnico](docs/informe_tecnico.md)
- [Diccionario de datos](docs/diccionario_datos.md)
- [Guía de SQL Server](docs/guia_sqlserver.md)
- [Evidencias](docs/evidencias.md)
- [Pruebas para el profesor](docs/pruebas_profesor.md)
- [Diagramas UML](docs/uml/README.md)
- [Diagramas en draw.io](docs/drawio/)
- [Despliegue, GitHub y copia en USB](docs/despliegue.md)

## Seguridad

- Contraseñas con `pbkdf2:sha256` (Werkzeug), nunca en texto plano.
- Roles de base de datos con `GRANT`/`DENY`; el rol de la aplicación no puede leer usuarios ni notas cifradas directamente.
- Notas técnicas en tabla fragmentada verticalmente y cifradas con AES-256; la lectura pasa por un procedimiento que valida al usuario.
- Contexto de sesión (`sp_set_session_context`) para que los disparadores registren quién hizo cada cambio.
- Consultas parametrizadas, validación de permisos en cada ruta y sesión con cookie `HttpOnly` y `SameSite=Lax`.
- Páginas privadas con `Cache-Control: no-store`: al cerrar sesión, el botón Atrás ya no muestra la página anterior.

## Reproducir la base demo

```bat
reiniciar_demo.bat
iniciar.bat
```

Se elimina `data\jass_demo.db` y se vuelve a crear con los datos de prueba. Las claves locales de cifrado se conservan para no perder notas existentes.

---

**ProyectoFInal** · Industrias Jass · Diciembre 2026


