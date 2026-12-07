# Diccionario de datos · ProyectoFInal

Base de datos: **ProyectoFInalDB** · Esquema: **jass** · Motor oficial: **SQL Server 2022**.
El modo demostración reproduce la misma estructura en SQLite con nombres en minúsculas y `snake_case`.

## 1. Entidades del caso

### 1.1 `jass.Areas`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdArea` | `INT IDENTITY(1,1)` | No | PK `PK_Areas` | Identificador del área |
| `Nombre` | `NVARCHAR(80)` | No | `UQ_Areas_Nombre` | Nombre único del área (Eléctrica, Mecánica, etc.) |

### 1.2 `jass.Equipos`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdEquipo` | `INT IDENTITY(1,1)` | No | PK `PK_Equipos` | Identificador del equipo |
| `Codigo` | `VARCHAR(20)` | No | `UQ_Equipos_Codigo` | Código único (por ejemplo `MOTOR-01`) |
| `Nombre` | `NVARCHAR(100)` | No | — | Nombre descriptivo |
| `IdArea` | `INT` | No | FK `FK_Equipos_Areas` | Área a la que pertenece |
| `Estado` | `VARCHAR(20)` | No | `CK_Equipos_Estado`, default `Operativo` | `Operativo`, `Averiado` o `En mantenimiento` |
| `Ubicacion` | `NVARCHAR(100)` | Sí | — | Ubicación física |

### 1.3 `jass.Tecnicos`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdTecnico` | `INT IDENTITY(1,1)` | No | PK `PK_Tecnicos` | Identificador interno del técnico |
| `Codigo` | `VARCHAR(20)` | No | `UQ_Tecnicos_Codigo`, `CK_Tecnicos_Codigo` (`TEC-###`) | ID de acceso, por ejemplo `TEC-001`; no se aceptan alias como `tecnico1` |
| `Nombre` | `NVARCHAR(100)` | No | — | Nombre completo |
| `Correo` | `VARCHAR(150)` | No | `UQ_Tecnicos_Correo` | Correo único |
| `Especialidad` | `NVARCHAR(80)` | Sí | — | Especialidad técnica |
| `Activo` | `BIT` | No | Default `1` | Solo los activos pueden recibir órdenes |

### 1.4 `jass.Usuarios`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdUsuario` | `INT IDENTITY(1,1)` | No | PK `PK_Usuarios` | Identificador del usuario |
| `Nombre` | `NVARCHAR(100)` | No | — | Nombre para mostrar |
| `Correo` | `VARCHAR(150)` | No | `UQ_Usuarios_Correo` | Correo de acceso para administrador/supervisor; en el técnico es solo contacto (entra con su `Codigo`) |
| `ClaveHash` | `VARCHAR(255)` | No | — | Hash PBKDF2 de Werkzeug; nunca texto plano |
| `IdPerfil` | `TINYINT` | No | `CK_Usuarios_Perfil` (1–3) | 1 Administrador, 2 Supervisor, 3 Técnico |
| `IdTecnico` | `INT` | Sí | FK `FK_Usuarios_Tecnicos` | Técnico ligado (obligatorio para perfil 3) |
| `Activo` | `BIT` | No | Default `1` | Permite bloquear el acceso sin borrar historial |

### 1.5 `jass.Ordenes`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdOrden` | `INT IDENTITY(1,1)` | No | PK `PK_Ordenes` | Identificador de la orden |
| `Folio` | `VARCHAR(20)` | No | `UQ_Ordenes_Folio` | Folio generado con `jass.seqFolio`: `OT-AAAA-000001` |
| `IdEquipo` | `INT` | No | FK `FK_Ordenes_Equipos` | Equipo que presenta la falla |
| `IdTecnico` | `INT` | Sí | FK `FK_Ordenes_Tecnicos` | Técnico asignado; nulo mientras está abierta |
| `Apertura` | `DATETIME2(0)` | No | Default `SYSDATETIME()` | Fecha y hora de apertura |
| `Estado` | `VARCHAR(15)` | No | `CK_Ordenes_Estado`, default `Abierta` | `Abierta`, `Asignada`, `Cerrada` |
| `Prioridad` | `TINYINT` | No | `CK_Ordenes_Prioridad` (1–3) | 1 Baja, 2 Media, 3 Alta |
| `DescripcionFalla` | `NVARCHAR(500)` | No | — | Falla reportada por el solicitante |
| `FechaCierre` | `DATETIME2(0)` | Sí | `CK_Ordenes_Cierre` | Obligatoria si y solo si el estado es `Cerrada` |

