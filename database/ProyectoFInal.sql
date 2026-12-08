-- PROYECTO FINAL - SISTEMA DE MANTENIMIENTO INDUSTRIAL
-- INDUSTRIAS JASS - SQL SERVER 2022

-- 1. BASE DE DATOS Y ESQUEMA

IF DB_ID(N'ProyectoFInalDB') IS NULL
    CREATE DATABASE ProyectoFInalDB;
GO

USE ProyectoFInalDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO

ALTER DATABASE ProyectoFInalDB SET RECOVERY SIMPLE;
GO

IF SCHEMA_ID(N'jass') IS NULL
    EXEC(N'CREATE SCHEMA jass');
GO

-- 2. LIMPIEZA PARA EJECUCION REPETIBLE

IF OBJECT_ID(N'jass.trg_Ordenes_Auditoria', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Ordenes_Auditoria;
END
IF OBJECT_ID(N'jass.trg_Ordenes_EstadoEquipo', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Ordenes_EstadoEquipo;
END
IF OBJECT_ID(N'jass.trg_Ordenes_CierreDocumentado', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Ordenes_CierreDocumentado;
END
IF OBJECT_ID(N'jass.trg_Intervenciones_Auditoria', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Intervenciones_Auditoria;
END
IF OBJECT_ID(N'jass.trg_Notas_Auditoria', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Notas_Auditoria;
END
IF OBJECT_ID(N'jass.trg_Repuestos_Auditoria', N'TR') IS NOT NULL
BEGIN
    DROP TRIGGER jass.trg_Repuestos_Auditoria;
END
GO

IF OBJECT_ID(N'jass.usp_CierresPorAreaMes', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_CierresPorAreaMes;
END
IF OBJECT_ID(N'jass.usp_ReporteFallasPorArea', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_ReporteFallasPorArea;
END
IF OBJECT_ID(N'jass.usp_EquiposRecurrentes', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_EquiposRecurrentes;
END
IF OBJECT_ID(N'jass.usp_Dashboard', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_Dashboard;
END
IF OBJECT_ID(N'jass.usp_LeerIntervencion', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_LeerIntervencion;
END
IF OBJECT_ID(N'jass.usp_CerrarOrden', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_CerrarOrden;
END
IF OBJECT_ID(N'jass.usp_RegistrarIntervencion', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_RegistrarIntervencion;
END
IF OBJECT_ID(N'jass.usp_AsignarTecnico', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_AsignarTecnico;
END
IF OBJECT_ID(N'jass.usp_AbrirOrden', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_AbrirOrden;
END
IF OBJECT_ID(N'jass.usp_AjustarRepuesto', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_AjustarRepuesto;
END
IF OBJECT_ID(N'jass.usp_GuardarRepuesto', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_GuardarRepuesto;
END
IF OBJECT_ID(N'jass.usp_GuardarTecnico', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_GuardarTecnico;
END
IF OBJECT_ID(N'jass.usp_GuardarEquipo', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_GuardarEquipo;
END
IF OBJECT_ID(N'jass.usp_GuardarArea', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_GuardarArea;
END
IF OBJECT_ID(N'jass.usp_GuardarUsuario', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_GuardarUsuario;
END
IF OBJECT_ID(N'jass.usp_RegistrarCuenta', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_RegistrarCuenta;
END
IF OBJECT_ID(N'jass.usp_ListarUsuarios', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_ListarUsuarios;
END
IF OBJECT_ID(N'jass.usp_ObtenerUsuario', N'P') IS NOT NULL
BEGIN
    DROP PROCEDURE jass.usp_ObtenerUsuario;
END
GO

IF OBJECT_ID(N'jass.vw_Errores', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_Errores;
END
IF OBJECT_ID(N'jass.vw_Auditoria', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_Auditoria;
END
IF OBJECT_ID(N'jass.vw_TecnicosDetalle', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_TecnicosDetalle;
END
IF OBJECT_ID(N'jass.vw_Intervenciones', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_Intervenciones;
END
IF OBJECT_ID(N'jass.vw_RankingEquipos', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_RankingEquipos;
END
IF OBJECT_ID(N'jass.vw_Repuestos', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_Repuestos;
END
IF OBJECT_ID(N'jass.vw_EquiposDetalle', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_EquiposDetalle;
END
IF OBJECT_ID(N'jass.vw_OrdenesDetalle', N'V') IS NOT NULL
BEGIN
    DROP VIEW jass.vw_OrdenesDetalle;
END
GO

IF OBJECT_ID(N'jass.seqFolio', N'SO') IS NOT NULL
BEGIN
    DROP SEQUENCE jass.seqFolio;
END
GO

IF OBJECT_ID(N'jass.Consumos', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Consumos;
END
IF OBJECT_ID(N'jass.IntervencionesNotas', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.IntervencionesNotas;
END
IF OBJECT_ID(N'jass.Intervenciones', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Intervenciones;
END
IF OBJECT_ID(N'jass.Ordenes', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Ordenes;
END
IF OBJECT_ID(N'jass.Repuestos', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Repuestos;
END
IF OBJECT_ID(N'jass.Usuarios', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Usuarios;
END
IF OBJECT_ID(N'jass.Tecnicos', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Tecnicos;
END
IF OBJECT_ID(N'jass.Equipos', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Equipos;
END
IF OBJECT_ID(N'jass.Areas', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Areas;
END
IF OBJECT_ID(N'jass.AuditoriaOrdenes', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.AuditoriaOrdenes;
END
IF OBJECT_ID(N'jass.AuditoriaIntervenciones', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.AuditoriaIntervenciones;
END
IF OBJECT_ID(N'jass.AuditoriaRepuestos', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.AuditoriaRepuestos;
END
IF OBJECT_ID(N'jass.Errores', N'U') IS NOT NULL
BEGIN
    DROP TABLE jass.Errores;
END
GO

-- 3. TABLAS

CREATE TABLE jass.Areas
(
    IdArea  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Areas PRIMARY KEY,
    Nombre  NVARCHAR(80) NOT NULL CONSTRAINT UQ_Areas_Nombre UNIQUE
);
GO

CREATE TABLE jass.Equipos
(
    IdEquipo  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Equipos PRIMARY KEY,
    Codigo    VARCHAR(20) NOT NULL CONSTRAINT UQ_Equipos_Codigo UNIQUE,
    Nombre    NVARCHAR(100) NOT NULL,
    IdArea    INT NOT NULL CONSTRAINT FK_Equipos_Areas REFERENCES jass.Areas(IdArea),
    Estado    VARCHAR(20) NOT NULL CONSTRAINT DF_Equipos_Estado DEFAULT 'Operativo'
              CONSTRAINT CK_Equipos_Estado CHECK (Estado IN ('Operativo', 'Averiado', 'En mantenimiento')),
    Ubicacion NVARCHAR(100) NULL
);
GO

CREATE TABLE jass.Tecnicos
(
    IdTecnico    INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Tecnicos PRIMARY KEY,
    Codigo       VARCHAR(20) NOT NULL CONSTRAINT UQ_Tecnicos_Codigo UNIQUE
                 CONSTRAINT CK_Tecnicos_Codigo CHECK (Codigo LIKE 'TEC-[0-9][0-9][0-9]'),
    Nombre       NVARCHAR(100) NOT NULL,
    Correo       VARCHAR(150) NOT NULL CONSTRAINT UQ_Tecnicos_Correo UNIQUE,
    Especialidad NVARCHAR(80) NULL,
    Activo       BIT NOT NULL CONSTRAINT DF_Tecnicos_Activo DEFAULT 1
);
GO

CREATE TABLE jass.Usuarios
(
    IdUsuario  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Usuarios PRIMARY KEY,
    Nombre     NVARCHAR(100) NOT NULL,
    Correo     VARCHAR(150) NOT NULL CONSTRAINT UQ_Usuarios_Correo UNIQUE,
    ClaveHash  VARCHAR(255) NOT NULL,
    IdPerfil   TINYINT NOT NULL CONSTRAINT CK_Usuarios_Perfil CHECK (IdPerfil IN (1, 2, 3)),
    IdTecnico  INT NULL CONSTRAINT FK_Usuarios_Tecnicos REFERENCES jass.Tecnicos(IdTecnico),
    Activo     BIT NOT NULL CONSTRAINT DF_Usuarios_Activo DEFAULT 1
);
GO

CREATE SEQUENCE jass.seqFolio AS INT START WITH 1 INCREMENT BY 1 CACHE 50;
GO

CREATE TABLE jass.Ordenes
(
    IdOrden          INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Ordenes PRIMARY KEY,
    Folio            VARCHAR(20) NOT NULL CONSTRAINT UQ_Ordenes_Folio UNIQUE,
    IdEquipo         INT NOT NULL CONSTRAINT FK_Ordenes_Equipos REFERENCES jass.Equipos(IdEquipo),
    IdTecnico        INT NULL CONSTRAINT FK_Ordenes_Tecnicos REFERENCES jass.Tecnicos(IdTecnico),
    Apertura         DATETIME2(0) NOT NULL CONSTRAINT DF_Ordenes_Apertura DEFAULT SYSDATETIME(),
    Estado           VARCHAR(15) NOT NULL CONSTRAINT DF_Ordenes_Estado DEFAULT 'Abierta'
                     CONSTRAINT CK_Ordenes_Estado CHECK (Estado IN ('Abierta', 'Asignada', 'Cerrada')),
    Prioridad        TINYINT NOT NULL CONSTRAINT CK_Ordenes_Prioridad CHECK (Prioridad BETWEEN 1 AND 3),
    DescripcionFalla NVARCHAR(500) NOT NULL,
    FechaCierre      DATETIME2(0) NULL,
    CONSTRAINT CK_Ordenes_Cierre CHECK ((Estado = 'Cerrada' AND FechaCierre IS NOT NULL) OR (Estado <> 'Cerrada' AND FechaCierre IS NULL))
);
GO

CREATE TABLE jass.Intervenciones
(
    IdIntervencion INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Intervenciones PRIMARY KEY,
    IdOrden        INT NOT NULL CONSTRAINT FK_Intervenciones_Ordenes REFERENCES jass.Ordenes(IdOrden),
    IdTecnico      INT NOT NULL CONSTRAINT FK_Intervenciones_Tecnicos REFERENCES jass.Tecnicos(IdTecnico),
    Fecha          DATETIME2(0) NOT NULL CONSTRAINT DF_Intervenciones_Fecha DEFAULT SYSDATETIME()
);
GO

CREATE TABLE jass.IntervencionesNotas
(
    IdIntervencion INT NOT NULL CONSTRAINT PK_IntervencionesNotas PRIMARY KEY
                   CONSTRAINT FK_Notas_Intervenciones REFERENCES jass.Intervenciones(IdIntervencion) ON DELETE CASCADE,
    Diagnostico    VARBINARY(MAX) NOT NULL,
    NotaTecnica    VARBINARY(MAX) NULL,
    RegistradoEl   DATETIME2(0) NOT NULL CONSTRAINT DF_Notas_Fecha DEFAULT SYSDATETIME()
);
GO

CREATE TABLE jass.Repuestos
(
    IdRepuesto  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Repuestos PRIMARY KEY,
    Clave       VARCHAR(30) NOT NULL CONSTRAINT UQ_Repuestos_Clave UNIQUE,
    Nombre      NVARCHAR(100) NOT NULL,
    Existencia  INT NOT NULL CONSTRAINT DF_Repuestos_Existencia DEFAULT 0
                CONSTRAINT CK_Repuestos_Existencia CHECK (Existencia >= 0),
    StockMinimo INT NOT NULL CONSTRAINT DF_Repuestos_StockMinimo DEFAULT 5
                CONSTRAINT CK_Repuestos_StockMinimo CHECK (StockMinimo >= 0)
);
GO

CREATE TABLE jass.Consumos
(
    IdConsumo      INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Consumos PRIMARY KEY,
    IdIntervencion INT NOT NULL CONSTRAINT FK_Consumos_Intervenciones REFERENCES jass.Intervenciones(IdIntervencion),
    IdRepuesto     INT NOT NULL CONSTRAINT FK_Consumos_Repuestos REFERENCES jass.Repuestos(IdRepuesto),
    Cantidad       INT NOT NULL CONSTRAINT CK_Consumos_Cantidad CHECK (Cantidad > 0),
    CONSTRAINT UQ_Consumos_Intervencion_Repuesto UNIQUE (IdIntervencion, IdRepuesto)
);
GO

CREATE TABLE jass.AuditoriaOrdenes
(
    IdAuditoria       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditoriaOrdenes PRIMARY KEY,
    IdRegistro        INT NOT NULL,
    Operacion         VARCHAR(10) NOT NULL,
    Fecha             DATETIME2(0) NOT NULL CONSTRAINT DF_AuditoriaOrdenes_Fecha DEFAULT SYSDATETIME(),
    Usuario           NVARCHAR(100) NOT NULL,
    ValoresAnteriores NVARCHAR(MAX) NULL,
    ValoresNuevos     NVARCHAR(MAX) NULL
);
GO

CREATE TABLE jass.AuditoriaIntervenciones
(
    IdAuditoria       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditoriaIntervenciones PRIMARY KEY,
    IdRegistro        INT NOT NULL,
    Operacion         VARCHAR(10) NOT NULL,
    Fecha             DATETIME2(0) NOT NULL CONSTRAINT DF_AuditoriaIntervenciones_Fecha DEFAULT SYSDATETIME(),
    Usuario           NVARCHAR(100) NOT NULL,
    ValoresAnteriores NVARCHAR(MAX) NULL,
    ValoresNuevos     NVARCHAR(MAX) NULL
);
GO

CREATE TABLE jass.AuditoriaRepuestos
(
    IdAuditoria       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditoriaRepuestos PRIMARY KEY,
    IdRegistro        INT NOT NULL,
    Operacion         VARCHAR(10) NOT NULL,
    Fecha             DATETIME2(0) NOT NULL CONSTRAINT DF_AuditoriaRepuestos_Fecha DEFAULT SYSDATETIME(),
    Usuario           NVARCHAR(100) NOT NULL,
    ValoresAnteriores NVARCHAR(MAX) NULL,
    ValoresNuevos     NVARCHAR(MAX) NULL
);
GO

CREATE TABLE jass.Errores
(
    IdError       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Errores PRIMARY KEY,
    Procedimiento NVARCHAR(200) NULL,
    Codigo        INT NULL,
    Mensaje       NVARCHAR(4000) NULL,
    Usuario       NVARCHAR(100) NULL,
    IdOrden       INT NULL,
    Fecha         DATETIME2(0) NOT NULL CONSTRAINT DF_Errores_Fecha DEFAULT SYSDATETIME()
);
GO

-- 4. INDICES

CREATE INDEX IX_Tecnicos_Correo_Activo ON jass.Tecnicos(Correo, Activo);
CREATE INDEX IX_Ordenes_Estado_Apertura ON jass.Ordenes(Estado, Apertura);
CREATE INDEX IX_Ordenes_Equipo_Apertura ON jass.Ordenes(IdEquipo, Apertura);
CREATE INDEX IX_Ordenes_Tecnico_Estado ON jass.Ordenes(IdTecnico, Estado);
CREATE INDEX IX_Ordenes_Abiertas ON jass.Ordenes(IdEquipo) WHERE Estado <> 'Cerrada';
CREATE INDEX IX_Intervenciones_Orden ON jass.Intervenciones(IdOrden);
CREATE INDEX IX_Intervenciones_Fecha ON jass.Intervenciones(Fecha);
CREATE INDEX IX_Consumos_Repuesto ON jass.Consumos(IdRepuesto);
CREATE INDEX IX_Consumos_Intervencion ON jass.Consumos(IdIntervencion);
CREATE INDEX IX_Repuestos_Existencia ON jass.Repuestos(Existencia);
CREATE UNIQUE INDEX UX_Ordenes_ActivaPorEquipo ON jass.Ordenes(IdEquipo) WHERE Estado <> 'Cerrada';
GO

GO

-- 5. VISTAS

CREATE VIEW jass.vw_OrdenesDetalle
AS
SELECT
    o.IdOrden,
    o.Folio,
    o.IdEquipo,
    e.Codigo AS CodigoEquipo,
    e.Nombre AS NombreEquipo,
    e.IdArea,
    a.Nombre AS Area,
    o.IdTecnico,
    ISNULL(t.Codigo + N' · ' + t.Nombre, N'Sin asignar') AS Tecnico,
    o.Apertura,
    o.Estado,
    o.Prioridad,
    CASE o.Prioridad WHEN 1 THEN 'Baja' WHEN 2 THEN 'Media' ELSE 'Alta' END AS PrioridadTexto,
    o.DescripcionFalla,
    o.FechaCierre,
    DATEDIFF(DAY, o.Apertura, ISNULL(o.FechaCierre, SYSDATETIME())) AS Dias,
    (SELECT COUNT(*) FROM jass.Intervenciones i WHERE i.IdOrden = o.IdOrden) AS Intervenciones
FROM jass.Ordenes o
INNER JOIN jass.Equipos e ON e.IdEquipo = o.IdEquipo
INNER JOIN jass.Areas a ON a.IdArea = e.IdArea
LEFT JOIN jass.Tecnicos t ON t.IdTecnico = o.IdTecnico;
GO

CREATE VIEW jass.vw_EquiposDetalle
AS
SELECT
    e.IdEquipo,
    e.Codigo,
    e.Nombre,
    e.IdArea,
    a.Nombre AS Area,
    e.Estado,
    e.Ubicacion,
    (SELECT COUNT(*) FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo AND o.Estado <> 'Cerrada') AS OrdenesAbiertas,
    (SELECT COUNT(*) FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo) AS TotalOrdenes,
    (SELECT COUNT(*) FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo AND o.Estado = 'Cerrada') AS OrdenesCerradas,
    (SELECT MAX(o.Apertura) FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo) AS UltimaFalla
FROM jass.Equipos e
INNER JOIN jass.Areas a ON a.IdArea = e.IdArea;
GO

CREATE VIEW jass.vw_Repuestos
AS
SELECT
    r.IdRepuesto,
    r.Clave,
    r.Nombre,
    r.Existencia,
    r.StockMinimo,
    ISNULL(SUM(c.Cantidad), 0) AS Consumido,
    CASE
        WHEN r.Existencia = 0 THEN 'Sin stock'
        WHEN r.Existencia <= r.StockMinimo THEN 'Stock bajo'
        ELSE 'Disponible'
    END AS EstadoStock
FROM jass.Repuestos r
LEFT JOIN jass.Consumos c ON c.IdRepuesto = r.IdRepuesto
GROUP BY r.IdRepuesto, r.Clave, r.Nombre, r.Existencia, r.StockMinimo;
GO

CREATE VIEW jass.vw_RankingEquipos
AS
WITH Fallas AS
(
    SELECT
        e.IdEquipo,
        e.Codigo,
        e.Nombre,
        a.Nombre AS Area,
        COUNT(o.IdOrden) AS TotalFallas,
        MAX(o.Apertura) AS UltimaFalla
    FROM jass.Equipos e
    INNER JOIN jass.Areas a ON a.IdArea = e.IdArea
    LEFT JOIN jass.Ordenes o ON o.IdEquipo = e.IdEquipo
    GROUP BY e.IdEquipo, e.Codigo, e.Nombre, a.Nombre
)
SELECT
    IdEquipo,
    Codigo,
    Nombre,
    Area,
    TotalFallas,
    UltimaFalla,
    DENSE_RANK() OVER (ORDER BY TotalFallas DESC) AS Posicion
FROM Fallas;
GO

CREATE VIEW jass.vw_TecnicosDetalle
AS
SELECT
    t.IdTecnico,
    t.Codigo,
    t.Nombre,
    t.Correo,
    t.Especialidad,
    t.Activo,
    ISNULL(u.Correo, '') AS CorreoUsuario,
    u.UsuarioActivo
FROM jass.Tecnicos t
OUTER APPLY
(
    SELECT TOP (1) u.Correo, u.Activo AS UsuarioActivo
    FROM jass.Usuarios u
    WHERE u.IdTecnico = t.IdTecnico
    ORDER BY u.IdUsuario
) u;
GO

CREATE VIEW jass.vw_Intervenciones
AS
SELECT
    i.IdIntervencion,
    i.IdOrden,
    o.Folio,
    o.IdEquipo,
    e.Codigo AS CodigoEquipo,
    i.IdTecnico,
    t.Nombre AS Tecnico,
    i.Fecha,
    (SELECT COUNT(*) FROM jass.Consumos c WHERE c.IdIntervencion = i.IdIntervencion) AS RepuestosUsados
FROM jass.Intervenciones i
INNER JOIN jass.Ordenes o ON o.IdOrden = i.IdOrden
INNER JOIN jass.Equipos e ON e.IdEquipo = o.IdEquipo
INNER JOIN jass.Tecnicos t ON t.IdTecnico = i.IdTecnico;
GO

CREATE VIEW jass.vw_Auditoria
AS
SELECT 'Orden' AS Entidad, IdAuditoria, IdRegistro, Operacion, Fecha, Usuario, ValoresAnteriores, ValoresNuevos FROM jass.AuditoriaOrdenes
UNION ALL
SELECT 'Intervencion', IdAuditoria, IdRegistro, Operacion, Fecha, Usuario, ValoresAnteriores, ValoresNuevos FROM jass.AuditoriaIntervenciones
UNION ALL
SELECT 'Repuesto', IdAuditoria, IdRegistro, Operacion, Fecha, Usuario, ValoresAnteriores, ValoresNuevos FROM jass.AuditoriaRepuestos;
GO

CREATE VIEW jass.vw_Errores
AS
SELECT IdError, Procedimiento, Codigo, Mensaje, Usuario, IdOrden, Fecha
FROM jass.Errores;
GO

GO

-- 6. DISPARADORES DE AUDITORIA Y ESTADO

CREATE TRIGGER jass.trg_Ordenes_Auditoria
ON jass.Ordenes
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT jass.AuditoriaOrdenes (IdRegistro, Operacion, Usuario, ValoresAnteriores, ValoresNuevos)
    SELECT
        COALESCE(i.IdOrden, d.IdOrden),
        CASE WHEN d.IdOrden IS NULL THEN 'ALTA' WHEN i.IdOrden IS NULL THEN 'BAJA' ELSE 'CAMBIO' END,
        ISNULL(CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), SUSER_SNAME()),
        CASE WHEN d.IdOrden IS NULL THEN NULL ELSE
            CONCAT(N'Folio=', d.Folio, N'; Equipo=', d.IdEquipo, N'; Tecnico=', ISNULL(CONVERT(NVARCHAR(20), d.IdTecnico), N'NULL'),
                   N'; Estado=', d.Estado, N'; Prioridad=', d.Prioridad, N'; Cierre=', ISNULL(CONVERT(NVARCHAR(30), d.FechaCierre, 120), N'NULL'))
        END,
        CASE WHEN i.IdOrden IS NULL THEN NULL ELSE
            CONCAT(N'Folio=', i.Folio, N'; Equipo=', i.IdEquipo, N'; Tecnico=', ISNULL(CONVERT(NVARCHAR(20), i.IdTecnico), N'NULL'),
                   N'; Estado=', i.Estado, N'; Prioridad=', i.Prioridad, N'; Cierre=', ISNULL(CONVERT(NVARCHAR(30), i.FechaCierre, 120), N'NULL'))
        END
    FROM inserted i
    FULL OUTER JOIN deleted d ON d.IdOrden = i.IdOrden;
END;
GO

CREATE TRIGGER jass.trg_Ordenes_EstadoEquipo
ON jass.Ordenes
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE e
    SET e.Estado = CASE
        WHEN EXISTS (SELECT 1 FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo AND o.Estado <> 'Cerrada') THEN 'Averiado'
        WHEN e.Estado = 'En mantenimiento' THEN 'En mantenimiento'
        ELSE 'Operativo'
    END
    FROM jass.Equipos e
    WHERE e.IdEquipo IN (SELECT IdEquipo FROM inserted UNION SELECT IdEquipo FROM deleted);
END;
GO

CREATE TRIGGER jass.trg_Ordenes_CierreDocumentado
ON jass.Ordenes
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS
    (
        SELECT 1
        FROM inserted i
        LEFT JOIN deleted d ON d.IdOrden = i.IdOrden
        WHERE i.Estado = 'Cerrada'
          AND ISNULL(d.Estado, '') <> 'Cerrada'
          AND NOT EXISTS
          (
              SELECT 1
              FROM jass.Intervenciones iv
              INNER JOIN jass.IntervencionesNotas n ON n.IdIntervencion = iv.IdIntervencion
              WHERE iv.IdOrden = i.IdOrden
          )
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50020, N'La orden requiere una intervencion documentada antes del cierre.', 1;
    END
END;
GO

CREATE TRIGGER jass.trg_Intervenciones_Auditoria
ON jass.Intervenciones
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT jass.AuditoriaIntervenciones (IdRegistro, Operacion, Usuario, ValoresAnteriores, ValoresNuevos)
    SELECT
        COALESCE(i.IdIntervencion, d.IdIntervencion),
        CASE WHEN d.IdIntervencion IS NULL THEN 'ALTA' WHEN i.IdIntervencion IS NULL THEN 'BAJA' ELSE 'CAMBIO' END,
        ISNULL(CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), SUSER_SNAME()),
        CASE WHEN d.IdIntervencion IS NULL THEN NULL ELSE
            CONCAT(N'Orden=', d.IdOrden, N'; Tecnico=', d.IdTecnico, N'; Fecha=', CONVERT(NVARCHAR(30), d.Fecha, 120))
        END,
        CASE WHEN i.IdIntervencion IS NULL THEN NULL ELSE
            CONCAT(N'Orden=', i.IdOrden, N'; Tecnico=', i.IdTecnico, N'; Fecha=', CONVERT(NVARCHAR(30), i.Fecha, 120))
        END
    FROM inserted i
    FULL OUTER JOIN deleted d ON d.IdIntervencion = i.IdIntervencion;
END;
GO

CREATE TRIGGER jass.trg_Notas_Auditoria
ON jass.IntervencionesNotas
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT jass.AuditoriaIntervenciones (IdRegistro, Operacion, Usuario, ValoresAnteriores, ValoresNuevos)
    SELECT
        COALESCE(i.IdIntervencion, d.IdIntervencion),
        CASE WHEN d.IdIntervencion IS NULL THEN 'ALTA' WHEN i.IdIntervencion IS NULL THEN 'BAJA' ELSE 'CAMBIO' END,
        ISNULL(CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), SUSER_SNAME()),
        N'Notas cifradas',
        N'Notas cifradas'
    FROM inserted i
    FULL OUTER JOIN deleted d ON d.IdIntervencion = i.IdIntervencion;
END;
GO

CREATE TRIGGER jass.trg_Repuestos_Auditoria
ON jass.Repuestos
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT jass.AuditoriaRepuestos (IdRegistro, Operacion, Usuario, ValoresAnteriores, ValoresNuevos)
    SELECT
        COALESCE(i.IdRepuesto, d.IdRepuesto),
        CASE WHEN d.IdRepuesto IS NULL THEN 'ALTA' WHEN i.IdRepuesto IS NULL THEN 'BAJA' ELSE 'CAMBIO' END,
        ISNULL(CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), SUSER_SNAME()),
        CASE WHEN d.IdRepuesto IS NULL THEN NULL ELSE
            CONCAT(N'Clave=', d.Clave, N'; Nombre=', d.Nombre, N'; Existencia=', d.Existencia, N'; Minimo=', d.StockMinimo)
        END,
        CASE WHEN i.IdRepuesto IS NULL THEN NULL ELSE
            CONCAT(N'Clave=', i.Clave, N'; Nombre=', i.Nombre, N'; Existencia=', i.Existencia, N'; Minimo=', i.StockMinimo)
        END
    FROM inserted i
    FULL OUTER JOIN deleted d ON d.IdRepuesto = i.IdRepuesto;
END;
GO

GO

-- 7. PROCEDIMIENTOS DE USUARIOS Y CATALOGOS

CREATE PROCEDURE jass.usp_ObtenerUsuario
    @Correo VARCHAR(150)
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        u.IdUsuario,
        u.Nombre,
        u.Correo,
        u.ClaveHash,
        u.IdPerfil,
        CASE u.IdPerfil WHEN 1 THEN 'Administrador' WHEN 2 THEN 'Supervisor' ELSE 'Técnico' END AS Perfil,
        u.IdTecnico,
        t.Nombre AS Tecnico,
        t.Codigo,
        u.Activo
    FROM jass.Usuarios u
    LEFT JOIN jass.Tecnicos t ON t.IdTecnico = u.IdTecnico
    WHERE (u.IdPerfil IN (1, 2) AND u.Correo = @Correo)
       OR (u.IdPerfil = 3 AND t.Codigo = UPPER(@Correo));
END;
GO

CREATE PROCEDURE jass.usp_ListarUsuarios
    @IdUsuarioSesion INT
AS
BEGIN
    SET NOCOUNT ON;

    IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
        THROW 50001, N'Solo el administrador puede consultar usuarios.', 1;

    SELECT
        u.IdUsuario,
        u.Nombre,
        u.Correo,
        u.IdPerfil,
        CASE u.IdPerfil WHEN 1 THEN 'Administrador' WHEN 2 THEN 'Supervisor' ELSE 'Técnico' END AS Perfil,
        u.IdTecnico,
        t.Nombre AS Tecnico,
        t.Codigo,
        u.Activo
    FROM jass.Usuarios u
    LEFT JOIN jass.Tecnicos t ON t.IdTecnico = u.IdTecnico
    ORDER BY u.IdPerfil, u.Nombre;
END;
GO

CREATE PROCEDURE jass.usp_GuardarUsuario
    @IdUsuarioEdit INT = NULL,
    @Nombre NVARCHAR(100),
    @Correo VARCHAR(150),
    @ClaveHash VARCHAR(255) = NULL,
    @IdPerfil TINYINT,
    @IdTecnico INT = NULL,
    @CodigoTecnico VARCHAR(20) = NULL,
    @Activo BIT,
    @IdUsuarioSesion INT,
    @IdUsuarioOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
            THROW 50001, N'Solo el administrador puede guardar usuarios.', 1;

        IF @IdPerfil NOT IN (1, 2, 3)
            THROW 50002, N'El perfil no es válido.', 1;

        IF @IdPerfil = 3
        BEGIN
            IF @IdTecnico IS NULL
                SELECT @IdTecnico = IdTecnico FROM jass.Tecnicos WHERE Correo = @Correo;

            IF NOT EXISTS (SELECT 1 FROM jass.Tecnicos WHERE IdTecnico = @IdTecnico AND Activo = 1)
                THROW 50003, N'El usuario técnico debe estar ligado a un técnico activo.', 1;

            IF @CodigoTecnico IS NOT NULL AND LTRIM(RTRIM(@CodigoTecnico)) <> ''
            BEGIN
                SET @CodigoTecnico = UPPER(LTRIM(RTRIM(@CodigoTecnico)));

                IF @CodigoTecnico NOT LIKE 'TEC-[0-9][0-9][0-9]'
                    THROW 50007, N'El ID del técnico debe tener el formato TEC-000.', 1;

                IF EXISTS (SELECT 1 FROM jass.Tecnicos WHERE Codigo = @CodigoTecnico AND IdTecnico <> @IdTecnico)
                    THROW 50008, N'Ese ID de técnico ya está registrado.', 1;

                UPDATE jass.Tecnicos SET Codigo = @CodigoTecnico WHERE IdTecnico = @IdTecnico;
            END
        END
        ELSE
            SET @IdTecnico = NULL;

        IF EXISTS (SELECT 1 FROM jass.Usuarios WHERE Correo = @Correo AND IdUsuario <> ISNULL(@IdUsuarioEdit, -1))
            THROW 50004, N'El correo ya está registrado.', 1;

        IF @IdUsuarioEdit IS NULL
        BEGIN
            IF @ClaveHash IS NULL OR LEN(@ClaveHash) < 20
                THROW 50005, N'La contraseña es obligatoria para un usuario nuevo.', 1;

            INSERT jass.Usuarios (Nombre, Correo, ClaveHash, IdPerfil, IdTecnico, Activo)
            VALUES (@Nombre, @Correo, @ClaveHash, @IdPerfil, @IdTecnico, @Activo);

            SET @IdUsuarioOut = SCOPE_IDENTITY();
        END
        ELSE
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioEdit)
                THROW 50006, N'El usuario no existe.', 1;

            UPDATE jass.Usuarios
            SET Nombre = @Nombre,
                Correo = @Correo,
                ClaveHash = ISNULL(@ClaveHash, ClaveHash),
                IdPerfil = @IdPerfil,
                IdTecnico = @IdTecnico,
                Activo = @Activo
            WHERE IdUsuario = @IdUsuarioEdit;

            SET @IdUsuarioOut = @IdUsuarioEdit;
        END

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;

        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));

        IF @@TRANCOUNT > 0 COMMIT;

        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_RegistrarCuenta
    @Nombre NVARCHAR(100),
    @Correo VARCHAR(150),
    @ClaveHash VARCHAR(255),
    @IdUsuarioOut INT OUTPUT,
    @CodigoTecnico VARCHAR(20) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        SET @Correo = LOWER(LTRIM(RTRIM(@Correo)));

        IF @Correo NOT LIKE '%@%.%'
            THROW 50002, N'El correo no tiene un formato válido.', 1;

        IF @ClaveHash IS NULL OR LEN(@ClaveHash) < 20
            THROW 50005, N'La contraseña es obligatoria.', 1;

        IF EXISTS (SELECT 1 FROM jass.Usuarios WHERE Correo = @Correo)
            THROW 50004, N'Ya existe una cuenta con ese correo.', 1;

        SET @Nombre = LTRIM(RTRIM(@Nombre));

        DECLARE @NombreCompacto NVARCHAR(100) =
            UPPER(REPLACE(REPLACE(REPLACE(REPLACE(@Nombre, N' ', N''), N'-', N''), N'_', N''), N'.', N''));

        IF @NombreCompacto NOT LIKE N'%[^0-9]%'
           OR (@NombreCompacto LIKE N'TEC[0-9]%' AND SUBSTRING(@NombreCompacto, 4, 100) NOT LIKE N'%[^0-9]%')
           OR (@NombreCompacto LIKE N'TECNICO[0-9]%' AND SUBSTRING(@NombreCompacto, 8, 100) NOT LIKE N'%[^0-9]%')
           OR EXISTS (SELECT 1 FROM jass.Tecnicos WHERE UPPER(Codigo) = UPPER(@Nombre))
            THROW 50009, N'El nombre no puede ser un ID (por ejemplo TEC-001). Escriba su nombre completo.', 1;

        DECLARE @IdTecnico INT = (SELECT IdTecnico FROM jass.Tecnicos WHERE Correo = @Correo);

        IF @IdTecnico IS NULL
           AND (EXISTS (SELECT 1 FROM jass.Usuarios WHERE LOWER(LTRIM(RTRIM(Nombre))) = LOWER(@Nombre))
             OR EXISTS (SELECT 1 FROM jass.Tecnicos WHERE LOWER(LTRIM(RTRIM(Nombre))) = LOWER(@Nombre)))
            THROW 50010, N'Ya existe una cuenta con ese nombre.', 1;

        IF @IdTecnico IS NOT NULL
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM jass.Tecnicos WHERE IdTecnico = @IdTecnico AND Activo = 1)
                THROW 50007, N'El técnico asociado a ese correo está inactivo. Contacte al administrador.', 1;

            IF EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdTecnico = @IdTecnico)
                THROW 50008, N'Ese técnico ya tiene una cuenta registrada.', 1;

            SELECT @CodigoTecnico = Codigo FROM jass.Tecnicos WHERE IdTecnico = @IdTecnico;
        END
        ELSE
        BEGIN
            DECLARE @Numero INT = 1;
            WHILE @Numero <= 999
              AND EXISTS (SELECT 1 FROM jass.Tecnicos WHERE Codigo = 'TEC-' + RIGHT('000' + CAST(@Numero AS VARCHAR(3)), 3))
                SET @Numero += 1;
            IF @Numero > 999
                THROW 50011, N'No hay IDs de técnico disponibles.', 1;
            SET @CodigoTecnico = 'TEC-' + RIGHT('000' + CAST(@Numero AS VARCHAR(3)), 3);

            INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo)
            VALUES (@CodigoTecnico, @Nombre, @Correo, N'General', 1);

            SET @IdTecnico = SCOPE_IDENTITY();
        END

        INSERT jass.Usuarios (Nombre, Correo, ClaveHash, IdPerfil, IdTecnico, Activo)
        VALUES (@Nombre, @Correo, @ClaveHash, 3, @IdTecnico, 1);

        SET @IdUsuarioOut = SCOPE_IDENTITY();

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;

        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), 'REGISTRO');

        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_GuardarArea
    @IdArea INT = NULL,
    @Nombre NVARCHAR(80),
    @IdUsuarioSesion INT,
    @IdAreaOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
            THROW 50001, N'Solo el administrador puede guardar áreas.', 1;

        IF EXISTS (SELECT 1 FROM jass.Areas WHERE Nombre = @Nombre AND IdArea <> ISNULL(@IdArea, -1))
            THROW 50002, N'El área ya existe.', 1;

        IF @IdArea IS NULL
        BEGIN
            INSERT jass.Areas (Nombre) VALUES (@Nombre);
            SET @IdAreaOut = SCOPE_IDENTITY();
        END
        ELSE
        BEGIN
            UPDATE jass.Areas SET Nombre = @Nombre WHERE IdArea = @IdArea;
            SET @IdAreaOut = @IdArea;
        END

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_GuardarEquipo
    @IdEquipo INT = NULL,
    @Codigo VARCHAR(20),
    @Nombre NVARCHAR(100),
    @IdArea INT,
    @Estado VARCHAR(20),
    @Ubicacion NVARCHAR(100) = NULL,
    @IdUsuarioSesion INT,
    @IdEquipoOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
            THROW 50001, N'Solo el administrador puede guardar equipos.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Areas WHERE IdArea = @IdArea)
            THROW 50002, N'El área no existe.', 1;

        IF @Estado NOT IN ('Operativo', 'Averiado', 'En mantenimiento')
            THROW 50003, N'El estado del equipo no es válido.', 1;

        IF EXISTS (SELECT 1 FROM jass.Equipos WHERE Codigo = @Codigo AND IdEquipo <> ISNULL(@IdEquipo, -1))
            THROW 50004, N'El código de equipo ya existe.', 1;

        IF @IdEquipo IS NULL
        BEGIN
            INSERT jass.Equipos (Codigo, Nombre, IdArea, Estado, Ubicacion)
            VALUES (@Codigo, @Nombre, @IdArea, @Estado, @Ubicacion);
            SET @IdEquipoOut = SCOPE_IDENTITY();
        END
        ELSE
        BEGIN
            UPDATE jass.Equipos
            SET Codigo = @Codigo, Nombre = @Nombre, IdArea = @IdArea, Estado = @Estado, Ubicacion = @Ubicacion
            WHERE IdEquipo = @IdEquipo;
            SET @IdEquipoOut = @IdEquipo;
        END

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_GuardarTecnico
    @IdTecnico INT = NULL,
    @Codigo VARCHAR(20),
    @Nombre NVARCHAR(100),
    @Correo VARCHAR(150),
    @Especialidad NVARCHAR(80) = NULL,
    @Activo BIT,
    @IdUsuarioSesion INT,
    @IdTecnicoOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
            THROW 50001, N'Solo el administrador puede guardar técnicos.', 1;

        SET @Codigo = UPPER(LTRIM(RTRIM(@Codigo)));

        IF @Codigo LIKE 'TECNICO[0-9]%' OR @Codigo NOT LIKE 'TEC-[0-9][0-9][0-9]'
            THROW 50006, N'El ID del técnico debe tener el formato TEC-000. No use tecnico1, tecnico2 ni tecnico3.', 1;

        IF EXISTS (SELECT 1 FROM jass.Tecnicos WHERE Correo = @Correo AND IdTecnico <> ISNULL(@IdTecnico, -1))
            THROW 50002, N'El correo del técnico ya existe.', 1;

        IF EXISTS (SELECT 1 FROM jass.Tecnicos WHERE Codigo = @Codigo AND IdTecnico <> ISNULL(@IdTecnico, -1))
            THROW 50007, N'Ese ID de técnico ya está registrado.', 1;

        IF @Activo = 0 AND EXISTS (SELECT 1 FROM jass.Ordenes WHERE IdTecnico = @IdTecnico AND Estado <> 'Cerrada')
            THROW 50003, N'No se puede desactivar un técnico con órdenes activas.', 1;

        IF @IdTecnico IS NULL
        BEGIN
            INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo)
            VALUES (@Codigo, @Nombre, @Correo, @Especialidad, @Activo);
            SET @IdTecnicoOut = SCOPE_IDENTITY();
        END
        ELSE
        BEGIN
            UPDATE jass.Tecnicos
            SET Codigo = @Codigo, Nombre = @Nombre, Correo = @Correo, Especialidad = @Especialidad, Activo = @Activo
            WHERE IdTecnico = @IdTecnico;
            SET @IdTecnicoOut = @IdTecnico;
        END

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_GuardarRepuesto
    @IdRepuesto INT = NULL,
    @Clave VARCHAR(30),
    @Nombre NVARCHAR(100),
    @Existencia INT,
    @StockMinimo INT,
    @IdUsuarioSesion INT,
    @IdRepuestoOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil = 1 AND Activo = 1)
            THROW 50001, N'Solo el administrador puede guardar repuestos.', 1;

        IF @Existencia < 0 OR @StockMinimo < 0
            THROW 50002, N'La existencia y el mínimo no pueden ser negativos.', 1;

        IF EXISTS (SELECT 1 FROM jass.Repuestos WHERE Clave = @Clave AND IdRepuesto <> ISNULL(@IdRepuesto, -1))
            THROW 50003, N'La clave ya existe.', 1;

        IF @IdRepuesto IS NULL
        BEGIN
            INSERT jass.Repuestos (Clave, Nombre, Existencia, StockMinimo)
            VALUES (@Clave, @Nombre, @Existencia, @StockMinimo);
            SET @IdRepuestoOut = SCOPE_IDENTITY();
        END
        ELSE
        BEGIN
            UPDATE jass.Repuestos
            SET Clave = @Clave, Nombre = @Nombre, Existencia = @Existencia, StockMinimo = @StockMinimo
            WHERE IdRepuesto = @IdRepuesto;
            SET @IdRepuestoOut = @IdRepuesto;
        END

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_AjustarRepuesto
    @IdRepuesto INT,
    @Cantidad INT,
    @Tipo VARCHAR(10),
    @IdUsuarioSesion INT,
    @ExistenciaOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil IN (1, 2) AND Activo = 1)
            THROW 50001, N'Solo el administrador o el supervisor pueden ajustar existencias.', 1;

        IF @Cantidad <= 0
            THROW 50002, N'La cantidad debe ser mayor que cero.', 1;

        IF @Tipo NOT IN ('AGREGAR', 'QUITAR')
            THROW 50003, N'El movimiento debe ser AGREGAR o QUITAR.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Repuestos WHERE IdRepuesto = @IdRepuesto)
            THROW 50004, N'El repuesto no existe.', 1;

        IF @Tipo = 'AGREGAR'
        BEGIN
            UPDATE jass.Repuestos WITH (UPDLOCK, ROWLOCK)
            SET Existencia = Existencia + @Cantidad
            WHERE IdRepuesto = @IdRepuesto;
        END
        ELSE
        BEGIN
            UPDATE jass.Repuestos WITH (UPDLOCK, ROWLOCK)
            SET Existencia = Existencia - @Cantidad
            WHERE IdRepuesto = @IdRepuesto
              AND Existencia >= @Cantidad;

            IF @@ROWCOUNT = 0
                THROW 50005, N'Stock insuficiente para quitar piezas.', 1;
        END

        SELECT @ExistenciaOut = Existencia FROM jass.Repuestos WHERE IdRepuesto = @IdRepuesto;

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

GO

-- 8. PROCEDIMIENTOS DE ORDENES

CREATE PROCEDURE jass.usp_AbrirOrden
    @IdEquipo INT,
    @Prioridad TINYINT,
    @Descripcion NVARCHAR(500),
    @IdUsuarioSesion INT,
    @IdOrdenOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Folio VARCHAR(20);

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil IN (1, 2, 3) AND Activo = 1)
            THROW 50001, N'Solo el administrador, el supervisor o el técnico pueden abrir órdenes.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Equipos WHERE IdEquipo = @IdEquipo)
            THROW 50002, N'El equipo no existe.', 1;

        IF @Prioridad NOT BETWEEN 1 AND 3
            THROW 50003, N'La prioridad debe ser 1, 2 o 3.', 1;

        IF LTRIM(RTRIM(ISNULL(@Descripcion, N''))) = N''
            THROW 50004, N'La descripción de la falla es obligatoria.', 1;

        IF EXISTS (SELECT 1 FROM jass.Ordenes WHERE IdEquipo = @IdEquipo AND Estado <> 'Cerrada')
            THROW 50005, N'El equipo ya tiene una orden activa.', 1;

        SET @Folio = CONCAT('OT-', YEAR(SYSDATETIME()), '-', RIGHT('000000' + CONVERT(VARCHAR(10), NEXT VALUE FOR jass.seqFolio), 6));

        INSERT jass.Ordenes (Folio, IdEquipo, Apertura, Estado, Prioridad, DescripcionFalla)
        VALUES (@Folio, @IdEquipo, SYSDATETIME(), 'Abierta', @Prioridad, @Descripcion);

        SET @IdOrdenOut = SCOPE_IDENTITY();

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')));
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_AsignarTecnico
    @IdOrden INT,
    @IdTecnico INT,
    @IdUsuarioSesion INT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF NOT EXISTS (SELECT 1 FROM jass.Usuarios WHERE IdUsuario = @IdUsuarioSesion AND IdPerfil IN (1, 2) AND Activo = 1)
            THROW 50001, N'Solo el administrador o el supervisor pueden asignar técnicos.', 1;

        IF NOT EXISTS (
            SELECT 1 FROM jass.Tecnicos t
            WHERE t.IdTecnico = @IdTecnico AND t.Activo = 1
              AND NOT EXISTS (SELECT 1 FROM jass.Usuarios u WHERE u.IdTecnico = t.IdTecnico AND u.Activo = 0)
        )
            THROW 50002, N'El técnico no existe o está inactivo.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Ordenes WHERE IdOrden = @IdOrden AND Estado = 'Abierta')
            THROW 50003, N'La orden debe estar abierta para asignarla.', 1;

        UPDATE jass.Ordenes
        SET IdTecnico = @IdTecnico, Estado = 'Asignada'
        WHERE IdOrden = @IdOrden AND Estado = 'Abierta';

        IF @@ROWCOUNT = 0
            THROW 50004, N'No se pudo asignar la orden.', 1;

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario, IdOrden)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), @IdOrden);
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_RegistrarIntervencion
    @IdOrden INT,
    @IdTecnico INT,
    @Diagnostico NVARCHAR(4000),
    @Nota NVARCHAR(4000) = NULL,
    @IdUsuarioSesion INT,
    @IdIntervencionOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Perfil TINYINT;
    DECLARE @IdTecnicoSesion INT;

    BEGIN TRY
        BEGIN TRAN;

        SELECT @Perfil = IdPerfil, @IdTecnicoSesion = IdTecnico
        FROM jass.Usuarios
        WHERE IdUsuario = @IdUsuarioSesion AND Activo = 1;

        IF @Perfil IS NULL
            THROW 50001, N'El usuario no está activo.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Ordenes WHERE IdOrden = @IdOrden AND Estado = 'Asignada' AND IdTecnico = @IdTecnico)
            THROW 50002, N'La orden debe estar asignada al técnico.', 1;

        IF @Perfil = 3 AND @IdTecnicoSesion <> @IdTecnico
            THROW 50003, N'El técnico solo puede documentar sus propias órdenes.', 1;

        IF @Perfil NOT IN (1, 2, 3)
            THROW 50004, N'El perfil no está autorizado.', 1;

        IF LTRIM(RTRIM(ISNULL(@Diagnostico, N''))) = N''
            THROW 50005, N'El diagnóstico es obligatorio.', 1;

        INSERT jass.Intervenciones (IdOrden, IdTecnico, Fecha)
        VALUES (@IdOrden, @IdTecnico, SYSDATETIME());

        SET @IdIntervencionOut = SCOPE_IDENTITY();

        OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;

        INSERT jass.IntervencionesNotas (IdIntervencion, Diagnostico, NotaTecnica)
        VALUES
        (
            @IdIntervencionOut,
            ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Diagnostico),
            CASE WHEN @Nota IS NULL OR LTRIM(RTRIM(@Nota)) = N'' THEN NULL ELSE ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Nota) END
        );

        CLOSE SYMMETRIC KEY KeyJass;

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        IF EXISTS (SELECT 1 FROM sys.openkeys WHERE key_name = 'KeyJass') CLOSE SYMMETRIC KEY KeyJass;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario, IdOrden)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), @IdOrden);
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_CerrarOrden
    @IdOrden INT,
    @IdTecnico INT,
    @Diagnostico NVARCHAR(4000),
    @Nota NVARCHAR(4000) = NULL,
    @ConsumosJson NVARCHAR(MAX) = N'[]',
    @IdUsuarioSesion INT,
    @IdIntervencionOut INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Perfil TINYINT;
    DECLARE @IdTecnicoSesion INT;
    DECLARE @IdRepuesto INT;
    DECLARE @Cantidad INT;
    DECLARE @Items TABLE (IdRepuesto INT NOT NULL PRIMARY KEY, Cantidad INT NOT NULL);
    DECLARE @Mensaje NVARCHAR(4000);

    BEGIN TRY
        BEGIN TRAN;

        SELECT @Perfil = IdPerfil, @IdTecnicoSesion = IdTecnico
        FROM jass.Usuarios
        WHERE IdUsuario = @IdUsuarioSesion AND Activo = 1;

        IF @Perfil IS NULL
            THROW 50001, N'El usuario no está activo.', 1;

        IF @Perfil = 3 AND (@IdTecnicoSesion IS NULL OR @IdTecnicoSesion <> @IdTecnico)
            THROW 50002, N'El técnico solo puede cerrar sus propias órdenes.', 1;

        IF NOT EXISTS (SELECT 1 FROM jass.Ordenes WHERE IdOrden = @IdOrden AND Estado = 'Asignada' AND IdTecnico = @IdTecnico)
            THROW 50003, N'La orden debe estar asignada al técnico y pendiente de cierre.', 1;

        IF LTRIM(RTRIM(ISNULL(@Diagnostico, N''))) = N''
            THROW 50004, N'El diagnóstico es obligatorio para cerrar la orden.', 1;

        IF @ConsumosJson IS NULL OR LTRIM(RTRIM(@ConsumosJson)) = N''
            SET @ConsumosJson = N'[]';

        IF EXISTS
        (
            SELECT 1
            FROM OPENJSON(@ConsumosJson) WITH (IdRepuesto INT '$.id_repuesto', Cantidad INT '$.cantidad')
            WHERE IdRepuesto IS NULL OR Cantidad IS NULL OR Cantidad <= 0
        )
            THROW 50005, N'Cada repuesto debe tener una cantidad positiva.', 1;

        INSERT @Items (IdRepuesto, Cantidad)
        SELECT IdRepuesto, SUM(Cantidad)
        FROM OPENJSON(@ConsumosJson) WITH (IdRepuesto INT '$.id_repuesto', Cantidad INT '$.cantidad')
        GROUP BY IdRepuesto;

        INSERT jass.Intervenciones (IdOrden, IdTecnico, Fecha)
        VALUES (@IdOrden, @IdTecnico, SYSDATETIME());

        SET @IdIntervencionOut = SCOPE_IDENTITY();

        OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;

        INSERT jass.IntervencionesNotas (IdIntervencion, Diagnostico, NotaTecnica)
        VALUES
        (
            @IdIntervencionOut,
            ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Diagnostico),
            CASE WHEN @Nota IS NULL OR LTRIM(RTRIM(@Nota)) = N'' THEN NULL ELSE ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Nota) END
        );

        CLOSE SYMMETRIC KEY KeyJass;

        DECLARE cConsumos CURSOR LOCAL FAST_FORWARD FOR
            SELECT IdRepuesto, Cantidad FROM @Items ORDER BY IdRepuesto;

        OPEN cConsumos;
        FETCH NEXT FROM cConsumos INTO @IdRepuesto, @Cantidad;

        WHILE @@FETCH_STATUS = 0
        BEGIN
            UPDATE jass.Repuestos WITH (UPDLOCK, ROWLOCK)
            SET Existencia = Existencia - @Cantidad
            WHERE IdRepuesto = @IdRepuesto AND Existencia >= @Cantidad;

            IF @@ROWCOUNT = 0
            BEGIN
                SET @Mensaje = CONCAT(N'Stock insuficiente para el repuesto ', @IdRepuesto, N'. Se revierte toda la operación.');
                THROW 50013, @Mensaje, 1;
            END

            INSERT jass.Consumos (IdIntervencion, IdRepuesto, Cantidad)
            VALUES (@IdIntervencionOut, @IdRepuesto, @Cantidad);

            FETCH NEXT FROM cConsumos INTO @IdRepuesto, @Cantidad;
        END

        CLOSE cConsumos;
        DEALLOCATE cConsumos;

        UPDATE jass.Ordenes
        SET Estado = 'Cerrada', FechaCierre = SYSDATETIME()
        WHERE IdOrden = @IdOrden AND Estado = 'Asignada';

        IF @@ROWCOUNT = 0
            THROW 50006, N'No se pudo cerrar la orden.', 1;

        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        IF CURSOR_STATUS('local', 'cConsumos') = 1 CLOSE cConsumos;
        IF CURSOR_STATUS('local', 'cConsumos') >= -1 DEALLOCATE cConsumos;
        IF EXISTS (SELECT 1 FROM sys.openkeys WHERE key_name = 'KeyJass') CLOSE SYMMETRIC KEY KeyJass;
        INSERT jass.Errores (Procedimiento, Codigo, Mensaje, Usuario, IdOrden)
        VALUES (ERROR_PROCEDURE(), ERROR_NUMBER(), ERROR_MESSAGE(), CONVERT(NVARCHAR(100), SESSION_CONTEXT(N'jass_usuario')), @IdOrden);
        IF @@TRANCOUNT > 0 COMMIT;
        THROW;
    END CATCH;
END;
GO

CREATE PROCEDURE jass.usp_LeerIntervencion
    @IdIntervencion INT,
    @IdUsuarioSesion INT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Perfil TINYINT;
    DECLARE @IdTecnicoSesion INT;
    DECLARE @IdTecnicoOrden INT;

    SELECT @Perfil = IdPerfil, @IdTecnicoSesion = IdTecnico
    FROM jass.Usuarios
    WHERE IdUsuario = @IdUsuarioSesion AND Activo = 1;

    IF @Perfil IS NULL
        THROW 50001, N'El usuario no está activo.', 1;

    SELECT @IdTecnicoOrden = o.IdTecnico
    FROM jass.Intervenciones i
    INNER JOIN jass.Ordenes o ON o.IdOrden = i.IdOrden
    WHERE i.IdIntervencion = @IdIntervencion;

    IF @IdTecnicoOrden IS NULL
        THROW 50002, N'La intervención no existe.', 1;

    IF @Perfil = 3 AND @IdTecnicoSesion <> @IdTecnicoOrden
        THROW 50003, N'No tiene permiso para leer estas notas técnicas.', 1;

    OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;

    SELECT
        i.IdIntervencion,
        i.IdOrden,
        i.IdTecnico,
        i.Fecha,
        CONVERT(NVARCHAR(4000), DECRYPTBYKEY(n.Diagnostico)) AS Diagnostico,
        CONVERT(NVARCHAR(4000), DECRYPTBYKEY(n.NotaTecnica)) AS NotaTecnica
    FROM jass.Intervenciones i
    INNER JOIN jass.IntervencionesNotas n ON n.IdIntervencion = i.IdIntervencion
    WHERE i.IdIntervencion = @IdIntervencion;

    CLOSE SYMMETRIC KEY KeyJass;
END;
GO

GO

-- 9. PROCEDIMIENTOS DE TABLERO Y REPORTES

CREATE PROCEDURE jass.usp_Dashboard
    @IdPerfil TINYINT,
    @IdTecnico INT = NULL
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        (SELECT COUNT(*) FROM jass.Ordenes WHERE Estado = 'Abierta' AND (@IdPerfil <> 3 OR IdTecnico = @IdTecnico)) AS Abiertas,
        (SELECT COUNT(*) FROM jass.Ordenes WHERE Estado = 'Asignada' AND (@IdPerfil <> 3 OR IdTecnico = @IdTecnico)) AS Asignadas,
        (SELECT COUNT(*) FROM jass.Ordenes WHERE Estado = 'Cerrada' AND FechaCierre >= DATEFROMPARTS(YEAR(SYSDATETIME()), MONTH(SYSDATETIME()), 1) AND (@IdPerfil <> 3 OR IdTecnico = @IdTecnico)) AS CerradasMes,
        (SELECT COUNT(*) FROM jass.Equipos WHERE Estado <> 'Operativo') AS EquiposAveriados,
        (SELECT COUNT(*) FROM jass.Repuestos WHERE Existencia <= StockMinimo) AS StockBajo,
        (SELECT COUNT(*) FROM jass.Ordenes WHERE Estado = 'Asignada' AND IdTecnico = @IdTecnico) AS MisAsignadas;
END;
GO

CREATE PROCEDURE jass.usp_ReporteFallasPorArea
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        a.IdArea,
        a.Nombre AS Area,
        COUNT(o.IdOrden) AS TotalOrdenes,
        SUM(CASE WHEN o.Estado = 'Abierta' THEN 1 ELSE 0 END) AS Abiertas,
        SUM(CASE WHEN o.Estado = 'Asignada' THEN 1 ELSE 0 END) AS Asignadas,
        SUM(CASE WHEN o.Estado = 'Cerrada' THEN 1 ELSE 0 END) AS Cerradas,
        COUNT(DISTINCT o.IdEquipo) AS Equipos,
        CAST(AVG(CASE WHEN o.Estado = 'Cerrada' THEN DATEDIFF(DAY, o.Apertura, o.FechaCierre) END) AS DECIMAL(10,1)) AS PromedioDias
    FROM jass.Areas a
    LEFT JOIN jass.Equipos e ON e.IdArea = a.IdArea
    LEFT JOIN jass.Ordenes o ON o.IdEquipo = e.IdEquipo
    GROUP BY a.IdArea, a.Nombre
    ORDER BY TotalOrdenes DESC, a.Nombre;
END;
GO

CREATE PROCEDURE jass.usp_CierresPorAreaMes
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        Mes,
        ISNULL([Eléctrica], 0) AS [Eléctrica],
        ISNULL([Mecánica], 0) AS [Mecánica],
        ISNULL([Instrumentación], 0) AS [Instrumentación],
        ISNULL([Servicios Auxiliares], 0) AS [Servicios Auxiliares],
        ISNULL([Eléctrica], 0) + ISNULL([Mecánica], 0) + ISNULL([Instrumentación], 0) + ISNULL([Servicios Auxiliares], 0) AS Total
    FROM
    (
        SELECT
            CONVERT(CHAR(7), o.FechaCierre, 120) AS Mes,
            a.Nombre AS Area,
            o.IdOrden
        FROM jass.Ordenes o
        INNER JOIN jass.Equipos e ON e.IdEquipo = o.IdEquipo
        INNER JOIN jass.Areas a ON a.IdArea = e.IdArea
        WHERE o.Estado = 'Cerrada' AND o.FechaCierre IS NOT NULL
    ) AS Origen
    PIVOT
    (
        COUNT(IdOrden) FOR Area IN ([Eléctrica], [Mecánica], [Instrumentación], [Servicios Auxiliares])
    ) AS Pivote
    ORDER BY Mes;
END;
GO

CREATE PROCEDURE jass.usp_EquiposRecurrentes
AS
BEGIN
    SET NOCOUNT ON;

    SELECT TOP (10)
        e.IdEquipo,
        e.Codigo,
        e.Nombre,
        a.Nombre AS Area,
        COUNT(o.IdOrden) AS Fallas,
        DENSE_RANK() OVER (ORDER BY COUNT(o.IdOrden) DESC) AS Posicion,
        MAX(o.Apertura) AS UltimaFalla
    FROM jass.Equipos e
    INNER JOIN jass.Areas a ON a.IdArea = e.IdArea
    INNER JOIN jass.Ordenes o ON o.IdEquipo = e.IdEquipo
    WHERE o.Apertura >= DATEADD(DAY, -90, SYSDATETIME())
    GROUP BY e.IdEquipo, e.Codigo, e.Nombre, a.Nombre
    HAVING COUNT(o.IdOrden) >= 2
    ORDER BY Fallas DESC, UltimaFalla DESC;
END;
GO

GO

-- 10. SEGURIDAD Y CIFRADO

IF NOT EXISTS (SELECT 1 FROM sys.symmetric_keys WHERE name = '##MS_DatabaseMasterKey##')
    CREATE MASTER KEY ENCRYPTION BY PASSWORD = 'Jass2026!Master';
GO

IF NOT EXISTS (SELECT 1 FROM sys.certificates WHERE name = 'CertJass')
    CREATE CERTIFICATE CertJass WITH SUBJECT = 'Cifrado de notas tecnicas - Industrias Jass';
GO

IF NOT EXISTS (SELECT 1 FROM sys.symmetric_keys WHERE name = 'KeyJass')
    CREATE SYMMETRIC KEY KeyJass WITH ALGORITHM = AES_256 ENCRYPTION BY CERTIFICATE CertJass;
GO

OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;
DECLARE @Prueba VARBINARY(8000) = ENCRYPTBYKEY(KEY_GUID('KeyJass'), N'Prueba de cifrado Industrias Jass');
SELECT @Prueba AS TextoCifrado, CONVERT(NVARCHAR(200), DECRYPTBYKEY(@Prueba)) AS TextoDescifrado;
CLOSE SYMMETRIC KEY KeyJass;
GO

-- 11. PERMISOS PARA LA APLICACION

IF DATABASE_PRINCIPAL_ID(N'jass_app_role') IS NULL
    CREATE ROLE jass_app_role;
GO

GRANT SELECT ON jass.vw_OrdenesDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_TecnicosDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_EquiposDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_Repuestos TO jass_app_role;
GRANT SELECT ON jass.vw_RankingEquipos TO jass_app_role;
GRANT SELECT ON jass.vw_Intervenciones TO jass_app_role;
GRANT SELECT ON jass.vw_Auditoria TO jass_app_role;
GRANT SELECT ON jass.vw_Errores TO jass_app_role;
GRANT SELECT ON jass.Areas TO jass_app_role;
GRANT SELECT ON jass.Equipos TO jass_app_role;
GRANT SELECT ON jass.Tecnicos TO jass_app_role;
GRANT SELECT ON jass.Ordenes TO jass_app_role;
GRANT SELECT ON jass.Intervenciones TO jass_app_role;
GRANT SELECT ON jass.Consumos TO jass_app_role;
GRANT SELECT ON jass.Repuestos TO jass_app_role;
GRANT SELECT ON jass.AuditoriaOrdenes TO jass_app_role;
GRANT SELECT ON jass.AuditoriaIntervenciones TO jass_app_role;
GRANT SELECT ON jass.AuditoriaRepuestos TO jass_app_role;
GRANT SELECT ON jass.Errores TO jass_app_role;
DENY SELECT ON jass.IntervencionesNotas TO jass_app_role;
DENY SELECT ON jass.Usuarios TO jass_app_role;
GRANT EXECUTE ON SCHEMA::jass TO jass_app_role;
GO

IF IS_SRVROLEMEMBER('sysadmin') = 1
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'jass_app')
        EXEC(N'CREATE LOGIN jass_app WITH PASSWORD = ''JassApp2026!'', CHECK_POLICY = OFF;');
END
GO

IF EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'jass_app')
   AND NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'jass_app')
    CREATE USER jass_app FOR LOGIN jass_app;
GO

IF EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'jass_app')
    ALTER ROLE jass_app_role ADD MEMBER jass_app;
GO

GO

-- 12. DATOS DE PRUEBA - CATALOGOS Y USUARIOS

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

INSERT jass.Areas (Nombre) VALUES
(N'Eléctrica'),
(N'Mecánica'),
(N'Instrumentación'),
(N'Servicios Auxiliares');
GO

INSERT jass.Equipos (Codigo, Nombre, IdArea, Estado, Ubicacion) VALUES
('MOTOR-01', N'Motor principal', 1, 'Operativo', N'Línea 1'),
('BOMBA-02', N'Bomba centrífuga', 2, 'Operativo', N'Cuarto de bombas'),
('COMPRESOR-03', N'Compresor de tornillo', 2, 'Operativo', N'Sala de máquinas'),
('BANDA-04', N'Banda transportadora', 2, 'Operativo', N'Línea 2'),
('TABLERO-05', N'Tablero de control', 1, 'Operativo', N'Subestación'),
('TORNO-06', N'Torno CNC', 2, 'Operativo', N'Taller'),
('PLC-07', N'PLC de línea', 3, 'Operativo', N'Línea 1'),
('CALDERA-08', N'Caldera industrial', 4, 'Operativo', N'Casa de calderas'),
('GRUA-09', N'Grúa de izaje', 2, 'Operativo', N'Nave principal'),
('CHILLER-10', N'Chiller de proceso', 4, 'Operativo', N'Azotea'),
('SENSOR-11', N'Sensor de temperatura', 3, 'Operativo', N'Horno 2'),
('PRENSA-12', N'Prensa hidráulica', 2, 'Operativo', N'Línea 3');
GO

INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo) VALUES
('TEC-001', N'Lidia Robles', 'lidia.robles@industriasjass.mx', N'Eléctrica', 1),
('TEC-002', N'Alejandro Gallur', 'alejandro.gallur@industriasjass.mx', N'Mecánica', 1),
('TEC-003', N'Paris Trejo', 'paris.trejo@industriasjass.mx', N'Instrumentación', 1),
('TEC-004', N'Juan Perez', 'juan.perez@industriasjass.mx', N'Servicios Auxiliares', 1),
('TEC-005', N'Claudia Sanchez', 'claudia.sanchez@industriasjass.mx', N'Mecánica', 1),
('TEC-006', N'Bianca Salgado', 'bianca.salgado@industriasjass.mx', N'Eléctrica', 1);
GO

INSERT jass.Usuarios (Nombre, Correo, ClaveHash, IdPerfil, IdTecnico, Activo) VALUES
(N'Rodrigo Salas', 'admin@industriasjass.mx', 'pbkdf2:sha256:1000000$VTB3AzbLMqalcB5G$21483cb9120a486e7136c9f13269335d3379603f470019a34d68cb6c231f091e', 1, NULL, 1),
(N'Janahy Robles', 'supervisor@industriasjass.mx', 'pbkdf2:sha256:1000000$4o0cIS6vBQvC4m0b$4af9bbc9be20ec38201b850fe30b414cd4d58a60e25fb581904061fe76c949c4', 2, NULL, 1),
(N'Lidia Robles', 'lidia.robles@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 1, 1),
(N'Alejandro Gallur', 'alejandro.gallur@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 2, 1),
(N'Paris Trejo', 'paris.trejo@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 3, 1),
(N'Juan Perez', 'juan.perez@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 4, 1),
(N'Claudia Sanchez', 'claudia.sanchez@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 5, 1),
(N'Bianca Salgado', 'bianca.salgado@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 6, 1);
GO

INSERT jass.Repuestos (Clave, Nombre, Existencia, StockMinimo) VALUES
('ROD-6205', N'Rodamiento 6205', 12, 4),
('FUS-10A', N'Fusible 10 A', 25, 8),
('SEN-PT100', N'Sensor PT100', 4, 3),
('ACEITE-ISO46', N'Aceite hidráulico ISO 46', 18, 6),
('BANDA-A42', N'Banda A-42', 6, 3),
('CONTACTOR-25A', N'Contactor 25 A', 8, 2),
('FILTRO-AIRE', N'Filtro de aire', 10, 4),
('GRASA-LITIO', N'Grasa de litio', 15, 5),
('SELLO-MEC', N'Sello mecánico', 3, 2),
('CORREA-B58', N'Correa B-58', 5, 3);
GO

GO

-- 13. DATOS DE PRUEBA - ORDENES E INTERVENCIONES

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

CREATE TABLE #Seed
(
    IdSeed        INT IDENTITY(1,1) PRIMARY KEY,
    IdEquipo      INT NOT NULL,
    IdTecnico     INT NULL,
    DiasApertura  INT NOT NULL,
    DiasCierre    INT NULL,
    Estado        VARCHAR(15) NOT NULL,
    Prioridad     TINYINT NOT NULL,
    Descripcion   NVARCHAR(500) NOT NULL,
    Diagnostico   NVARCHAR(4000) NULL,
    Nota          NVARCHAR(4000) NULL,
    IdRepuesto    INT NULL,
    Cantidad      INT NULL
);
GO

INSERT #Seed (IdEquipo, IdTecnico, DiasApertura, DiasCierre, Estado, Prioridad, Descripcion, Diagnostico, Nota, IdRepuesto, Cantidad) VALUES
(1, 1, 150, 149, 'Cerrada', 3, N'Sobrecalentamiento del motor', N'Rodamiento desgastado', N'Se reemplazó el rodamiento 6205 y se verificó la temperatura.', 1, 2),
(2, 2, 135, 133, 'Cerrada', 2, N'Fuga por sello mecánico', N'Sello mecánico vencido', N'Se cambió el sello y se probó sin fuga.', 9, 1),
(3, 2, 120, 118, 'Cerrada', 3, N'Vibración y ruido en compresor', N'Filtro de aire obstruido', N'Se reemplazó el filtro y se ajustó la vibración.', 7, 1),
(5, 1, 105, 103, 'Cerrada', 2, N'Contactor quemado', N'Contactor fuera de servicio', N'Se instaló contactor nuevo y se midió la protección.', 6, 2),
(4, 2, 90, 89, 'Cerrada', 1, N'Banda desalineada', N'Banda vencida', N'Se alineó la banda y se cambió la correa.', 10, 1),
(8, 4, 75, 72, 'Cerrada', 3, N'Lectura errática de temperatura', N'Sensor PT100 dañado', N'Se cambió el sensor y se verificó la lectura.', 3, 1),
(6, 2, 60, 58, 'Cerrada', 2, N'Falta de lubricación', N'Aceite degradado', N'Se realizó cambio de aceite y limpieza.', 4, 3),
(7, 3, 45, 44, 'Cerrada', 3, N'Fusible de control abierto', N'Fusible abierto por sobrecarga', N'Se reemplazó el fusible y se revisó el circuito.', 2, 4),
(1, 1, 40, 39, 'Cerrada', 2, N'Ruido en rodamiento', N'Rodamiento con desgaste', N'Se lubricó y se ajustó el conjunto.', 8, 1),
(2, 2, 30, 29, 'Cerrada', 2, N'Sello con desgaste', N'Sello mecánico con fuga', N'Se cambió el sello mecánico.', 9, 1),
(12, 2, 25, 24, 'Cerrada', 1, N'Ajuste de guías', N'Guías desajustadas', N'Se ajustaron las guías y se lubricó.', 8, 1),
(11, 3, 20, 19, 'Cerrada', 1, N'Falso contacto en sensor', N'Conector flojo', N'Se ajustó el conector y se aseguró el cableado.', 2, 1),
(6, 2, 15, 14, 'Cerrada', 2, N'Cambio de aceite programado', N'Aceite contaminado', N'Se realizó cambio de aceite.', 4, 2),
(9, 2, 55, 54, 'Cerrada', 3, N'Cable de izaje con desgaste', N'Cable con hilos rotos', N'Se reemplazó el cable y se inspeccionó el gancho.', 8, 1),
(11, 3, 10, 9, 'Cerrada', 2, N'Deriva de medición', N'Sensor descalibrado', N'Se calibró y se reemplazó el sensor.', 3, 1),
(2, 2, 5, NULL, 'Asignada', 3, N'Fuga en sello mecánico', NULL, NULL, NULL, NULL),
(3, NULL, 3, NULL, 'Abierta', 2, N'Vibración anormal', NULL, NULL, NULL, NULL),
(4, 2, 2, NULL, 'Asignada', 1, N'Banda desalineada', NULL, NULL, NULL, NULL),
(5, NULL, 1, NULL, 'Abierta', 3, N'Disparo de protección', NULL, NULL, NULL, NULL),
(10, NULL, 0, NULL, 'Abierta', 2, N'Baja presión de refrigerante', NULL, NULL, NULL, NULL);
GO

DECLARE @IdSeed INT, @IdEquipo INT, @IdTecnico INT, @DiasApertura INT, @DiasCierre INT;
DECLARE @Estado VARCHAR(15), @Prioridad TINYINT, @Descripcion NVARCHAR(500);
DECLARE @Diagnostico NVARCHAR(4000), @Nota NVARCHAR(4000), @IdRepuesto INT, @Cantidad INT;
DECLARE @Apertura DATETIME2(0), @Cierre DATETIME2(0), @Folio VARCHAR(20), @IdOrden INT, @IdIntervencion INT;

OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;

WHILE EXISTS (SELECT 1 FROM #Seed)
BEGIN
    SELECT TOP (1)
        @IdSeed = IdSeed, @IdEquipo = IdEquipo, @IdTecnico = IdTecnico,
        @DiasApertura = DiasApertura, @DiasCierre = DiasCierre, @Estado = Estado,
        @Prioridad = Prioridad, @Descripcion = Descripcion, @Diagnostico = Diagnostico,
        @Nota = Nota, @IdRepuesto = IdRepuesto, @Cantidad = Cantidad
    FROM #Seed
    ORDER BY IdSeed;

    DELETE #Seed WHERE IdSeed = @IdSeed;

    SET @Apertura = DATEADD(DAY, -@DiasApertura, SYSDATETIME());
    SET @Cierre = CASE WHEN @DiasCierre IS NULL THEN NULL ELSE DATEADD(DAY, -@DiasCierre, SYSDATETIME()) END;
    SET @Folio = CONCAT('OT-', YEAR(@Apertura), '-', RIGHT('000000' + CONVERT(VARCHAR(10), NEXT VALUE FOR jass.seqFolio), 6));

    INSERT jass.Ordenes (Folio, IdEquipo, IdTecnico, Apertura, Estado, Prioridad, DescripcionFalla, FechaCierre)
    VALUES (@Folio, @IdEquipo, @IdTecnico, @Apertura, @Estado, @Prioridad, @Descripcion, @Cierre);

    SET @IdOrden = SCOPE_IDENTITY();

    IF @Diagnostico IS NOT NULL
    BEGIN
        INSERT jass.Intervenciones (IdOrden, IdTecnico, Fecha)
        VALUES (@IdOrden, @IdTecnico, @Cierre);

        SET @IdIntervencion = SCOPE_IDENTITY();

        INSERT jass.IntervencionesNotas (IdIntervencion, Diagnostico, NotaTecnica)
        VALUES
        (
            @IdIntervencion,
            ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Diagnostico),
            ENCRYPTBYKEY(KEY_GUID('KeyJass'), @Nota)
        );

        IF @IdRepuesto IS NOT NULL AND @Cantidad IS NOT NULL
        BEGIN
            INSERT jass.Consumos (IdIntervencion, IdRepuesto, Cantidad)
            VALUES (@IdIntervencion, @IdRepuesto, @Cantidad);

            UPDATE jass.Repuestos
            SET Existencia = Existencia - @Cantidad
            WHERE IdRepuesto = @IdRepuesto;
        END
    END
END

CLOSE SYMMETRIC KEY KeyJass;

UPDATE e
SET e.Estado = CASE
    WHEN EXISTS (SELECT 1 FROM jass.Ordenes o WHERE o.IdEquipo = e.IdEquipo AND o.Estado <> 'Cerrada') THEN 'Averiado'
    ELSE 'Operativo'
END
FROM jass.Equipos e;

DROP TABLE #Seed;
GO

GO

-- 14. CASO DE ACEPTACION: 3 PIEZAS, DOS SOLICITUDES DE 2

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

UPDATE jass.Repuestos SET Existencia = 3 WHERE Clave = 'ROD-6205';
GO

DECLARE @IdOrdenA INT, @IdOrdenB INT, @IdIntervencion INT;

EXEC jass.usp_AbrirOrden @IdEquipo = 12, @Prioridad = 3, @Descripcion = N'Prueba de concurrencia A', @IdUsuarioSesion = 2, @IdOrdenOut = @IdOrdenA OUTPUT;
EXEC jass.usp_AbrirOrden @IdEquipo = 1, @Prioridad = 2, @Descripcion = N'Prueba de concurrencia B', @IdUsuarioSesion = 2, @IdOrdenOut = @IdOrdenB OUTPUT;

EXEC jass.usp_AsignarTecnico @IdOrden = @IdOrdenA, @IdTecnico = 1, @IdUsuarioSesion = 2;
EXEC jass.usp_AsignarTecnico @IdOrden = @IdOrdenB, @IdTecnico = 2, @IdUsuarioSesion = 2;

EXEC jass.usp_CerrarOrden
    @IdOrden = @IdOrdenA,
    @IdTecnico = 1,
    @Diagnostico = N'Rodamiento con ruido',
    @Nota = N'Lidia consume 2 piezas y confirma la operación.',
    @ConsumosJson = N'[{"id_repuesto":1,"cantidad":2}]',
    @IdUsuarioSesion = 3,
    @IdIntervencionOut = @IdIntervencion OUTPUT;

BEGIN TRY
    EXEC jass.usp_CerrarOrden
        @IdOrden = @IdOrdenB,
        @IdTecnico = 2,
        @Diagnostico = N'Sobrecalentamiento',
        @Nota = N'Alejandro intenta consumir 2 cuando queda 1; toda su transacción se revierte.',
        @ConsumosJson = N'[{"id_repuesto":1,"cantidad":2}]',
        @IdUsuarioSesion = 4,
        @IdIntervencionOut = @IdIntervencion OUTPUT;
END TRY
BEGIN CATCH
    SELECT ERROR_MESSAGE() AS ResultadoSegundaOperacion;
END CATCH;

SELECT Clave, Existencia AS StockFinal FROM jass.Repuestos WHERE Clave = 'ROD-6205';
SELECT IdOrden, Folio, Estado, FechaCierre FROM jass.Ordenes WHERE IdOrden IN (@IdOrdenA, @IdOrdenB) ORDER BY IdOrden;
SELECT IdError, Procedimiento, Codigo, Mensaje, IdOrden FROM jass.Errores WHERE IdOrden = @IdOrdenB ORDER BY IdError DESC;
GO

GO

-- 15. PLANES DE EJECUCION ANTES Y DESPUES DEL INDICE

USE ProyectoFInalDB;
GO

PRINT N'PLAN ANTES: indice deshabilitado';
DROP INDEX IF EXISTS IX_Ordenes_Estado_Apertura ON jass.Ordenes;
GO

SET SHOWPLAN_TEXT ON;
GO

SELECT IdOrden, Folio, Estado, Apertura
FROM jass.Ordenes
WHERE Estado = 'Asignada'
ORDER BY Apertura DESC;
GO

SET SHOWPLAN_TEXT OFF;
GO

PRINT N'PLAN DESPUES: indice habilitado';
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Ordenes_Estado_Apertura' AND object_id = OBJECT_ID('jass.Ordenes'))
    CREATE INDEX IX_Ordenes_Estado_Apertura ON jass.Ordenes(Estado, Apertura);
GO

SET SHOWPLAN_TEXT ON;
GO

SELECT IdOrden, Folio, Estado, Apertura
FROM jass.Ordenes
WHERE Estado = 'Asignada'
ORDER BY Apertura DESC;
GO

SET SHOWPLAN_TEXT OFF;
GO

GO

-- 16. CONSULTAS DE VERIFICACION Y EVIDENCIA

USE ProyectoFInalDB;
GO

PRINT N'1. Conteo de tablas';
SELECT 'Areas' AS Tabla, COUNT(*) AS Registros FROM jass.Areas
UNION ALL SELECT 'Equipos', COUNT(*) FROM jass.Equipos
UNION ALL SELECT 'Tecnicos', COUNT(*) FROM jass.Tecnicos
UNION ALL SELECT 'Usuarios', COUNT(*) FROM jass.Usuarios
UNION ALL SELECT 'Ordenes', COUNT(*) FROM jass.Ordenes
UNION ALL SELECT 'Intervenciones', COUNT(*) FROM jass.Intervenciones
UNION ALL SELECT 'Consumos', COUNT(*) FROM jass.Consumos
UNION ALL SELECT 'Repuestos', COUNT(*) FROM jass.Repuestos
UNION ALL SELECT 'AuditoriaOrdenes', COUNT(*) FROM jass.AuditoriaOrdenes
UNION ALL SELECT 'AuditoriaIntervenciones', COUNT(*) FROM jass.AuditoriaIntervenciones
UNION ALL SELECT 'AuditoriaRepuestos', COUNT(*) FROM jass.AuditoriaRepuestos
UNION ALL SELECT 'Errores', COUNT(*) FROM jass.Errores;
GO

PRINT N'2. Ordenes por estado';
SELECT Estado, COUNT(*) AS Total FROM jass.Ordenes GROUP BY Estado ORDER BY Estado;
GO

PRINT N'3. Stock y estado del repuesto';
SELECT Clave, Nombre, Existencia, StockMinimo, EstadoStock, Consumido
FROM jass.vw_Repuestos
ORDER BY Existencia, Clave;
GO

PRINT N'4. Notas cifradas y descifrado autorizado';
SELECT TOP (3) i.IdIntervencion, DATALENGTH(n.Diagnostico) AS BytesCifrados, DATALENGTH(n.NotaTecnica) AS BytesNota
FROM jass.Intervenciones i
INNER JOIN jass.IntervencionesNotas n ON n.IdIntervencion = i.IdIntervencion
ORDER BY i.IdIntervencion;
GO

EXEC jass.usp_LeerIntervencion @IdIntervencion = 1, @IdUsuarioSesion = 1;
GO

PRINT N'5. Ranking DENSE_RANK de equipos con mas fallas';
SELECT Posicion, Codigo, Nombre, Area, TotalFallas, UltimaFalla
FROM jass.vw_RankingEquipos
ORDER BY Posicion, Codigo;
GO

PRINT N'6. Cierres por area y mes con PIVOT';
EXEC jass.usp_CierresPorAreaMes;
GO

PRINT N'7. Fallas por area';
EXEC jass.usp_ReporteFallasPorArea;
GO

PRINT N'8. Equipos recurrentes en los ultimos 90 dias';
EXEC jass.usp_EquiposRecurrentes;
GO

PRINT N'9. Tablero';
EXEC jass.usp_Dashboard @IdPerfil = 1, @IdTecnico = NULL;
GO

PRINT N'10. Auditoria reciente';
SELECT TOP (15) Entidad, IdRegistro, Operacion, Fecha, Usuario, ValoresNuevos
FROM jass.vw_Auditoria
ORDER BY Fecha DESC, IdAuditoria DESC;
GO

PRINT N'11. Errores registrados';
SELECT TOP (10) IdError, Procedimiento, Codigo, Mensaje, IdOrden, Fecha
FROM jass.vw_Errores
ORDER BY IdError DESC;
GO

GO

-- 17. PRUEBAS DE RUPTURA

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

IF OBJECT_ID('tempdb..#Ruptura') IS NOT NULL DROP TABLE #Ruptura;
CREATE TABLE #Ruptura
(
    OrdenPrueba INT IDENTITY(1,1),
    Prueba NVARCHAR(160) NOT NULL,
    Resultado NVARCHAR(20) NOT NULL,
    Detalle NVARCHAR(500) NULL
);
GO

/* 1. Cerrar una orden con UPDATE directo, sin intervencion */
BEGIN TRY
    DECLARE @IdOrdenPrueba INT;
    SELECT TOP (1) @IdOrdenPrueba = IdOrden FROM jass.Ordenes WHERE Estado = 'Abierta' ORDER BY IdOrden;
    IF @IdOrdenPrueba IS NULL
        THROW 50999, N'No hay una orden abierta para la prueba.', 1;
    UPDATE jass.Ordenes
    SET Estado = 'Cerrada', FechaCierre = SYSDATETIME()
    WHERE IdOrden = @IdOrdenPrueba;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Cierre directo sin intervencion', N'VULNERABLE', N'La base acepto el UPDATE.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Cierre directo sin intervencion', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 2. Existencia negativa */
BEGIN TRY
    UPDATE jass.Repuestos SET Existencia = -5 WHERE Clave = 'ROD-6205';
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Existencia negativa', N'VULNERABLE', N'El CHECK no detuvo el UPDATE.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Existencia negativa', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 3. Consumo en cero o negativo */
BEGIN TRY
    INSERT jass.Consumos (IdIntervencion, IdRepuesto, Cantidad)
    SELECT TOP (1) i.IdIntervencion, r.IdRepuesto, 0
    FROM jass.Intervenciones i
    CROSS JOIN jass.Repuestos r
    WHERE NOT EXISTS
    (
        SELECT 1 FROM jass.Consumos c
        WHERE c.IdIntervencion = i.IdIntervencion AND c.IdRepuesto = r.IdRepuesto
    );
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Consumo con cantidad 0', N'VULNERABLE', N'Acepto cantidad no positiva.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Consumo con cantidad 0', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

BEGIN TRY
    INSERT jass.Consumos (IdIntervencion, IdRepuesto, Cantidad)
    SELECT TOP (1) i.IdIntervencion, r.IdRepuesto, -2
    FROM jass.Intervenciones i
    CROSS JOIN jass.Repuestos r
    WHERE NOT EXISTS
    (
        SELECT 1 FROM jass.Consumos c
        WHERE c.IdIntervencion = i.IdIntervencion AND c.IdRepuesto = r.IdRepuesto
    );
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Consumo negativo', N'VULNERABLE', N'Acepto cantidad negativa.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Consumo negativo', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 4. Estado y prioridad invalidos */
BEGIN TRY
    INSERT jass.Ordenes (Folio, IdEquipo, Apertura, Estado, Prioridad, DescripcionFalla)
    VALUES ('OT-TEST-INVALIDO', 1, SYSDATETIME(), 'Cancelada', 2, N'Estado que no existe');
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Estado de orden invalido', N'VULNERABLE', N'Acepto Cancelada.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Estado de orden invalido', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

BEGIN TRY
    INSERT jass.Ordenes (Folio, IdEquipo, Apertura, Estado, Prioridad, DescripcionFalla)
    VALUES ('OT-TEST-PRIO', 1, SYSDATETIME(), 'Abierta', 9, N'Prioridad fuera de rango');
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Prioridad fuera de 1 a 3', N'VULNERABLE', N'Acepto prioridad 9.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Prioridad fuera de 1 a 3', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 5. Dos ordenes activas del mismo equipo */
BEGIN TRY
    DECLARE @EquipoActivo INT;
    SELECT TOP (1) @EquipoActivo = IdEquipo FROM jass.Ordenes WHERE Estado <> 'Cerrada';
    INSERT jass.Ordenes (Folio, IdEquipo, Apertura, Estado, Prioridad, DescripcionFalla)
    VALUES ('OT-TEST-DOBLE', @EquipoActivo, SYSDATETIME(), 'Abierta', 2, N'Segunda orden activa');
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Segunda orden activa del mismo equipo', N'VULNERABLE', N'El indice unico no detuvo el alta.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Segunda orden activa del mismo equipo', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 6. ID de tecnico generico */
BEGIN TRY
    INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo)
    VALUES ('tecnico1', N'Alias generico', 'tecnico1@industriasjass.mx', N'General', 1);
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Alta de tecnico1', N'VULNERABLE', N'Acepto un alias en lugar de TEC-000.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Alta de tecnico1', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 7. Tecnico inactivo y tecnico sin permiso, via procedimientos */
BEGIN TRY
    DECLARE @IdInactivo INT, @IdOrdenAbierta INT, @IdOrdenAjena INT;
    IF NOT EXISTS (SELECT 1 FROM jass.Tecnicos WHERE Correo = 'inactivo.prueba@industriasjass.mx')
        INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo)
        VALUES ('TEC-909', N'Tecnico inactivo de prueba', 'inactivo.prueba@industriasjass.mx', N'General', 0);
    SELECT @IdInactivo = IdTecnico FROM jass.Tecnicos WHERE Correo = 'inactivo.prueba@industriasjass.mx';
    SELECT TOP (1) @IdOrdenAbierta = IdOrden FROM jass.Ordenes WHERE Estado = 'Abierta' ORDER BY IdOrden;
    EXEC jass.usp_AsignarTecnico @IdOrden = @IdOrdenAbierta, @IdTecnico = @IdInactivo, @IdUsuarioSesion = 2;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Asignar tecnico inactivo', N'VULNERABLE', N'El procedimiento acepto al inactivo.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Asignar tecnico inactivo', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

BEGIN TRY
    DECLARE @IdOrdenNueva INT, @EstadoNuevo VARCHAR(15), @TecnicoNuevo INT;
    EXEC jass.usp_AbrirOrden
        @IdEquipo = 6,
        @Prioridad = 2,
        @Descripcion = N'Reporte de falla de un tecnico',
        @IdUsuarioSesion = 3,
        @IdOrdenOut = @IdOrdenNueva OUTPUT;
    SELECT @EstadoNuevo = Estado, @TecnicoNuevo = IdTecnico FROM jass.Ordenes WHERE IdOrden = @IdOrdenNueva;
    IF @EstadoNuevo = 'Abierta' AND @TecnicoNuevo IS NULL
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'Tecnico reporta falla sin asignarse', N'BLOQUEADO', N'La orden queda Abierta y sin tecnico.');
    ELSE
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'Tecnico reporta falla sin asignarse', N'VULNERABLE', CONCAT(N'Estado=', @EstadoNuevo, N' Tecnico=', @TecnicoNuevo));
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Tecnico reporta falla sin asignarse', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

BEGIN TRY
    DECLARE @IdAjena INT, @Nota NVARCHAR(200);
    SELECT TOP (1) @IdAjena = i.IdIntervencion
    FROM jass.Intervenciones i
    INNER JOIN jass.Ordenes o ON o.IdOrden = i.IdOrden
    WHERE o.IdTecnico <> 2 OR o.IdTecnico IS NULL
    ORDER BY i.IdIntervencion;
    EXEC jass.usp_LeerIntervencion @IdIntervencion = @IdAjena, @IdUsuarioSesion = 4;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Leer notas de una orden ajena', N'VULNERABLE', N'Ivan leyo una nota que no le corresponde.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Leer notas de una orden ajena', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

BEGIN TRY
    EXEC jass.usp_ListarUsuarios @IdUsuarioSesion = 2;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Supervisor lista usuarios', N'VULNERABLE', N'El supervisor consulto usuarios.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Supervisor lista usuarios', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

/* 8. La cuenta de la aplicacion no lee tablas sensibles */
IF EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'jass_app')
BEGIN
    BEGIN TRY
        EXECUTE AS USER = 'jass_app';
        SELECT TOP (1) Correo FROM jass.Usuarios;
        REVERT;
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'jass_app lee Usuarios', N'VULNERABLE', N'El DENY no se aplico.');
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        REVERT;
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'jass_app lee Usuarios', N'BLOQUEADO', ERROR_MESSAGE());
    END CATCH;

    BEGIN TRY
        EXECUTE AS USER = 'jass_app';
        SELECT TOP (1) Diagnostico FROM jass.IntervencionesNotas;
        REVERT;
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'jass_app lee notas cifradas', N'VULNERABLE', N'El DENY no se aplico.');
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        REVERT;
        INSERT #Ruptura (Prueba, Resultado, Detalle)
        VALUES (N'jass_app lee notas cifradas', N'BLOQUEADO', ERROR_MESSAGE());
    END CATCH;
END
ELSE
BEGIN
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'jass_app lee Usuarios', N'OMITIDA', N'El usuario jass_app no existe en esta instancia.');
END;
GO

/* 9. Stock insuficiente revierte el cierre completo */
BEGIN TRY
    DECLARE @OrdenStock INT, @Intervencion INT, @Antes INT, @Despues INT;
    SELECT @Antes = Existencia FROM jass.Repuestos WHERE Clave = 'FUS-10A';
    UPDATE jass.Repuestos SET Existencia = 1 WHERE Clave = 'FUS-10A';

    EXEC jass.usp_AbrirOrden
        @IdEquipo = 7, @Prioridad = 2, @Descripcion = N'Prueba de stock',
        @IdUsuarioSesion = 2, @IdOrdenOut = @OrdenStock OUTPUT;
    EXEC jass.usp_AsignarTecnico @IdOrden = @OrdenStock, @IdTecnico = 1, @IdUsuarioSesion = 2;
    EXEC jass.usp_CerrarOrden
        @IdOrden = @OrdenStock, @IdTecnico = 1,
        @Diagnostico = N'Intento con exceso',
        @Nota = N'Debe revertirse.',
        @ConsumosJson = N'[{"id_repuesto":2,"cantidad":4}]',
        @IdUsuarioSesion = 3, @IdIntervencionOut = @Intervencion OUTPUT;

    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Cierre con stock insuficiente', N'VULNERABLE', N'El cierre se confirmo sin piezas.');
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    INSERT #Ruptura (Prueba, Resultado, Detalle)
    VALUES (N'Cierre con stock insuficiente', N'BLOQUEADO', ERROR_MESSAGE());
END CATCH;
GO

UPDATE jass.Repuestos SET Existencia = 25 WHERE Clave = 'FUS-10A';
GO

SELECT
    OrdenPrueba,
    Prueba,
    Resultado,
    Detalle
FROM #Ruptura
ORDER BY OrdenPrueba;
GO

SELECT
    SUM(CASE WHEN Resultado = 'BLOQUEADO' THEN 1 ELSE 0 END) AS Bloqueadas,
    SUM(CASE WHEN Resultado = 'VULNERABLE' THEN 1 ELSE 0 END) AS Vulnerables,
    SUM(CASE WHEN Resultado = 'OMITIDA' THEN 1 ELSE 0 END) AS Omitidas
FROM #Ruptura;
GO

DELETE t
FROM jass.Tecnicos t
WHERE t.Correo = 'inactivo.prueba@industriasjass.mx'
  AND NOT EXISTS (SELECT 1 FROM jass.Ordenes o WHERE o.IdTecnico = t.IdTecnico)
  AND NOT EXISTS (SELECT 1 FROM jass.Usuarios u WHERE u.IdTecnico = t.IdTecnico);
GO

GO

