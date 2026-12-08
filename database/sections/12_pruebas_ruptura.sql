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
