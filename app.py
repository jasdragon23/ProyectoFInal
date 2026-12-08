# ============================================================
# PROYECTOFINAL - INDUSTRIAS JASS
# SISTEMA DE MANTENIMIENTO INDUSTRIAL
# BACKEND UNICO - FLASK + SQL SERVER / SQLITE DEMO
# ============================================================

# ============================================================
# 01. IMPORTACIONES Y CONFIGURACION
# ============================================================

import json
import os
import re
import secrets
import sqlite3
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from cryptography.fernet import Fernet, InvalidToken
    CIFRADO_DISPONIBLE = True
except Exception:
    Fernet = None
    InvalidToken = Exception
    CIFRADO_DISPONIBLE = False

try:
    import pyodbc
    PYODBC_DISPONIBLE = True
except Exception:
    pyodbc = None
    PYODBC_DISPONIBLE = False


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DB_DIR = os.path.join(BASE_DIR, "database")
SECCIONES_SQL_DIR = os.path.join(DB_DIR, "sections")
SQL_PRINCIPAL = "ProyectoFInal.sql"
PATRON_ARCHIVO_SQL = re.compile(r"^(?:ProyectoFInal\.sql|\d{2}[a-z]?_[a-z0-9_]+\.sql)$")


def cargar_env(ruta):
    if not os.path.isfile(ruta):
        return
    with open(ruta, "r", encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


cargar_env(os.path.join(BASE_DIR, ".env"))

DB_BACKEND = os.environ.get("JASS_BACKEND", "sqlserver").strip().lower()
SQLITE_PATH = os.environ.get("JASS_DB_PATH", os.path.join(DATA_DIR, "jass_demo.db"))
SQLSERVER_DSN = os.environ.get(
    "JASS_SQLSERVER_DSN",
    "DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=ProyectoFInalDB;"
    "UID=jass_app;PWD=JassApp2026!;TrustServerCertificate=yes;Encrypt=yes",
)

PERFILES = {1: "Administrador", 2: "Supervisor", 3: "Técnico"}
ESTADOS_ORDEN = ("Abierta", "Asignada", "Cerrada")
ESTADOS_EQUIPO = ("Operativo", "Averiado", "En mantenimiento")
PRIORIDADES = {1: "Baja", 2: "Media", 3: "Alta"}
ESPECIALIDADES = ("Eléctrica", "Mecánica", "Instrumentación", "Servicios Auxiliares", "General")

HASH_ADMIN = "pbkdf2:sha256:1000000$VTB3AzbLMqalcB5G$21483cb9120a486e7136c9f13269335d3379603f470019a34d68cb6c231f091e"
HASH_SUPERVISOR = "pbkdf2:sha256:1000000$4o0cIS6vBQvC4m0b$4af9bbc9be20ec38201b850fe30b414cd4d58a60e25fb581904061fe76c949c4"
HASH_TECNICO = "pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a"


def _secreto_persistente(nombre, generador):
    ruta = os.path.join(DATA_DIR, nombre)
    if os.path.isfile(ruta):
        with open(ruta, "r", encoding="utf-8") as archivo:
            valor = archivo.read().strip()
        if valor:
            return valor
    valor = generador()
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(valor)
    return valor


SECRET_KEY = os.environ.get("JASS_SECRET_KEY") or _secreto_persistente(".secret_key", lambda: secrets.token_hex(32))
_FERNET = None


def fernet():
    global _FERNET
    if _FERNET is None:
        if not CIFRADO_DISPONIBLE:
            raise RuntimeError("La librería cryptography no está instalada.")
        clave = os.environ.get("JASS_NOTAS_KEY") or _secreto_persistente(".notas.key", lambda: Fernet.generate_key().decode())
        _FERNET = Fernet(clave.encode())
    return _FERNET


# ============================================================
# 02. ERRORES Y UTILIDADES
# ============================================================


class ReglaError(Exception):
    pass


class PermisoError(Exception):
    pass


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def entero(valor, campo, minimo=None, maximo=None):
    try:
        numero = int(str(valor).strip())
    except Exception:
        raise ReglaError(f"{campo} debe ser un número entero.")
    if minimo is not None and numero < minimo:
        raise ReglaError(f"{campo} debe ser mayor o igual a {minimo}.")
    if maximo is not None and numero > maximo:
        raise ReglaError(f"{campo} debe ser menor o igual a {maximo}.")
    return numero


def texto(valor, campo, maximo=200, obligatorio=True):
    limpio = (valor or "").strip()
    if obligatorio and not limpio:
        raise ReglaError(f"{campo} es obligatorio.")
    if len(limpio) > maximo:
        raise ReglaError(f"{campo} no puede superar {maximo} caracteres.")
    return limpio


def codigo_tecnico(valor):
    codigo = texto(valor, "ID del técnico", 20).upper()
    if re.fullmatch(r"TECNICO\d+", codigo):
        raise ReglaError("No use tecnico1, tecnico2 ni tecnico3. El ID debe tener el formato TEC-000.")
    if not re.fullmatch(r"TEC-\d{3}", codigo):
        raise ReglaError("El ID del técnico debe tener el formato TEC-000, por ejemplo TEC-001.")
    return codigo


def cifrar(valor):
    if not valor:
        return None
    return fernet().encrypt(valor.encode("utf-8"))


def descifrar(valor):
    if valor is None:
        return ""
    if isinstance(valor, str):
        valor = valor.encode("utf-8")
    try:
        return fernet().decrypt(bytes(valor)).decode("utf-8")
    except Exception:
        return "[Contenido cifrado no disponible]"


def perfil_de(usuario):
    return int(usuario["id_perfil"])


def es_admin(usuario):
    return perfil_de(usuario) == 1


def es_supervisor(usuario):
    return perfil_de(usuario) == 2


def es_tecnico(usuario):
    return perfil_de(usuario) == 3


def exigir_perfil(usuario, *perfiles):
    if usuario is None or perfil_de(usuario) not in perfiles:
        raise PermisoError("No tiene permiso para realizar esta operación.")


def normalizar(nombre):
    nombre = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", str(nombre))
    nombre = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", nombre)
    nombre = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    nombre = re.sub(r"[^0-9a-zA-Z]+", "_", nombre).strip("_")
    return nombre.lower()


def filas_dict(cursor):
    columnas = [d[0] for d in cursor.description] if cursor.description else []
    return [{normalizar(c): v for c, v in zip(columnas, fila)} for fila in cursor.fetchall()]


def nombre_sql_valido(nombre):
    return bool(nombre and PATRON_ARCHIVO_SQL.fullmatch(str(nombre)))


def ruta_sql(nombre):
    if not nombre_sql_valido(nombre):
        raise ReglaError("El archivo SQL solicitado no es válido.")
    carpeta = DB_DIR if nombre == SQL_PRINCIPAL else SECCIONES_SQL_DIR
    ruta = os.path.abspath(os.path.join(carpeta, nombre))
    if os.path.commonpath([ruta, os.path.abspath(DB_DIR)]) != os.path.abspath(DB_DIR):
        raise ReglaError("La ruta del archivo SQL no está permitida.")
    return ruta


def listar_archivos_sql():
    archivos = []
    principal = os.path.join(DB_DIR, SQL_PRINCIPAL)
    if os.path.isfile(principal):
        archivos.append({"nombre": SQL_PRINCIPAL, "bytes": os.path.getsize(principal), "principal": True})
    if os.path.isdir(SECCIONES_SQL_DIR):
        for nombre in sorted(os.listdir(SECCIONES_SQL_DIR)):
            ruta = os.path.join(SECCIONES_SQL_DIR, nombre)
            if os.path.isfile(ruta) and nombre_sql_valido(nombre):
                archivos.append({"nombre": nombre, "bytes": os.path.getsize(ruta), "principal": False})
    return archivos


def leer_sql(nombre):
    ruta = ruta_sql(nombre)
    if not os.path.isfile(ruta):
        raise ReglaError("El archivo SQL no existe.")
    with open(ruta, "r", encoding="utf-8") as archivo:
        return archivo.read()


def guardar_sql(nombre, contenido):
    ruta = ruta_sql(nombre)
    if not os.path.isfile(ruta):
        raise ReglaError("El archivo SQL no existe.")
    contenido = (contenido or "").replace("\r\n", "\n")
    if len(contenido.encode("utf-8")) > 2 * 1024 * 1024:
        raise ReglaError("El contenido supera el límite de 2 MB.")
    with open(ruta, "r", encoding="utf-8") as archivo:
        anterior = archivo.read()
    if anterior == contenido:
        return False
    with open(ruta + ".bak", "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write(anterior)
    with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write(contenido)
    return True


def crear_seccion_sql(numero, nombre, contenido):
    numero = entero(numero, "Número de sección", 1, 99)
    limpio = re.sub(r"[^a-z0-9]+", "_", (nombre or "").strip().lower()).strip("_")
    if not limpio:
        raise ReglaError("El nombre de la sección es obligatorio.")
    archivo = f"{numero:02d}_{limpio}.sql"
    ruta = ruta_sql(archivo)
    if os.path.exists(ruta):
        raise ReglaError(f"La sección {archivo} ya existe.")
    contenido = (contenido or "").strip()
    if not contenido:
        raise ReglaError("El contenido SQL de la sección es obligatorio.")
    os.makedirs(SECCIONES_SQL_DIR, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="\n") as archivo_sql:
        archivo_sql.write(contenido + "\n")
    principal = os.path.join(DB_DIR, SQL_PRINCIPAL)
    if os.path.isfile(principal):
        with open(principal, "r", encoding="utf-8") as archivo_sql:
            actual = archivo_sql.read()
        bloque = (
            "\n\n/* ============================================================\n"
            f"   SECCION {numero:02d} - {limpio.replace('_', ' ').upper()}\n"
            f"   Agregada desde la interfaz el {ahora()}\n"
            "   ============================================================ */\n\n"
            f"{contenido}\n"
        )
        with open(principal + ".bak", "w", encoding="utf-8", newline="\n") as archivo_sql:
            archivo_sql.write(actual)
        with open(principal, "w", encoding="utf-8", newline="\n") as archivo_sql:
            archivo_sql.write(actual.rstrip() + bloque)
    return archivo


def resumen_sql(contenido):
    return {
        "lineas": contenido.count("\n") + 1,
        "bytes": len(contenido.encode("utf-8")),
        "tablas": len(re.findall(r"CREATE TABLE", contenido)),
        "procedimientos": len(re.findall(r"CREATE OR ALTER PROCEDURE", contenido)),
        "vistas": len(re.findall(r"CREATE VIEW", contenido)),
        "disparadores": len(re.findall(r"CREATE TRIGGER", contenido)),
    }


def valor_tabla(columna, valor):
    if valor is None:
        return "NULL"
    if isinstance(valor, (bytes, bytearray)):
        return "(dato cifrado)"
    nombre = str(columna).lower()
    if "clave" in nombre and "hash" in nombre:
        return str(valor)[:22] + "…"
    limpio = str(valor)
    if nombre.startswith("valores_"):
        limpio = limpio.replace("; ", "\n")
        return limpio if len(limpio) <= 400 else limpio[:399] + "…"
    return limpio if len(limpio) <= 120 else limpio[:119] + "…"


# ============================================================
# 03. ESQUEMA SQLITE DEMO CON DISPARADORES
# ============================================================

ESQUEMA_SQLITE = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS areas (
    id_area INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS equipos (
    id_equipo INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    id_area INTEGER NOT NULL REFERENCES areas(id_area),
    estado TEXT NOT NULL DEFAULT 'Operativo' CHECK (estado IN ('Operativo','Averiado','En mantenimiento')),
    ubicacion TEXT
);

CREATE TABLE IF NOT EXISTS tecnicos (
    id_tecnico INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT CHECK (codigo IS NULL OR codigo GLOB 'TEC-[0-9][0-9][0-9]'),
    nombre TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE,
    especialidad TEXT,
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1))
);

CREATE TRIGGER IF NOT EXISTS trg_tecnicos_codigo_valido_ai
BEFORE INSERT ON tecnicos
WHEN NEW.codigo IS NOT NULL AND NEW.codigo NOT GLOB 'TEC-[0-9][0-9][0-9]'
BEGIN
    SELECT RAISE(ABORT, 'El ID del tecnico debe tener el formato TEC-000.');
END;

CREATE TRIGGER IF NOT EXISTS trg_tecnicos_codigo_valido_au
BEFORE UPDATE OF codigo ON tecnicos
WHEN NEW.codigo IS NOT NULL AND NEW.codigo NOT GLOB 'TEC-[0-9][0-9][0-9]'
BEGIN
    SELECT RAISE(ABORT, 'El ID del tecnico debe tener el formato TEC-000.');
END;

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE,
    clave_hash TEXT NOT NULL,
    id_perfil INTEGER NOT NULL CHECK (id_perfil IN (1,2,3)),
    id_tecnico INTEGER REFERENCES tecnicos(id_tecnico),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1))
);

CREATE TABLE IF NOT EXISTS ordenes (
    id_orden INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT NOT NULL UNIQUE,
    id_equipo INTEGER NOT NULL REFERENCES equipos(id_equipo),
    id_tecnico INTEGER REFERENCES tecnicos(id_tecnico),
    apertura TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'Abierta' CHECK (estado IN ('Abierta','Asignada','Cerrada')),
    prioridad INTEGER NOT NULL CHECK (prioridad BETWEEN 1 AND 3),
    descripcion_falla TEXT NOT NULL,
    fecha_cierre TEXT,
    CHECK ((estado = 'Cerrada' AND fecha_cierre IS NOT NULL) OR (estado <> 'Cerrada' AND fecha_cierre IS NULL))
);

