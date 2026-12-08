# Informe técnico · ProyectoFInal

**Empresa:** Industrias Jass
**Sistema:** Mantenimiento industrial
**Base de datos:** `ProyectoFInalDB` · esquema `jass`
**Motor objetivo:** SQL Server 2022
**Aplicación:** Flask 3 + Jinja2 + Tabler
**Fecha:** diciembre de 2026

---

## 1. Resumen ejecutivo

Se desarrolló un sistema web para administrar el mantenimiento industrial de Industrias Jass. La solución permite registrar equipos y repuestos, abrir órdenes de trabajo, asignarlas únicamente a técnicos activos, documentar intervenciones, consumir repuestos y cerrar la orden con validaciones de negocio. Cada cambio relevante queda auditado y las notas técnicas se almacenan cifradas.

La entrega incluye:

- Aplicación Flask ejecutable en modo demostración con SQLite.
- Script único para SQL Server 2022 con 13 tablas, 8 vistas, 18 procedimientos, 6 disparadores, secuencia de folios, índices, permisos, cifrado AES-256 y datos de prueba.
- Frontend adaptado de Tabler, servido localmente y sin paso de compilación.
- Caso de aceptación de concurrencia de stock y pruebas automatizadas.
- Diagramas UML, evidencias, guía de instalación y presentación.

El modo demostración se validó con **40 de 40 comprobaciones** funcionales y de concurrencia. El script de SQL Server se validó con **19 de 19 comprobaciones** estáticas de objetos y reglas, y además se ejecutó en vivo sobre la instancia **JASS** de SQL Server: la base `ProyectoFInalDB` se creó completa y las **15 pruebas de ruptura** salieron bloqueadas (`Vulnerables = 0`). La aplicación web quedó conectada a esa base por IP y los cambios hechos desde la página se comprobaron directamente en la base.

## 2. Introducción

### 2.1 Situación planteada

Industrias Jass necesita controlar el mantenimiento de sus equipos. El proceso actual carece de trazabilidad: las fallas se reportan por distintos medios, no siempre se asigna un responsable, los repuestos se descuentan sin control y no existe evidencia de qué técnico intervino cada equipo.

### 2.2 Objetivo general

Construir un sistema de mantenimiento industrial que registre el ciclo completo de una orden de trabajo, controle el inventario de repuestos y garantice la trazabilidad mediante auditoría, roles y cifrado.

### 2.3 Objetivos específicos

1. Modelar áreas, equipos, técnicos, órdenes, intervenciones, repuestos y consumos.
2. Implementar el flujo `Abierta → Asignada → Cerrada` con reglas de negocio en la base de datos.
3. Proteger el stock ante consumos concurrentes.
4. Auditar las operaciones y registrar errores de base de datos.
5. Cifrar las notas técnicas y proteger las contraseñas con hash.
6. Ofrecer reportes operativos por área, mes y equipo.
7. Entregar una interfaz sencilla, sin manual de uso.

## 3. Alcance

### 3.1 Incluido

- Catálogos de áreas, equipos, técnicos y repuestos.
- Usuarios con tres perfiles: Administrador, Supervisor y Técnico.
- Apertura, priorización, asignación, intervención y cierre de órdenes.
- Consumos de repuestos con control transaccional de existencias.
- Historial por equipo y consulta de notas cifradas.
- Reportes con agregación, `PIVOT`, `CASE` y `DENSE_RANK`.
- Auditoría por entidad y bitácora de errores.
- Datos de prueba y credenciales de demostración.

### 3.2 Fuera de alcance

- Compras, proveedores y facturación.
- Notificaciones por correo o mensajería.
- Aplicación móvil nativa.
- Firma electrónica o adjuntos binarios.
- Integración con sensores o SCADA.

## 4. Arquitectura

La solución sigue una arquitectura de tres capas:

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Presentación | HTML5, CSS Tabler, JavaScript local | Interfaz responsiva y formularios |
| Aplicación | Flask, Jinja2, Werkzeug | Rutas, sesión, permisos, validación y renderizado |
| Datos | SQL Server 2022 (oficial) / SQLite (demo) | Persistencia, reglas, auditoría, cifrado y reportes |

