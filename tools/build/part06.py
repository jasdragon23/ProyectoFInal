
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
