# Evidencias · ProyectoFInal

Resultados de la aplicación **Industrias Jass** y de las pruebas del modo demostración. Las capturas se tomaron con el servidor local en `http://127.0.0.1:5000`.

## 1. Interfaz

Plantilla adaptada: **Tabler 1.0.0**, servida desde `app/static/vendor/`. No usa CDN ni paso de compilación.

### Inicio de sesión

![Inicio de sesión](evidencias/01_login.jpg)

El administrador y el supervisor entran con correo. El técnico entra con su ID (`TEC-001`, `TEC-002`, etc.), no con un alias. La pantalla de inicio ya no muestra credenciales: se entregan por separado y también permite crear una cuenta nueva.

### Tablero

![Tablero](evidencias/02_tablero.jpg)

Indicadores de órdenes abiertas, asignadas y cerradas del mes, equipos fuera de operación y repuestos en stock bajo. El técnico solo ve sus propias órdenes.

### Órdenes

![Listado de órdenes](evidencias/03_ordenes.jpg)

Bandeja con folio, equipo, área, prioridad, estado y técnico. Arriba de la tabla, botones grandes para filtrar por estado con su cantidad entre paréntesis: Sin asignar (n), Asignada (n), Cerradas (n) y Todas (n). El botón grande **+ Nueva orden** va arriba a la derecha y abre el formulario; el alta queda reservada a administrador y supervisor.

### Detalle, intervención y cierre

![Detalle de orden](evidencias/04_orden_detalle.jpg)

Falla reportada, asignación a un técnico activo, diagnóstico, nota cifrada y consumo de repuestos. El cierre exige diagnóstico y revierte todo si el stock no alcanza.

### Reportes

![Reportes](evidencias/05_reportes.jpg)

Fallas por área, cierres con `PIVOT` por área y mes, ranking con `DENSE_RANK` y equipos con fallas repetidas en 90 días.

### Auditoría

![Auditoría](evidencias/06_auditoria.jpg)

Bitácora de órdenes, intervenciones y repuestos, más el registro de errores de los procedimientos. El técnico no entra a esta pantalla.

### Técnicos

![Técnicos](evidencias/07_tecnicos.jpg)

Cada técnico muestra su ID de acceso `TEC-####`, su correo de contacto, especialidad, estado y conteo de órdenes. El correo ya no es la credencial del técnico.

### Repuestos

![Repuestos](evidencias/08_repuestos.jpg)

La tabla usa **Clave** y, en lugar del botón Editar, cada fila trae cantidad más **Agregar** y **Quitar**. Solo el administrador o el supervisor mueven existencias; quitar más piezas de las que hay no deja el stock negativo y todo queda auditado.

### Mis órdenes del técnico

![Mis órdenes](evidencias/10_mis_ordenes.jpg)

Al iniciar sesión, el técnico entra directo a **Mis órdenes** (sin pantalla de Inicio). Sus órdenes aparecen agrupadas en **Por atender** y **Cerradas**. En las asignadas puede abrir **Registrar reparación** o **Ver orden**; en las cerradas, solo ver el detalle. Desde el menú superior solo tiene Mis órdenes, Reportar falla y Repuestos (consulta).

### Registrar reparación

![Registrar reparación](evidencias/11_registrar_reparacion.jpg)

Formulario simple: qué tenía el equipo, notas opcionales, piezas usadas y la casilla para cerrar la orden al guardar. Los textos se guardan cifrados y, si el stock no alcanza, no se guarda nada.

## 2. Pruebas del backend

Comando:

```bat
E:\ProyectoFInal\.venv\Scripts\python.exe E:\ProyectoFInal\tools\smoke_test.py
```

La prueba crea `data\smoke_test.db`, recorre el flujo con clientes HTTP y lo borra al terminar. Resultado: **40 de 40**.