El backend es un solo archivo `app.py`, organizado por secciones numeradas. El adaptador de datos selecciona SQL Server o SQLite según `JASS_BACKEND`. La aplicación se comunica con SQL Server mediante `pyodbc` y propaga el usuario a los disparadores con `sp_set_session_context`.

![Arquitectura](uml/Arquitectura.png)

Los diagramas completos están en [`docs/uml/`](uml/README.md).

## 5. Modelo de datos

### 5.1 Entidades principales

| Entidad | Propósito |
|---|---|
| `Areas` | Clasificación de equipos |
| `Equipos` | Activos físicos y su estado |
| `Tecnicos` | Personal que atiende órdenes |
| `Usuarios` | Cuentas, perfil y vínculo con técnico |
| `Ordenes` | Solicitud de mantenimiento y su ciclo de vida |
| `Intervenciones` | Trabajo documentado sobre una orden |
| `IntervencionesNotas` | Diagnóstico y nota cifrada (fragmentación vertical) |
| `Repuestos` | Inventario y stock mínimo |
| `Consumos` | Repuestos usados por intervención |
| `AuditoriaOrdenes` | Bitácora de órdenes |
| `AuditoriaIntervenciones` | Bitácora de intervenciones |
| `AuditoriaRepuestos` | Bitácora de inventario |
| `Errores` | Errores controlados de los procedimientos |

### 5.2 Relaciones

- Un área tiene muchos equipos.
- Un equipo tiene muchas órdenes, pero **solo una activa** a la vez.
- Un técnico tiene muchas órdenes e intervenciones.
- Una orden tiene muchas intervenciones.
- Una intervención tiene una nota cifrada y muchos consumos.
- Un repuesto tiene muchos consumos.

La relación crítica `Ordenes(IdEquipo)` está protegida por un índice único filtrado:

```sql
CREATE UNIQUE INDEX UX_Ordenes_ActivaPorEquipo
ON jass.Ordenes(IdEquipo)
WHERE Estado <> 'Cerrada';
```

### 5.3 Fragmentación vertical

Las notas técnicas se separaron de `Intervenciones` en `IntervencionesNotas`. El objetivo es doble:

1. Evitar que las consultas operativas carguen columnas cifradas pesadas.
2. Aplicar `DENY SELECT` a la tabla de notas y obligar a leerlas mediante `usp_LeerIntervencion`, que valida el perfil y la propiedad de la orden.

### 5.4 Integridad

- Claves primarias `IDENTITY`.
- Claves foráneas con integridad referencial.
- Restricciones `CHECK` para estados, prioridades, cantidades y stock no negativo.
- Restricción de cierre coherente: `Estado = 'Cerrada'` exige `FechaCierre`; en cualquier otro estado debe ser nula.
- Unicidad de folio, correo, código de equipo, clave de repuesto y par intervención/repuesto.

![Modelo de clases](uml/Clases.png)

## 6. Lógica de negocio

### 6.1 Flujo de la orden

![Estados de la orden](uml/EstadosOrden.png)

1. **Abierta:** la crea un administrador o supervisor. Se genera el folio con `NEXT VALUE FOR jass.seqFolio`.
2. **Asignada:** solo un administrador o supervisor asigna un técnico **activo**. La orden queda vinculada a ese técnico.
3. **Cerrada:** solo el técnico asignado (o un perfil autorizado) puede cerrar. Se exige diagnóstico, se registra la intervención, se descuentan los consumos y se actualiza la fecha de cierre.

### 6.2 Procedimientos almacenados

| Grupo | Procedimientos |
|---|---|
| Usuarios | `usp_ObtenerUsuario`, `usp_ListarUsuarios`, `usp_GuardarUsuario`, `usp_RegistrarCuenta` |
| Catálogos | `usp_GuardarArea`, `usp_GuardarEquipo`, `usp_GuardarTecnico`, `usp_GuardarRepuesto`, `usp_AjustarRepuesto` |
| Órdenes | `usp_AbrirOrden`, `usp_AsignarTecnico`, `usp_RegistrarIntervencion`, `usp_CerrarOrden` |
| Notas | `usp_LeerIntervencion` |
| Reportes | `usp_Dashboard`, `usp_ReporteFallasPorArea`, `usp_CierresPorAreaMes`, `usp_EquiposRecurrentes` |

