import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "data", "ruptura.db")
os.environ["JASS_BACKEND"] = "sqlite"
os.environ["JASS_DB_PATH"] = DB
if os.path.exists(DB):
    os.remove(DB)

sys.path.insert(0, BASE)
import app as jass

resultados = []


def anotar(nombre, bloqueado, detalle=""):
    resultados.append((nombre, bool(bloqueado), detalle))
    print(("BLOQUEADO" if bloqueado else "VULNERABLE") + " | " + nombre + ((" | " + str(detalle)) if detalle and not bloqueado else ""))


def login(cliente, identificador, clave):
    respuesta = cliente.post("/login", data={"correo": identificador, "clave": clave}, follow_redirects=True)
    return respuesta.status_code == 200 and "Cerrar sesión" in respuesta.get_data(as_text=True)


admin = jass.app.test_client()
anotar("Login administrador", login(admin, "admin@industriasjass.mx", "Admin123*"))
anotar("Rechaza tecnico1", not login(jass.app.test_client(), "tecnico1", "Tecnico123*"))
anotar("Rechaza tecnico2", not login(jass.app.test_client(), "tecnico2", "Tecnico123*"))
anotar("Tecnico entra con TEC-001", login(jass.app.test_client(), "TEC-001", "Tecnico123*"))
anotar("Tecnico entra con TEC-002", login(jass.app.test_client(), "tec-002", "Tecnico123*"))
anotar("Rechaza el correo del tecnico", not login(jass.app.test_client(), "paris.trejo@industriasjass.mx", "Tecnico123*"))

rosa = jass.app.test_client()
login(rosa, "TEC-001", "Tecnico123*")
pagina = rosa.get("/ordenes")
anotar("La pagina autenticada no se guarda en cache", "no-store" in pagina.headers.get("Cache-Control", ""))
anotar("Tecnico no abre ordenes", rosa.post("/ordenes/nueva", data={"id_equipo": 8, "prioridad": 2, "descripcion": "Intento"}).status_code in (302, 403))
anotar("Tecnico no entra a usuarios", rosa.get("/usuarios").status_code == 403)
anotar("Tecnico no entra al editor SQL", rosa.get("/base-datos").status_code == 403)
anotar("Tecnico no guarda el script SQL", rosa.post("/base-datos/guardar", data={"archivo": "ProyectoFInal.sql", "contenido": "-- hack"}).status_code == 403)
anotar("Tecnico no crea secciones SQL", rosa.post("/base-datos/nueva", data={"numero": "50", "nombre": "hack", "contenido": "-- hack"}).status_code == 403)

try:
    jass.ruta_sql("../../app.py")
    anotar("Ruta SQL con traversal rechazada", False)
except jass.ReglaError:
    anotar("Ruta SQL con traversal rechazada", True)
anotar(
    "Solo se aceptan nombres SQL del proyecto",
    not any(jass.nombre_sql_valido(n) for n in ("app.py", "../x.sql", "ProyectoFInal.sql.bak"))
    and jass.nombre_sql_valido("ProyectoFInal.sql")
    and jass.nombre_sql_valido("12_extra.sql"),
)

rosa.get("/logout")
despues = rosa.get("/ordenes", follow_redirects=False)
anotar("Tras cerrar sesion, la orden ya no abre", despues.status_code in (302, 401) and "/login" in despues.headers.get("Location", ""))
sesion = rosa.get("/sesion")
anotar("Tras cerrar sesion, /sesion responde 401", sesion.status_code == 401)

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
try:
    con.execute("UPDATE ordenes SET estado = 'Cerrada', fecha_cierre = '2026-12-07 10:00:00' WHERE estado = 'Abierta'")
    con.commit()
    anotar("Cierre directo sin intervencion", False, "el UPDATE se confirmo")
except sqlite3.IntegrityError as exc:
    anotar("Cierre directo sin intervencion", True, exc)

try:
    con.execute("UPDATE repuestos SET existencia = -5 WHERE clave = 'ROD-6205'")
    con.commit()
    anotar("Existencia negativa", False)
except sqlite3.IntegrityError:
    anotar("Existencia negativa", True)

try:
    con.execute("INSERT INTO consumos (id_intervencion, id_repuesto, cantidad) SELECT id_intervencion, 1, 0 FROM intervenciones LIMIT 1")
    con.commit()
    anotar("Consumo con cantidad 0", False)
except sqlite3.IntegrityError:
    anotar("Consumo con cantidad 0", True)

try:
    con.execute("INSERT INTO ordenes (folio, id_equipo, apertura, estado, prioridad, descripcion_falla) VALUES ('OT-MALA', 1, '2026-12-07', 'Cancelada', 2, 'Estado invalido')")
    con.commit()
    anotar("Estado de orden invalido", False)
except sqlite3.IntegrityError:
    anotar("Estado de orden invalido", True)

