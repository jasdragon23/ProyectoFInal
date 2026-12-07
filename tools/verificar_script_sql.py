import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = os.path.join(BASE, "database", "ProyectoFInal.sql")

with open(RUTA, "r", encoding="utf-8") as archivo:
    sql = archivo.read()
normalizado = re.sub(r"\s+", " ", sql)

pruebas = [
    ("Base de datos y esquema", ["CREATE DATABASE ProyectoFInalDB", "CREATE SCHEMA jass"]),
    ("Siete entidades del caso", ["CREATE TABLE jass.Areas", "CREATE TABLE jass.Equipos", "CREATE TABLE jass.Tecnicos",
                                  "CREATE TABLE jass.Ordenes", "CREATE TABLE jass.Intervenciones", "CREATE TABLE jass.Repuestos",
                                  "CREATE TABLE jass.Consumos"]),
    ("Usuarios y notas fragmentadas", ["CREATE TABLE jass.Usuarios", "CREATE TABLE jass.IntervencionesNotas"]),
    ("Folios con SEQUENCE", ["CREATE SEQUENCE jass.seqFolio", "NEXT VALUE FOR jass.seqFolio"]),
    ("Auditoria por entidad", ["CREATE TABLE jass.AuditoriaOrdenes", "CREATE TABLE jass.AuditoriaIntervenciones",
                               "CREATE TABLE jass.AuditoriaRepuestos"]),
    ("Disparadores de auditoria y estado", ["CREATE TRIGGER jass.trg_Ordenes_Auditoria", "CREATE TRIGGER jass.trg_Ordenes_EstadoEquipo",
                                            "CREATE TRIGGER jass.trg_Intervenciones_Auditoria", "CREATE TRIGGER jass.trg_Notas_Auditoria",
                                            "CREATE TRIGGER jass.trg_Repuestos_Auditoria"]),
    ("Flujo Abierta/Asignada/Cerrada", ["usp_AbrirOrden", "usp_AsignarTecnico", "usp_RegistrarIntervencion", "usp_CerrarOrden"]),
    ("Cierre documentado y consumo positivo", ["La orden requiere una intervencion documentada", "Cantidad <= 0", "Cantidad > 0"]),
    ("Concurrencia de stock", ["UPDLOCK", "Existencia >= @Cantidad", "Stock insuficiente"]),
    ("Manejo de errores", ["BEGIN TRY", "BEGIN CATCH", "ROLLBACK", "INSERT jass.Errores", "THROW"]),
    ("Reportes avanzados", ["PIVOT", "DENSE_RANK", "CASE", "usp_CierresPorAreaMes", "usp_ReporteFallasPorArea", "usp_EquiposRecurrentes"]),
    ("Cifrado AES_256", ["CREATE MASTER KEY", "CREATE CERTIFICATE CertJass", "AES_256", "ENCRYPTBYKEY", "DECRYPTBYKEY"]),
    ("Permisos por rol", ["jass_app_role", "GRANT EXECUTE", "DENY SELECT ON jass.IntervencionesNotas", "DENY SELECT ON jass.Usuarios"]),
    ("Indices y plan de ejecucion", ["CREATE INDEX IX_Ordenes_Estado_Apertura", "UX_Ordenes_ActivaPorEquipo"]),
    ("Datos de prueba", ["INSERT jass.Areas", "INSERT jass.Equipos", "INSERT jass.Tecnicos", "INSERT jass.Usuarios", "INSERT jass.Repuestos", "CK_Tecnicos_Codigo", "'TEC-001'", "UQ_Repuestos_Clave", "usp_AjustarRepuesto"]),
    ("Contexto de aplicacion", ["SESSION_CONTEXT(N'jass_usuario')"]),
    ("Hash de contrasenas del framework", ["pbkdf2:sha256"]),
    ("Consultas con JOIN e historial", ["vw_OrdenesDetalle", "vw_EquiposDetalle", "vw_TecnicosDetalle", "vw_Intervenciones", "vw_RankingEquipos", "vw_Auditoria"]),
]

fallos = 0
print("VERIFICACION ESTATICA DEL SCRIPT SQL SERVER")
print("Archivo:", RUTA)
print("Lineas:", sql.count("\n") + 1)
print("Tamano:", len(sql.encode("utf-8")), "bytes")
print("Procedimientos:", len(re.findall(r"CREATE (?:OR ALTER )?PROCEDURE", sql)))
print("Vistas:", len(re.findall(r"CREATE VIEW", sql)))
print("Disparadores:", len(re.findall(r"CREATE TRIGGER", sql)))
print("")
for nombre, agujas in pruebas:
    faltantes = [aguja for aguja in agujas if aguja not in sql and aguja not in normalizado]
    if faltantes:
        fallos += 1
        print("FALLA |", nombre, "| falta:", ", ".join(faltantes))
    else:
        print("OK    |", nombre)

with open(os.path.join(BASE, "app.py"), "r", encoding="utf-8") as archivo:
    backend = archivo.read()
if "sp_set_session_context" in backend and "jass_usuario" in backend and "no-store" in backend and "Clear-Site-Data" in backend:
    print("OK    | La aplicacion propaga el usuario con sp_set_session_context y evita cache tras cerrar sesion")
else:
    fallos += 1
    print("FALLA | La aplicacion no propaga el usuario a SQL Server")

print("")
print("Resultado:", "TODO CORRECTO" if fallos == 0 else f"{fallos} verificaciones fallidas")
sys.exit(1 if fallos else 0)
