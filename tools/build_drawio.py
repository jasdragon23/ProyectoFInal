import xml.etree.ElementTree as ET
from pathlib import Path

SALIDA = Path(__file__).resolve().parents[1] / "docs" / "drawio"
SALIDA.mkdir(parents=True, exist_ok=True)

AZUL = "fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=12;"
VERDE = "fillColor=#d5e8d4;strokeColor=#82b366;fontSize=12;"
ROJO = "fillColor=#f8cecc;strokeColor=#b85450;fontSize=12;"
AMARILLO = "fillColor=#fff2cc;strokeColor=#d6b656;fontSize=12;"
GRIS = "fillColor=#f5f5f5;strokeColor=#666666;fontSize=12;"
ACTOR = "rounded=1;whiteSpace=wrap;html=1;align=center;verticalAlign=middle;fontSize=13;fontStyle=1;"
CAJA = "rounded=1;whiteSpace=wrap;html=1;align=center;verticalAlign=middle;fontSize=12;"
TABLA = "swimlane;fontStyle=1;align=left;startSize=22;whiteSpace=wrap;html=1;fontSize=12;fillColor=#f5f5f5;strokeColor=#666666;"
CASO = "ellipse;whiteSpace=wrap;html=1;fontSize=12;fillColor=#dae8fc;strokeColor=#6c8ebf;"
ASPA = "endArrow=classic;html=1;fontSize=12;"


class Diagrama:
    def __init__(self, nombre):
        self.nombre = nombre
        self.celdas = []
        self.contador = 2

    def nuevo_id(self):
        self.contador += 1
        return str(self.contador)

    def caja(self, valor, x, y, w, h, estilo=CAJA):
        cid = self.nuevo_id()
        celda = ET.Element("mxCell", {"id": cid, "value": valor, "style": estilo, "vertex": "1", "parent": "1"})
        ET.SubElement(celda, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})
        self.celdas.append(celda)
        return cid

    def texto(self, valor, x, y, w, h, estilo="text;html=1;fontSize=13;"):
        return self.caja(valor, x, y, w, h, estilo)

    def flecha(self, origen, destino, etiqueta=""):
        cid = self.nuevo_id()
        celda = ET.Element("mxCell", {"id": cid, "value": etiqueta, "style": ASPA, "edge": "1", "parent": "1", "source": origen, "target": destino})
        ET.SubElement(celda, "mxGeometry", {"relative": "1", "as": "geometry"})
        self.celdas.append(celda)
        return cid

    def guardar(self, archivo):
        mxfile = ET.Element("mxfile", {"host": "app.diagrams.net"})
        diagrama = ET.SubElement(mxfile, "diagram", {"name": self.nombre})
        modelo = ET.SubElement(diagrama, "mxGraphModel", {"dx": "1400", "dy": "900", "grid": "1", "gridSize": "10", "guides": "1", "connect": "1", "arrows": "1", "page": "1", "pageWidth": "1169", "pageHeight": "826"})
        raiz = ET.SubElement(modelo, "root")
        ET.SubElement(raiz, "mxCell", {"id": "0"})
        ET.SubElement(raiz, "mxCell", {"id": "1", "parent": "0"})
        for celda in self.celdas:
            raiz.append(celda)
        ruta = SALIDA / archivo
        ET.indent(mxfile, space="  ")
        ruta.write_text(ET.tostring(mxfile, encoding="unicode"), encoding="utf-8")
        print("Creado:", ruta)


