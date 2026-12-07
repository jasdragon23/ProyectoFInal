import os
import re
import sqlite3
import sys
import threading

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "data", "smoke_test.db")
os.environ["JASS_BACKEND"] = "sqlite"
os.environ["JASS_DB_PATH"] = DB
if os.path.exists(DB):
    os.remove(DB)

sys.path.insert(0, BASE)
import app as jass

resultados = []


def comprobar(nombre, condicion, detalle=""):
    resultados.append((nombre, bool(condicion), detalle))
    print(("OK   " if condicion else "FALLA") + " | " + nombre + ((" | " + str(detalle)) if detalle and not condicion else ""))


def conectar():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def login(cliente, correo, clave):
    respuesta = cliente.post("/login", data={"correo": correo, "clave": clave}, follow_redirects=True)
    return respuesta.status_code == 200 and "Cerrar sesión" in respuesta.get_data(as_text=True)


def abrir(cliente, id_equipo, prioridad, descripcion):
    respuesta = cliente.post(
        "/ordenes/nueva",
        data={"id_equipo": id_equipo, "prioridad": prioridad, "descripcion": descripcion},
        follow_redirects=False,
    )
    destino = respuesta.headers.get("Location", "")
    coincidencia = re.search(r"/ordenes/(\d+)", destino)
    return respuesta.status_code, int(coincidencia.group(1)) if coincidencia else None


def asignar(cliente, id_orden, id_tecnico):
    return cliente.post(f"/ordenes/{id_orden}/asignar", data={"id_tecnico": id_tecnico}, follow_redirects=True)


admin = jass.app.test_client()
comprobar("Login administrador", login(admin, "admin@industriasjass.mx", "Admin123*"))
comprobar("Login rechaza clave incorrecta", not login(jass.app.test_client(), "admin@industriasjass.mx", "incorrecta"))

registro = jass.app.test_client()
datos_registro = {"nombre": "Carlos Mendoza", "correo": "carlos.mendoza@industriasjass.mx", "clave": "Clave123*", "clave2": "Clave123*"}
respuesta = registro.post("/registro", data=datos_registro, follow_redirects=True)
comprobar("Registro crea una cuenta nueva", respuesta.status_code == 200 and "Cuenta creada" in respuesta.get_data(as_text=True))
comprobar("Registro exige contraseñas iguales", registro.post("/registro", data={**datos_registro, "correo": "otro@industriasjass.mx", "clave2": "Distinta123*"}).status_code == 400)
comprobar("Registro rechaza correo duplicado", registro.post("/registro", data=datos_registro).status_code == 400)
with conectar() as con:
    nueva = con.execute(
        "SELECT u.id_perfil, t.codigo FROM usuarios u INNER JOIN tecnicos t ON t.id_tecnico = u.id_tecnico WHERE u.correo = ?",
        ("carlos.mendoza@industriasjass.mx",),
    ).fetchone()
comprobar("La cuenta nueva queda como Técnico con ID", nueva is not None and nueva["id_perfil"] == 3 and str(nueva["codigo"]).startswith("TEC-"), dict(nueva) if nueva else None)
comprobar("Login con la cuenta nueva", login(jass.app.test_client(), nueva["codigo"], "Clave123*"))

estado, orden_a = abrir(admin, 7, 3, "Prueba automatizada de flujo A")
comprobar("Abrir orden con folio y secuencia", estado == 302 and orden_a is not None, (estado, orden_a))
asignar(admin, orden_a, 1)
with conectar() as con:
    fila = con.execute("SELECT estado, id_tecnico FROM ordenes WHERE id_orden = ?", (orden_a,)).fetchone()
comprobar("Asignar técnico cambia estado a Asignada", fila["estado"] == "Asignada" and fila["id_tecnico"] == 1, dict(fila))

admin.post(f"/ordenes/{orden_a}/intervencion", data={"diagnostico": "Diagnóstico de prueba", "nota": "Nota privada"}, follow_redirects=True)
with conectar() as con:
    intervencion = con.execute("SELECT n.diagnostico, n.nota_tecnica FROM intervenciones i INNER JOIN intervenciones_notas n ON n.id_intervencion = i.id_intervencion WHERE i.id_orden = ?", (orden_a,)).fetchone()
