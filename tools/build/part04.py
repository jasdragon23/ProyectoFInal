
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
