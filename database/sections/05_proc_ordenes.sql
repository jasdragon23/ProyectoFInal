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