CREATE TABLE IF NOT EXISTS intervenciones (
    id_intervencion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_orden INTEGER NOT NULL REFERENCES ordenes(id_orden),
    id_tecnico INTEGER NOT NULL REFERENCES tecnicos(id_tecnico),
    fecha TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS intervenciones_notas (
    id_intervencion INTEGER PRIMARY KEY REFERENCES intervenciones(id_intervencion) ON DELETE CASCADE,
    diagnostico BLOB NOT NULL,
    nota_tecnica BLOB,
    registrado_el TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS repuestos (
    id_repuesto INTEGER PRIMARY KEY AUTOINCREMENT,
    clave TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    existencia INTEGER NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0)
);

CREATE TABLE IF NOT EXISTS consumos (
    id_consumo INTEGER PRIMARY KEY AUTOINCREMENT,
    id_intervencion INTEGER NOT NULL REFERENCES intervenciones(id_intervencion),
    id_repuesto INTEGER NOT NULL REFERENCES repuestos(id_repuesto),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    UNIQUE (id_intervencion, id_repuesto)
);

CREATE TABLE IF NOT EXISTS auditoria_ordenes (
    id_auditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    id_registro INTEGER NOT NULL,
    operacion TEXT NOT NULL,
    fecha TEXT NOT NULL,
    usuario TEXT NOT NULL,
    valores_anteriores TEXT,
    valores_nuevos TEXT
);

CREATE TABLE IF NOT EXISTS auditoria_intervenciones (
    id_auditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    id_registro INTEGER NOT NULL,
    operacion TEXT NOT NULL,
    fecha TEXT NOT NULL,
    usuario TEXT NOT NULL,
    valores_anteriores TEXT,
    valores_nuevos TEXT
);

CREATE TABLE IF NOT EXISTS auditoria_repuestos (
    id_auditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    id_registro INTEGER NOT NULL,
    operacion TEXT NOT NULL,
    fecha TEXT NOT NULL,
    usuario TEXT NOT NULL,
    valores_anteriores TEXT,
    valores_nuevos TEXT
);

CREATE TABLE IF NOT EXISTS errores (
    id_error INTEGER PRIMARY KEY AUTOINCREMENT,
    procedimiento TEXT,
    codigo INTEGER,
    mensaje TEXT,
    usuario TEXT,
    id_orden INTEGER,
    fecha TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS secuencia (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    valor INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS contexto_sesion (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    usuario TEXT NOT NULL DEFAULT 'sistema'
);

INSERT OR IGNORE INTO secuencia (id, valor) VALUES (1, 0);
INSERT OR IGNORE INTO contexto_sesion (id, usuario) VALUES (1, 'sistema');

CREATE INDEX IF NOT EXISTS ix_ordenes_estado_apertura ON ordenes(estado, apertura);
CREATE INDEX IF NOT EXISTS ix_ordenes_equipo_apertura ON ordenes(id_equipo, apertura);
CREATE INDEX IF NOT EXISTS ix_ordenes_tecnico_estado ON ordenes(id_tecnico, estado);
CREATE INDEX IF NOT EXISTS ix_intervenciones_orden ON intervenciones(id_orden);
CREATE INDEX IF NOT EXISTS ix_consumos_repuesto ON consumos(id_repuesto);
CREATE UNIQUE INDEX IF NOT EXISTS ux_ordenes_activa_por_equipo ON ordenes(id_equipo) WHERE estado <> 'Cerrada';

CREATE TRIGGER IF NOT EXISTS trg_ordenes_ai AFTER INSERT ON ordenes
BEGIN
    INSERT INTO auditoria_ordenes (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_orden, 'ALTA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), NULL,
            'Folio=' || NEW.folio || '; Equipo=' || NEW.id_equipo || '; Tecnico=' || COALESCE(CAST(NEW.id_tecnico AS TEXT),'NULL') ||
            '; Estado=' || NEW.estado || '; Prioridad=' || NEW.prioridad || '; Cierre=' || COALESCE(NEW.fecha_cierre,'NULL'));
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_au AFTER UPDATE ON ordenes
BEGIN
    INSERT INTO auditoria_ordenes (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_orden, 'CAMBIO', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Folio=' || OLD.folio || '; Equipo=' || OLD.id_equipo || '; Tecnico=' || COALESCE(CAST(OLD.id_tecnico AS TEXT),'NULL') ||
            '; Estado=' || OLD.estado || '; Prioridad=' || OLD.prioridad || '; Cierre=' || COALESCE(OLD.fecha_cierre,'NULL'),
            'Folio=' || NEW.folio || '; Equipo=' || NEW.id_equipo || '; Tecnico=' || COALESCE(CAST(NEW.id_tecnico AS TEXT),'NULL') ||
            '; Estado=' || NEW.estado || '; Prioridad=' || NEW.prioridad || '; Cierre=' || COALESCE(NEW.fecha_cierre,'NULL'));
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_ad AFTER DELETE ON ordenes
BEGIN
    INSERT INTO auditoria_ordenes (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (OLD.id_orden, 'BAJA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Folio=' || OLD.folio || '; Equipo=' || OLD.id_equipo || '; Tecnico=' || COALESCE(CAST(OLD.id_tecnico AS TEXT),'NULL') ||
            '; Estado=' || OLD.estado || '; Prioridad=' || OLD.prioridad || '; Cierre=' || COALESCE(OLD.fecha_cierre,'NULL'), NULL);
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_estado_ai AFTER INSERT ON ordenes
BEGIN
    UPDATE equipos SET estado = CASE
        WHEN EXISTS (SELECT 1 FROM ordenes WHERE id_equipo = NEW.id_equipo AND estado <> 'Cerrada') THEN 'Averiado'
        WHEN estado = 'En mantenimiento' THEN 'En mantenimiento'
        ELSE 'Operativo' END
    WHERE id_equipo = NEW.id_equipo;
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_estado_au AFTER UPDATE OF estado, id_equipo ON ordenes
BEGIN
    UPDATE equipos SET estado = CASE
        WHEN EXISTS (SELECT 1 FROM ordenes WHERE id_equipo = equipos.id_equipo AND estado <> 'Cerrada') THEN 'Averiado'
        WHEN estado = 'En mantenimiento' THEN 'En mantenimiento'
        ELSE 'Operativo' END
    WHERE id_equipo IN (OLD.id_equipo, NEW.id_equipo);
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_estado_ad AFTER DELETE ON ordenes
BEGIN
    UPDATE equipos SET estado = CASE
        WHEN EXISTS (SELECT 1 FROM ordenes WHERE id_equipo = OLD.id_equipo AND estado <> 'Cerrada') THEN 'Averiado'
        WHEN estado = 'En mantenimiento' THEN 'En mantenimiento'
        ELSE 'Operativo' END
    WHERE id_equipo = OLD.id_equipo;
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_cerrar_documentada BEFORE UPDATE OF estado ON ordenes
WHEN NEW.estado = 'Cerrada' AND OLD.estado <> 'Cerrada'
     AND NOT EXISTS (SELECT 1 FROM intervenciones i
                     INNER JOIN intervenciones_notas n ON n.id_intervencion = i.id_intervencion
                     WHERE i.id_orden = NEW.id_orden)
BEGIN
    SELECT RAISE(ABORT, 'La orden requiere una intervencion documentada antes del cierre');
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_tecnico_activo_ai BEFORE INSERT ON ordenes
WHEN NEW.id_tecnico IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM tecnicos WHERE id_tecnico = NEW.id_tecnico AND activo = 1)
BEGIN
    SELECT RAISE(ABORT, 'El tecnico asignado debe estar activo');
END;

CREATE TRIGGER IF NOT EXISTS trg_ordenes_tecnico_activo_au BEFORE UPDATE OF id_tecnico ON ordenes
WHEN NEW.id_tecnico IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM tecnicos WHERE id_tecnico = NEW.id_tecnico AND activo = 1)
BEGIN
    SELECT RAISE(ABORT, 'El tecnico asignado debe estar activo');
END;

CREATE TRIGGER IF NOT EXISTS trg_intervenciones_ai AFTER INSERT ON intervenciones
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_intervencion, 'ALTA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), NULL,
            'Orden=' || NEW.id_orden || '; Tecnico=' || NEW.id_tecnico || '; Fecha=' || NEW.fecha);
END;

CREATE TRIGGER IF NOT EXISTS trg_intervenciones_au AFTER UPDATE ON intervenciones
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_intervencion, 'CAMBIO', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Orden=' || OLD.id_orden || '; Tecnico=' || OLD.id_tecnico || '; Fecha=' || OLD.fecha,
            'Orden=' || NEW.id_orden || '; Tecnico=' || NEW.id_tecnico || '; Fecha=' || NEW.fecha);
END;

CREATE TRIGGER IF NOT EXISTS trg_intervenciones_ad AFTER DELETE ON intervenciones
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (OLD.id_intervencion, 'BAJA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Orden=' || OLD.id_orden || '; Tecnico=' || OLD.id_tecnico || '; Fecha=' || OLD.fecha, NULL);
END;

CREATE TRIGGER IF NOT EXISTS trg_notas_ai AFTER INSERT ON intervenciones_notas
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_intervencion, 'ALTA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), NULL, 'Notas cifradas registradas');
END;

CREATE TRIGGER IF NOT EXISTS trg_notas_au AFTER UPDATE ON intervenciones_notas
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_intervencion, 'CAMBIO', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), 'Notas cifradas', 'Notas cifradas actualizadas');
END;

