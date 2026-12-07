import struct
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

BASE = Path(__file__).resolve().parents[1]
UML = BASE / "docs" / "uml"
EVI = BASE / "docs" / "evidencias"
SALIDA = BASE / "docs" / "Presentacion_ProyectoFInal.pptx"

NAVY = RGBColor(0x12, 0x23, 0x3F)
BLUE = RGBColor(0x20, 0x6B, 0xC4)
TEAL = RGBColor(0x0C, 0xA6, 0x78)
AMBER = RGBColor(0xB4, 0x74, 0x09)
RED = RGBColor(0xC9, 0x2A, 0x2A)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5B, 0x67, 0x75)
LINE = RGBColor(0xD8, 0xE0, 0xEA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF4, 0xF7, 0xFB)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
SOFT = RGBColor(0xE8, 0xF0, 0xFA)

W = 13.333
H = 7.5
FONT = "Calibri"


def imagen_tamano(ruta):
    with open(ruta, "rb") as archivo:
        cabecera = archivo.read(32)
        if cabecera[:8] == b"\x89PNG\r\n\x1a\n":
            ancho, alto = struct.unpack(">II", cabecera[16:24])
            return ancho, alto
        archivo.seek(0)
        if archivo.read(2) != b"\xff\xd8":
            return 1200, 800
        while True:
            marca = archivo.read(1)
            if not marca:
                return 1200, 800
            if marca != b"\xff":
                continue
            tipo = archivo.read(1)
            while tipo == b"\xff":
                tipo = archivo.read(1)
            if tipo in (b"\xc0", b"\xc1", b"\xc2"):
                archivo.read(3)
                alto, ancho = struct.unpack(">HH", archivo.read(4))
                return ancho, alto
            if tipo in (b"\xd8", b"\xd9", b"\x01"):
                continue
            largo = struct.unpack(">H", archivo.read(2))[0]
            archivo.seek(largo - 2, 1)


def ajustar(ruta, max_w, max_h):
    ancho, alto = imagen_tamano(ruta)
    escala = min(max_w / ancho, max_h / alto)
    return ancho * escala, alto * escala


def fondo(diapositiva, color):
    relleno = diapositiva.background.fill
    relleno.solid()
    relleno.fore_color.rgb = color


def caja(diapositiva, izquierda, arriba, ancho, alto, relleno, linea=None):
    forma = diapositiva.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(izquierda), Inches(arriba), Inches(ancho), Inches(alto)
    )
    forma.fill.solid()
    forma.fill.fore_color.rgb = relleno
    if linea is None:
        forma.line.fill.background()
    else:
        forma.line.color.rgb = linea
    forma.shadow.inherit = False
    return forma


def texto(diapositiva, contenido, izquierda, arriba, ancho, alto, tamano=16, negrita=False, color=INK, alineacion=PP_ALIGN.LEFT, ancla=MSO_ANCHOR.TOP):
    cuadro = diapositiva.shapes.add_textbox(Inches(izquierda), Inches(arriba), Inches(ancho), Inches(alto))
    marco = cuadro.text_frame
    marco.word_wrap = True
    marco.auto_size = None
    marco.margin_left = Emu(0)
    marco.margin_right = Emu(0)
    marco.margin_top = Emu(0)
    marco.margin_bottom = Emu(0)
    try:
        marco._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[ancla])
    except Exception:
        pass
    parrafo = marco.paragraphs[0]
    parrafo.alignment = alineacion
    run = parrafo.add_run()
    run.text = contenido
    run.font.name = FONT
    run.font.size = Pt(tamano)
    run.font.bold = negrita
    run.font.color.rgb = color
    return cuadro


def vinietas(diapositiva, lineas, izquierda, arriba, ancho, alto, tamano=16, color=INK, espacio=8):
    cuadro = diapositiva.shapes.add_textbox(Inches(izquierda), Inches(arriba), Inches(ancho), Inches(alto))
    marco = cuadro.text_frame
    marco.word_wrap = True
    for indice, linea in enumerate(lineas):
        parrafo = marco.paragraphs[0] if indice == 0 else marco.add_paragraph()
        parrafo.alignment = PP_ALIGN.LEFT
        parrafo.space_after = Pt(espacio)
        parrafo.level = 0
        run = parrafo.add_run()
        run.text = linea
        run.font.name = FONT
        run.font.size = Pt(tamano)
        run.font.color.rgb = color
    return cuadro


