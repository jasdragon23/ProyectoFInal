-- 10. SEGURIDAD Y CIFRADO

IF NOT EXISTS (SELECT 1 FROM sys.symmetric_keys WHERE name = '##MS_DatabaseMasterKey##')
    CREATE MASTER KEY ENCRYPTION BY PASSWORD = 'Jass2026!Master';
GO

IF NOT EXISTS (SELECT 1 FROM sys.certificates WHERE name = 'CertJass')
    CREATE CERTIFICATE CertJass WITH SUBJECT = 'Cifrado de notas tecnicas - Industrias Jass';
GO

IF NOT EXISTS (SELECT 1 FROM sys.symmetric_keys WHERE name = 'KeyJass')
    CREATE SYMMETRIC KEY KeyJass WITH ALGORITHM = AES_256 ENCRYPTION BY CERTIFICATE CertJass;
GO

OPEN SYMMETRIC KEY KeyJass DECRYPTION BY CERTIFICATE CertJass;
DECLARE @Prueba VARBINARY(8000) = ENCRYPTBYKEY(KEY_GUID('KeyJass'), N'Prueba de cifrado Industrias Jass');
SELECT @Prueba AS TextoCifrado, CONVERT(NVARCHAR(200), DECRYPTBYKEY(@Prueba)) AS TextoDescifrado;
CLOSE SYMMETRIC KEY KeyJass;
GO

-- 11. PERMISOS PARA LA APLICACION

IF DATABASE_PRINCIPAL_ID(N'jass_app_role') IS NULL
    CREATE ROLE jass_app_role;
GO

GRANT SELECT ON jass.vw_OrdenesDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_TecnicosDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_EquiposDetalle TO jass_app_role;
GRANT SELECT ON jass.vw_Repuestos TO jass_app_role;
GRANT SELECT ON jass.vw_RankingEquipos TO jass_app_role;
GRANT SELECT ON jass.vw_Intervenciones TO jass_app_role;
GRANT SELECT ON jass.vw_Auditoria TO jass_app_role;
GRANT SELECT ON jass.vw_Errores TO jass_app_role;
GRANT SELECT ON jass.Areas TO jass_app_role;
GRANT SELECT ON jass.Equipos TO jass_app_role;
GRANT SELECT ON jass.Tecnicos TO jass_app_role;
GRANT SELECT ON jass.Ordenes TO jass_app_role;
GRANT SELECT ON jass.Intervenciones TO jass_app_role;
GRANT SELECT ON jass.Consumos TO jass_app_role;
GRANT SELECT ON jass.Repuestos TO jass_app_role;
GRANT SELECT ON jass.AuditoriaOrdenes TO jass_app_role;
GRANT SELECT ON jass.AuditoriaIntervenciones TO jass_app_role;
GRANT SELECT ON jass.AuditoriaRepuestos TO jass_app_role;
GRANT SELECT ON jass.Errores TO jass_app_role;
DENY SELECT ON jass.IntervencionesNotas TO jass_app_role;
DENY SELECT ON jass.Usuarios TO jass_app_role;
GRANT EXECUTE ON SCHEMA::jass TO jass_app_role;
GO

IF IS_SRVROLEMEMBER('sysadmin') = 1
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'jass_app')
        EXEC(N'CREATE LOGIN jass_app WITH PASSWORD = ''JassApp2026!'', CHECK_POLICY = OFF;');
END
GO

IF EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'jass_app')
   AND NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'jass_app')
    CREATE USER jass_app FOR LOGIN jass_app;
GO

IF EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'jass_app')
    ALTER ROLE jass_app_role ADD MEMBER jass_app;
GO
