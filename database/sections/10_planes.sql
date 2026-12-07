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