try:
    equipo = con.execute("SELECT id_equipo FROM ordenes WHERE estado <> 'Cerrada' LIMIT 1").fetchone()[0]
    con.execute(
        "INSERT INTO ordenes (folio, id_equipo, apertura, estado, prioridad, descripcion_falla) VALUES ('OT-DOBLE', ?, '2026-12-07', 'Abierta', 2, 'Duplicada')",
        (equipo,),
    )
    con.commit()
    anotar("Segunda orden activa del mismo equipo", False)
except sqlite3.IntegrityError:
    anotar("Segunda orden activa del mismo equipo", True)

try:
    con.execute("INSERT INTO tecnicos (codigo, nombre, correo, especialidad, activo) VALUES ('tecnico1', 'Alias', 'tecnico1@industriasjass.mx', 'General', 1)")
    con.commit()
    anotar("Alta directa de tecnico1", False, "SQLite no tiene el CHECK de formato; la aplicacion si lo rechaza")
except sqlite3.IntegrityError:
    anotar("Alta directa de tecnico1", True)
con.close()

try:
    jass.codigo_tecnico("tecnico1")
    anotar("La aplicacion rechaza el alias tecnico1", False)
except jass.ReglaError:
    anotar("La aplicacion rechaza el alias tecnico1", True)

try:
    jass.codigo_tecnico("TEC-001")
    anotar("La aplicacion acepta TEC-001", True)
except jass.ReglaError as exc:
    anotar("La aplicacion acepta TEC-001", False, exc)

try:
    jass.codigo_tecnico("TEC-1842")
    anotar("La aplicacion rechaza IDs de 4 digitos", False)
except jass.ReglaError:
    anotar("La aplicacion rechaza IDs de 4 digitos", True)

jass.app.test_client().post(
    "/registro",
    data={"nombre": "Intruso", "correo": "intruso@industriasjass.mx", "clave": "Clave123*", "clave2": "Clave123*", "id_perfil": "1"},
)
cuenta_intruso = jass.STORE.get_user_by_email("intruso@industriasjass.mx")
anotar(
    "El registro siempre crea perfil Tecnico",
    cuenta_intruso is not None and int(cuenta_intruso["id_perfil"]) == 3,
    cuenta_intruso["id_perfil"] if cuenta_intruso else "sin cuenta",
)

ivan = jass.app.test_client()
login(ivan, "TEC-002", "Tecnico123*")
respuesta = ivan.post(
    "/ordenes/1/cerrar",
    data={"diagnostico": "No es mi orden", "repuesto_id": 1, "cantidad": 1},
    follow_redirects=False,
)
anotar("Tecnico no cierra una orden ajena", respuesta.status_code in (302, 403))

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
fila_rod = con.execute("SELECT id_repuesto, existencia FROM repuestos WHERE clave = 'ROD-6205'").fetchone()
id_rod = fila_rod["id_repuesto"]
antes = fila_rod["existencia"]
todos_antes = {r["clave"]: r["existencia"] for r in con.execute("SELECT clave, existencia FROM repuestos")}
admin.post(f"/repuestos/{id_rod}/ajustar", data={"accion": "agregar", "cantidad": "2"}, follow_redirects=True)
despues_suma = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
todos_despues = {r["clave"]: r["existencia"] for r in con.execute("SELECT clave, existencia FROM repuestos")}
otros_iguales = all(todos_despues[c] == v for c, v in todos_antes.items() if c != "ROD-6205")
anotar("Agregar solo suma al repuesto indicado", despues_suma == antes + 2 and otros_iguales, (antes, despues_suma, otros_iguales))

admin.post(f"/repuestos/{id_rod}/ajustar", data={"accion": "quitar", "cantidad": "1"}, follow_redirects=True)
despues_resta = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
anotar("Quitar una pieza descuenta uno", despues_resta == antes + 1, (antes, despues_resta))

admin.post(f"/repuestos/{id_rod}/ajustar", data={"accion": "quitar", "cantidad": "999"}, follow_redirects=True)
sin_cambio = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
anotar("Quitar más de lo que hay no deja negativo", sin_cambio == antes + 1, (antes, sin_cambio))

admin.post(f"/repuestos/{id_rod}/ajustar", data={"accion": "quitar", "cantidad": "0"}, follow_redirects=True)
con_cero = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
anotar("Cantidad 0 no mueve el stock", con_cero == antes + 1, (antes, con_cero))

respuesta_tecnico = ivan.post(f"/repuestos/{id_rod}/ajustar", data={"accion": "agregar", "cantidad": "5"}, follow_redirects=False)
con_tecnico = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
anotar("El técnico no ajusta existencias", respuesta_tecnico.status_code == 403 and con_tecnico == antes + 1, (respuesta_tecnico.status_code, con_tecnico))
con.close()

fallos = [item for item in resultados if not item[1]]
print("")
print(f"Total: {len(resultados)} | Bloqueadas: {len(resultados) - len(fallos)} | Vulnerables: {len(fallos)}")
if fallos:
    for nombre, _, detalle in fallos:
        print(" - " + nombre + " | " + str(detalle))
    sys.exit(1)