Cada procedimiento de escritura valida el perfil, usa `BEGIN TRY`/`BEGIN CATCH`, revierte la transacción y registra el error en `jass.Errores` antes de relanzarlo con `THROW`.

### 6.3 Disparadores

| Disparador | Función |
|---|---|
| `trg_Ordenes_Auditoria` | Bitácora de altas, cambios y bajas de órdenes |
| `trg_Ordenes_EstadoEquipo` | Marca el equipo como `Averiado` si tiene una orden activa |
| `trg_Ordenes_CierreDocumentado` | Revierte el cierre si no hay intervención documentada |
| `trg_Intervenciones_Auditoria` | Bitácora de intervenciones |
| `trg_Notas_Auditoria` | Bitácora de notas sin exponer su contenido |
| `trg_Repuestos_Auditoria` | Bitácora de cambios de inventario |

El disparador de cierre documentado protege incluso ante un `UPDATE` directo, no solo ante la aplicación:

```sql
IF EXISTS (
    SELECT 1 FROM inserted i
    LEFT JOIN deleted d ON d.IdOrden = i.IdOrden
    WHERE i.Estado = 'Cerrada'
      AND ISNULL(d.Estado, '') <> 'Cerrada'
      AND NOT EXISTS (
          SELECT 1 FROM jass.Intervenciones iv
          INNER JOIN jass.IntervencionesNotas n
              ON n.IdIntervencion = iv.IdIntervencion
          WHERE iv.IdOrden = i.IdOrden
      )
)
BEGIN
    ROLLBACK TRANSACTION;
    THROW 50020, N'La orden requiere una intervencion documentada antes del cierre.', 1;
END
```

### 6.4 Reglas implementadas

| Regla | Implementación |
|---|---|
| Solo técnicos activos reciben órdenes | Validación en `usp_AsignarTecnico` y en la interfaz |
| Cierre con intervención documentada | Procedimiento + disparador `trg_Ordenes_CierreDocumentado` |
| Consumos positivos | `CHECK (Cantidad > 0)` + validación del JSON en `usp_CerrarOrden` |
| Stock nunca negativo | `CHECK (Existencia >= 0)` + `UPDATE ... WHERE Existencia >= @Cantidad` |
| Una orden activa por equipo | Índice único filtrado + validación en `usp_AbrirOrden` |
| Técnico solo opera sus órdenes | Validación de perfil y `IdTecnico` en procedimientos y rutas |
| Solo administrador modifica catálogos y usuarios | Validación en procedimientos + decorador `@solo(1)` |
| No desactivar técnico con órdenes activas | Validación en `usp_GuardarTecnico` |

## 7. Concurrencia y caso de aceptación

### 7.1 Escenario

- Stock inicial de `ROD-6205`: **3**.
- Dos técnicos cierran órdenes distintas y cada uno consume **2** unidades.
- Ambos intentan descontar al mismo tiempo.

### 7.2 Mecanismo

`usp_CerrarOrden` ejecuta todo el cierre en una transacción:

1. Valida perfil, propiedad de la orden y diagnóstico.
2. Inserta la intervención y su nota cifrada.
3. Recorre los consumos y ejecuta un `UPDATE` condicional con bloqueo:

```sql
UPDATE jass.Repuestos WITH (UPDLOCK, ROWLOCK)
SET Existencia = Existencia - @Cantidad
WHERE IdRepuesto = @IdRepuesto
  AND Existencia >= @Cantidad;

IF @@ROWCOUNT = 0
    THROW 50013, N'Stock insuficiente...', 1;
```

4. Si el stock no alcanza, el `CATCH` revierte toda la transacción, registra el error y relanza.
5. Si todo es correcto, inserta el consumo y cierra la orden.

`UPDLOCK` impide que dos transacciones lean y actualicen la misma fila a la vez. La segunda espera, vuelve a evaluar la condición y falla si ya no hay existencias. El `ROLLBACK` elimina también la intervención y la nota que se hubieran insertado antes del descuento, por lo que no quedan cierres parciales.

![Secuencia del caso de aceptación](uml/SecuenciaCierre.png)

### 7.3 Resultado esperado y obtenido

