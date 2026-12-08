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
