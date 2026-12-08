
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