### 1.6 `jass.Intervenciones`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdIntervencion` | `INT IDENTITY(1,1)` | No | PK `PK_Intervenciones` | Identificador de la intervención |
| `IdOrden` | `INT` | No | FK `FK_Intervenciones_Ordenes` | Orden intervenida |
| `IdTecnico` | `INT` | No | FK `FK_Intervenciones_Tecnicos` | Técnico que ejecutó el trabajo |
| `Fecha` | `DATETIME2(0)` | No | Default `SYSDATETIME()` | Fecha de la intervención |

### 1.7 `jass.IntervencionesNotas`

Fragmentación vertical: separa las notas cifradas de la cabecera de la intervención.

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdIntervencion` | `INT` | No | PK y FK con `ON DELETE CASCADE` | Una nota por intervención |
| `Diagnostico` | `VARBINARY(MAX)` | No | — | Diagnóstico cifrado con `ENCRYPTBYKEY` (AES-256) |
| `NotaTecnica` | `VARBINARY(MAX)` | Sí | — | Nota técnica cifrada |
| `RegistradoEl` | `DATETIME2(0)` | No | Default `SYSDATETIME()` | Fecha de registro |

### 1.8 `jass.Repuestos`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdRepuesto` | `INT IDENTITY(1,1)` | No | PK `PK_Repuestos` | Identificador del repuesto |
| `Clave` | `VARCHAR(30)` | No | `UQ_Repuestos_Clave` | Código único de inventario, por ejemplo `ROD-6205` |
| `Nombre` | `NVARCHAR(100)` | No | — | Descripción del repuesto |
| `Existencia` | `INT` | No | `CK_Repuestos_Existencia` (≥ 0) | Existencias disponibles; nunca negativas |
| `StockMinimo` | `INT` | No | `CK_Repuestos_StockMinimo` (≥ 0) | Umbral de reposición |

### 1.9 `jass.Consumos`

| Columna | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| `IdConsumo` | `INT IDENTITY(1,1)` | No | PK `PK_Consumos` | Identificador del consumo |
| `IdIntervencion` | `INT` | No | FK `FK_Consumos_Intervenciones` | Intervención que consume |
| `IdRepuesto` | `INT` | No | FK `FK_Consumos_Repuestos` | Repuesto consumido |
| `Cantidad` | `INT` | No | `CK_Consumos_Cantidad` (> 0) | Cantidad positiva |
| — | — | — | `UQ_Consumos_Intervencion_Repuesto` | Un repuesto no se repite en la misma intervención |

## 2. Auditoría y errores

Las tres tablas de auditoría comparten la misma estructura:

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `IdAuditoria` | `INT IDENTITY(1,1)` | No | PK de la bitácora |
| `IdRegistro` | `INT` | No | Id del registro afectado en la entidad auditada |
| `Operacion` | `VARCHAR(10)` | No | `ALTA`, `CAMBIO` o `BAJA` |
| `Fecha` | `DATETIME2(0)` | No | Momento del cambio |
| `Usuario` | `NVARCHAR(100)` | No | Usuario tomado de `SESSION_CONTEXT(N'jass_usuario')` |
| `ValoresAnteriores` | `NVARCHAR(MAX)` | Sí | Estado previo serializado |
| `ValoresNuevos` | `NVARCHAR(MAX)` | Sí | Estado nuevo serializado |

| Tabla | Entidad auditada |
|---|---|
| `jass.AuditoriaOrdenes` | Altas, cambios de estado, asignación, prioridad y cierre de órdenes |
| `jass.AuditoriaIntervenciones` | Diagnósticos e intervenciones registradas |
| `jass.AuditoriaRepuestos` | Cambios de existencias y catálogo de repuestos |

### `jass.Errores`

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `IdError` | `INT IDENTITY(1,1)` | No | PK del error |
| `Procedimiento` | `NVARCHAR(200)` | Sí | Nombre devuelto por `ERROR_PROCEDURE()` |
| `Codigo` | `INT` | Sí | Número devuelto por `ERROR_NUMBER()` |
| `Mensaje` | `NVARCHAR(4000)` | Sí | Mensaje devuelto por `ERROR_MESSAGE()` |
| `Usuario` | `NVARCHAR(100)` | Sí | Usuario de sesión |
| `IdOrden` | `INT` | Sí | Orden involucrada, cuando aplica |
| `Fecha` | `DATETIME2(0)` | No | Fecha del error |

