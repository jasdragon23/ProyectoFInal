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