comprobar("Notas se guardan cifradas", intervencion is not None and b"Diagn" not in bytes(intervencion["diagnostico"]), intervencion["diagnostico"] if intervencion else None)
comprobar("Notas se descifran con la clave", intervencion is not None and jass.descifrar(intervencion["diagnostico"]) == "Diagnóstico de prueba")

tecnico = jass.app.test_client()
comprobar("Login técnico", login(tecnico, "TEC-001", "Tecnico123*"))
comprobar("Técnico no accede a usuarios", tecnico.get("/usuarios").status_code == 403)
comprobar("Técnico no abre órdenes por la ruta general", abrir(tecnico, 8, 2, "Intento no autorizado")[0] == 302)
comprobar("Técnico no ve órdenes ajenas", tecnico.get("/ordenes/2").status_code in (302, 403))
comprobar("Técnico no entra a equipos", tecnico.get("/equipos").status_code == 403)
comprobar("Técnico no entra a técnicos", tecnico.get("/tecnicos").status_code == 403)
comprobar("Técnico sí consulta repuestos", tecnico.get("/repuestos").status_code == 200)
pagina_reporte = tecnico.get("/reportar-falla")
comprobar("Técnico ve Reportar falla", pagina_reporte.status_code == 200 and "Reportar falla" in pagina_reporte.get_data(as_text=True))
equipo_libre = next(e for e in jass.STORE.list_equipos() if e["ordenes_abiertas"] == 0)
respuesta_reporte = tecnico.post("/reportar-falla", data={"id_equipo": equipo_libre["id_equipo"], "prioridad": "2", "descripcion": "Falla reportada por técnico en prueba"}, follow_redirects=True)
with conectar() as con:
    fila_reporte = con.execute("SELECT estado, id_tecnico FROM ordenes WHERE descripcion_falla = ?", ("Falla reportada por técnico en prueba",)).fetchone()
comprobar("Técnico reporta una falla y queda Abierta", respuesta_reporte.status_code == 200 and fila_reporte is not None and fila_reporte["estado"] == "Abierta" and fila_reporte["id_tecnico"] is None, dict(fila_reporte) if fila_reporte else None)
comprobar("Técnico ve Mis órdenes agrupadas", tecnico.get("/ordenes").status_code == 200 and "Por atender" in tecnico.get("/ordenes").get_data(as_text=True))
comprobar("Técnico no entra a la base de datos", tecnico.get("/base-datos").status_code == 403)

supervisor = jass.app.test_client()
comprobar("Login supervisor", login(supervisor, "supervisor@industriasjass.mx", "Super123*"))
comprobar("Supervisor no entra a usuarios", supervisor.get("/usuarios").status_code == 403)
comprobar("Supervisor no entra a la base de datos", supervisor.get("/base-datos").status_code == 403)
comprobar("Supervisor consulta equipos", supervisor.get("/equipos").status_code == 200)
pagina_tablas = admin.get("/base-datos")
contenido_tablas = pagina_tablas.get_data(as_text=True)
comprobar("Administrador ve las tablas", pagina_tablas.status_code == 200 and "usuarios" in contenido_tablas and "clave_hash" in contenido_tablas)
comprobar("La tabla de cuentas oculta el hash completo", "21483cb9" not in contenido_tablas)
pagina_script = admin.get("/base-datos?vista=script")
comprobar("La base de datos no muestra el editor SQL", pagina_script.status_code == 200 and "jass-db-editor" not in pagina_script.get_data(as_text=True))

with conectar() as con:
    repuesto = con.execute("SELECT id_repuesto, existencia FROM repuestos WHERE clave = 'ROD-6205'").fetchone()
id_rod = repuesto["id_repuesto"]

_, orden_b = abrir(admin, 8, 2, "Prueba automatizada de flujo B")
asignar(admin, orden_b, 2)

with conectar() as con:
    con.execute("UPDATE repuestos SET existencia = 3 WHERE id_repuesto = ?", (id_rod,))
    con.commit()

_, orden_c = abrir(admin, 9, 2, "Prueba de stock insuficiente")
asignar(admin, orden_c, 2)
ivan = jass.app.test_client()
login(ivan, "TEC-002", "Tecnico123*")
respuesta = ivan.post(
    f"/ordenes/{orden_c}/cerrar",
    data={"diagnostico": "Intento con exceso", "repuesto_id": id_rod, "cantidad": 10},
    follow_redirects=True,
)
with conectar() as con:
    stock = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
    estado_c = con.execute("SELECT estado FROM ordenes WHERE id_orden = ?", (orden_c,)).fetchone()["estado"]
