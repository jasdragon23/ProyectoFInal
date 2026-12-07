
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
