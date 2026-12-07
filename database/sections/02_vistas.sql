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