## 3. Secuencia de folios

| Objeto | Definición | Uso |
|---|---|---|
| `jass.seqFolio` | `SEQUENCE AS INT START WITH 1 INCREMENT BY 1 CACHE 50` | Los procedimientos de apertura y la carga de datos generan `OT-AAAA-000001` sin bloquear la tabla |

## 4. Vistas

| Vista | Propósito |
|---|---|
| `jass.vw_OrdenesDetalle` | Órdenes con equipo, área, técnico, prioridad en texto, días transcurridos y número de intervenciones. Base de la bandeja y el historial. |
| `jass.vw_EquiposDetalle` | Equipos con área, órdenes activas, total, cerradas y última falla. |
| `jass.vw_Repuestos` | Inventario con consumo histórico y estado `Disponible`, `Stock bajo` o `Sin stock` mediante `CASE`. |
| `jass.vw_RankingEquipos` | Ranking de equipos por número de fallas con `DENSE_RANK()`. |
| `jass.vw_TecnicosDetalle` | Técnicos con ID `TEC-####` y correo de contacto; permite consultar sin exponer la tabla `Usuarios`. |
| `jass.vw_Intervenciones` | Intervenciones con folio, equipo, técnico y cantidad de repuestos usados. |
| `jass.vw_Auditoria` | Unión de las tres bitácoras con la entidad de origen. |
| `jass.vw_Errores` | Vista de solo lectura del registro de errores. |

## 5. Procedimientos almacenados

| Procedimiento | Parámetros principales | Función |
|---|---|---|
| `usp_ObtenerUsuario` | `@Correo` | Devuelve usuario, hash y perfil; el identificador es correo para perfiles 1/2 y `Codigo` `TEC-####` para el técnico |
| `usp_ListarUsuarios` | `@IdUsuarioSesion` | Lista usuarios; solo administrador |
| `usp_GuardarUsuario` | datos del usuario, `@IdUsuarioSesion` | Alta/edición; valida perfil y técnico activo |
| `usp_RegistrarCuenta` | nombre, correo, hash | Registro público; siempre crea perfil Técnico y devuelve su ID si el correo ya era de un técnico |
| `usp_GuardarArea` | `@IdArea`, `@Nombre`, `@IdUsuarioSesion` | Alta/edición de áreas; solo administrador |
| `usp_GuardarEquipo` | datos del equipo, `@IdUsuarioSesion` | Alta/edición; valida área, estado y código único |
| `usp_GuardarTecnico` | datos del técnico, `@IdUsuarioSesion` | Alta/edición; impide desactivar con órdenes activas |
| `usp_GuardarRepuesto` | datos del repuesto, `@IdUsuarioSesion` | Alta/edición; existencias no negativas y clave única |
| `usp_AjustarRepuesto` | `@IdRepuesto`, `@Cantidad`, `@Tipo`, `@IdUsuarioSesion` | Botones Agregar/Quitar de Repuestos; solo administrador o supervisor, cantidad positiva y nunca deja existencia negativa |
| `usp_AbrirOrden` | equipo, prioridad, descripción, usuario | Crea la orden `Abierta` con folio de secuencia (admin, supervisor o técnico reportando); evita duplicados activos |
| `usp_AsignarTecnico` | orden, técnico, usuario | Valida técnico activo y pasa a `Asignada` |
| `usp_RegistrarIntervencion` | orden, técnico, diagnóstico, nota, usuario | Inserta intervención y nota cifrada; valida propiedad |
| `usp_CerrarOrden` | orden, técnico, diagnóstico, nota, JSON de consumos, usuario | Cierra en una transacción: intervención, notas, consumos y descuento con `UPDLOCK` |
| `usp_LeerIntervencion` | intervención, usuario | Descifra notas y valida que el técnico sea el dueño de la orden |
| `usp_Dashboard` | perfil, técnico | Indicadores del tablero filtrados por perfil |
| `usp_ReporteFallasPorArea` | — | Agregados por área con `CASE` y promedio de días |
| `usp_CierresPorAreaMes` | — | `PIVOT` de órdenes cerradas por área y mes |
| `usp_EquiposRecurrentes` | — | Equipos con dos o más fallas en 90 días y `DENSE_RANK` |