comprobar("Stock insuficiente revierte el cierre", respuesta.status_code == 200 and stock == 3 and estado_c == "Asignada", (stock, estado_c))

respuesta = ivan.post(
    f"/ordenes/{orden_c}/cerrar",
    data={"diagnostico": "Cantidad inválida", "repuesto_id": id_rod, "cantidad": -2},
    follow_redirects=True,
)
comprobar("Cantidad negativa se rechaza", respuesta.status_code == 200 and b"mayor o igual a 1" in respuesta.data)

estado_a = None
estado_b = None
barrier = threading.Barrier(2)
resultados_hilo = []


def cerrar(cliente, id_orden, etiqueta):
    barrier.wait()
    respuesta = cliente.post(
        f"/ordenes/{id_orden}/cerrar",
        data={"diagnostico": "Cierre concurrente " + etiqueta, "repuesto_id": id_rod, "cantidad": 2},
        follow_redirects=True,
    )
    resultados_hilo.append((etiqueta, respuesta.status_code))


clientes = []
for correo, clave in (("TEC-001", "Tecnico123*"), ("TEC-002", "Tecnico123*")):
    cliente = jass.app.test_client()
    login(cliente, correo, clave)
    clientes.append(cliente)

hilos = [
    threading.Thread(target=cerrar, args=(clientes[0], orden_a, "Lidia")),
    threading.Thread(target=cerrar, args=(clientes[1], orden_b, "Alejandro")),
]
for hilo in hilos:
    hilo.start()
for hilo in hilos:
    hilo.join()

with conectar() as con:
    stock_final = con.execute("SELECT existencia FROM repuestos WHERE id_repuesto = ?", (id_rod,)).fetchone()["existencia"]
    estados = {fila["id_orden"]: fila["estado"] for fila in con.execute("SELECT id_orden, estado FROM ordenes WHERE id_orden IN (?, ?)", (orden_a, orden_b))}
    errores = con.execute("SELECT COUNT(*) FROM errores WHERE mensaje LIKE '%Stock insuficiente%'").fetchone()[0]

comprobar("Caso de aceptación: stock final = 1", stock_final == 1, stock_final)
comprobar("Caso de aceptación: una orden cerrada y otra revertida", sorted(estados.values()) == ["Asignada", "Cerrada"], estados)
comprobar("Caso de aceptación: error de stock registrado", errores >= 1, errores)

with conectar() as con:
    auditoria = con.execute("SELECT COUNT(*) FROM auditoria_ordenes").fetchone()[0]
    auditoria_int = con.execute("SELECT COUNT(*) FROM auditoria_intervenciones").fetchone()[0]
comprobar("Disparadores de auditoría activos", auditoria > 0 and auditoria_int > 0, (auditoria, auditoria_int))

_, orden_d = abrir(admin, 12, 1, "Prueba de cierre sin intervención")
with conectar() as con:
    try:
        con.execute("UPDATE ordenes SET estado = 'Cerrada', fecha_cierre = '2026-01-01 10:00:00' WHERE id_orden = ?", (orden_d,))
        con.commit()
        bloqueado = False
    except sqlite3.IntegrityError:
        bloqueado = True
comprobar("Disparador impide cierre sin intervención", bloqueado)

cliente_tecnico = jass.app.test_client()
login(cliente_tecnico, "TEC-001", "Tecnico123*")
comprobar("Técnico no puede desactivar técnicos", cliente_tecnico.post("/tecnicos/guardar", data={"codigo": "TEC-9999", "nombre": "X", "correo": "x@x.mx", "activo": "0"}).status_code == 403)

fallas = jass.STORE.reporte_fallas_area()
cierres = jass.STORE.cierres_area_mes()
ranking = jass.STORE.ranking_equipos()
comprobar("Reporte por área devuelve filas", len(fallas) >= 4)
comprobar("PIVOT de cierres devuelve filas", len(cierres) >= 1)
comprobar("Ranking con DENSE_RANK devuelve filas", len(ranking) >= 1 and "posicion" in ranking[0])

fallidos = [r for r in resultados if not r[1]]
print("")
print(f"Total: {len(resultados)} | Correctos: {len(resultados) - len(fallidos)} | Fallidos: {len(fallidos)}")
if fallidos:
    for nombre, _, detalle in fallidos:
        print(" - " + nombre + " | " + str(detalle))
    sys.exit(1)