CREATE TRIGGER IF NOT EXISTS trg_notas_ad AFTER DELETE ON intervenciones_notas
BEGIN
    INSERT INTO auditoria_intervenciones (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (OLD.id_intervencion, 'BAJA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), 'Notas cifradas', NULL);
END;

CREATE TRIGGER IF NOT EXISTS trg_repuestos_ai AFTER INSERT ON repuestos
BEGIN
    INSERT INTO auditoria_repuestos (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_repuesto, 'ALTA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1), NULL,
            'Clave=' || NEW.clave || '; Nombre=' || NEW.nombre || '; Existencia=' || NEW.existencia || '; Minimo=' || NEW.stock_minimo);
END;

CREATE TRIGGER IF NOT EXISTS trg_repuestos_au AFTER UPDATE ON repuestos
BEGIN
    INSERT INTO auditoria_repuestos (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (NEW.id_repuesto, 'CAMBIO', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Clave=' || OLD.clave || '; Nombre=' || OLD.nombre || '; Existencia=' || OLD.existencia || '; Minimo=' || OLD.stock_minimo,
            'Clave=' || NEW.clave || '; Nombre=' || NEW.nombre || '; Existencia=' || NEW.existencia || '; Minimo=' || NEW.stock_minimo);
END;

CREATE TRIGGER IF NOT EXISTS trg_repuestos_ad AFTER DELETE ON repuestos
BEGIN
    INSERT INTO auditoria_repuestos (id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos)
    VALUES (OLD.id_repuesto, 'BAJA', datetime('now','localtime'),
            (SELECT usuario FROM contexto_sesion WHERE id = 1),
            'Clave=' || OLD.clave || '; Nombre=' || OLD.nombre || '; Existencia=' || OLD.existencia || '; Minimo=' || OLD.stock_minimo, NULL);
END;
"""


# ============================================================
# 04. DATOS DE DEMOSTRACION
# ============================================================


def asegurar_codigo_tecnico(con):
    columnas = [fila[1] for fila in con.execute("PRAGMA table_info(tecnicos)")]
    if "codigo" not in columnas:
        con.execute("ALTER TABLE tecnicos ADD COLUMN codigo TEXT")
    asignados = {
        "lidia.robles@industriasjass.mx": "TEC-001",
        "alejandro.gallur@industriasjass.mx": "TEC-002",
        "paris.trejo@industriasjass.mx": "TEC-003",
        "juan.perez@industriasjass.mx": "TEC-004",
        "claudia.sanchez@industriasjass.mx": "TEC-005",
        "bianca.salgado@industriasjass.mx": "TEC-006",
    }
    for correo, codigo in asignados.items():
        con.execute(
            "UPDATE tecnicos SET codigo = ? WHERE lower(correo) = lower(?) AND (codigo IS NULL OR codigo = '')",
            (codigo, correo),
        )
    faltantes = con.execute("SELECT id_tecnico FROM tecnicos WHERE codigo IS NULL OR codigo = ''").fetchall()
    for fila in faltantes:
        con.execute("UPDATE tecnicos SET codigo = ? WHERE id_tecnico = ?", (f"TEC-{500 + int(fila[0]):03d}", fila[0]))
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_tecnicos_codigo ON tecnicos(codigo) WHERE codigo IS NOT NULL")


def siguiente_codigo_tecnico(con):
    usados = {fila[0] for fila in con.execute("SELECT codigo FROM tecnicos WHERE codigo IS NOT NULL")}
    for numero in range(1, 1000):
        codigo = f"TEC-{numero:03d}"
        if codigo not in usados:
            return codigo
    raise ReglaError("No hay IDs de técnico disponibles.")


def asegurar_clave_repuesto(con):
    columnas = [fila[1] for fila in con.execute("PRAGMA table_info(repuestos)")]
    if "clave" in columnas or "sku" not in columnas:
        return
    con.commit()
    con.execute("PRAGMA foreign_keys = OFF")
    for disparo in ("trg_repuestos_ai", "trg_repuestos_au", "trg_repuestos_ad"):
        con.execute(f"DROP TRIGGER IF EXISTS {disparo}")
    con.execute("DROP TABLE IF EXISTS repuestos_nueva")
    con.execute(
        "CREATE TABLE repuestos_nueva ("
        "id_repuesto INTEGER PRIMARY KEY AUTOINCREMENT, "
        "clave TEXT NOT NULL UNIQUE, "
        "nombre TEXT NOT NULL, "
        "existencia INTEGER NOT NULL DEFAULT 0 CHECK (existencia >= 0), "
        "stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0))"
    )
    con.execute(
        "INSERT INTO repuestos_nueva (id_repuesto, clave, nombre, existencia, stock_minimo) "
        "SELECT id_repuesto, sku, nombre, existencia, stock_minimo FROM repuestos"
    )
    con.execute("DROP TABLE repuestos")
    con.execute("ALTER TABLE repuestos_nueva RENAME TO repuestos")
    con.executescript(ESQUEMA_SQLITE)
    con.execute(
        "UPDATE auditoria_repuestos "
        "SET valores_anteriores = replace(valores_anteriores, 'SKU=', 'Clave='), "
        "valores_nuevos = replace(valores_nuevos, 'SKU=', 'Clave=')"
    )
    con.execute("UPDATE errores SET mensaje = replace(mensaje, 'SKU', 'Clave') WHERE mensaje LIKE '%SKU%'")


def inicializar_sqlite():
    con = sqlite3.connect(SQLITE_PATH, timeout=20)
    con.executescript(ESQUEMA_SQLITE)
    asegurar_codigo_tecnico(con)
    asegurar_clave_repuesto(con)
    con.commit()
    existentes = con.execute("SELECT COUNT(*) FROM areas").fetchone()[0]
    if existentes:
        con.close()
        return

    con.execute("UPDATE contexto_sesion SET usuario = 'SEED' WHERE id = 1")
    areas = ["Eléctrica", "Mecánica", "Instrumentación", "Servicios Auxiliares"]
    for nombre in areas:
        con.execute("INSERT INTO areas (nombre) VALUES (?)", (nombre,))
    id_area = {fila[1]: fila[0] for fila in con.execute("SELECT id_area, nombre FROM areas")}

    equipos = [
        ("MOTOR-01", "Motor principal", "Eléctrica", "Línea 1"),
        ("BOMBA-02", "Bomba centrífuga", "Mecánica", "Cuarto de bombas"),
        ("COMPRESOR-03", "Compresor de tornillo", "Mecánica", "Sala de máquinas"),
        ("BANDA-04", "Banda transportadora", "Mecánica", "Línea 2"),
        ("TABLERO-05", "Tablero de control", "Eléctrica", "Subestación"),
        ("TORNO-06", "Torno CNC", "Mecánica", "Taller"),
        ("PLC-07", "PLC de línea", "Instrumentación", "Línea 1"),
        ("CALDERA-08", "Caldera industrial", "Servicios Auxiliares", "Casa de calderas"),
        ("GRUA-09", "Grúa de izaje", "Mecánica", "Nave principal"),
        ("CHILLER-10", "Chiller de proceso", "Servicios Auxiliares", "Azotea"),
        ("SENSOR-11", "Sensor de temperatura", "Instrumentación", "Horno 2"),
        ("PRENSA-12", "Prensa hidráulica", "Mecánica", "Línea 3"),
    ]
    for codigo, nombre, area, ubicacion in equipos:
        con.execute(
            "INSERT INTO equipos (codigo, nombre, id_area, estado, ubicacion) VALUES (?,?,?,?,?)",
            (codigo, nombre, id_area[area], "Operativo", ubicacion),
        )

    tecnicos = [
        ("TEC-001", "Lidia Robles", "lidia.robles@industriasjass.mx", "Eléctrica", 1),
        ("TEC-002", "Alejandro Gallur", "alejandro.gallur@industriasjass.mx", "Mecánica", 1),
        ("TEC-003", "Paris Trejo", "paris.trejo@industriasjass.mx", "Instrumentación", 1),
        ("TEC-004", "Juan Perez", "juan.perez@industriasjass.mx", "Servicios Auxiliares", 1),
        ("TEC-005", "Claudia Sanchez", "claudia.sanchez@industriasjass.mx", "Mecánica", 1),
        ("TEC-006", "Bianca Salgado", "bianca.salgado@industriasjass.mx", "Eléctrica", 1),
    ]
    for codigo, nombre, correo, especialidad, activo in tecnicos:
        con.execute(
            "INSERT INTO tecnicos (codigo, nombre, correo, especialidad, activo) VALUES (?,?,?,?,?)",
            (codigo, nombre, correo, especialidad, activo),
        )

    usuarios = [
        ("Rodrigo Salas", "admin@industriasjass.mx", HASH_ADMIN, 1, None),
        ("Janahy Robles", "supervisor@industriasjass.mx", HASH_SUPERVISOR, 2, None),
        ("Lidia Robles", "lidia.robles@industriasjass.mx", HASH_TECNICO, 3, 1),
        ("Alejandro Gallur", "alejandro.gallur@industriasjass.mx", HASH_TECNICO, 3, 2),
        ("Paris Trejo", "paris.trejo@industriasjass.mx", HASH_TECNICO, 3, 3),
        ("Juan Perez", "juan.perez@industriasjass.mx", HASH_TECNICO, 3, 4),
        ("Claudia Sanchez", "claudia.sanchez@industriasjass.mx", HASH_TECNICO, 3, 5),
        ("Bianca Salgado", "bianca.salgado@industriasjass.mx", HASH_TECNICO, 3, 6),
    ]
    for nombre, correo, clave, perfil, id_tecnico in usuarios:
        con.execute(
            "INSERT INTO usuarios (nombre, correo, clave_hash, id_perfil, id_tecnico, activo) VALUES (?,?,?,?,?,1)",
            (nombre, correo, clave, perfil, id_tecnico),
        )

    repuestos = [
        ("ROD-6205", "Rodamiento 6205", 12, 4),
        ("FUS-10A", "Fusible 10 A", 25, 8),
        ("SEN-PT100", "Sensor PT100", 4, 3),
        ("ACEITE-ISO46", "Aceite hidráulico ISO 46", 18, 6),
        ("BANDA-A42", "Banda A-42", 6, 3),
        ("CONTACTOR-25A", "Contactor 25 A", 8, 2),
        ("FILTRO-AIRE", "Filtro de aire", 10, 4),
        ("GRASA-LITIO", "Grasa de litio", 15, 5),
        ("SELLO-MEC", "Sello mecánico", 3, 2),
        ("CORREA-B58", "Correa B-58", 5, 3),
    ]
    for clave_rep, nombre, existencia, minimo in repuestos:
        con.execute(
            "INSERT INTO repuestos (clave, nombre, existencia, stock_minimo) VALUES (?,?,?,?)",
            (clave_rep, nombre, existencia, minimo),
        )
    id_repuesto = {fila[1]: fila[0] for fila in con.execute("SELECT id_repuesto, clave FROM repuestos")}

    def fecha(dias):
        return (datetime.now() - timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")

    ordenes = [
        (1, 1, 150, 149, "Cerrada", 3, "Sobrecalentamiento del motor", "Rodamiento desgastado", "Se reemplazó el rodamiento 6205 y se verificó la temperatura.", "ROD-6205", 2),
        (2, 2, 135, 133, "Cerrada", 2, "Fuga por sello mecánico", "Sello mecánico vencido", "Se cambió el sello y se probó sin fuga.", "SELLO-MEC", 1),
        (3, 2, 120, 118, "Cerrada", 3, "Vibración y ruido en compresor", "Filtro de aire obstruido", "Se reemplazó el filtro y se ajustó la vibración.", "FILTRO-AIRE", 1),
        (5, 1, 105, 103, "Cerrada", 2, "Contactor quemado", "Contactor fuera de servicio", "Se instaló contactor nuevo y se midió la protección.", "CONTACTOR-25A", 2),
        (4, 2, 90, 89, "Cerrada", 1, "Banda desalineada", "Banda vencida", "Se alineó la banda y se cambió la correa.", "CORREA-B58", 1),
        (8, 4, 75, 72, "Cerrada", 3, "Lectura errática de temperatura", "Sensor PT100 dañado", "Se cambió el sensor y se verificó la lectura.", "SEN-PT100", 1),
        (6, 2, 60, 58, "Cerrada", 2, "Falta de lubricación", "Aceite degradado", "Se realizó cambio de aceite y limpieza.", "ACEITE-ISO46", 3),
        (7, 3, 45, 44, "Cerrada", 3, "Fusible de control abierto", "Fusible abierto por sobrecarga", "Se reemplazó el fusible y se revisó el circuito.", "FUS-10A", 4),
        (1, 1, 40, 39, "Cerrada", 2, "Ruido en rodamiento", "Rodamiento con desgaste", "Se lubricó y se ajustó el conjunto.", "GRASA-LITIO", 1),
        (2, 2, 30, 29, "Cerrada", 2, "Sello con desgaste", "Sello mecánico con fuga", "Se cambió el sello mecánico.", "SELLO-MEC", 1),
        (12, 2, 25, 24, "Cerrada", 1, "Ajuste de guías", "Guías desajustadas", "Se ajustaron las guías y se lubricó.", "GRASA-LITIO", 1),
        (11, 3, 20, 19, "Cerrada", 1, "Falso contacto en sensor", "Conector flojo", "Se ajustó el conector y se aseguró el cableado.", "FUS-10A", 1),
        (6, 2, 15, 14, "Cerrada", 2, "Cambio de aceite programado", "Aceite contaminado", "Se realizó cambio de aceite.", "ACEITE-ISO46", 2),
        (9, 2, 55, 54, "Cerrada", 3, "Cable de izaje con desgaste", "Cable con hilos rotos", "Se reemplazó el cable y se inspeccionó el gancho.", "GRASA-LITIO", 1),
        (11, 3, 10, 9, "Cerrada", 2, "Deriva de medición", "Sensor descalibrado", "Se calibró y se reemplazó el sensor.", "SEN-PT100", 1),
        (2, 2, 5, None, "Asignada", 3, "Fuga en sello mecánico", None, None, None, None),
        (3, None, 3, None, "Abierta", 2, "Vibración anormal", None, None, None, None),
        (4, 2, 2, None, "Asignada", 1, "Banda desalineada", None, None, None, None),
        (5, None, 1, None, "Abierta", 3, "Disparo de protección", None, None, None, None),
        (10, None, 0, None, "Abierta", 2, "Baja presión de refrigerante", None, None, None, None),
    ]

    consecutivo = 0
    for id_equipo, id_tecnico, dias_apertura, dias_cierre, estado, prioridad, descripcion, diagnostico, nota, clave_rep, cantidad in ordenes:
        consecutivo += 1
        apertura = fecha(dias_apertura)
        cierre = fecha(dias_cierre) if dias_cierre is not None else None
        folio = f"OT-{datetime.now().year}-{consecutivo:06d}"
        con.execute(
            "INSERT INTO ordenes (folio, id_equipo, id_tecnico, apertura, estado, prioridad, descripcion_falla, fecha_cierre) VALUES (?,?,?,?,?,?,?,?)",
            (folio, id_equipo, id_tecnico, apertura, estado, prioridad, descripcion, cierre),
        )
        id_orden = con.execute("SELECT last_insert_rowid()").fetchone()[0]
        if diagnostico:
            fecha_intervencion = cierre or fecha(dias_apertura)
            con.execute(
                "INSERT INTO intervenciones (id_orden, id_tecnico, fecha) VALUES (?,?,?)",
                (id_orden, id_tecnico, fecha_intervencion),
            )
            id_intervencion = con.execute("SELECT last_insert_rowid()").fetchone()[0]
            con.execute(
                "INSERT INTO intervenciones_notas (id_intervencion, diagnostico, nota_tecnica, registrado_el) VALUES (?,?,?,?)",
                (id_intervencion, cifrar(diagnostico), cifrar(nota), fecha_intervencion),
            )
            if clave_rep and cantidad:
                con.execute(
                    "INSERT INTO consumos (id_intervencion, id_repuesto, cantidad) VALUES (?,?,?)",
                    (id_intervencion, id_repuesto[clave_rep], cantidad),
                )
                con.execute(
                    "UPDATE repuestos SET existencia = existencia - ? WHERE id_repuesto = ?",
                    (cantidad, id_repuesto[clave_rep]),
                )
    con.execute("UPDATE secuencia SET valor = ? WHERE id = 1", (consecutivo,))
    con.commit()
    con.close()


# ============================================================
# 05. ALMACEN SQLITE - CONSULTAS
# ============================================================


class SqliteStore:
    nombre = "sqlite"

    @contextmanager
    def _read(self):
        con = sqlite3.connect(SQLITE_PATH, timeout=20)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
        finally:
            con.close()

    @contextmanager
    def _write(self, usuario):
        con = sqlite3.connect(SQLITE_PATH, timeout=30, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("BEGIN IMMEDIATE")
        con.execute("UPDATE contexto_sesion SET usuario = ? WHERE id = 1", (usuario or "sistema",))
        try:
            yield con
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    def _log_error(self, procedimiento, mensaje, usuario, codigo=0, id_orden=None):
        try:
            con = sqlite3.connect(SQLITE_PATH, timeout=20)
            con.execute(
                "INSERT INTO errores (procedimiento, codigo, mensaje, usuario, id_orden, fecha) VALUES (?,?,?,?,?,?)",
                (procedimiento, codigo, mensaje[:4000], usuario, id_orden, ahora()),
            )
            con.commit()
            con.close()
        except Exception:
            pass

    def get_user_by_email(self, correo):
        with self._read() as con:
            fila = con.execute(
                "SELECT u.*, t.nombre AS tecnico_nombre, t.codigo AS codigo FROM usuarios u "
                "LEFT JOIN tecnicos t ON t.id_tecnico = u.id_tecnico "
                "WHERE lower(u.correo) = lower(?) OR upper(t.codigo) = upper(?)",
                ((correo or "").strip(), (correo or "").strip()),
            ).fetchone()
        return dict(fila) if fila else None

    def list_areas(self):
        with self._read() as con:
            return [dict(f) for f in con.execute("SELECT * FROM areas ORDER BY nombre")]

    def list_equipos(self, id_area=None, busqueda=None):
        sql = (
            "SELECT e.*, a.nombre AS area, "
            "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo AND o.estado <> 'Cerrada') AS ordenes_abiertas, "
            "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo) AS total_ordenes, "
            "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo AND o.estado = 'Cerrada') AS ordenes_cerradas, "
            "(SELECT MAX(o.apertura) FROM ordenes o WHERE o.id_equipo = e.id_equipo) AS ultima_falla "
            "FROM equipos e INNER JOIN areas a ON a.id_area = e.id_area WHERE 1 = 1 "
        )
        parametros = []
        if id_area:
            sql += " AND e.id_area = ?"
            parametros.append(id_area)
        if busqueda:
            sql += " AND (e.codigo LIKE ? OR e.nombre LIKE ? OR a.nombre LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron, patron])
        sql += " ORDER BY a.nombre, e.codigo"
        with self._read() as con:
            return [dict(f) for f in con.execute(sql, parametros)]

    def get_equipo(self, id_equipo):
        with self._read() as con:
            fila = con.execute(
                "SELECT e.*, a.nombre AS area, "
                "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo AND o.estado <> 'Cerrada') AS ordenes_abiertas, "
                "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo) AS total_ordenes, "
                "(SELECT COUNT(*) FROM ordenes o WHERE o.id_equipo = e.id_equipo AND o.estado = 'Cerrada') AS ordenes_cerradas, "
                "(SELECT MAX(o.apertura) FROM ordenes o WHERE o.id_equipo = e.id_equipo) AS ultima_falla "
                "FROM equipos e INNER JOIN areas a ON a.id_area = e.id_area WHERE e.id_equipo = ?",
                (id_equipo,),
            ).fetchone()
        return dict(fila) if fila else None

    def equipo_historial(self, id_equipo):
        with self._read() as con:
            filas = con.execute(
                "SELECT o.*, COALESCE(t.codigo || ' · ' || t.nombre, 'Sin asignar') AS tecnico, CASE o.prioridad WHEN 1 THEN 'Baja' WHEN 2 THEN 'Media' ELSE 'Alta' END AS prioridad_texto "
                "FROM ordenes o LEFT JOIN tecnicos t ON t.id_tecnico = o.id_tecnico WHERE o.id_equipo = ? ORDER BY o.apertura DESC",
                (id_equipo,),
            ).fetchall()
        return [dict(f) for f in filas]

    def list_tecnicos(self, solo_activos=False):
        sql = (
            "SELECT t.*, u.correo AS correo_usuario, "
            "(SELECT COUNT(*) FROM ordenes o WHERE o.id_tecnico = t.id_tecnico AND o.estado <> 'Cerrada') AS ordenes_activas, "
            "(SELECT COUNT(*) FROM ordenes o WHERE o.id_tecnico = t.id_tecnico AND o.estado = 'Cerrada') AS ordenes_cerradas "
            "FROM tecnicos t LEFT JOIN usuarios u ON u.id_tecnico = t.id_tecnico WHERE 1 = 1 "
        )
        if solo_activos:
            sql += (
                " AND t.activo = 1"
                " AND NOT EXISTS (SELECT 1 FROM usuarios ux WHERE ux.id_tecnico = t.id_tecnico AND ux.activo = 0)"
            )
        sql += " ORDER BY t.nombre"
        with self._read() as con:
            return [dict(f) for f in con.execute(sql)]

    def list_repuestos(self, busqueda=None):
        sql = (
            "SELECT r.*, COALESCE((SELECT SUM(c.cantidad) FROM consumos c WHERE c.id_repuesto = r.id_repuesto), 0) AS consumido, "
            "CASE WHEN r.existencia = 0 THEN 'Sin stock' WHEN r.existencia <= r.stock_minimo THEN 'Stock bajo' ELSE 'Disponible' END AS estado_stock "
            "FROM repuestos r WHERE 1 = 1 "
        )
        parametros = []
        if busqueda:
            sql += " AND (r.clave LIKE ? OR r.nombre LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron])
        sql += " ORDER BY r.clave"
        with self._read() as con:
            return [dict(f) for f in con.execute(sql, parametros)]

    def list_ordenes(self, usuario, estado=None, id_area=None, busqueda=None):
        sql = (
            "SELECT o.*, e.codigo AS codigo_equipo, e.nombre AS nombre_equipo, a.nombre AS area, "
            "COALESCE(t.codigo || ' · ' || t.nombre, 'Sin asignar') AS tecnico, "
            "CASE o.prioridad WHEN 1 THEN 'Baja' WHEN 2 THEN 'Media' ELSE 'Alta' END AS prioridad_texto, "
            "CAST(julianday(COALESCE(o.fecha_cierre, datetime('now','localtime'))) - julianday(o.apertura) AS INTEGER) AS dias, "
            "(SELECT COUNT(*) FROM intervenciones i WHERE i.id_orden = o.id_orden) AS intervenciones "
            "FROM ordenes o INNER JOIN equipos e ON e.id_equipo = o.id_equipo "
            "INNER JOIN areas a ON a.id_area = e.id_area LEFT JOIN tecnicos t ON t.id_tecnico = o.id_tecnico WHERE 1 = 1 "
        )
        parametros = []
        if es_tecnico(usuario):
            sql += " AND o.id_tecnico = ?"
            parametros.append(usuario["id_tecnico"])
        if estado:
            sql += " AND o.estado = ?"
            parametros.append(estado)
        if id_area:
            sql += " AND e.id_area = ?"
            parametros.append(id_area)
        if busqueda:
            sql += " AND (o.folio LIKE ? OR e.codigo LIKE ? OR e.nombre LIKE ? OR o.descripcion_falla LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron, patron, patron])
        sql += (" ORDER BY CASE o.estado WHEN 'Abierta' THEN 0 WHEN 'Asignada' THEN 1 ELSE 2 END, "
                "o.prioridad DESC, o.apertura DESC")
        with self._read() as con:
            return [dict(f) for f in con.execute(sql, parametros)]

    def get_orden(self, id_orden, usuario):
        with self._read() as con:
            fila = con.execute(
                "SELECT o.*, e.codigo AS codigo_equipo, e.nombre AS nombre_equipo, e.ubicacion, a.nombre AS area, "
                "COALESCE(t.codigo || ' · ' || t.nombre, 'Sin asignar') AS tecnico, "
                "CASE o.prioridad WHEN 1 THEN 'Baja' WHEN 2 THEN 'Media' ELSE 'Alta' END AS prioridad_texto, "
                "CAST(julianday(COALESCE(o.fecha_cierre, datetime('now','localtime'))) - julianday(o.apertura) AS INTEGER) AS dias "
                "FROM ordenes o INNER JOIN equipos e ON e.id_equipo = o.id_equipo "
                "INNER JOIN areas a ON a.id_area = e.id_area LEFT JOIN tecnicos t ON t.id_tecnico = o.id_tecnico WHERE o.id_orden = ?",
                (id_orden,),
            ).fetchone()
            if not fila:
                return None
            orden = dict(fila)
            if es_tecnico(usuario) and orden["id_tecnico"] != usuario["id_tecnico"]:
                raise PermisoError("Solo puede consultar sus propias órdenes.")
            intervenciones = con.execute(
                "SELECT i.*, t.nombre AS tecnico FROM intervenciones i INNER JOIN tecnicos t ON t.id_tecnico = i.id_tecnico "
                "WHERE i.id_orden = ? ORDER BY i.fecha, i.id_intervencion",
                (id_orden,),
            ).fetchall()
            lista = []
            for intervencion in intervenciones:
                item = dict(intervencion)
                notas = con.execute(
                    "SELECT * FROM intervenciones_notas WHERE id_intervencion = ?",
                    (item["id_intervencion"],),
                ).fetchone()
                item["diagnostico"] = descifrar(notas["diagnostico"]) if notas else ""
                item["nota_tecnica"] = descifrar(notas["nota_tecnica"]) if notas else ""
                consumos = con.execute(
                    "SELECT c.*, r.clave, r.nombre FROM consumos c INNER JOIN repuestos r ON r.id_repuesto = c.id_repuesto "
                    "WHERE c.id_intervencion = ? ORDER BY r.nombre",
                    (item["id_intervencion"],),
                ).fetchall()
                item["consumos"] = [dict(c) for c in consumos]
                lista.append(item)
            orden["intervenciones"] = lista
        return orden

    def dashboard(self, usuario):
        filtro = ""
        parametros = []
        if es_tecnico(usuario):
            filtro = " AND id_tecnico = ?"
            parametros = [usuario["id_tecnico"]] * 4
        with self._read() as con:
            fila = con.execute(
                "SELECT "
                f"(SELECT COUNT(*) FROM ordenes WHERE estado = 'Abierta'{filtro}) AS abiertas, "
                f"(SELECT COUNT(*) FROM ordenes WHERE estado = 'Asignada'{filtro}) AS asignadas, "
                f"(SELECT COUNT(*) FROM ordenes WHERE estado = 'Cerrada' AND fecha_cierre >= strftime('%Y-%m-01', datetime('now','localtime')){filtro}) AS cerradas_mes, "
                "(SELECT COUNT(*) FROM equipos WHERE estado <> 'Operativo') AS equipos_averiados, "
                "(SELECT COUNT(*) FROM repuestos WHERE existencia <= stock_minimo) AS stock_bajo, "
                f"(SELECT COUNT(*) FROM ordenes WHERE estado = 'Asignada'{filtro}) AS mis_asignadas",
                parametros,
            ).fetchone()
        return dict(fila)

    def list_usuarios(self, usuario=None):
        with self._read() as con:
            filas = con.execute(
                "SELECT u.*, t.nombre AS tecnico_nombre, t.codigo AS codigo, "
                "CASE u.id_perfil WHEN 1 THEN 'Administrador' WHEN 2 THEN 'Supervisor' ELSE 'Técnico' END AS perfil "
                "FROM usuarios u LEFT JOIN tecnicos t ON t.id_tecnico = u.id_tecnico ORDER BY u.id_perfil, u.nombre"
            ).fetchall()
        return [dict(f) for f in filas]

    def auditoria(self, limite=150):
        with self._read() as con:
            filas = con.execute(
                "SELECT 'Orden' AS entidad, id_auditoria, id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos FROM auditoria_ordenes "
                "UNION ALL SELECT 'Intervención', id_auditoria, id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos FROM auditoria_intervenciones "
                "UNION ALL SELECT 'Repuesto', id_auditoria, id_registro, operacion, fecha, usuario, valores_anteriores, valores_nuevos FROM auditoria_repuestos "
                "ORDER BY fecha DESC, id_auditoria DESC LIMIT ?",
                (limite,),
            ).fetchall()
        return [dict(f) for f in filas]

    def errores(self, limite=50):
        with self._read() as con:
            filas = con.execute(
                "SELECT * FROM errores ORDER BY fecha DESC, id_error DESC LIMIT ?",
                (limite,),
            ).fetchall()
        return [dict(f) for f in filas]

    def reporte_fallas_area(self):
        with self._read() as con:
            filas = con.execute(
                "SELECT a.id_area, a.nombre AS area, COUNT(o.id_orden) AS total_ordenes, "
                "SUM(CASE WHEN o.estado = 'Abierta' THEN 1 ELSE 0 END) AS abiertas, "
                "SUM(CASE WHEN o.estado = 'Asignada' THEN 1 ELSE 0 END) AS asignadas, "
                "SUM(CASE WHEN o.estado = 'Cerrada' THEN 1 ELSE 0 END) AS cerradas, "
                "COUNT(DISTINCT o.id_equipo) AS equipos, "
                "COALESCE(ROUND(AVG(CASE WHEN o.estado = 'Cerrada' THEN julianday(o.fecha_cierre) - julianday(o.apertura) END), 1), 0) AS promedio_dias "
                "FROM areas a LEFT JOIN equipos e ON e.id_area = a.id_area LEFT JOIN ordenes o ON o.id_equipo = e.id_equipo "
                "GROUP BY a.id_area, a.nombre ORDER BY total_ordenes DESC, a.nombre"
            ).fetchall()
        return [dict(f) for f in filas]

    def cierres_area_mes(self):
        with self._read() as con:
            filas = con.execute(
                "SELECT strftime('%Y-%m', o.fecha_cierre) AS mes, "
                "SUM(CASE WHEN a.nombre = 'Eléctrica' THEN 1 ELSE 0 END) AS electrica, "
                "SUM(CASE WHEN a.nombre = 'Mecánica' THEN 1 ELSE 0 END) AS mecanica, "
                "SUM(CASE WHEN a.nombre = 'Instrumentación' THEN 1 ELSE 0 END) AS instrumentacion, "
                "SUM(CASE WHEN a.nombre = 'Servicios Auxiliares' THEN 1 ELSE 0 END) AS servicios_auxiliares, "
                "COUNT(*) AS total "
                "FROM ordenes o INNER JOIN equipos e ON e.id_equipo = o.id_equipo INNER JOIN areas a ON a.id_area = e.id_area "
                "WHERE o.estado = 'Cerrada' AND o.fecha_cierre IS NOT NULL "
                "GROUP BY mes ORDER BY mes"
            ).fetchall()
        return [dict(f) for f in filas]

    def ranking_equipos(self):
        with self._read() as con:
            filas = con.execute(
                "SELECT e.id_equipo, e.codigo, e.nombre, a.nombre AS area, COUNT(o.id_orden) AS total_fallas, "
                "MAX(o.apertura) AS ultima_falla, DENSE_RANK() OVER (ORDER BY COUNT(o.id_orden) DESC) AS posicion "
                "FROM equipos e INNER JOIN areas a ON a.id_area = e.id_area LEFT JOIN ordenes o ON o.id_equipo = e.id_equipo "
                "GROUP BY e.id_equipo, e.codigo, e.nombre, a.nombre ORDER BY posicion, e.codigo"
            ).fetchall()
        return [dict(f) for f in filas]

    def equipos_recurrentes(self):
        with self._read() as con:
            filas = con.execute(
                "SELECT e.id_equipo, e.codigo, e.nombre, a.nombre AS area, COUNT(o.id_orden) AS fallas, "
                "DENSE_RANK() OVER (ORDER BY COUNT(o.id_orden) DESC) AS posicion, MAX(o.apertura) AS ultima_falla "
                "FROM equipos e INNER JOIN areas a ON a.id_area = e.id_area INNER JOIN ordenes o ON o.id_equipo = e.id_equipo "
                "WHERE o.apertura >= datetime('now','localtime','-90 days') "
                "GROUP BY e.id_equipo, e.codigo, e.nombre, a.nombre HAVING COUNT(o.id_orden) >= 2 "
                "ORDER BY fallas DESC, ultima_falla DESC LIMIT 10"
            ).fetchall()
        return [dict(f) for f in filas]

    def listar_tablas(self):
        with self._read() as con:
            filas = con.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        nombres = [fila["name"] for fila in filas]
        if "usuarios" in nombres:
            nombres.remove("usuarios")
            nombres.insert(0, "usuarios")
        return nombres

    def leer_tabla(self, nombre, usuario=None, limite=200):
        tablas = self.listar_tablas()
        if nombre not in tablas:
            raise ReglaError("La tabla solicitada no existe.")
        limite = max(1, min(int(limite), 500))
        with self._read() as con:
            cursor = con.execute(f'SELECT * FROM "{nombre}" LIMIT {limite}')
            columnas = [d[0] for d in cursor.description]
            filas = [
                [valor_tabla(columna, valor) for columna, valor in zip(columnas, fila)]
                for fila in cursor.fetchall()
            ]
            total = con.execute(f'SELECT COUNT(*) FROM "{nombre}"').fetchone()[0]
        return {"columnas": columnas, "filas": filas, "total": total, "limite": limite}


# ============================================================
# 06. ALMACEN SQLITE - OPERACIONES
# ============================================================


class SqliteEscrituras(SqliteStore):
    def open_orden(self, usuario, id_equipo, prioridad, descripcion):
        exigir_perfil(usuario, 1, 2, 3)
        id_equipo = entero(id_equipo, "Equipo", 1)
        prioridad = entero(prioridad, "Prioridad", 1, 3)
        descripcion = texto(descripcion, "Descripción de la falla", 500)
        try:
            with self._write(usuario["nombre"]) as con:
                equipo = con.execute("SELECT * FROM equipos WHERE id_equipo = ?", (id_equipo,)).fetchone()
                if not equipo:
                    raise ReglaError("El equipo no existe.")
                activa = con.execute(
                    "SELECT folio FROM ordenes WHERE id_equipo = ? AND estado <> 'Cerrada'",
                    (id_equipo,),
                ).fetchone()
                if activa:
                    raise ReglaError(f"El equipo ya tiene la orden activa {activa['folio']}.")
                con.execute("UPDATE secuencia SET valor = valor + 1 WHERE id = 1")
                consecutivo = con.execute("SELECT valor FROM secuencia WHERE id = 1").fetchone()["valor"]
                folio = f"OT-{datetime.now().year}-{consecutivo:06d}"
                con.execute(
                    "INSERT INTO ordenes (folio, id_equipo, apertura, estado, prioridad, descripcion_falla) VALUES (?,?,?,?,?,?)",
                    (folio, id_equipo, ahora(), "Abierta", prioridad, descripcion),
                )
                return con.execute("SELECT last_insert_rowid()").fetchone()[0]
        except sqlite3.IntegrityError as exc:
            raise ReglaError(f"No fue posible abrir la orden: {exc}")

    def assign_orden(self, usuario, id_orden, id_tecnico):
        exigir_perfil(usuario, 1, 2)
        id_orden = entero(id_orden, "Orden", 1)
        id_tecnico = entero(id_tecnico, "Técnico", 1)
        with self._write(usuario["nombre"]) as con:
            tecnico = con.execute(
                "SELECT * FROM tecnicos WHERE id_tecnico = ? AND activo = 1",
                (id_tecnico,),
            ).fetchone()
            if not tecnico:
                raise ReglaError("El técnico no existe o está inactivo.")
            cuenta_inactiva = con.execute(
                "SELECT 1 FROM usuarios WHERE id_tecnico = ? AND activo = 0",
                (id_tecnico,),
            ).fetchone()
            if cuenta_inactiva:
                raise ReglaError("El técnico no existe o está inactivo.")
            orden = con.execute("SELECT * FROM ordenes WHERE id_orden = ?", (id_orden,)).fetchone()
            if not orden:
                raise ReglaError("La orden no existe.")
            if orden["estado"] != "Abierta":
                raise ReglaError("La orden debe estar Abierta para asignarla.")
            cursor = con.execute(
                "UPDATE ordenes SET id_tecnico = ?, estado = 'Asignada' WHERE id_orden = ? AND estado = 'Abierta'",
                (id_tecnico, id_orden),
            )
            if cursor.rowcount == 0:
                raise ReglaError("No fue posible asignar la orden.")

    def add_intervencion(self, usuario, id_orden, diagnostico, nota):
        id_orden = entero(id_orden, "Orden", 1)
        diagnostico = texto(diagnostico, "Diagnóstico", 4000)
        nota = texto(nota, "Nota técnica", 4000, obligatorio=False)
        with self._write(usuario["nombre"]) as con:
            orden = con.execute("SELECT * FROM ordenes WHERE id_orden = ?", (id_orden,)).fetchone()
            if not orden:
                raise ReglaError("La orden no existe.")
            if es_tecnico(usuario) and orden["id_tecnico"] != usuario["id_tecnico"]:
                raise PermisoError("Solo puede documentar sus propias órdenes.")
            if orden["estado"] != "Asignada":
                raise ReglaError("La orden debe estar Asignada para registrar intervenciones.")
            if not orden["id_tecnico"]:
                raise ReglaError("La orden no tiene técnico asignado.")
            con.execute(
                "INSERT INTO intervenciones (id_orden, id_tecnico, fecha) VALUES (?,?,?)",
                (id_orden, orden["id_tecnico"], ahora()),
            )
            id_intervencion = con.execute("SELECT last_insert_rowid()").fetchone()[0]
            con.execute(
                "INSERT INTO intervenciones_notas (id_intervencion, diagnostico, nota_tecnica, registrado_el) VALUES (?,?,?,?)",
                (id_intervencion, cifrar(diagnostico), cifrar(nota) if nota else None, ahora()),
            )
            return id_intervencion

    def close_orden(self, usuario, id_orden, diagnostico, nota, consumos):
        id_orden = entero(id_orden, "Orden", 1)
        diagnostico = texto(diagnostico, "Diagnóstico de cierre", 4000)
        nota = texto(nota, "Nota técnica", 4000, obligatorio=False)
        items = {}
        for item in consumos or []:
            id_repuesto = entero(item.get("id_repuesto"), "Repuesto", 1)
            cantidad = entero(item.get("cantidad"), "Cantidad", 1)
            if cantidad > 0:
                items[id_repuesto] = items.get(id_repuesto, 0) + cantidad
        try:
            with self._write(usuario["nombre"]) as con:
                orden = con.execute("SELECT * FROM ordenes WHERE id_orden = ?", (id_orden,)).fetchone()
                if not orden:
                    raise ReglaError("La orden no existe.")
                if es_tecnico(usuario) and orden["id_tecnico"] != usuario["id_tecnico"]:
                    raise PermisoError("Solo puede cerrar sus propias órdenes.")
                if orden["estado"] != "Asignada":
                    raise ReglaError("La orden debe estar Asignada para cerrarla.")
                if not orden["id_tecnico"]:
                    raise ReglaError("La orden no tiene técnico asignado.")
                for id_repuesto, cantidad in sorted(items.items()):
                    repuesto = con.execute("SELECT * FROM repuestos WHERE id_repuesto = ?", (id_repuesto,)).fetchone()
                    if not repuesto:
                        raise ReglaError(f"El repuesto {id_repuesto} no existe.")
                    cursor = con.execute(
                        "UPDATE repuestos SET existencia = existencia - ? WHERE id_repuesto = ? AND existencia >= ?",
                        (cantidad, id_repuesto, cantidad),
                    )
                    if cursor.rowcount == 0:
                        raise ReglaError(
                            f"Stock insuficiente para {repuesto['clave']} ({repuesto['nombre']}). "
                            "Se revierte toda la operación."
                        )
                con.execute(
                    "INSERT INTO intervenciones (id_orden, id_tecnico, fecha) VALUES (?,?,?)",
                    (id_orden, orden["id_tecnico"], ahora()),
                )
                id_intervencion = con.execute("SELECT last_insert_rowid()").fetchone()[0]
                con.execute(
                    "INSERT INTO intervenciones_notas (id_intervencion, diagnostico, nota_tecnica, registrado_el) VALUES (?,?,?,?)",
                    (id_intervencion, cifrar(diagnostico), cifrar(nota) if nota else None, ahora()),
                )
                for id_repuesto, cantidad in sorted(items.items()):
                    con.execute(
                        "INSERT INTO consumos (id_intervencion, id_repuesto, cantidad) VALUES (?,?,?)",
                        (id_intervencion, id_repuesto, cantidad),
                    )
                cursor = con.execute(
                    "UPDATE ordenes SET estado = 'Cerrada', fecha_cierre = ? WHERE id_orden = ? AND estado = 'Asignada'",
                    (ahora(), id_orden),
                )
                if cursor.rowcount == 0:
                    raise ReglaError("No fue posible cerrar la orden.")
                return id_intervencion
        except PermisoError:
            raise
        except ReglaError as exc:
            self._log_error("usp_CerrarOrden", str(exc), usuario["nombre"], 50013, id_orden)
            raise
        except Exception as exc:
            self._log_error("usp_CerrarOrden", str(exc), usuario["nombre"], 0, id_orden)
            raise ReglaError(f"No fue posible cerrar la orden: {exc}")

    def save_area(self, usuario, id_area, nombre):
        exigir_perfil(usuario, 1)
        nombre = texto(nombre, "Nombre del área", 80)
        with self._write(usuario["nombre"]) as con:
            duplicado = con.execute(
                "SELECT id_area FROM areas WHERE lower(nombre) = lower(?) AND id_area <> ?",
                (nombre, int(id_area or 0)),
            ).fetchone()
            if duplicado:
                raise ReglaError("El área ya existe.")
            if id_area:
                con.execute("UPDATE areas SET nombre = ? WHERE id_area = ?", (nombre, entero(id_area, "Área", 1)))
            else:
                con.execute("INSERT INTO areas (nombre) VALUES (?)", (nombre,))

    def save_equipo(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_equipo = int(datos.get("id_equipo") or 0)
        codigo = texto(datos.get("codigo"), "Código", 20).upper()
        nombre = texto(datos.get("nombre"), "Nombre del equipo", 100)
        id_area = entero(datos.get("id_area"), "Área", 1)
        estado = datos.get("estado") or "Operativo"
        if estado not in ESTADOS_EQUIPO:
            raise ReglaError("El estado del equipo no es válido.")
        ubicacion = texto(datos.get("ubicacion"), "Ubicación", 100, obligatorio=False)
        with self._write(usuario["nombre"]) as con:
            if not con.execute("SELECT 1 FROM areas WHERE id_area = ?", (id_area,)).fetchone():
                raise ReglaError("El área no existe.")
            if con.execute(
                "SELECT 1 FROM equipos WHERE lower(codigo) = lower(?) AND id_equipo <> ?",
                (codigo, id_equipo),
            ).fetchone():
                raise ReglaError("El código de equipo ya existe.")
            if id_equipo:
                cursor = con.execute(
                    "UPDATE equipos SET codigo = ?, nombre = ?, id_area = ?, estado = ?, ubicacion = ? WHERE id_equipo = ?",
                    (codigo, nombre, id_area, estado, ubicacion, id_equipo),
                )
                if cursor.rowcount == 0:
                    raise ReglaError("El equipo no existe.")
            else:
                con.execute(
                    "INSERT INTO equipos (codigo, nombre, id_area, estado, ubicacion) VALUES (?,?,?,?,?)",
                    (codigo, nombre, id_area, estado, ubicacion),
                )

    def save_tecnico(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_tecnico = int(datos.get("id_tecnico") or 0)
        nombre = texto(datos.get("nombre"), "Nombre del técnico", 100)
        codigo = codigo_tecnico(datos.get("codigo"))
        correo = texto(datos.get("correo"), "Correo", 150).lower()
        especialidad = texto(datos.get("especialidad"), "Especialidad", 80, obligatorio=False)
        activo = 1 if str(datos.get("activo")) in ("1", "true", "on", "si", "sí") else 0
        if "@" not in correo:
            raise ReglaError("El correo no tiene un formato válido.")
        with self._write(usuario["nombre"]) as con:
            if con.execute(
                "SELECT 1 FROM tecnicos WHERE lower(correo) = lower(?) AND id_tecnico <> ?",
                (correo, id_tecnico),
            ).fetchone():
                raise ReglaError("El correo del técnico ya existe.")
            if con.execute(
                "SELECT 1 FROM tecnicos WHERE upper(codigo) = upper(?) AND id_tecnico <> ?",
                (codigo, id_tecnico),
            ).fetchone():
                raise ReglaError("Ese ID de técnico ya está registrado.")
            if id_tecnico and activo == 0:
                activas = con.execute(
                    "SELECT COUNT(*) FROM ordenes WHERE id_tecnico = ? AND estado <> 'Cerrada'",
                    (id_tecnico,),
                ).fetchone()[0]
                if activas:
                    raise ReglaError("No se puede desactivar un técnico con órdenes activas.")
            if id_tecnico:
                cursor = con.execute(
                    "UPDATE tecnicos SET codigo = ?, nombre = ?, correo = ?, especialidad = ?, activo = ? WHERE id_tecnico = ?",
                    (codigo, nombre, correo, especialidad, activo, id_tecnico),
                )
                if cursor.rowcount == 0:
                    raise ReglaError("El técnico no existe.")
            else:
                con.execute(
                    "INSERT INTO tecnicos (codigo, nombre, correo, especialidad, activo) VALUES (?,?,?,?,?)",
                    (codigo, nombre, correo, especialidad, activo),
                )

    def save_repuesto(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_repuesto = int(datos.get("id_repuesto") or 0)
        clave_rep = texto(datos.get("clave"), "Clave", 30).upper()
        nombre = texto(datos.get("nombre"), "Nombre del repuesto", 100)
        existencia = entero(datos.get("existencia"), "Existencia", 0)
        stock_minimo = entero(datos.get("stock_minimo"), "Stock mínimo", 0)
        with self._write(usuario["nombre"]) as con:
            if con.execute(
                "SELECT 1 FROM repuestos WHERE lower(clave) = lower(?) AND id_repuesto <> ?",
                (clave_rep, id_repuesto),
            ).fetchone():
                raise ReglaError("La clave ya existe.")
            if id_repuesto:
                cursor = con.execute(
                    "UPDATE repuestos SET clave = ?, nombre = ?, existencia = ?, stock_minimo = ? WHERE id_repuesto = ?",
                    (clave_rep, nombre, existencia, stock_minimo, id_repuesto),
                )
                if cursor.rowcount == 0:
                    raise ReglaError("El repuesto no existe.")
            else:
                con.execute(
                    "INSERT INTO repuestos (clave, nombre, existencia, stock_minimo) VALUES (?,?,?,?)",
                    (clave_rep, nombre, existencia, stock_minimo),
                )

    def adjust_repuesto(self, usuario, id_repuesto, accion, cantidad):
        exigir_perfil(usuario, 1, 2)
        id_repuesto = entero(id_repuesto, "Repuesto", 1)
        cantidad = entero(cantidad, "Cantidad", 1)
        accion = (accion or "").strip().lower()
        if accion not in ("agregar", "quitar"):
            raise ReglaError("Seleccione Agregar o Quitar.")
        with self._write(usuario["nombre"]) as con:
            repuesto = con.execute("SELECT * FROM repuestos WHERE id_repuesto = ?", (id_repuesto,)).fetchone()
            if not repuesto:
                raise ReglaError("El repuesto no existe.")
            if accion == "agregar":
                con.execute(
                    "UPDATE repuestos SET existencia = existencia + ? WHERE id_repuesto = ?",
                    (cantidad, id_repuesto),
                )
            else:
                cursor = con.execute(
                    "UPDATE repuestos SET existencia = existencia - ? WHERE id_repuesto = ? AND existencia >= ?",
                    (cantidad, id_repuesto, cantidad),
                )
                if cursor.rowcount == 0:
                    raise ReglaError(
                        f"Stock insuficiente para {repuesto['clave']} ({repuesto['nombre']}). "
                        f"Hay {repuesto['existencia']} y se intentó quitar {cantidad}."
                    )
            actualizado = con.execute(
                "SELECT clave, nombre, existencia FROM repuestos WHERE id_repuesto = ?",
                (id_repuesto,),
            ).fetchone()
            return dict(actualizado)

    def save_usuario(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_usuario = int(datos.get("id_usuario") or 0)
        nombre = texto(datos.get("nombre"), "Nombre del usuario", 100)
        correo = texto(datos.get("correo"), "Correo", 150).lower()
        id_perfil = entero(datos.get("id_perfil"), "Perfil", 1, 3)
        activo = 1 if str(datos.get("activo")) in ("1", "true", "on", "si", "sí") else 0
        clave = (datos.get("clave") or "").strip()
        id_tecnico = int(datos.get("id_tecnico") or 0) or None
        codigo = (datos.get("codigo") or "").strip().upper()
        if "@" not in correo:
            raise ReglaError("El correo no tiene un formato válido.")
        if id_perfil == 3:
            with self._read() as con:
                if id_tecnico is None:
                    fila = con.execute(
                        "SELECT id_tecnico FROM tecnicos WHERE lower(correo) = lower(?)",
                        (correo,),
                    ).fetchone()
                    id_tecnico = fila["id_tecnico"] if fila else None
                tecnico = con.execute(
                    "SELECT id_tecnico, activo FROM tecnicos WHERE id_tecnico = ?",
                    (id_tecnico or 0,),
                ).fetchone()
            if not tecnico or not tecnico["activo"]:
                raise ReglaError("Un usuario Técnico debe estar ligado a un técnico activo.")
            id_tecnico = tecnico["id_tecnico"]
            codigo = codigo_tecnico(codigo) if codigo else ""
        else:
            id_tecnico = None
            codigo = ""
        if id_usuario == usuario["id_usuario"] and (id_perfil != 1 or activo == 0):
            raise ReglaError("No puede quitarse a sí mismo el perfil de administrador ni desactivarse.")
        with self._write(usuario["nombre"]) as con:
            if con.execute(
                "SELECT 1 FROM usuarios WHERE lower(correo) = lower(?) AND id_usuario <> ?",
                (correo, id_usuario),
            ).fetchone():
                raise ReglaError("El correo ya está registrado.")
            if id_tecnico and codigo:
                if con.execute(
                    "SELECT 1 FROM tecnicos WHERE upper(codigo) = upper(?) AND id_tecnico <> ?",
                    (codigo, id_tecnico),
                ).fetchone():
                    raise ReglaError("Ese ID de técnico ya está registrado.")
                con.execute("UPDATE tecnicos SET codigo = ? WHERE id_tecnico = ?", (codigo, id_tecnico))
            if id_usuario:
                actual = con.execute("SELECT * FROM usuarios WHERE id_usuario = ?", (id_usuario,)).fetchone()
                if not actual:
                    raise ReglaError("El usuario no existe.")
                if actual["id_perfil"] == 1 and (id_perfil != 1 or activo == 0):
                    activos = con.execute(
                        "SELECT COUNT(*) FROM usuarios WHERE id_perfil = 1 AND activo = 1 AND id_usuario <> ?",
                        (id_usuario,),
                    ).fetchone()[0]
                    if activos == 0:
                        raise ReglaError("Debe existir al menos un administrador activo.")
                if clave:
                    if len(clave) < 8:
                        raise ReglaError("La contraseña debe tener al menos 8 caracteres.")
                    con.execute(
                        "UPDATE usuarios SET nombre = ?, correo = ?, clave_hash = ?, id_perfil = ?, id_tecnico = ?, activo = ? WHERE id_usuario = ?",
                        (nombre, correo, generate_password_hash(clave), id_perfil, id_tecnico, activo, id_usuario),
                    )
                else:
                    con.execute(
                        "UPDATE usuarios SET nombre = ?, correo = ?, id_perfil = ?, id_tecnico = ?, activo = ? WHERE id_usuario = ?",
                        (nombre, correo, id_perfil, id_tecnico, activo, id_usuario),
                    )
            else:
                if len(clave) < 8:
                    raise ReglaError("La contraseña debe tener al menos 8 caracteres.")
                con.execute(
                    "INSERT INTO usuarios (nombre, correo, clave_hash, id_perfil, id_tecnico, activo) VALUES (?,?,?,?,?,?)",
                    (nombre, correo, generate_password_hash(clave), id_perfil, id_tecnico, activo),
                )

    def registrar_cuenta(self, nombre, correo, clave):
        nombre = texto(nombre, "Nombre completo", 100)
        correo = texto(correo, "Correo", 150).lower()
        clave = clave or ""
        if "@" not in correo or "." not in correo.rsplit("@", 1)[-1]:
            raise ReglaError("El correo no tiene un formato válido.")
        if len(clave) < 8:
            raise ReglaError("La contraseña debe tener al menos 8 caracteres.")
        compacto = re.sub(r"[\s\-_.]", "", nombre).upper()
        if not re.search(r"[^0-9]", compacto) or re.fullmatch(r"(?:TECNICO|TEC)\d+", compacto):
            raise ReglaError("El nombre no puede ser un ID (por ejemplo TEC-001). Escriba su nombre completo.")
        with self._write("REGISTRO") as con:
            if con.execute("SELECT 1 FROM usuarios WHERE lower(correo) = lower(?)", (correo,)).fetchone():
                raise ReglaError("Ya existe una cuenta con ese correo.")
            tecnico = con.execute("SELECT * FROM tecnicos WHERE lower(correo) = lower(?)", (correo,)).fetchone()
            if not tecnico and con.execute(
                "SELECT 1 FROM usuarios WHERE lower(trim(nombre)) = lower(?) "
                "UNION SELECT 1 FROM tecnicos WHERE lower(trim(nombre)) = lower(?)",
                (nombre, nombre),
            ).fetchone():
                raise ReglaError("Ya existe una cuenta con ese nombre.")
            if tecnico:
                if not tecnico["activo"]:
                    raise ReglaError("El técnico asociado a ese correo está inactivo. Contacte al administrador.")
                if con.execute("SELECT 1 FROM usuarios WHERE id_tecnico = ?", (tecnico["id_tecnico"],)).fetchone():
                    raise ReglaError("Ese técnico ya tiene una cuenta registrada.")
                id_tecnico = tecnico["id_tecnico"]
                codigo = tecnico["codigo"]
                nombre_cuenta = tecnico["nombre"]
            else:
                codigo = siguiente_codigo_tecnico(con)
                con.execute(
                    "INSERT INTO tecnicos (codigo, nombre, correo, especialidad, activo) VALUES (?,?,?,?,1)",
                    (codigo, nombre, correo, "General"),
                )
                id_tecnico = con.execute("SELECT last_insert_rowid()").fetchone()[0]
                nombre_cuenta = nombre
            con.execute(
                "INSERT INTO usuarios (nombre, correo, clave_hash, id_perfil, id_tecnico, activo) VALUES (?,?,?,3,?,1)",
                (nombre_cuenta, correo, generate_password_hash(clave), id_tecnico),
            )
        return {"codigo": codigo, "correo": correo}


# ============================================================
# 07. ALMACEN SQL SERVER
# ============================================================


class SqlServerStore:
    nombre = "sqlserver"

    def __init__(self, dsn):
        if not PYODBC_DISPONIBLE:
            raise RuntimeError("pyodbc no está instalado. Instale las dependencias del proyecto.")
        self.dsn = dsn

    @contextmanager
    def _conn(self, usuario=None):
        con = pyodbc.connect(self.dsn, autocommit=False)
        nombre = (usuario or {}).get("nombre", "sistema")[:100]
        try:
            con.execute("EXEC sys.sp_set_session_context @key = N'jass_usuario', @value = ?", nombre)
        except Exception:
            pass
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def _mensaje(self, exc):
        texto_error = str(exc)
        if "]" in texto_error:
            texto_error = texto_error.split("]", 1)[-1].strip()
        return texto_error or "Error de base de datos."

    def _exec_write(self, usuario, sql, parametros, id_orden=None):
        try:
            with self._conn(usuario) as con:
                cursor = con.execute(sql, parametros)
                fila = cursor.fetchone() if cursor.description else None
                return int(fila[0]) if fila and fila[0] is not None else None
        except Exception as exc:
            raise ReglaError(self._mensaje(exc))

    def get_user_by_email(self, correo):
        with self._conn() as con:
            filas = filas_dict(con.execute("EXEC jass.usp_ObtenerUsuario @Correo = ?", (correo or "").strip()))
        return filas[0] if filas else None

    def list_areas(self):
        with self._conn() as con:
            return filas_dict(con.execute("SELECT IdArea, Nombre FROM jass.Areas ORDER BY Nombre"))

    def list_equipos(self, id_area=None, busqueda=None):
        sql = "SELECT * FROM jass.vw_EquiposDetalle WHERE 1 = 1"
        parametros = []
        if id_area:
            sql += " AND IdArea = ?"
            parametros.append(id_area)
        if busqueda:
            sql += " AND (Codigo LIKE ? OR Nombre LIKE ? OR Area LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron, patron])
        sql += " ORDER BY Area, Codigo"
        with self._conn() as con:
            return filas_dict(con.execute(sql, parametros))

    def get_equipo(self, id_equipo):
        with self._conn() as con:
            filas = filas_dict(con.execute("SELECT * FROM jass.vw_EquiposDetalle WHERE IdEquipo = ?", (id_equipo,)))
        return filas[0] if filas else None

    def equipo_historial(self, id_equipo):
        with self._conn() as con:
            return filas_dict(
                con.execute(
                    "SELECT * FROM jass.vw_OrdenesDetalle WHERE IdEquipo = ? ORDER BY Apertura DESC",
                    (id_equipo,),
                )
            )

    def list_tecnicos(self, solo_activos=False):
        sql = (
            "SELECT t.IdTecnico, t.Codigo, t.Nombre, t.Correo, t.Especialidad, t.Activo, t.CorreoUsuario, "
            "(SELECT COUNT(*) FROM jass.Ordenes o WHERE o.IdTecnico = t.IdTecnico AND o.Estado <> 'Cerrada') AS OrdenesActivas, "
            "(SELECT COUNT(*) FROM jass.Ordenes o WHERE o.IdTecnico = t.IdTecnico AND o.Estado = 'Cerrada') AS OrdenesCerradas "
            "FROM jass.vw_TecnicosDetalle t WHERE 1 = 1"
        )
        if solo_activos:
            sql += " AND t.Activo = 1 AND ISNULL(t.UsuarioActivo, 1) = 1"
        sql += " ORDER BY t.Nombre"
        with self._conn() as con:
            return filas_dict(con.execute(sql))

    def list_repuestos(self, busqueda=None):
        sql = "SELECT * FROM jass.vw_Repuestos WHERE 1 = 1"
        parametros = []
        if busqueda:
            sql += " AND (Clave LIKE ? OR Nombre LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron])
        sql += " ORDER BY Clave"
        with self._conn() as con:
            return filas_dict(con.execute(sql, parametros))

    def list_ordenes(self, usuario, estado=None, id_area=None, busqueda=None):
        sql = "SELECT * FROM jass.vw_OrdenesDetalle WHERE 1 = 1"
        parametros = []
        if es_tecnico(usuario):
            sql += " AND IdTecnico = ?"
            parametros.append(usuario["id_tecnico"])
        if estado:
            sql += " AND Estado = ?"
            parametros.append(estado)
        if id_area:
            sql += " AND IdArea = ?"
            parametros.append(id_area)
        if busqueda:
            sql += " AND (Folio LIKE ? OR CodigoEquipo LIKE ? OR NombreEquipo LIKE ? OR DescripcionFalla LIKE ?)"
            patron = f"%{busqueda}%"
            parametros.extend([patron, patron, patron, patron])
        sql += " ORDER BY CASE Estado WHEN 'Abierta' THEN 0 WHEN 'Asignada' THEN 1 ELSE 2 END, Prioridad DESC, Apertura DESC"
        with self._conn() as con:
            return filas_dict(con.execute(sql, parametros))

    def get_orden(self, id_orden, usuario):
        with self._conn() as con:
            filas = filas_dict(con.execute("SELECT * FROM jass.vw_OrdenesDetalle WHERE IdOrden = ?", (id_orden,)))
            if not filas:
                return None
            orden = filas[0]
            if es_tecnico(usuario) and orden.get("id_tecnico") != usuario["id_tecnico"]:
                raise PermisoError("Solo puede consultar sus propias órdenes.")
            intervenciones = filas_dict(
                con.execute("SELECT * FROM jass.vw_Intervenciones WHERE IdOrden = ? ORDER BY Fecha, IdIntervencion", (id_orden,))
            )
            for item in intervenciones:
                item["diagnostico"] = ""
                item["nota_tecnica"] = ""
                try:
                    notas = filas_dict(
                        con.execute(
                            "EXEC jass.usp_LeerIntervencion @IdIntervencion = ?, @IdUsuarioSesion = ?",
                            (item["id_intervencion"], usuario["id_usuario"]),
                        )
                    )
                    if notas:
                        item["diagnostico"] = notas[0].get("diagnostico") or ""
                        item["nota_tecnica"] = notas[0].get("nota_tecnica") or ""
                except Exception:
                    item["diagnostico"] = "[Sin permiso para leer las notas]"
                item["consumos"] = filas_dict(
                    con.execute(
                        "SELECT c.IdConsumo, c.IdRepuesto, c.Cantidad, r.Clave, r.Nombre FROM jass.Consumos c "
                        "INNER JOIN jass.Repuestos r ON r.IdRepuesto = c.IdRepuesto WHERE c.IdIntervencion = ? ORDER BY r.Nombre",
                        (item["id_intervencion"],),
                    )
                )
            orden["intervenciones"] = intervenciones
        return orden

    def dashboard(self, usuario):
        with self._conn() as con:
            filas = filas_dict(
                con.execute(
                    "EXEC jass.usp_Dashboard @IdPerfil = ?, @IdTecnico = ?",
                    (usuario["id_perfil"], usuario.get("id_tecnico")),
                )
            )
        return filas[0] if filas else {}

    def list_usuarios(self, usuario):
        with self._conn() as con:
            return filas_dict(con.execute("EXEC jass.usp_ListarUsuarios @IdUsuarioSesion = ?", (usuario["id_usuario"],)))

    def auditoria(self, limite=150):
        with self._conn() as con:
            return filas_dict(
                con.execute(
                    f"SELECT TOP ({int(limite)}) * FROM jass.vw_Auditoria ORDER BY Fecha DESC, IdAuditoria DESC"
                )
            )

    def errores(self, limite=50):
        with self._conn() as con:
            return filas_dict(
                con.execute(f"SELECT TOP ({int(limite)}) * FROM jass.vw_Errores ORDER BY IdError DESC")
            )

    def reporte_fallas_area(self):
        with self._conn() as con:
            return filas_dict(con.execute("EXEC jass.usp_ReporteFallasPorArea"))

    def cierres_area_mes(self):
        with self._conn() as con:
            return filas_dict(con.execute("EXEC jass.usp_CierresPorAreaMes"))

    def ranking_equipos(self):
        with self._conn() as con:
            return filas_dict(con.execute("SELECT * FROM jass.vw_RankingEquipos ORDER BY Posicion, Codigo"))

    def equipos_recurrentes(self):
        with self._conn() as con:
            return filas_dict(con.execute("EXEC jass.usp_EquiposRecurrentes"))

    def listar_tablas(self):
        with self._conn() as con:
            filas = filas_dict(con.execute(
                "SELECT TABLE_NAME AS nombre FROM INFORMATION_SCHEMA.TABLES "
                "WHERE TABLE_SCHEMA = 'jass' AND TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_NAME"
            ))
        nombres = [fila["nombre"] for fila in filas]
        if "Usuarios" in nombres:
            nombres.remove("Usuarios")
            nombres.insert(0, "Usuarios")
        return nombres

    def leer_tabla(self, nombre, usuario=None, limite=200):
        tablas = self.listar_tablas()
        real = next((item for item in tablas if item.lower() == str(nombre).lower()), None)
        if not real or not re.fullmatch(r"[A-Za-z0-9_]+", real):
            raise ReglaError("La tabla solicitada no existe.")
        limite = max(1, min(int(limite), 500))
        if real.lower() == "usuarios":
            if not usuario:
                raise ReglaError("No hay usuario de sesión para consultar las cuentas.")
            with self._conn() as con:
                cuentas = filas_dict(con.execute("EXEC jass.usp_ListarUsuarios @IdUsuarioSesion = ?", (usuario["id_usuario"],)))
            columnas = list(cuentas[0].keys()) if cuentas else []
            filas = [[valor_tabla(columna, cuenta.get(columna)) for columna in columnas] for cuenta in cuentas]
            return {"columnas": columnas, "filas": filas, "total": len(filas), "limite": limite}
        if real.lower() == "intervencionesnotas":
            raise ReglaError("La tabla de notas está cifrada y restringida por permisos.")
        try:
            with self._conn() as con:
                cursor = con.execute(f"SELECT TOP ({limite}) * FROM jass.[{real}]")
                columnas = [d[0] for d in cursor.description]
                filas = [
                    [valor_tabla(columna, valor) for columna, valor in zip(columnas, fila)]
                    for fila in cursor.fetchall()
                ]
                total = con.execute(f"SELECT COUNT(*) FROM jass.[{real}]").fetchone()[0]
        except Exception as exc:
            raise ReglaError(self._mensaje(exc))
        return {"columnas": columnas, "filas": filas, "total": total, "limite": limite}

    def open_orden(self, usuario, id_equipo, prioridad, descripcion):
        exigir_perfil(usuario, 1, 2, 3)
        id_equipo = entero(id_equipo, "Equipo", 1)
        prioridad = entero(prioridad, "Prioridad", 1, 3)
        descripcion = texto(descripcion, "Descripción de la falla", 500)
        return self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_AbrirOrden @IdEquipo = ?, @Prioridad = ?, @Descripcion = ?, "
            "@IdUsuarioSesion = ?, @IdOrdenOut = @id OUTPUT; SELECT @id;",
            (id_equipo, prioridad, descripcion, usuario["id_usuario"]),
        )

    def assign_orden(self, usuario, id_orden, id_tecnico):
        exigir_perfil(usuario, 1, 2)
        id_orden = entero(id_orden, "Orden", 1)
        id_tecnico = entero(id_tecnico, "Técnico", 1)
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; EXEC jass.usp_AsignarTecnico @IdOrden = ?, @IdTecnico = ?, @IdUsuarioSesion = ?;",
            (id_orden, id_tecnico, usuario["id_usuario"]),
            id_orden,
        )

    def add_intervencion(self, usuario, id_orden, diagnostico, nota):
        id_orden = entero(id_orden, "Orden", 1)
        diagnostico = texto(diagnostico, "Diagnóstico", 4000)
        nota = texto(nota, "Nota técnica", 4000, obligatorio=False)
        return self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; DECLARE @tec INT = (SELECT IdTecnico FROM jass.Ordenes WHERE IdOrden = ?); "
            "EXEC jass.usp_RegistrarIntervencion @IdOrden = ?, @IdTecnico = @tec, @Diagnostico = ?, @Nota = ?, "
            "@IdUsuarioSesion = ?, @IdIntervencionOut = @id OUTPUT; SELECT @id;",
            (id_orden, id_orden, diagnostico, nota or None, usuario["id_usuario"]),
            id_orden,
        )

    def close_orden(self, usuario, id_orden, diagnostico, nota, consumos):
        id_orden = entero(id_orden, "Orden", 1)
        diagnostico = texto(diagnostico, "Diagnóstico de cierre", 4000)
        nota = texto(nota, "Nota técnica", 4000, obligatorio=False)
        items = []
        for item in consumos or []:
            id_repuesto = entero(item.get("id_repuesto"), "Repuesto", 1)
            cantidad = entero(item.get("cantidad"), "Cantidad", 1)
            if cantidad > 0:
                items.append({"id_repuesto": id_repuesto, "cantidad": cantidad})
        return self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; DECLARE @tec INT = (SELECT IdTecnico FROM jass.Ordenes WHERE IdOrden = ?); "
            "EXEC jass.usp_CerrarOrden @IdOrden = ?, @IdTecnico = @tec, @Diagnostico = ?, @Nota = ?, "
            "@ConsumosJson = ?, @IdUsuarioSesion = ?, @IdIntervencionOut = @id OUTPUT; SELECT @id;",
            (id_orden, id_orden, diagnostico, nota or None, json.dumps(items), usuario["id_usuario"]),
            id_orden,
        )

    def save_area(self, usuario, id_area, nombre):
        exigir_perfil(usuario, 1)
        nombre = texto(nombre, "Nombre del área", 80)
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_GuardarArea @IdArea = ?, @Nombre = ?, "
            "@IdUsuarioSesion = ?, @IdAreaOut = @id OUTPUT; SELECT @id;",
            (int(id_area) if id_area else None, nombre, usuario["id_usuario"]),
        )

    def save_equipo(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_equipo = int(datos.get("id_equipo") or 0) or None
        codigo = texto(datos.get("codigo"), "Código", 20).upper()
        nombre = texto(datos.get("nombre"), "Nombre del equipo", 100)
        id_area = entero(datos.get("id_area"), "Área", 1)
        estado = datos.get("estado") or "Operativo"
        ubicacion = texto(datos.get("ubicacion"), "Ubicación", 100, obligatorio=False)
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_GuardarEquipo @IdEquipo = ?, @Codigo = ?, @Nombre = ?, "
            "@IdArea = ?, @Estado = ?, @Ubicacion = ?, @IdUsuarioSesion = ?, @IdEquipoOut = @id OUTPUT; SELECT @id;",
            (id_equipo, codigo, nombre, id_area, estado, ubicacion or None, usuario["id_usuario"]),
        )

    def save_tecnico(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_tecnico = int(datos.get("id_tecnico") or 0) or None
        codigo = codigo_tecnico(datos.get("codigo"))
        nombre = texto(datos.get("nombre"), "Nombre del técnico", 100)
        correo = texto(datos.get("correo"), "Correo", 150).lower()
        especialidad = texto(datos.get("especialidad"), "Especialidad", 80, obligatorio=False)
        activo = 1 if str(datos.get("activo")) in ("1", "true", "on", "si", "sí") else 0
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_GuardarTecnico @IdTecnico = ?, @Codigo = ?, @Nombre = ?, @Correo = ?, "
            "@Especialidad = ?, @Activo = ?, @IdUsuarioSesion = ?, @IdTecnicoOut = @id OUTPUT; SELECT @id;",
            (id_tecnico, codigo, nombre, correo, especialidad or None, activo, usuario["id_usuario"]),
        )

    def save_repuesto(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_repuesto = int(datos.get("id_repuesto") or 0) or None
        clave_rep = texto(datos.get("clave"), "Clave", 30).upper()
        nombre = texto(datos.get("nombre"), "Nombre del repuesto", 100)
        existencia = entero(datos.get("existencia"), "Existencia", 0)
        minimo = entero(datos.get("stock_minimo"), "Stock mínimo", 0)
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_GuardarRepuesto @IdRepuesto = ?, @Clave = ?, @Nombre = ?, "
            "@Existencia = ?, @StockMinimo = ?, @IdUsuarioSesion = ?, @IdRepuestoOut = @id OUTPUT; SELECT @id;",
            (id_repuesto, clave_rep, nombre, existencia, minimo, usuario["id_usuario"]),
        )

    def adjust_repuesto(self, usuario, id_repuesto, accion, cantidad):
        exigir_perfil(usuario, 1, 2)
        id_repuesto = entero(id_repuesto, "Repuesto", 1)
        cantidad = entero(cantidad, "Cantidad", 1)
        accion = (accion or "").strip().lower()
        if accion == "agregar":
            tipo = "AGREGAR"
        elif accion == "quitar":
            tipo = "QUITAR"
        else:
            raise ReglaError("Seleccione Agregar o Quitar.")
        existencia = self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @ex INT; EXEC jass.usp_AjustarRepuesto @IdRepuesto = ?, @Cantidad = ?, "
            "@Tipo = ?, @IdUsuarioSesion = ?, @ExistenciaOut = @ex OUTPUT; SELECT @ex;",
            (id_repuesto, cantidad, tipo, usuario["id_usuario"]),
        )
        with self._conn() as con:
            filas = filas_dict(
                con.execute(
                    "SELECT Clave, Nombre, Existencia FROM jass.Repuestos WHERE IdRepuesto = ?",
                    (id_repuesto,),
                )
            )
        if filas:
            return filas[0]
        return {"clave": "", "nombre": "", "existencia": existencia}

    def save_usuario(self, usuario, datos):
        exigir_perfil(usuario, 1)
        id_usuario = int(datos.get("id_usuario") or 0) or None
        nombre = texto(datos.get("nombre"), "Nombre del usuario", 100)
        correo = texto(datos.get("correo"), "Correo", 150).lower()
        id_perfil = entero(datos.get("id_perfil"), "Perfil", 1, 3)
        activo = 1 if str(datos.get("activo")) in ("1", "true", "on", "si", "sí") else 0
        clave = (datos.get("clave") or "").strip()
        id_tecnico = int(datos.get("id_tecnico") or 0) or None
        codigo = (datos.get("codigo") or "").strip().upper()
        if clave and len(clave) < 8:
            raise ReglaError("La contraseña debe tener al menos 8 caracteres.")
        hash_clave = generate_password_hash(clave) if clave else None
        self._exec_write(
            usuario,
            "SET NOCOUNT ON; DECLARE @id INT; EXEC jass.usp_GuardarUsuario @IdUsuarioEdit = ?, @Nombre = ?, @Correo = ?, "
            "@ClaveHash = ?, @IdPerfil = ?, @IdTecnico = ?, @CodigoTecnico = ?, @Activo = ?, @IdUsuarioSesion = ?, @IdUsuarioOut = @id OUTPUT; SELECT @id;",
            (id_usuario, nombre, correo, hash_clave, id_perfil, id_tecnico, codigo or None, activo, usuario["id_usuario"]),
        )

    def registrar_cuenta(self, nombre, correo, clave):
        nombre = texto(nombre, "Nombre completo", 100)
        correo = texto(correo, "Correo", 150).lower()
        clave = clave or ""
        if "@" not in correo or "." not in correo.rsplit("@", 1)[-1]:
            raise ReglaError("El correo no tiene un formato válido.")
        if len(clave) < 8:
            raise ReglaError("La contraseña debe tener al menos 8 caracteres.")
        try:
            with self._conn() as con:
                cursor = con.execute(
                    "SET NOCOUNT ON; DECLARE @id INT, @cod VARCHAR(20); "
                    "EXEC jass.usp_RegistrarCuenta @Nombre = ?, @Correo = ?, @ClaveHash = ?, "
                    "@IdUsuarioOut = @id OUTPUT, @CodigoTecnico = @cod OUTPUT; SELECT @id, @cod;",
                    (nombre, correo, generate_password_hash(clave)),
                )
                fila = cursor.fetchone()
        except Exception as exc:
            raise ReglaError(self._mensaje(exc))
        return {"codigo": (fila[1] if fila else "") or "", "correo": correo}


# ============================================================
# 08. APLICACION FLASK
# ============================================================

if DB_BACKEND == "sqlserver":
    STORE = SqlServerStore(SQLSERVER_DSN)
else:
    inicializar_sqlite()
    STORE = SqliteEscrituras()

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "app", "templates"),
    static_folder=os.path.join(BASE_DIR, "app", "static"),
)
app.secret_key = SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_REFRESH_EACH_REQUEST"] = True


def usuario_actual():
    return session.get("usuario")


def login_requerido(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if not usuario_actual():
            return redirect(url_for("login", next=request.path))
        return funcion(*args, **kwargs)

    return envoltura


def solo(*perfiles):
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            usuario = usuario_actual()
            if not usuario:
                return redirect(url_for("login", next=request.path))
            if perfil_de(usuario) not in perfiles:
                raise PermisoError("No tiene permiso para acceder a esta sección.")
            return funcion(*args, **kwargs)

        return envoltura

    return decorador


@app.after_request
def cabeceras_privadas(respuesta):
    if request.endpoint != "static":
        respuesta.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
        respuesta.headers["Pragma"] = "no-cache"
        respuesta.headers["Expires"] = "0"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta


@app.context_processor
def contexto_global():
    usuario = usuario_actual()
    return {
        "usuario": usuario,
        "perfiles": PERFILES,
        "prioridades": PRIORIDADES,
        "estados_orden": ESTADOS_ORDEN,
        "estados_equipo": ESTADOS_EQUIPO,
        "backend": DB_BACKEND,
        "anio": datetime.now().year,
    }


@app.template_filter("fecha")
def filtro_fecha(valor):
    if not valor:
        return "—"
    return str(valor)[:10]


@app.template_filter("fechahora")
def filtro_fechahora(valor):
    if not valor:
        return "—"
    return str(valor).replace("T", " ")[:16]


@app.template_filter("recorte")
def filtro_recorte(valor, largo=70):
    limpio = str(valor or "")
    return limpio if len(limpio) <= largo else limpio[: largo - 1] + "…"


@app.template_filter("lineas")
def filtro_lineas(valor):
    return str(valor or "").replace("; ", "\n")


@app.template_filter("prioridad_clase")
def filtro_prioridad(valor):
    return {
        1: "bg-green text-white",
        2: "bg-yellow text-dark",
        3: "bg-red text-white",
    }.get(int(valor or 0), "bg-secondary-lt")


@app.template_filter("estado_clase")
def filtro_estado(valor):
    return {
        "Abierta": "bg-red text-white",
        "Asignada": "bg-yellow text-dark",
        "Cerrada": "bg-green text-white",
        "Operativo": "bg-green text-white",
        "Averiado": "bg-red text-white",
        "En mantenimiento": "bg-yellow-lt",
        "Disponible": "bg-green text-white",
        "Stock bajo": "bg-red text-white",
        "Sin stock": "bg-red-lt",
    }.get(str(valor), "bg-secondary-lt")


PALETA_GRAFICAS = ["#1f6f8b", "#b08d57", "#3a7d5c", "#8a5a9e", "#c2413b", "#d4a017", "#5a6b8a", "#2f8f9d"]


def datos_pastel(filas, etiqueta, valor):
    """Geometría de una gráfica de pastel/dona estática (SVG, sin animación)."""
    total = sum(max(int(fila.get(valor) or 0), 0) for fila in filas)
    if total <= 0:
        return {"total": 0, "segmentos": []}
    circunferencia = 2 * 3.141592653589793 * 70
    segmentos = []
    acumulado = 0.0
    for indice, fila in enumerate(filas):
        cantidad = max(int(fila.get(valor) or 0), 0)
        if cantidad <= 0:
            continue
        largo = circunferencia * cantidad / total
        segmentos.append({
            "etiqueta": str(fila.get(etiqueta) or "Sin dato"),
            "valor": cantidad,
            "porcentaje": round(cantidad * 100 / total, 1),
            "color": PALETA_GRAFICAS[indice % len(PALETA_GRAFICAS)],
            "largo": round(largo, 2),
            "resto": round(circunferencia - largo, 2),
            "desfase": round(-acumulado, 2),
        })
        acumulado += largo
    return {"total": total, "segmentos": segmentos}


MESES_CORTOS = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")


def texto_eje_x(valor):
    cadena = str(valor or "")
    coincidencia = re.fullmatch(r"\d{4}-(\d{2})(?:-\d{2})?", cadena)
    if coincidencia:
        numero = int(coincidencia.group(1))
        if 1 <= numero <= 12:
            return MESES_CORTOS[numero - 1]
    return cadena or "—"


def datos_linea(filas, etiqueta_x, series):
    """Geometría de una gráfica lineal estática (SVG, sin animación)."""
    ancho, alto = 640, 250
    izquierda, derecha, arriba, abajo = 42, 14, 16, 34
    util_ancho = ancho - izquierda - derecha
    util_alto = alto - arriba - abajo
    valores = {clave: [max(int(fila.get(clave) or 0), 0) for fila in filas] for clave, _, _ in series}
    maximo = max([1] + [valor for lista in valores.values() for valor in lista])
    total = len(filas)

    def posicion_x(indice):
        if total <= 1:
            return izquierda + util_ancho / 2
        return izquierda + util_ancho * indice / (total - 1)

    def posicion_y(valor):
        return arriba + util_alto - util_alto * valor / maximo

    lineas = []
    for clave, nombre_serie, color in series:
        puntos = [(posicion_x(indice), posicion_y(valor)) for indice, valor in enumerate(valores[clave])]
        lineas.append({
            "nombre": nombre_serie,
            "color": color,
            "puntos": [
                {"x": round(x, 1), "y": round(y, 1), "valor": valor}
                for (x, y), valor in zip(puntos, valores[clave])
            ],
            "polilinea": " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos),
        })
    paso = max(1, (maximo + 3) // 4)
    marcas = [
        {"valor": valor, "y": round(posicion_y(valor), 1)}
        for valor in sorted(set(list(range(0, maximo + 1, paso)) + [maximo]))
    ]
    etiquetas = [
        {"x": round(posicion_x(indice), 1), "texto": texto_eje_x(filas[indice].get(etiqueta_x))}
        for indice in range(total)
    ]
    return {
        "ancho": ancho, "alto": alto, "izquierda": izquierda, "derecha": derecha,
        "marcas": marcas, "etiquetas": etiquetas, "lineas": lineas, "total": total,
        "titulo_y": "(cierres)",
    }


@app.errorhandler(PermisoError)
def error_permiso(exc):
    return render_template("error.html", codigo=403, titulo="Acceso restringido", detalle=str(exc)), 403


@app.errorhandler(403)
def error_403(exc):
    return render_template("error.html", codigo=403, titulo="Acceso restringido", detalle="No tiene permiso para esta operación."), 403


@app.errorhandler(404)
def error_404(exc):
    return render_template("error.html", codigo=404, titulo="No encontrado", detalle="El recurso solicitado no existe."), 404


@app.route("/login", methods=["GET", "POST"])
def login():
    if usuario_actual():
        return redirect(url_for("tablero"))
    if request.method == "POST":
        correo = (request.form.get("correo") or "").strip()
        clave = request.form.get("clave") or ""
        usuario = STORE.get_user_by_email(correo)
        identificador_ok = (
            not usuario
            or int(usuario.get("id_perfil") or 0) != 3
            or correo.strip().upper() == (usuario.get("codigo") or "").strip().upper()
        )
        if not usuario or not identificador_ok or not usuario.get("activo") or not check_password_hash(usuario["clave_hash"], clave):
            flash("ID, correo o contraseña incorrectos, o usuario inactivo.", "danger")
            return render_template("login.html", correo=correo, cuenta_creada=session.get("cuenta_creada")), 401
        session.clear()
        session["usuario"] = {
            "id_usuario": usuario["id_usuario"],
            "nombre": usuario["nombre"],
            "correo": usuario["correo"],
            "id_perfil": int(usuario["id_perfil"]),
            "id_tecnico": usuario.get("id_tecnico"),
            "codigo": usuario.get("codigo") or "",
            "tecnico": usuario.get("tecnico") or usuario.get("tecnico_nombre") or "",
        }
        destino = request.args.get("next") or ""
        if not destino.startswith("/") or destino.startswith("//"):
            destino = url_for("tablero")
        return redirect(destino)
    return render_template("login.html", correo="", cuenta_creada=session.get("cuenta_creada"))


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if usuario_actual():
        return redirect(url_for("tablero"))
    if request.method == "POST":
        nombre = (request.form.get("nombre") or "").strip()
        correo = (request.form.get("correo") or "").strip()
        clave = request.form.get("clave") or ""
        clave2 = request.form.get("clave2") or ""
        try:
            if clave != clave2:
                raise ReglaError("Las contraseñas no coinciden.")
            cuenta = STORE.registrar_cuenta(nombre, correo, clave)
        except ReglaError as exc:
            flash(str(exc), "danger")
            return render_template("registro.html", nombre=nombre, correo=correo), 400
        session["cuenta_creada"] = {"correo": cuenta["correo"], "codigo": cuenta["codigo"]}
        return redirect(url_for("login"))
    return render_template("registro.html", nombre="", correo="")


@app.route("/logout")
def logout():
    session.clear()
    respuesta = redirect(url_for("login"))
    respuesta.headers["Clear-Site-Data"] = '"cache"'
    return respuesta


@app.route("/sesion")
def sesion_activa():
    if not usuario_actual():
        return jsonify({"activa": False}), 401
    return jsonify({"activa": True})


@app.route("/")
@login_requerido
def tablero():
    usuario = usuario_actual()
    if perfil_de(usuario) == 3:
        return redirect(url_for("ordenes"))
    datos = STORE.dashboard(usuario)
    ordenes = STORE.list_ordenes(usuario)[:8]
    repuestos = [r for r in STORE.list_repuestos() if r["existencia"] <= r["stock_minimo"]][:5]
    return render_template("dashboard.html", datos=datos, ordenes=ordenes, repuestos=repuestos)


@app.route("/ordenes")
@login_requerido
def ordenes():
    usuario = usuario_actual()
    if perfil_de(usuario) == 3:
        lista = STORE.list_ordenes(usuario)
        activas = [o for o in lista if o["estado"] == "Asignada"]
        terminadas = [o for o in lista if o["estado"] == "Cerrada"]
        return render_template("mis_ordenes.html", activas=activas, terminadas=terminadas)
    estado = request.args.get("estado") or None
    id_area = request.args.get("area") or None
    id_area = int(id_area) if id_area and id_area.isdigit() else None
    busqueda = (request.args.get("q") or "").strip() or None
    lista = STORE.list_ordenes(usuario, estado, id_area, busqueda)
    conteos = {"Abierta": 0, "Asignada": 0, "Cerrada": 0}
    for orden in STORE.list_ordenes(usuario):
        if orden["estado"] in conteos:
            conteos[orden["estado"]] += 1
    conteos["total"] = sum(conteos.values())
    areas = STORE.list_areas()
    equipos = []
    if perfil_de(usuario) in (1, 2):
        equipos = STORE.list_equipos()
    return render_template("ordenes.html", ordenes=lista, areas=areas, equipos=equipos, tecnicos=STORE.list_tecnicos(solo_activos=True), conteos=conteos, filtros={
        "estado": estado or "", "area": id_area or "", "q": busqueda or "",
    })


@app.route("/ordenes/nueva", methods=["POST"])
@login_requerido
def orden_nueva():
    usuario = usuario_actual()
    if perfil_de(usuario) == 3:
        flash("Para avisar una falla usa Reportar falla.", "warning")
        return redirect(url_for("reportar_falla"))
    try:
        id_orden = STORE.open_orden(usuario, request.form.get("id_equipo"), request.form.get("prioridad"), request.form.get("descripcion"))
        flash("Orden abierta y auditada correctamente.", "success")
        return redirect(url_for("orden_detalle", id_orden=id_orden))
    except PermisoError as exc:
        flash(str(exc), "warning")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("ordenes"))


@app.route("/ordenes/<int:id_orden>")
@login_requerido
def orden_detalle(id_orden):
    usuario = usuario_actual()
    try:
        orden = STORE.get_orden(id_orden, usuario)
    except PermisoError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("ordenes"))
    if not orden:
        return render_template("error.html", codigo=404, titulo="Orden no encontrada", detalle="La orden solicitada no existe."), 404
    tecnicos = STORE.list_tecnicos(solo_activos=True) if perfil_de(usuario) in (1, 2) else []
    repuestos = STORE.list_repuestos() if orden["estado"] == "Asignada" else []
    return render_template("orden_detalle.html", orden=orden, tecnicos=tecnicos, repuestos=repuestos)


@app.route("/ordenes/<int:id_orden>/asignar", methods=["POST"])
@login_requerido
def orden_asignar(id_orden):
    usuario = usuario_actual()
    try:
        STORE.assign_orden(usuario, id_orden, request.form.get("id_tecnico"))
        flash("Técnico asignado. La orden pasó a Asignada.", "success")
    except PermisoError as exc:
        flash(str(exc), "warning")
    except ReglaError as exc:
        flash(str(exc), "danger")
    if request.form.get("origen") == "lista":
        return redirect(url_for("ordenes"))
    return redirect(url_for("orden_detalle", id_orden=id_orden))


@app.route("/ordenes/<int:id_orden>/intervencion", methods=["POST"])
@login_requerido
def orden_intervencion(id_orden):
    usuario = usuario_actual()
    try:
        STORE.add_intervencion(usuario, id_orden, request.form.get("diagnostico"), request.form.get("nota"))
        flash("Intervención documentada y cifrada correctamente.", "success")
    except PermisoError as exc:
        flash(str(exc), "warning")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("orden_detalle", id_orden=id_orden))


@app.route("/ordenes/<int:id_orden>/cerrar", methods=["POST"])
@login_requerido
def orden_cerrar(id_orden):
    usuario = usuario_actual()
    ids = request.form.getlist("repuesto_id")
    cantidades = request.form.getlist("cantidad")
    consumos = []
    for id_repuesto, cantidad in zip(ids, cantidades):
        if (cantidad or "").strip() and (cantidad or "0").strip() != "0":
            consumos.append({"id_repuesto": id_repuesto, "cantidad": cantidad})
    try:
        STORE.close_orden(usuario, id_orden, request.form.get("diagnostico"), request.form.get("nota"), consumos)
        flash("Orden cerrada con intervención documentada y consumos descontados.", "success")
    except PermisoError as exc:
        flash(str(exc), "warning")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("orden_detalle", id_orden=id_orden))


@app.route("/reportar-falla", methods=["GET", "POST"])
@login_requerido
def reportar_falla():
    usuario = usuario_actual()
    if perfil_de(usuario) != 3:
        flash("Esta pantalla es solo para técnicos.", "warning")
        return redirect(url_for("tablero"))
    if request.method == "POST":
        try:
            STORE.open_orden(usuario, request.form.get("id_equipo"), request.form.get("prioridad"), request.form.get("descripcion"))
            flash("Falla reportada. Quedó Abierta para que el supervisor la asigne.", "success")
            return redirect(url_for("ordenes"))
        except PermisoError as exc:
            flash(str(exc), "warning")
        except ReglaError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("reportar_falla"))
    equipos = STORE.list_equipos()
    return render_template("reportar_falla.html", equipos=equipos)


@app.route("/ordenes/<int:id_orden>/reparacion", methods=["GET", "POST"])
@login_requerido
def registrar_reparacion(id_orden):
    usuario = usuario_actual()
    if perfil_de(usuario) != 3:
        raise PermisoError("Esta pantalla es solo para técnicos.")
    try:
        orden = STORE.get_orden(id_orden, usuario)
    except PermisoError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("ordenes"))
    if not orden:
        return render_template("error.html", codigo=404, titulo="Orden no encontrada", detalle="La orden solicitada no existe."), 404
    if orden["estado"] != "Asignada":
        flash("Solo una orden Asignada puede repararse desde aquí.", "warning")
        return redirect(url_for("orden_detalle", id_orden=id_orden))
    if request.method == "POST":
        consumos = []
        for id_repuesto, cantidad in zip(request.form.getlist("repuesto_id"), request.form.getlist("cantidad")):
            if (id_repuesto or "").strip() and (cantidad or "").strip() not in ("", "0"):
                consumos.append({"id_repuesto": id_repuesto, "cantidad": cantidad})
        cerrar = (request.form.get("cerrar") or "") in ("1", "on", "true", "True")
        try:
            if cerrar:
                STORE.close_orden(usuario, id_orden, request.form.get("diagnostico"), request.form.get("nota"), consumos)
                flash("Reparación guardada y orden cerrada.", "success")
            else:
                STORE.add_intervencion(usuario, id_orden, request.form.get("diagnostico"), request.form.get("nota"))
                flash("Reparación guardada. La orden sigue Asignada.", "success")
                if consumos:
                    flash("Las piezas no se descontaron porque no cerraste la orden.", "warning")
            return redirect(url_for("ordenes"))
        except PermisoError as exc:
            flash(str(exc), "warning")
            return redirect(url_for("ordenes"))
        except ReglaError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("registrar_reparacion", id_orden=id_orden))
    return render_template("reparacion.html", orden=orden, repuestos=STORE.list_repuestos())


@app.route("/equipos")
@login_requerido
@solo(1, 2)
def equipos():
    usuario = usuario_actual()
    id_area = request.args.get("area") or None
    id_area = int(id_area) if id_area and id_area.isdigit() else None
    busqueda = (request.args.get("q") or "").strip() or None
    lista = STORE.list_equipos(id_area, busqueda)
    editar = None
    id_editar = request.args.get("editar") or ""
    if id_editar.isdigit():
        editar = STORE.get_equipo(int(id_editar))
    return render_template("equipos.html", equipos=lista, areas=STORE.list_areas(), editar=editar, filtros={
        "area": id_area or "", "q": busqueda or "",
    })


@app.route("/equipos/guardar", methods=["POST"])
@login_requerido
@solo(1)
def equipo_guardar():
    usuario = usuario_actual()
    try:
        STORE.save_equipo(usuario, request.form)
        flash("Equipo guardado correctamente.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("equipos"))


@app.route("/equipos/<int:id_equipo>")
@login_requerido
@solo(1, 2)
def equipo_detalle(id_equipo):
    equipo = STORE.get_equipo(id_equipo)
    if not equipo:
        return render_template("error.html", codigo=404, titulo="Equipo no encontrado", detalle="El equipo solicitado no existe."), 404
    historial = STORE.equipo_historial(id_equipo)
    return render_template("equipo_detalle.html", equipo=equipo, historial=historial)


@app.route("/tecnicos")
@login_requerido
@solo(1, 2)
def tecnicos():
    lista = STORE.list_tecnicos()
    editar = None
    id_editar = request.args.get("editar") or ""
    if id_editar.isdigit():
        editar = next((t for t in lista if t["id_tecnico"] == int(id_editar)), None)
    areas = STORE.list_areas()
    especialidades = sorted(
        set(ESPECIALIDADES) | {a["nombre"] for a in areas} | {t["especialidad"] for t in lista if t.get("especialidad")}
    )
    return render_template("tecnicos.html", tecnicos=lista, areas=areas, editar=editar, especialidades=especialidades)


@app.route("/tecnicos/guardar", methods=["POST"])
@login_requerido
@solo(1)
def tecnico_guardar():
    usuario = usuario_actual()
    try:
        STORE.save_tecnico(usuario, request.form)
        flash("Técnico guardado correctamente.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("tecnicos"))


@app.route("/repuestos")
@login_requerido
def repuestos():
    busqueda = (request.args.get("q") or "").strip() or None
    lista = STORE.list_repuestos(busqueda)
    editar = None
    id_editar = request.args.get("editar") or ""
    if id_editar.isdigit():
        editar = next((r for r in lista if r["id_repuesto"] == int(id_editar)), None)
    resumen = {
        "registrados": len(lista),
        "piezas": sum(int(r["existencia"]) for r in lista),
        "bajos": sum(1 for r in lista if r["estado_stock"] != "Disponible"),
    }
    return render_template("repuestos.html", repuestos=lista, q=busqueda or "", editar=editar, resumen=resumen)


@app.route("/repuestos/guardar", methods=["POST"])
@login_requerido
@solo(1)
def repuesto_guardar():
    usuario = usuario_actual()
    try:
        STORE.save_repuesto(usuario, request.form)
        flash("Repuesto guardado. El cambio quedó auditado.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("repuestos"))


@app.route("/repuestos/<int:id_repuesto>/ajustar", methods=["POST"])
@login_requerido
@solo(1, 2)
def repuesto_ajustar(id_repuesto):
    usuario = usuario_actual()
    try:
        datos = STORE.adjust_repuesto(usuario, id_repuesto, request.form.get("accion"), request.form.get("cantidad"))
        flash(f"Existencia actualizada para {datos['clave']}: ahora hay {datos['existencia']} pieza(s).", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    busqueda = (request.form.get("q") or "").strip()
    if busqueda:
        return redirect(url_for("repuestos", q=busqueda))
    return redirect(url_for("repuestos"))


@app.route("/areas")
@login_requerido
@solo(1, 2)
def areas():
    lista = STORE.list_areas()
    editar = None
    id_editar = request.args.get("editar") or ""
    if id_editar.isdigit():
        editar = next((a for a in lista if a["id_area"] == int(id_editar)), None)
    return render_template("areas.html", areas=lista, editar=editar)


@app.route("/areas/guardar", methods=["POST"])
@login_requerido
@solo(1)
def area_guardar():
    usuario = usuario_actual()
    try:
        STORE.save_area(usuario, request.form.get("id_area"), request.form.get("nombre"))
        flash("Área guardada correctamente.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("areas"))


@app.route("/usuarios")
@login_requerido
@solo(1)
def usuarios():
    usuario = usuario_actual()
    lista = STORE.list_usuarios(usuario)
    editar = None
    id_editar = request.args.get("editar") or ""
    if id_editar.isdigit():
        editar = next((u for u in lista if u["id_usuario"] == int(id_editar)), None)
    return render_template(
        "usuarios.html",
        usuarios=lista,
        tecnicos=STORE.list_tecnicos(solo_activos=True),
        editar=editar,
    )


@app.route("/usuarios/guardar", methods=["POST"])
@login_requerido
@solo(1)
def usuario_guardar():
    usuario = usuario_actual()
    datos = request.form.to_dict()
    id_usuario = datos.get("id_usuario") or ""
    if id_usuario.isdigit():
        actual = next((u for u in STORE.list_usuarios(usuario) if u["id_usuario"] == int(id_usuario)), None)
        if actual and actual.get("id_tecnico"):
            datos["id_tecnico"] = actual["id_tecnico"]
    numero = (datos.get("codigo_numero") or "").strip()
    if numero:
        datos["codigo"] = "TEC-" + numero.zfill(3)
    try:
        STORE.save_usuario(usuario, datos)
        flash("Usuario guardado correctamente.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("usuarios"))


@app.route("/base-datos")
@login_requerido
@solo(1)
def base_datos():
    tablas = []
    tabla = ""
    datos_tabla = None
    error_tabla = None
    try:
        tablas = STORE.listar_tablas()
    except Exception as exc:
        error_tabla = f"No fue posible leer las tablas: {exc}"
    if tablas:
        tabla = request.args.get("tabla") or tablas[0]
        try:
            datos_tabla = STORE.leer_tabla(tabla, usuario_actual())
        except ReglaError as exc:
            error_tabla = str(exc)
    return render_template(
        "base_datos.html",
        tablas=tablas,
        tabla=tabla,
        datos_tabla=datos_tabla,
        error_tabla=error_tabla,
    )


@app.route("/base-datos/guardar", methods=["POST"])
@login_requerido
@solo(1)
def base_datos_guardar():
    nombre = request.form.get("archivo") or ""
    try:
        cambio = guardar_sql(nombre, request.form.get("contenido") or "")
        if cambio:
            flash("Script SQL guardado. Se conservó una copia .bak del contenido anterior.", "success")
        else:
            flash("Sin cambios: el contenido es idéntico al que ya estaba guardado.", "info")
    except ReglaError as exc:
        flash(str(exc), "danger")
    except OSError as exc:
        flash(f"No fue posible guardar el archivo: {exc}", "danger")
    return redirect(url_for("base_datos", archivo=nombre if nombre_sql_valido(nombre) else SQL_PRINCIPAL))


@app.route("/base-datos/nueva", methods=["POST"])
@login_requerido
@solo(1)
def base_datos_nueva():
    try:
        archivo = crear_seccion_sql(
            request.form.get("numero"),
            request.form.get("nombre"),
            request.form.get("contenido"),
        )
        flash(f"Sección {archivo} creada y anexada al script consolidado.", "success")
    except ReglaError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("base_datos"))
    except OSError as exc:
        flash(f"No fue posible crear la sección: {exc}", "danger")
        return redirect(url_for("base_datos"))
    return redirect(url_for("base_datos", archivo=archivo))


@app.route("/reportes")
@login_requerido
@solo(1, 2)
def reportes():
    fallas = STORE.reporte_fallas_area()
    cierres = STORE.cierres_area_mes()
    return render_template(
        "reportes.html",
        fallas=fallas,
        cierres=cierres,
        ranking=STORE.ranking_equipos(),
        recurrentes=STORE.equipos_recurrentes(),
        pastel=datos_pastel(fallas, "area", "total_ordenes"),
        linea=datos_linea(cierres, "mes", [
            ("electrica", "Eléctrica", PALETA_GRAFICAS[0]),
            ("mecanica", "Mecánica", PALETA_GRAFICAS[1]),
            ("instrumentacion", "Instrumentación", PALETA_GRAFICAS[2]),
            ("servicios_auxiliares", "Servicios Auxiliares", PALETA_GRAFICAS[3]),
        ]),
    )


@app.route("/auditoria")
@login_requerido
@solo(1, 2)
def auditoria():
    return render_template("auditoria.html", registros=STORE.auditoria(), errores=STORE.errores())


@app.route("/health")
def health():
    return jsonify({"estado": "ok", "backend": DB_BACKEND, "hora": ahora()})


if __name__ == "__main__":
    puerto = int(os.environ.get("JASS_PORT", "5000"))
    app.run(host=os.environ.get("JASS_HOST", "127.0.0.1"), port=puerto, debug=False)