## 6. Disparadores

| Disparador | Evento | Efecto |
|---|---|---|
| `trg_Ordenes_Auditoria` | `AFTER INSERT, UPDATE, DELETE` en `Ordenes` | Registra alta, cambio o baja con valores anteriores y nuevos |
| `trg_Ordenes_EstadoEquipo` | `AFTER INSERT, UPDATE, DELETE` en `Ordenes` | Sincroniza el estado del equipo: `Averiado` si tiene orden activa |
| `trg_Ordenes_CierreDocumentado` | `AFTER UPDATE` en `Ordenes` | Revierte el cierre si no existe intervención documentada |
| `trg_Intervenciones_Auditoria` | `AFTER INSERT, UPDATE, DELETE` en `Intervenciones` | Bitácora de intervenciones |
| `trg_Notas_Auditoria` | `AFTER INSERT, UPDATE, DELETE` en `IntervencionesNotas` | Bitácora de notas sin exponer el contenido cifrado |
| `trg_Repuestos_Auditoria` | `AFTER INSERT, UPDATE, DELETE` en `Repuestos` | Bitácora de inventario |

## 7. Índices

| Índice | Tabla y columnas | Motivo |
|---|---|---|
| `IX_Tecnicos_Correo_Activo` | `Tecnicos(Correo, Activo)` | Búsqueda de técnicos activos |
| `IX_Ordenes_Estado_Apertura` | `Ordenes(Estado, Apertura)` | Filtros de bandeja y tablero |
| `IX_Ordenes_Equipo_Apertura` | `Ordenes(IdEquipo, Apertura)` | Historial por equipo |
| `IX_Ordenes_Tecnico_Estado` | `Ordenes(IdTecnico, Estado)` | Órdenes propias del técnico |
| `IX_Ordenes_Abiertas` | `Ordenes(IdEquipo)` filtrado `Estado <> 'Cerrada'` | Regla de una sola orden activa por equipo |
| `UX_Ordenes_ActivaPorEquipo` | `Ordenes(IdEquipo)` único filtrado | Garantía física de no duplicar órdenes activas |
| `IX_Intervenciones_Orden` | `Intervenciones(IdOrden)` | Historial de la orden |
| `IX_Intervenciones_Fecha` | `Intervenciones(Fecha)` | Reportes por periodo |
| `IX_Consumos_Repuesto` | `Consumos(IdRepuesto)` | Consumo histórico por repuesto |
| `IX_Consumos_Intervencion` | `Consumos(IdIntervencion)` | Detalle de consumos |
| `IX_Repuestos_Existencia` | `Repuestos(Existencia)` | Alertas de stock |

## 8. Seguridad y cifrado

| Objeto | Definición | Uso |
|---|---|---|
| Master key | `ProyectoFInalDB` | Protege el certificado |
| `CertJass` | Certificado con asunto «Cifrado de notas técnicas - Industrias Jass» | Protege la clave simétrica |
| `KeyJass` | Clave simétrica `AES_256` | `ENCRYPTBYKEY` / `DECRYPTBYKEY` de las notas |
| Rol `jass_app_role` | `GRANT SELECT` en vistas y catálogos, `GRANT EXECUTE` en el esquema | Acceso mínimo de la aplicación |
| `DENY SELECT ON jass.IntervencionesNotas` | Para `jass_app_role` | Obliga a leer notas por procedimiento |
| `DENY SELECT ON jass.Usuarios` | Para `jass_app_role` | Obliga a usar `usp_ObtenerUsuario` |
| Login `jass_app` | Contraseña `JassApp2026!` (cambiable) | Cuenta de conexión de la aplicación |

## 9. Equivalencia con el modo demo

El modo SQLite crea las mismas entidades en `snake_case`, con disparadores equivalentes (`trg_ordenes_auditoria`, `trg_ordenes_estado_equipo`, `trg_ordenes_cierre_documentado`, `trg_intervenciones_auditoria`, `trg_notas_auditoria`, `trg_repuestos_auditoria`) y una tabla `secuencia` que reemplaza a `seqFolio`. Las notas se cifran con Fernet y las contraseñas conservan el mismo hash PBKDF2.
