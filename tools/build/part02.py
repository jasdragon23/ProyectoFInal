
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
