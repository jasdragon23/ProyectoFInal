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