def casos_uso():
    d = Diagrama("Casos de uso")
    d.texto("Sistema de mantenimiento industrial - Industrias Jass", 330, 10, 540, 30, "text;html=1;fontSize=16;fontStyle=1;align=center;")
    actores = {
        "Administrador": d.caja("Administrador", 40, 110, 150, 44, ACTOR + "fillColor=#d5e8d4;strokeColor=#82b366;"),
        "Supervisor": d.caja("Supervisor", 40, 300, 150, 44, ACTOR + "fillColor=#fff2cc;strokeColor=#d6b656;"),
        "Técnico": d.caja("Técnico", 40, 500, 150, 44, ACTOR + "fillColor=#dae8fc;strokeColor=#6c8ebf;"),
    }
    borde = d.caja("", 280, 60, 620, 600, "rounded=0;dashed=1;fillColor=none;strokeColor=#666666;")
    casos = {
        "login": ("Iniciar sesión", 470, 80),
        "catalogos": ("Gestionar áreas, equipos,\ntécnicos y repuestos", 440, 165),
        "usuarios": ("Gestionar usuarios\ny permisos", 470, 270),
        "abrir": ("Abrir orden", 470, 355),
        "asignar": ("Asignar técnico activo", 450, 430),
        "reparar": ("Registrar reparación", 450, 505),
        "cerrar": ("Cerrar orden\ny consumir piezas", 450, 580),
        "repuestos": ("Consultar repuestos", 760, 355),
        "reportar": ("Reportar falla", 760, 430),
        "reportes": ("Ver reportes\ny auditoría", 740, 505),
    }
    ids = {k: d.caja(v[0], v[1], v[2], 200, 54, CASO) for k, v in casos.items()}
    d.flecha(actores["Administrador"], ids["login"])
    d.flecha(actores["Supervisor"], ids["login"])
    d.flecha(actores["Técnico"], ids["login"])
    for caso in ("catalogos", "usuarios", "abrir", "asignar", "reparar", "cerrar"):
        d.flecha(actores["Administrador"], ids[caso])
    for caso in ("abrir", "asignar", "reparar", "cerrar", "reportes"):
        d.flecha(actores["Supervisor"], ids[caso])
    for caso in ("reparar", "cerrar", "repuestos", "reportar"):
        d.flecha(actores["Técnico"], ids[caso])
    d.flecha(actores["Administrador"], ids["reportes"])
    d.guardar("01_casos_uso.drawio")


def modelo_datos():
    d = Diagrama("Modelo de datos")
    d.texto("Modelo de datos (7 tablas principales)", 330, 10, 520, 30, "text;html=1;fontSize=16;fontStyle=1;align=center;")
    tablas = {
        "areas": ("Areas", "IdArea (PK)\nNombre", 60, 80),
        "equipos": ("Equipos", "IdEquipo (PK)\nCodigo\nNombre · Estado\nIdArea (FK)", 330, 80),
        "tecnicos": ("Tecnicos", "IdTecnico (PK)\nCodigo (TEC-)\nNombre · Correo\nActivo", 620, 80),
        "ordenes": ("Ordenes", "IdOrden (PK)\nFolio (SEQUENCE)\nIdEquipo (FK)\nIdTecnico (FK)\nEstado · Prioridad", 330, 300),
        "intervenciones": ("Intervenciones", "IdIntervencion (PK)\nIdOrden (FK)\nIdTecnico (FK)\nFecha", 620, 300),
        "notas": ("IntervencionesNotas", "IdIntervencion (PK/FK)\nDiagnostico (cifrado)\nNotaTecnica (cifrado)", 900, 300),
        "repuestos": ("Repuestos", "IdRepuesto (PK)\nClave\nNombre\nExistencia · StockMinimo", 60, 300),
        "consumos": ("Consumos", "IdConsumo (PK)\nIdIntervencion (FK)\nIdRepuesto (FK)\nCantidad > 0", 620, 520),
        "usuarios": ("Usuarios y auditoria", "Usuarios: correo + hash\nAuditoria por entidad\nErrores", 60, 520),
    }
    ids = {}
    for clave, (titulo, campos, x, y) in tablas.items():
        valor = titulo + "\n" + campos
        ids[clave] = d.caja(valor, x, y, 215, 110, TABLA)
    d.flecha(ids["areas"], ids["equipos"], "1 a N")
    d.flecha(ids["equipos"], ids["ordenes"], "1 a N")
    d.flecha(ids["tecnicos"], ids["ordenes"], "atiende")
    d.flecha(ids["ordenes"], ids["intervenciones"], "1 a N")
    d.flecha(ids["intervenciones"], ids["notas"], "1 a 1")
    d.flecha(ids["intervenciones"], ids["consumos"], "1 a N")
    d.flecha(ids["repuestos"], ids["consumos"], "1 a N")
    d.flecha(ids["tecnicos"], ids["usuarios"], "ligado por correo")
    d.texto("Notas: una orden activa por equipo. El cierre exige intervencion documentada.", 60, 680, 900, 30)
    d.guardar("02_modelo_datos.drawio")


