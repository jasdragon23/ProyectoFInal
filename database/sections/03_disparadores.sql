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