| Elemento | Resultado |
|---|---|
| Stock final | **1** |
| Orden de Lidia | `Cerrada` |
| Orden de Alejandro | `Asignada` (revertida) |
| Error registrado | `Stock insuficiente para el repuesto 1...` |
| Consumos | Solo los 2 de la operación confirmada |

En el modo demostración, la prueba se ejecutó con dos hilos y dos clientes HTTP reales. El resultado fue:

```text
OK | Caso de aceptación: stock final = 1
OK | Caso de aceptación: una orden cerrada y otra revertida
OK | Caso de aceptación: error de stock registrado
```

El script `database/ProyectoFInal.sql` reproduce el mismo escenario en SQL Server con Lidia y Alejandro, dejando la segunda operación en el registro de errores.

## 8. Seguridad

### 8.1 Autenticación y sesión

- Contraseñas almacenadas con `pbkdf2:sha256` de Werkzeug (1.000.000 de iteraciones), nunca en texto plano.
- Sesión Flask con cookie `HttpOnly` y `SameSite=Lax`.
- Validación de usuario activo en cada inicio de sesión.
- Cierre de sesión con limpieza completa del objeto `session`.

### 8.2 Autorización

| Perfil | Alcance |
|---|---|
| Administrador (1) | Catálogos, usuarios, órdenes, reportes y auditoría |
| Supervisor (2) | Órdenes, asignación, cierre, reportes y auditoría |
| Técnico (3) | Entra directo a Mis órdenes; Reportar falla y consulta de Repuestos; intervenciones, consumos y cierre solo en sus órdenes asignadas |

La autorización se aplica en dos niveles: rutas Flask (`@login_requerido`, `@solo`) y procedimientos almacenados (validación de `IdPerfil` e `IdTecnico`). Así, una llamada directa a la base tampoco puede saltarse las reglas.

### 8.3 Cifrado de notas

En SQL Server:

```sql
CREATE MASTER KEY ENCRYPTION BY PASSWORD = '...';
CREATE CERTIFICATE CertJass WITH SUBJECT = '...';
CREATE SYMMETRIC KEY KeyJass WITH ALGORITHM = AES_256
ENCRYPTION BY CERTIFICATE CertJass;

OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;
INSERT jass.IntervencionesNotas (IdIntervencion, Diagnostico, NotaTecnica)
VALUES (@Id, ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Diagnostico),
        ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Nota));
CLOSE SYMMETRIC KEY KeyJass;
```

La lectura usa `DECRYPTBYKEY` dentro de `usp_LeerIntervencion`, previa validación del usuario. El rol de la aplicación tiene `DENY SELECT` sobre la tabla de notas y sobre `Usuarios`; solo puede acceder mediante procedimientos.

En el modo demo se usa `cryptography.Fernet` con una clave local persistida en `data/.notas.key`. El objetivo es que el comportamiento funcional sea equivalente sin depender de SQL Server.

### 8.4 Auditoría

Los disparadores toman el usuario de `SESSION_CONTEXT(N'jass_usuario')`. La aplicación lo establece con `sp_set_session_context` al abrir cada conexión. Cada registro de auditoría guarda entidad, id, operación, fecha, usuario y valores anteriores/nuevos. Los errores guardan procedimiento, código, mensaje, usuario y orden.

## 9. Reportes y análisis

| Reporte | Técnica |
|---|---|
| Fallas por área | `LEFT JOIN`, `COUNT`, `SUM(CASE ...)`, `AVG` de días de cierre |
| Cierres por área y mes | `PIVOT` sobre los nombres de área y `CONVERT(CHAR(7), FechaCierre, 120)` |
| Ranking de equipos | `DENSE_RANK() OVER (ORDER BY COUNT(...) DESC)` |
| Equipos recurrentes | `HAVING COUNT(...) >= 2` en los últimos 90 días |
| Prioridad legible | `CASE Prioridad WHEN 1 THEN 'Baja' ...` |
| Historial | Vistas con `JOIN` a equipos, áreas, técnicos e intervenciones |

El tablero muestra indicadores filtrados por perfil: un técnico solo ve sus órdenes abiertas, asignadas y cerradas del mes.

## 10. Frontend

La interfaz adapta **Tabler 1.0.0**, servido localmente desde `app/static/vendor/`. No requiere Node, npm ni compilación.

