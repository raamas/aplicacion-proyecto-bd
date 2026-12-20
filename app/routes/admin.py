from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.auth import role_required
from app.services import catalogos_service, medicos_service

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@role_required("administrador")
def dashboard():
    return render_template("admin/dashboard.html")


# ---------- helpers ----------
def _redir_list(entity):
    return redirect(url_for(f"admin.{entity}_list"))


def _report(errores):
    for e in errores:
        flash(e, "danger")


def _lista_form(nombre_campo):
    """Lee un input de texto libre (un valor por linea o separados por coma)."""
    crudo = request.form.get(nombre_campo, "")
    return [x.strip() for x in crudo.replace("\r\n", ",").split(",") if x.strip()]


# ---------- Especialidades ----------
@admin_bp.route("/especialidades")
@role_required("administrador")
def especialidades_list():
    items = catalogos_service.listar_especialidades()
    return render_template("admin/especialidades_list.html", items=items)


@admin_bp.route("/especialidades/nuevo", methods=["GET", "POST"])
@admin_bp.route("/especialidades/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def especialidad_form(item_id=None):
    item = catalogos_service.obtener_especialidad(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "codigo": request.form.get("codigo", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
        }
        res = catalogos_service.guardar_especialidad(data, item_id)
        if res["ok"]:
            flash("Especialidad guardada.", "success")
            return _redir_list("especialidades")
        _report(res["errores"])
        item = data
    return render_template("admin/especialidad_form.html", item=item, item_id=item_id)


@admin_bp.route("/especialidades/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def especialidad_eliminar(item_id):
    res = catalogos_service.eliminar_especialidad(item_id)
    if res["ok"]:
        flash("Especialidad eliminada.", "success")
    else:
        _report(res["errores"])
    return _redir_list("especialidades")


# ---------- Aseguradoras ----------
@admin_bp.route("/aseguradoras")
@role_required("administrador")
def aseguradoras_list():
    items = catalogos_service.listar_aseguradoras()
    return render_template("admin/aseguradoras_list.html", items=items)


@admin_bp.route("/aseguradoras/nuevo", methods=["GET", "POST"])
@admin_bp.route("/aseguradoras/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def aseguradora_form(item_id=None):
    item = catalogos_service.obtener_aseguradora(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "codigo": request.form.get("codigo", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
        }
        res = catalogos_service.guardar_aseguradora(data, item_id)
        if res["ok"]:
            flash("Aseguradora guardada.", "success")
            return _redir_list("aseguradoras")
        _report(res["errores"])
        item = data
    return render_template("admin/aseguradora_form.html", item=item, item_id=item_id)


@admin_bp.route("/aseguradoras/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def aseguradora_eliminar(item_id):
    res = catalogos_service.eliminar_aseguradora(item_id)
    if res["ok"]:
        flash("Aseguradora eliminada.", "success")
    else:
        _report(res["errores"])
    return _redir_list("aseguradoras")


# ---------- Convenios (empresa + vigencia + beneficios) ----------
@admin_bp.route("/convenios")
@role_required("administrador")
def convenios_list():
    items = catalogos_service.listar_convenios()
    return render_template("admin/convenios_list.html", items=items)


@admin_bp.route("/convenios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/convenios/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def convenio_form(item_id=None):
    item = catalogos_service.obtener_convenio(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "codigo": request.form.get("codigo", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
            "nit_empresa": request.form.get("nit_empresa", "").strip(),
            "fecha_inicio": request.form.get("fecha_inicio", "").strip(),
            "fecha_fin": request.form.get("fecha_fin", "").strip(),
            # Tablas multivaluadas: convenio_beneficio y empresa_telefono.
            "beneficios": _lista_form("beneficios"),
            "telefonos": _lista_form("telefonos"),
        }
        res = catalogos_service.guardar_convenio(data, item_id)
        if res["ok"]:
            flash("Convenio guardado.", "success")
            return _redir_list("convenios")
        _report(res["errores"])
        item = data
    return render_template("admin/convenio_form.html", item=item, item_id=item_id)


@admin_bp.route("/convenios/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def convenio_eliminar(item_id):
    res = catalogos_service.eliminar_convenio(item_id)
    if res["ok"]:
        flash("Convenio eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("convenios")


# ---------- Descuentos (convenio + tipo de consulta) ----------
@admin_bp.route("/descuentos")
@role_required("administrador")
def descuentos_list():
    items = catalogos_service.listar_descuentos()
    return render_template("admin/descuentos_list.html", items=items)


@admin_bp.route("/descuentos/nuevo", methods=["GET", "POST"])
@admin_bp.route("/descuentos/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def descuento_form(item_id=None):
    item = catalogos_service.obtener_descuento(item_id) if item_id else {}
    convenios = catalogos_service.listar_convenios()
    tipos = catalogos_service.listar_tarifas()
    if request.method == "POST":
        data = {
            "codigo_convenio": request.form.get("codigo_convenio", "").strip(),
            "codigo_tipo": request.form.get("codigo_tipo", "").strip(),
            "porcentaje": request.form.get("porcentaje", 0),
        }
        res = catalogos_service.guardar_descuento(data, item_id)
        if res["ok"]:
            flash("Descuento guardado.", "success")
            return _redir_list("descuentos")
        _report(res["errores"])
        item = data
    return render_template("admin/descuento_form.html", item=item, item_id=item_id,
                           convenios=convenios, tipos=tipos)


@admin_bp.route("/descuentos/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def descuento_eliminar(item_id):
    res = catalogos_service.eliminar_descuento(item_id)
    if res["ok"]:
        flash("Descuento eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("descuentos")


# ---------- Servicios ----------
@admin_bp.route("/servicios")
@role_required("administrador")
def servicios_list():
    items = catalogos_service.listar_servicios()
    return render_template("admin/servicios_list.html", items=items)


@admin_bp.route("/servicios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/servicios/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def servicio_form(item_id=None):
    item = catalogos_service.obtener_servicio(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "codigo": request.form.get("codigo", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
            "costo": request.form.get("costo", 0),
        }
        res = catalogos_service.guardar_servicio(data, item_id)
        if res["ok"]:
            flash("Servicio guardado.", "success")
            return _redir_list("servicios")
        _report(res["errores"])
        item = data
    return render_template("admin/servicio_form.html", item=item, item_id=item_id)


@admin_bp.route("/servicios/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def servicio_eliminar(item_id):
    res = catalogos_service.eliminar_servicio(item_id)
    if res["ok"]:
        flash("Servicio eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("servicios")


# ---------- Tipos de consulta (antes "tarifas") ----------
@admin_bp.route("/tarifas")
@role_required("administrador")
def tarifas_list():
    items = catalogos_service.listar_tarifas()
    return render_template("admin/tarifas_list.html", items=items)


@admin_bp.route("/tarifas/nuevo", methods=["GET", "POST"])
@admin_bp.route("/tarifas/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def tarifa_form(item_id=None):
    item = catalogos_service.obtener_tarifa(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "codigo": request.form.get("codigo", "").strip(),
            # El formulario envia el nombre en `tipo_consulta`; se acepta tambien
            # `nombre` para no depender del nombre del input.
            "nombre": request.form.get("tipo_consulta") or request.form.get("nombre", ""),
            "costo": request.form.get("costo", 0),
            "duracion_minutos": request.form.get("duracion_minutos", 20),
        }
        res = catalogos_service.guardar_tarifa(data, item_id)
        if res["ok"]:
            flash("Tipo de consulta guardado.", "success")
            return _redir_list("tarifas")
        _report(res["errores"])
        item = data
    return render_template("admin/tarifa_form.html", item=item, item_id=item_id)


@admin_bp.route("/tarifas/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def tarifa_eliminar(item_id):
    res = catalogos_service.eliminar_tarifa(item_id)
    if res["ok"]:
        flash("Tipo de consulta eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("tarifas")


# ---------- Médicos ----------
@admin_bp.route("/medicos")
@role_required("administrador")
def medicos_list():
    items = medicos_service.listar_medicos()
    return render_template("admin/medicos_list.html", items=items)


@admin_bp.route("/medicos/nuevo", methods=["GET", "POST"])
@admin_bp.route("/medicos/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def medico_form(item_id=None):
    item = medicos_service.obtener_medico(item_id) if item_id else {}
    especialidades = catalogos_service.listar_especialidades()
    medicos = medicos_service.listar_medicos()
    if request.method == "POST":
        data = {
            "identificacion": request.form.get("identificacion", "").strip(),
            "nombre": request.form.get("nombre", "").strip(),
            "apellido": request.form.get("apellido", "").strip(),
            "registro_medico": request.form.get("registro_medico", "").strip(),
            "id_supervisor": request.form.get("id_supervisor", "").strip() or None,
            "especialidades": [c for c in request.form.getlist("especialidades") if c],
            "telefono": request.form.get("telefono", "").strip(),
        }
        res = medicos_service.guardar_medico(data, item_id)
        if res["ok"]:
            flash("Médico guardado.", "success")
            return _redir_list("medicos")
        _report(res["errores"])
        item = dict(data, especialidades_codigos=data["especialidades"])
    return render_template("admin/medico_form.html", item=item, item_id=item_id,
                           especialidades=especialidades, medicos=medicos)


@admin_bp.route("/medicos/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def medico_eliminar(item_id):
    res = medicos_service.eliminar_medico(item_id)
    if res["ok"]:
        flash("Médico eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("medicos")


# ---------- Horarios (PK compuesta id_medico + consecutivo) ----------
@admin_bp.route("/horarios")
@role_required("administrador")
def horarios_list():
    medico_id = request.args.get("medico_id") or None
    items = medicos_service.listar_horarios(medico_id)
    medicos = medicos_service.listar_medicos()
    return render_template("admin/horarios_list.html", items=items, medicos=medicos, medico_id=medico_id)


@admin_bp.route("/horarios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/horarios/<item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def horario_form(item_id=None):
    item = medicos_service.obtener_horario(item_id) if item_id else {}
    medicos = medicos_service.listar_medicos()
    if request.method == "POST":
        data = {
            "medico_id": request.form.get("medico_id"),
            "dia_semana": request.form.get("dia_semana"),
            "hora_inicio": request.form.get("hora_inicio"),
            "hora_fin": request.form.get("hora_fin"),
        }
        res = medicos_service.guardar_horario(data, item_id)
        if res["ok"]:
            flash("Horario guardado.", "success")
            return _redir_list("horarios")
        _report(res["errores"])
        item = data
    return render_template("admin/horario_form.html", item=item, item_id=item_id, medicos=medicos)


@admin_bp.route("/horarios/<item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def horario_eliminar(item_id):
    res = medicos_service.eliminar_horario(item_id)
    if res["ok"]:
        flash("Horario eliminado.", "success")
    else:
        _report(res["errores"])
    return _redir_list("horarios")
