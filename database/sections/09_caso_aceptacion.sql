-- 14. CASO DE ACEPTACION: 3 PIEZAS, DOS SOLICITUDES DE 2

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

UPDATE jass.Repuestos SET Existencia = 3 WHERE Clave = 'ROD-6205';
GO

DECLARE @IdOrdenA INT, @IdOrdenB INT, @IdIntervencion INT;

EXEC jass.usp_AbrirOrden @IdEquipo = 12, @Prioridad = 3, @Descripcion = N'Prueba de concurrencia A', @IdUsuarioSesion = 2, @IdOrdenOut = @IdOrdenA OUTPUT;
EXEC jass.usp_AbrirOrden @IdEquipo = 1, @Prioridad = 2, @Descripcion = N'Prueba de concurrencia B', @IdUsuarioSesion = 2, @IdOrdenOut = @IdOrdenB OUTPUT;

EXEC jass.usp_AsignarTecnico @IdOrden = @IdOrdenA, @IdTecnico = 1, @IdUsuarioSesion = 2;
EXEC jass.usp_AsignarTecnico @IdOrden = @IdOrdenB, @IdTecnico = 2, @IdUsuarioSesion = 2;

EXEC jass.usp_CerrarOrden
    @IdOrden = @IdOrdenA,
    @IdTecnico = 1,
    @Diagnostico = N'Rodamiento con ruido',
    @Nota = N'Lidia consume 2 piezas y confirma la operación.',
    @ConsumosJson = N'[{"id_repuesto":1,"cantidad":2}]',
    @IdUsuarioSesion = 3,
    @IdIntervencionOut = @IdIntervencion OUTPUT;

BEGIN TRY
    EXEC jass.usp_CerrarOrden
        @IdOrden = @IdOrdenB,
        @IdTecnico = 2,
        @Diagnostico = N'Sobrecalentamiento',
        @Nota = N'Alejandro intenta consumir 2 cuando queda 1; toda su transacción se revierte.',
        @ConsumosJson = N'[{"id_repuesto":1,"cantidad":2}]',
        @IdUsuarioSesion = 4,
        @IdIntervencionOut = @IdIntervencion OUTPUT;
END TRY
BEGIN CATCH
    SELECT ERROR_MESSAGE() AS ResultadoSegundaOperacion;
END CATCH;

SELECT Clave, Existencia AS StockFinal FROM jass.Repuestos WHERE Clave = 'ROD-6205';
SELECT IdOrden, Folio, Estado, FechaCierre FROM jass.Ordenes WHERE IdOrden IN (@IdOrdenA, @IdOrdenB) ORDER BY IdOrden;
SELECT IdError, Procedimiento, Codigo, Mensaje, IdOrden FROM jass.Errores WHERE IdOrden = @IdOrdenB ORDER BY IdError DESC;
GO