| Pantalla | Contenido |
|---|---|
| Inicio de sesión | Acceso y cuentas de demostración |
| Tablero | Indicadores, órdenes recientes y repuestos por reponer |
| Órdenes | Filtros por estado, área y texto; apertura de órdenes |
| Detalle de orden | Datos, falla, asignación, intervención, cierre con consumos e historial |
| Equipos | Catálogo, estado e historial |
| Técnicos | Catálogo con ID de acceso `TEC-####`, especialidad y órdenes activas |
| Repuestos | Inventario, consumo histórico y alerta de stock |
| Áreas | Catálogo |
| Usuarios | Alta/edición, perfil, técnico ligado y estado |
| Reportes | Cuatro reportes analíticos |
| Auditoría | Bitácora y errores |

La navegación se adapta al perfil: al iniciar sesión el técnico entra directo a Mis órdenes (sin sección de Inicio) y solo ve Mis órdenes, Reportar falla y Repuestos de consulta; no ve usuarios, reportes ni auditoría. Los formularios usan confirmación en cierres y bloqueo del botón para evitar dobles envíos. Las capturas están en [`docs/evidencias.md`](evidencias.md).

## 11. Pruebas y evidencias

### 11.1 Pruebas funcionales

`tools/smoke_test.py` levanta una base demo limpia y prueba:

1. Inicio de sesión correcto e incorrecto.
2. Apertura de orden con folio y secuencia.
3. Asignación y cambio de estado.
4. Cifrado y descifrado de notas.
5. Permisos del técnico (usuarios, apertura y órdenes ajenas).
6. Stock insuficiente y reversión.
7. Cantidad negativa.
8. Caso de aceptación con dos hilos.
9. Auditoría.
10. Cierre sin intervención bloqueado por disparador.
11. Reportes por área, `PIVOT` y `DENSE_RANK`.

Resultado: **40/40**.

Además, `tools/pruebas_ruptura.py` intenta romper las reglas sin usar el flujo normal: alias `tecnico1`, cierre directo sin intervención, existencia negativa, consumo 0, estado inválido, doble orden activa, orden ajena y regreso con el botón Atrás tras cerrar sesión. Resultado: **32/32 bloqueadas**. En SQL Server el equivalente es `database/ProyectoFInal.sql`, pensado para que el profesor se conecte directo a `ProyectoFInalDB` y ataque bloqueado tras bloqueado.

### 11.2 Verificación del script SQL

`tools/verificar_script_sql.py` comprueba la presencia y coherencia de:

- Base, esquema y siete entidades.
- Tablas de usuarios, notas y auditorías.
- Secuencia y folios.
- Seis disparadores.
- Procedimientos de apertura, asignación, intervención y cierre.
- Cierre documentado, consumo positivo y concurrencia.
- `TRY/CATCH`, `ROLLBACK`, `THROW` y registro de errores.
- `PIVOT`, `DENSE_RANK`, `CASE` y vistas.
- Master key, certificado, AES-256 y `ENCRYPTBYKEY`/`DECRYPTBYKEY`.
- Permisos y `DENY`.
- Índices y datos de prueba.
- Propagación de `SESSION_CONTEXT`.

Resultado: **19/19**.

### 11.3 Validación en vivo en SQL Server

La instancia original `MSSQL$SQLEXPRESS` no pudo iniciarse por permisos del servicio. Se instaló y configuró una instancia nueva llamada **JASS** sobre SQL Server, con datos en `E:\SQLServer2025`, puerto TCP **1433** y autenticación mixta.

Con esa instancia:

- `database\ProyectoFInal.sql` se ejecutó completo sin errores.
- Las 15 pruebas de ruptura salieron **BLOQUEADO** (`Vulnerables = 0`).
- La aplicación web se conectó a `ProyectoFInalDB` y una orden creada desde la página se verificó con una consulta directa en la base.
- Desde otra PC se puede abrir SSMS con el servidor `192.168.1.100,1433` y la cuenta `sa`.

El detalle de la conexión está en [`guia_sqlserver.md`](guia_sqlserver.md).

## 12. Instalación y ejecución

### SQL Server + SSMS (modo principal)

```bat
sqlcmd -S .\JASS -E -C -f 65001 -i database\ProyectoFInal.sql
```