def cromo(diapositiva, titulo, numero):
    fondo(diapositiva, PAPER)
    caja(diapositiva, 0, 0, 0.12, H, BLUE)
    caja(diapositiva, 0, 0, W, 0.08, NAVY)
    texto(diapositiva, titulo, 0.42, 0.22, 10.6, 0.48, tamano=26, negrita=True, color=NAVY)
    caja(diapositiva, 0.42, 0.78, 1.15, 0.045, BLUE)
    texto(diapositiva, "ProyectoFInal  ·  Industrias Jass", 0.42, 7.12, 8.5, 0.28, tamano=11, color=MUTED)
    texto(diapositiva, str(numero), 12.2, 7.12, 0.7, 0.28, tamano=11, color=MUTED, alineacion=PP_ALIGN.RIGHT)


def tarjeta(diapositiva, izquierda, arriba, ancho, alto, titulo, cuerpo, acento=BLUE):
    caja(diapositiva, izquierda, arriba, ancho, alto, CARD, LINE)
    caja(diapositiva, izquierda, arriba, 0.08, alto, acento)
    texto(diapositiva, titulo, izquierda + 0.22, arriba + 0.12, ancho - 0.36, 0.36, tamano=15, negrita=True, color=NAVY)
    texto(diapositiva, cuerpo, izquierda + 0.22, arriba + 0.5, ancho - 0.36, alto - 0.62, tamano=13, color=INK)


def imagen(diapositiva, ruta, izquierda, arriba, max_w, max_h):
    ancho, alto = ajustar(ruta, max_w, max_h)
    x = izquierda + (max_w - ancho) / 2
    y = arriba + (max_h - alto) / 2
    diapositiva.shapes.add_picture(str(ruta), Inches(x), Inches(y), Inches(ancho), Inches(alto))


