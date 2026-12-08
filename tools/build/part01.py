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