| Comprobación | Resultado |
|---|---|
| Login administrador | OK |
| Login rechaza clave incorrecta | OK |
| Abrir orden con folio y secuencia | OK |
| Asignar técnico cambia estado a Asignada | OK |
| Notas se guardan cifradas | OK |
| Notas se descifran con la clave | OK |
| Login técnico | OK |
| Técnico no accede a usuarios | OK |
| Técnico no abre órdenes por la ruta general | OK |
| Técnico ve Reportar falla | OK |
| Técnico reporta una falla y queda Abierta | OK |
| Técnico ve Mis órdenes agrupadas | OK |
| Técnico sí consulta repuestos | OK |
| Técnico no ve órdenes ajenas | OK |
| Stock insuficiente revierte el cierre | OK |
| Cantidad negativa se rechaza | OK |
| Caso de aceptación: stock final = 1 | OK |
| Caso de aceptación: una orden cerrada y otra revertida | OK |
| Caso de aceptación: error de stock registrado | OK |
| Disparadores de auditoría activos | OK |
| Disparador impide cierre sin intervención | OK |
| Técnico no puede desactivar técnicos | OK |
| Reporte por área devuelve filas | OK |
| PIVOT de cierres devuelve filas | OK |
| Ranking con DENSE_RANK devuelve filas | OK |

El caso de aceptación usa dos hilos (Lidia y Alejandro). Cada uno intenta consumir 2 unidades de `ROD-6205` cuando hay 3. Una transacción confirma y la otra se revierte completa. Stock final: **1**.

### Pruebas de ruptura

```bat
E:\ProyectoFInal\.venv\Scripts\python.exe E:\ProyectoFInal\tools\pruebas_ruptura.py
sqlcmd -S .\JASS -E -C -f 65001 -i database\ProyectoFInal.sql
```

Resultado local: **32 de 32 bloqueadas**. En SQL Server (instancia `JASS`): **15 de 15 bloqueadas**, `Vulnerables = 0`. Intenta entrar con `tecnico1` y `tecnico2` (deben fallar; el ID correcto es `TEC-###`), cerrar una orden con un `UPDATE` directo, bajar la existencia a -5, consumir 0, inventar un estado, abrir una segunda orden activa del mismo equipo, escalar privilegios desde el registro de cuentas, cerrar una orden ajena y volver con el botón Atrás después de cerrar sesión. La guía completa está en [pruebas_profesor.md](pruebas_profesor.md).

## 3. Verificación del script SQL Server

Comando:

```bat
E:\ProyectoFInal\.venv\Scripts\python.exe E:\ProyectoFInal\tools\verificar_script_sql.py
```

Resultado: **19 de 19**. Revisa base y esquema, las siete entidades, usuarios, notas fragmentadas, secuencia de folios, auditoría, flujo de estados, cierre documentado, consumo positivo, concurrencia, `TRY/CATCH`, reportes, AES-256, permisos, índices, datos de prueba, contexto de sesión, hash de contraseñas y vistas con `JOIN`.

Ejecución real en SQL Server (instancia `JASS`, SSMS/sqlcmd):

```bat
sqlcmd -S .\JASS -E -C -f 65001 -i E:\ProyectoFInal\database\ProyectoFInal.sql
```

Todo va en ese solo archivo: al final corren el caso de aceptación (sección 14), los planes (15), la verificación (16) y las pruebas de ruptura (17). La salida completa quedó en `docs\evidencias\ejecucion_sqlserver.txt`.

El caso de aceptación en SQL Server deja `ROD-6205` en **1**, la orden de Lidia en `Cerrada` y la de Alejandro en `Asignada`, con el error 50013 en `jass.Errores`.

## 4. SQL Server en vivo

La instancia original `MSSQL$SQLEXPRESS` no arrancaba por permisos. Se instaló y configuró una instancia nueva **JASS** (SQL Server, datos en `E:\SQLServer2025`, puerto TCP **1433**, autenticación mixta) y la base `ProyectoFInalDB` se creó ejecutando el script único.

- **SSMS** instalado en `E:\SSMS` (`E:\SSMS\Common7\IDE\SSMS.exe`).
- Conexión desde otra PC: servidor **`192.168.1.100,1433`**, autenticación SQL, usuario **`sa`** / `Jass2026!Sa`.
- La aplicación web corre contra esa base (`http://127.0.0.1:5000`, también accesible por IP en la red local) y una orden creada desde la página se comprobó con una consulta directa en la base.

La guía está en [guia_sqlserver.md](guia_sqlserver.md).