def construir():
    presentacion = Presentation()
    presentacion.slide_width = Inches(W)
    presentacion.slide_height = Inches(H)
    blanco = presentacion.slide_layouts[6]
    numero = 1

    portada = presentacion.slides.add_slide(blanco)
    fondo(portada, NAVY)
    caja(portada, 0, 0, 0.18, H, BLUE)
    texto(portada, "GESTIÓN DE BASES DE DATOS", 0.7, 1.35, 10, 0.35, tamano=14, negrita=True, color=RGBColor(0x8E, 0xC5, 0xFF))
    texto(portada, "ProyectoFInal", 0.7, 1.85, 11, 0.85, tamano=48, negrita=True, color=WHITE)
    texto(portada, "Sistema de mantenimiento industrial", 0.7, 2.75, 10, 0.45, tamano=24, color=RGBColor(0xD6, 0xE4, 0xF5))
    texto(portada, "Industrias Jass", 0.7, 3.35, 8, 0.4, tamano=20, color=RGBColor(0x8E, 0xC5, 0xFF))
    caja(portada, 0.7, 4.05, 1.4, 0.045, BLUE)
    texto(
        portada,
        "SQL Server 2022  ·  Procedimientos, disparadores, transacciones y cifrado\nIngeniería en Sistemas Computacionales  ·  Diciembre 2026",
        0.7,
        4.3,
        9,
        0.8,
        tamano=15,
        color=RGBColor(0xC5, 0xD4, 0xE8),
    )
    numero += 1

    problema = presentacion.slides.add_slide(blanco)
    cromo(problema, "Problema y objetivo", numero)
    tarjeta(problema, 0.42, 1.15, 6.05, 2.55, "Situación", "Las fallas se reportan por distintos medios. No siempre hay un responsable, los repuestos se descuentan sin control y no queda evidencia de quién intervino cada equipo.", RED)
    tarjeta(problema, 6.7, 1.15, 6.15, 2.55, "Objetivo", "Registrar el ciclo completo de una orden de trabajo y dejar las reglas de negocio en la base de datos, no solo en la pantalla.", TEAL)
    vinietas(
        problema,
        [
            "Áreas, equipos, técnicos, órdenes, intervenciones, repuestos y consumos.",
            "Flujo Abierta → Asignada → Cerrada, con técnico activo y cierre documentado.",
            "Stock concurrente: si no alcanza, se revierte toda la transacción.",
            "Auditoría, roles, hash de contraseñas y notas cifradas con AES-256.",
        ],
        0.55,
        4.0,
        12.2,
        2.8,
        tamano=16,
        espacio=10,
    )
    numero += 1

    roles = presentacion.slides.add_slide(blanco)
    cromo(roles, "Tres perfiles, permisos distintos", numero)
    tarjeta(roles, 0.42, 1.2, 4.05, 5.4, "Administrador", "Catálogos de áreas, equipos, técnicos y repuestos.\n\nUsuarios y perfiles.\n\nÓrdenes, reportes y auditoría.", BLUE)
    tarjeta(roles, 4.64, 1.2, 4.05, 5.4, "Supervisor", "Abre y prioriza órdenes.\n\nAsigna solo técnicos activos.\n\nPuede documentar, cerrar, ver reportes y auditoría.\n\nNo administra usuarios.", AMBER)
    tarjeta(roles, 8.86, 1.2, 4.05, 5.4, "Técnico", "Solo ve sus órdenes asignadas.\n\nDocumenta la intervención, consume repuestos y cierra la suya.\n\nNo abre órdenes ni entra a usuarios.", TEAL)
    numero += 1

    arquitectura = presentacion.slides.add_slide(blanco)
    cromo(arquitectura, "Arquitectura", numero)
    imagen(arquitectura, UML / "Arquitectura.png", 0.35, 1.05, 8.3, 5.85)
    tarjeta(arquitectura, 8.8, 1.2, 4.1, 1.7, "Presentación", "Tabler, servido en local. Sin compilación y sin depender de internet.", BLUE)
    tarjeta(arquitectura, 8.8, 3.05, 4.1, 1.7, "Aplicación", "Un solo script: app.py. Sesión, permisos y formularios.", AMBER)
    tarjeta(arquitectura, 8.8, 4.9, 4.1, 1.7, "Datos", "SQL Server 2022 es la entrega oficial. SQLite replica las reglas para demostrarlas.", TEAL)
    numero += 1

    modelo = presentacion.slides.add_slide(blanco)
    cromo(modelo, "Modelo de datos", numero)
    imagen(modelo, UML / "Clases.png", 0.3, 1.0, 8.55, 5.9)
    vinietas(
        modelo,
        [
            "13 tablas en el esquema jass.",
            "Una orden activa por equipo.",
            "Notas en tabla aparte: fragmentación vertical.",
            "Auditoría por entidad y bitácora de errores.",
            "Folios con SEQUENCE: OT-AAAA-000001.",
        ],
        8.95,
        1.25,
        4.0,
        5.4,
        tamano=15,
        espacio=12,
    )
    numero += 1

    casos = presentacion.slides.add_slide(blanco)
    cromo(casos, "Casos de uso", numero)
    imagen(casos, UML / "CasosUso.png", 0.35, 1.05, 12.6, 5.85)
    numero += 1

    estados = presentacion.slides.add_slide(blanco)
    cromo(estados, "Ciclo de la orden", numero)
    imagen(estados, UML / "EstadosOrden.png", 0.3, 1.05, 7.3, 5.85)
    vinietas(
        estados,
        [
            "Abierta: la crea administrador o supervisor.",
            "Asignada: solo a un técnico activo.",
            "Cerrada: exige diagnóstico e intervención.",
            "El disparador bloquea un cierre directo sin nota.",
            "El equipo queda Averiado mientras tenga una orden activa.",
        ],
        7.7,
        1.35,
        5.2,
        5.3,
        tamano=16,
        espacio=14,
    )
    numero += 1

    objetos = presentacion.slides.add_slide(blanco)
    cromo(objetos, "Lo que vive en la base de datos", numero)
    datos = [
        ("13", "tablas"),
        ("8", "vistas"),
        ("18", "procedimientos"),
        ("6", "disparadores"),
        ("11", "índices"),
    ]
    for indice, (cifra, etiqueta) in enumerate(datos):
        x = 0.42 + indice * 2.56
        caja(objetos, x, 1.2, 2.4, 1.55, CARD, LINE)
        texto(objetos, cifra, x, 1.32, 2.4, 0.75, tamano=32, negrita=True, color=BLUE, alineacion=PP_ALIGN.CENTER)
        texto(objetos, etiqueta, x, 2.1, 2.4, 0.4, tamano=14, color=MUTED, alineacion=PP_ALIGN.CENTER)
    tarjeta(objetos, 0.42, 3.05, 4.05, 3.55, "Transacciones", "Cada escritura usa TRY/CATCH. Si falla, ROLLBACK y el error queda en jass.Errores.", BLUE)
    tarjeta(objetos, 4.64, 3.05, 4.05, 3.55, "Concurrencia", "El descuento de stock usa UPDLOCK. La segunda operación espera y, si no alcanza, se revierte completa.", AMBER)
    tarjeta(objetos, 8.86, 3.05, 4.05, 3.55, "Integridad", "CHECK de estado, prioridad y cantidad. Índice único filtrado: un equipo, una orden activa.", TEAL)
    numero += 1

    aceptacion = presentacion.slides.add_slide(blanco)
    cromo(aceptacion, "Caso de aceptación", numero)
    imagen(aceptacion, UML / "SecuenciaCierre.png", 0.25, 1.0, 8.15, 5.9)
    caja(aceptacion, 8.55, 1.2, 4.35, 1.35, NAVY)
    texto(aceptacion, "Stock inicial  3", 8.75, 1.32, 4.0, 0.35, tamano=14, color=RGBColor(0xC5, 0xD4, 0xE8))
    texto(aceptacion, "Stock final  1", 8.75, 1.72, 4.0, 0.55, tamano=26, negrita=True, color=WHITE)
    tarjeta(aceptacion, 8.55, 2.75, 4.35, 1.45, "Lidia confirma", "Consume 2. La orden pasa a Cerrada.", TEAL)
    tarjeta(aceptacion, 8.55, 4.35, 4.35, 2.2, "Alejandro se revierte", "Intenta consumir 2 cuando queda 1. No hay cierre parcial: la orden sigue Asignada y el error queda registrado.", RED)
    numero += 1

    seguridad = presentacion.slides.add_slide(blanco)
    cromo(seguridad, "Seguridad", numero)
    tarjeta(seguridad, 0.42, 1.2, 6.2, 2.55, "Contraseñas", "Hash PBKDF2 de Werkzeug. Nunca se guardan en texto plano. La aplicación solo compara el hash.", BLUE)
    tarjeta(seguridad, 6.8, 1.2, 6.1, 2.55, "Notas técnicas", "Tabla fragmentada. En SQL Server se cifran con clave simétrica AES-256, certificado y master key.", TEAL)
    tarjeta(seguridad, 0.42, 3.95, 6.2, 2.55, "Permisos de la base", "El rol de la aplicación no puede leer Usuarios ni IntervencionesNotas. Solo entra por procedimientos.", AMBER)
    tarjeta(seguridad, 6.8, 3.95, 6.1, 2.55, "Quién hizo el cambio", "sp_set_session_context propaga el usuario. Los disparadores lo guardan en la auditoría.", NAVY)
    numero += 1

    reportes = presentacion.slides.add_slide(blanco)
    cromo(reportes, "Consultas que pide la materia", numero)
    filas = [
        ("PIVOT", "Cierres por área y mes."),
        ("CASE", "Prioridad Baja, Media o Alta, y estado del stock."),
        ("DENSE_RANK", "Equipos ordenados por número de fallas."),
        ("JOIN", "Historial de la orden con equipo, área, técnico e intervenciones."),
        ("SHOWPLAN", "Plan antes y después del índice de estado y fecha."),
    ]
    for indice, (titulo, cuerpo) in enumerate(filas):
        y = 1.15 + indice * 1.1
        caja(reportes, 0.42, y, 12.5, 0.98, CARD, LINE)
        texto(reportes, titulo, 0.65, y + 0.28, 2.3, 0.42, tamano=16, negrita=True, color=BLUE)
        texto(reportes, cuerpo, 3.1, y + 0.28, 9.4, 0.42, tamano=16, color=INK)
    numero += 1

    pantallas = presentacion.slides.add_slide(blanco)
    cromo(pantallas, "La aplicación, sin manual", numero)
    capturas = [
        (EVI / "01_login.jpg", "Acceso"),
        (EVI / "02_tablero.jpg", "Tablero"),
        (EVI / "03_ordenes.jpg", "Órdenes"),
    ]
    for indice, (ruta, etiqueta) in enumerate(capturas):
        x = 0.4 + indice * 4.28
        caja(pantallas, x, 1.15, 4.1, 5.55, CARD, LINE)
        imagen(pantallas, ruta, x + 0.12, 1.28, 3.86, 4.85)
        texto(pantallas, etiqueta, x, 6.2, 4.1, 0.35, tamano=13, negrita=True, color=NAVY, alineacion=PP_ALIGN.CENTER)
    numero += 1

    pantallas2 = presentacion.slides.add_slide(blanco)
    cromo(pantallas2, "Cierre, reportes y auditoría", numero)
    capturas = [
        (EVI / "04_orden_detalle.jpg", "Detalle y cierre"),
        (EVI / "05_reportes.jpg", "Reportes"),
        (EVI / "06_auditoria.jpg", "Auditoría"),
    ]
    for indice, (ruta, etiqueta) in enumerate(capturas):
        x = 0.4 + indice * 4.28
        caja(pantallas2, x, 1.15, 4.1, 5.55, CARD, LINE)
        imagen(pantallas2, ruta, x + 0.12, 1.28, 3.86, 4.85)
        texto(pantallas2, etiqueta, x, 6.2, 4.1, 0.35, tamano=13, negrita=True, color=NAVY, alineacion=PP_ALIGN.CENTER)
    numero += 1

    pruebas = presentacion.slides.add_slide(blanco)
    cromo(pruebas, "Evidencia de pruebas", numero)
    caja(pruebas, 0.42, 1.2, 6.15, 2.3, NAVY)
    texto(pruebas, "Backend demo + ruptura", 0.68, 1.4, 5.6, 0.35, tamano=14, color=RGBColor(0xC5, 0xD4, 0xE8))
    texto(pruebas, "40 / 40", 0.68, 1.85, 5.6, 0.7, tamano=36, negrita=True, color=WHITE)
    texto(pruebas, "Login, registro, roles, cifrado, stock, concurrencia y ruptura 32/32.", 0.68, 2.7, 5.6, 0.45, tamano=14, color=RGBColor(0xC5, 0xD4, 0xE8))
    caja(pruebas, 6.75, 1.2, 6.15, 2.3, BLUE)
    texto(pruebas, "Script SQL Server", 7.0, 1.4, 5.6, 0.35, tamano=14, color=RGBColor(0xD6, 0xE8, 0xFF))
    texto(pruebas, "19 / 19", 7.0, 1.85, 5.6, 0.7, tamano=36, negrita=True, color=WHITE)
    texto(pruebas, "Objetos, reglas, cifrado y permisos presentes.", 7.0, 2.7, 5.6, 0.45, tamano=14, color=RGBColor(0xD6, 0xE8, 0xFF))
    vinietas(
        pruebas,
        [
            "Ruptura 32/32: tecnico1, cierre directo, stock negativo, ajuste sin permiso y Atrás tras cerrar sesión quedan bloqueados.",
            "La instancia local no inició: Acceso denegado al servicio MSSQL$SQLEXPRESS.",
            "El script está listo para ejecutarse con sqlcmd en una instancia con permisos.",
            "El modo SQLite permite demostrar el sistema completo en este equipo.",
            "Las credenciales de demostración se entregan por separado; la pantalla de inicio permite crear una cuenta.",
        ],
        0.55,
        3.8,
        12.2,
        3.0,
        tamano=16,
        espacio=10,
    )
    numero += 1

    cierre = presentacion.slides.add_slide(blanco)
    cromo(cierre, "Cómo ejecutarlo", numero)
    tarjeta(cierre, 0.42, 1.2, 6.2, 3.3, "Demostración", "cd /d E:\\ProyectoFInal\niniciar.bat\n\nAbre http://127.0.0.1:5000", TEAL)
    tarjeta(cierre, 6.8, 1.2, 6.1, 3.3, "SQL Server 2022", "sqlcmd -S .\\SQLEXPRESS -E -C -f 65001 -i database\\ProyectoFInal.sql\n\nLuego iniciar_sqlserver.bat", BLUE)
    texto(
        cierre,
        "Las reglas importantes están en la base: procedimientos, disparadores, transacciones, auditoría y cifrado. La página solo las hace usables.",
        0.5,
        4.75,
        12.3,
        0.9,
        tamano=18,
        color=NAVY,
    )
    texto(cierre, "Industrias Jass  ·  ProyectoFInal  ·  Diciembre 2026", 0.5, 5.8, 12.3, 0.4, tamano=14, color=MUTED)

    presentacion.save(SALIDA)
    print(f"Diapositivas: {len(presentacion.slides)}")
    print(f"Archivo: {SALIDA}")


if __name__ == "__main__":
    construir()