Configurar `.env` con `JASS_BACKEND=sqlserver` y el DSN apuntando a la IP del servidor (`192.168.1.100,1433`), y ejecutar `iniciar.bat`. Desde otra PC se abre SSMS con el servidor `192.168.1.100,1433` y la cuenta `sa`. Los detalles están en [`guia_sqlserver.md`](guia_sqlserver.md).

### Modo demostración SQLite (opcional)

```bat
set JASS_BACKEND=sqlite
iniciar.bat
```

## 13. Conclusiones

1. El sistema cubre el ciclo completo de mantenimiento con reglas verificables en la base de datos y en la aplicación.
2. La concurrencia de stock quedó resuelta con transacciones, bloqueo `UPDLOCK`, actualización condicional y reversión total.
3. La trazabilidad se refuerza con auditoría por entidad, registro de errores y propagación del usuario de sesión.
4. La seguridad combina roles, permisos de base de datos, hash de contraseñas y cifrado AES-256 de las notas.
5. La interfaz Tabler es simple, responsiva y no requiere manual ni compilación.
6. La entrega es reproducible: modo demo ejecutable y script SQL Server documentado para su puesta en marcha.

## 14. Anexos

### 14.1 Credenciales de prueba

Las credenciales se entregan por separado. No se muestran en la pantalla de inicio ni quedan escritas en la aplicación o en el repositorio. El técnico entra con su ID `TEC-000`; administrador y supervisor, con su correo.

### 14.2 Datos de prueba

- 4 áreas: Eléctrica, Mecánica, Instrumentación, Servicios Auxiliares.
- 12 equipos: motor, bomba, compresor, banda, tablero, torno, PLC, caldera, grúa, chiller, sensor y prensa.
- 6 técnicos activos y 8 usuarios.
- 10 repuestos con existencias y mínimos.
- 20 órdenes: 15 cerradas con intervención y consumo, 5 activas.
- Notas cifradas en todas las intervenciones cerradas.

### 14.3 Trazabilidad de requisitos

| Requisito | Implementación | Evidencia |
|---|---|---|
| SQL Server 2022 | `database/ProyectoFInal.sql` | Verificación estática 19/19 y ejecución en vivo en la instancia JASS |
| Disparadores | 6 triggers de auditoría, estado y cierre | `03_disparadores.sql` |
| Transacciones | `BEGIN TRAN` / `COMMIT` / `ROLLBACK` | Procedimientos de escritura |
| Procedimientos almacenados | 18 procedimientos | `04`, `05`, `06` |
| Auditoría por entidad | 3 tablas + vista unificada | `01_tablas.sql`, `02_vistas.sql` |
| SEQUENCE para folios | `jass.seqFolio` | `usp_AbrirOrden`, datos de prueba |
| Fragmentación vertical | `IntervencionesNotas` + `DENY SELECT` | `01_tablas.sql`, `07_seguridad` |
| PIVOT por área/mes | `usp_CierresPorAreaMes` | Reportes y verificación |
| CASE de prioridades | `vw_OrdenesDetalle`, reportes | Vistas y pantalla de órdenes |
| Historial con JOIN | Vistas de detalle | Pantalla de equipo |
| DENSE_RANK de fallas | `vw_RankingEquipos`, `usp_EquiposRecurrentes` | Reportes |
| Índices y planes | 11 índices + `ProyectoFInal.sql` | Guía y script |
| TRY/CATCH, rollback y log | Procedimientos + `jass.Errores` | Código y auditoría |
| AES-256 | Master key, certificado, clave simétrica | `07_seguridad_permisos.sql` |
| Hash de contraseñas | PBKDF2 de Werkzeug | `Usuarios.ClaveHash` |
| Roles y permisos | Administrador, Supervisor, Técnico | Rutas y procedimientos |
| Caso de aceptación | Stock 3, dos consumos de 2 | `smoke_test.py`, `ProyectoFInal.sql` |
| UML mínimo 3 | 5 diagramas | `docs/uml/` |
| Datos de prueba | 20 órdenes y catálogos | `08a`, `08b` |
| Instrucciones | README + guía | `README.md`, `guia_sqlserver.md` |
| Evidencias | Capturas y resultados | `docs/evidencias.md` |

