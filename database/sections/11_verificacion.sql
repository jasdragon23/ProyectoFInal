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