def estados_orden():
    d = Diagrama("Estados de la orden")
    d.texto("Flujo de la orden de trabajo", 330, 10, 520, 30, "text;html=1;fontSize=16;fontStyle=1;align=center;")
    inicio = d.caja("Inicio", 40, 190, 110, 44, AMARILLO)
    abierta = d.caja("Abierta\n(sin técnico)", 240, 170, 170, 80, AMARILLO)
    asignada = d.caja("Asignada\n(técnico activo)", 520, 170, 180, 80, AZUL)
    cerrada = d.caja("Cerrada\n(documentada)", 820, 170, 190, 80, VERDE)
    d.flecha(inicio, abierta, "reportar / abrir")
    d.flecha(abierta, asignada, "asignar")
    d.flecha(asignada, cerrada, "reparación + cierre")
    d.texto("Reglas: solo un tecnico por orden · cierre con diagnostico · stock nunca negativo", 150, 330, 880, 30)
    d.texto("Si falta stock al cerrar, se revierte todo y la orden sigue Asignada.", 150, 370, 880, 30)
    d.guardar("03_estados_orden.drawio")


def secuencia_stock():
    d = Diagrama("Secuencia: dos consumos a la vez")
    d.texto("Caso de aceptacion: stock = 3, dos tecnicos consumen 2", 250, 10, 700, 30, "text;html=1;fontSize=16;fontStyle=1;align=center;")
    actores = {
        "rosa": d.caja("Tecnico A\n(Lidia)", 60, 70, 170, 54, ACTOR + AZUL),
        "ivan": d.caja("Tecnico B\n(Alejandro)", 330, 70, 170, 54, ACTOR + AZUL),
        "bd": d.caja("Base de datos", 640, 70, 190, 54, ACTOR + VERDE),
    }
    mensajes = [
        ("rosa", "bd", "1. Cerrar orden consumiendo 2", 180),
        ("bd", "rosa", "2. Stock 3 - 2 = 1 · confirma", 240),
        ("ivan", "bd", "3. Cerrar otra orden consumiendo 2", 330),
        ("bd", "ivan", "4. Stock insuficiente · revierte todo", 400),
    ]
    for origen, destino, etiqueta, y in mensajes:
        d.texto(etiqueta, 190, y - 24, 440, 22)
        d.flecha(actores[origen], actores[destino], "")
    d.texto("Resultado final: stock = 1 · una orden cerrada y la otra sigue Asignada.", 130, 500, 760, 30)
    d.guardar("04_secuencia_stock.drawio")


def arquitectura():
    d = Diagrama("Arquitectura simple")
    d.texto("Arquitectura del proyecto (simple)", 330, 10, 520, 30, "text;html=1;fontSize=16;fontStyle=1;align=center;")
    nav = d.caja("Navegador\n(HTML + Tabler)", 60, 170, 200, 80, GRIS)
    flask = d.caja("app.py - Flask\nrutas, permisos y formularios", 360, 150, 260, 110, AZUL)
    demo = d.caja("SQLite demo\n(data/jass_demo.db)", 760, 80, 240, 80, AMARILLO)
    sql = d.caja("SQL Server 2022\nProyectoFInalDB · jass", 760, 280, 240, 80, VERDE)
    d.flecha(nav, flask, "peticiones")
    d.flecha(flask, demo, "modo demo")
    d.flecha(flask, sql, "modo oficial")
    d.texto("El mismo app.py cambia de base con JASS_BACKEND=sqlite o sqlserver en el archivo .env", 150, 430, 900, 30)
    d.guardar("05_arquitectura.drawio")


if __name__ == "__main__":
    casos_uso()
    modelo_datos()
    estados_orden()
    secuencia_stock()
    arquitectura()

