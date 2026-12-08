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
