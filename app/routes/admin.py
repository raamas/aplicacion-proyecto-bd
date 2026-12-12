from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.auth import role_required
from app.services import catalogos_service, medicos_service

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@role_required("administrador")
def dashboard():
    return render_template("admin/dashboard.html")


# ---------- helpers ----------
def _bool(name):
    return request.form.get(name) == "on"


def _redir_list(entity):
    return redirect(url_for(f"admin.{entity}_list"))


# ---------- Especialidades ----------
@admin_bp.route("/especialidades")
@role_required("administrador")
def especialidades_list():
    items = catalogos_service.listar_especialidades()
    return render_template("admin/especialidades_list.html", items=items)


@admin_bp.route("/especialidades/nuevo", methods=["GET", "POST"])
@admin_bp.route("/especialidades/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def especialidad_form(item_id=None):
    item = catalogos_service.obtener_especialidad(item_id) if item_id else {}
    if request.method == "POST":
        data = {"nombre": request.form.get("nombre", "").strip(),
                "descripcion": request.form.get("descripcion", "").strip(),
                "activa": _bool("activa")}
        res = catalogos_service.guardar_especialidad(data, item_id)
        if res["ok"]:
            flash("Especialidad guardada.", "success")
            return _redir_list("especialidades")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/especialidad_form.html", item=item, item_id=item_id)


@admin_bp.route("/especialidades/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def especialidad_eliminar(item_id):
    catalogos_service.eliminar_especialidad(item_id)
    flash("Especialidad eliminada.", "success")
    return _redir_list("especialidades")


# ---------- Aseguradoras ----------
@admin_bp.route("/aseguradoras")
@role_required("administrador")
def aseguradoras_list():
    items = catalogos_service.listar_aseguradoras()
    return render_template("admin/aseguradoras_list.html", items=items)


@admin_bp.route("/aseguradoras/nuevo", methods=["GET", "POST"])
@admin_bp.route("/aseguradoras/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def aseguradora_form(item_id=None):
    item = catalogos_service.obtener_aseguradora(item_id) if item_id else {}
    if request.method == "POST":
        data = {"nombre": request.form.get("nombre", "").strip(),
                "telefono": request.form.get("telefono", "").strip(),
                "activa": _bool("activa")}
        res = catalogos_service.guardar_aseguradora(data, item_id)
        if res["ok"]:
            flash("Aseguradora guardada.", "success")
            return _redir_list("aseguradoras")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/aseguradora_form.html", item=item, item_id=item_id)


@admin_bp.route("/aseguradoras/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def aseguradora_eliminar(item_id):
    catalogos_service.eliminar_aseguradora(item_id)
    flash("Aseguradora eliminada.", "success")
    return _redir_list("aseguradoras")


# ---------- Convenios ----------
@admin_bp.route("/convenios")
@role_required("administrador")
def convenios_list():
    items = catalogos_service.listar_convenios()
    return render_template("admin/convenios_list.html", items=items)


@admin_bp.route("/convenios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/convenios/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def convenio_form(item_id=None):
    item = catalogos_service.obtener_convenio(item_id) if item_id else {}
    aseguradoras = catalogos_service.listar_aseguradoras()
    if request.method == "POST":
        data = {
            "nombre": request.form.get("nombre", "").strip(),
            "aseguradora_id": int(request.form["aseguradora_id"]) if request.form.get("aseguradora_id") else None,
            "descuento_porcentaje": request.form.get("descuento_porcentaje", 0),
            "condiciones": request.form.get("condiciones", "").strip(),
            "activo": _bool("activo"),
        }
        res = catalogos_service.guardar_convenio(data, item_id)
        if res["ok"]:
            flash("Convenio guardado.", "success")
            return _redir_list("convenios")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/convenio_form.html", item=item, item_id=item_id, aseguradoras=aseguradoras)


@admin_bp.route("/convenios/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def convenio_eliminar(item_id):
    catalogos_service.eliminar_convenio(item_id)
    flash("Convenio eliminado.", "success")
    return _redir_list("convenios")


# ---------- Descuentos / Beneficios ----------
@admin_bp.route("/descuentos")
@role_required("administrador")
def descuentos_list():
    items = catalogos_service.listar_descuentos()
    return render_template("admin/descuentos_list.html", items=items)


@admin_bp.route("/descuentos/nuevo", methods=["GET", "POST"])
@admin_bp.route("/descuentos/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def descuento_form(item_id=None):
    item = catalogos_service.obtener_descuento(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "nombre": request.form.get("nombre", "").strip(),
            "porcentaje": request.form.get("porcentaje", 0),
            "categoria_aplicable": request.form.get("categoria_aplicable", ""),
            "activo": _bool("activo"),
        }
        res = catalogos_service.guardar_descuento(data, item_id)
        if res["ok"]:
            flash("Descuento/beneficio guardado.", "success")
            return _redir_list("descuentos")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/descuento_form.html", item=item, item_id=item_id)


@admin_bp.route("/descuentos/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def descuento_eliminar(item_id):
    catalogos_service.eliminar_descuento(item_id)
    flash("Descuento eliminado.", "success")
    return _redir_list("descuentos")


# ---------- Servicios ----------
@admin_bp.route("/servicios")
@role_required("administrador")
def servicios_list():
    items = catalogos_service.listar_servicios()
    return render_template("admin/servicios_list.html", items=items)


@admin_bp.route("/servicios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/servicios/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def servicio_form(item_id=None):
    item = catalogos_service.obtener_servicio(item_id) if item_id else {}
    if request.method == "POST":
        data = {"nombre": request.form.get("nombre", "").strip(),
                "costo": request.form.get("costo", 0),
                "activo": _bool("activo")}
        res = catalogos_service.guardar_servicio(data, item_id)
        if res["ok"]:
            flash("Servicio guardado.", "success")
            return _redir_list("servicios")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/servicio_form.html", item=item, item_id=item_id)


@admin_bp.route("/servicios/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def servicio_eliminar(item_id):
    catalogos_service.eliminar_servicio(item_id)
    flash("Servicio eliminado.", "success")
    return _redir_list("servicios")


# ---------- Tarifas ----------
@admin_bp.route("/tarifas")
@role_required("administrador")
def tarifas_list():
    items = catalogos_service.listar_tarifas()
    return render_template("admin/tarifas_list.html", items=items)


@admin_bp.route("/tarifas/nuevo", methods=["GET", "POST"])
@admin_bp.route("/tarifas/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def tarifa_form(item_id=None):
    item = catalogos_service.obtener_tarifa(item_id) if item_id else {}
    if request.method == "POST":
        data = {
            "tipo_consulta": request.form.get("tipo_consulta", "").strip(),
            "categoria_paciente": request.form.get("categoria_paciente", ""),
            "costo": request.form.get("costo", 0),
            "descripcion": request.form.get("descripcion", "").strip(),
        }
        res = catalogos_service.guardar_tarifa(data, item_id)
        if res["ok"]:
            flash("Tarifa guardada.", "success")
            return _redir_list("tarifas")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/tarifa_form.html", item=item, item_id=item_id)


@admin_bp.route("/tarifas/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def tarifa_eliminar(item_id):
    catalogos_service.eliminar_tarifa(item_id)
    flash("Tarifa eliminada.", "success")
    return _redir_list("tarifas")


# ---------- Médicos ----------
@admin_bp.route("/medicos")
@role_required("administrador")
def medicos_list():
    items = medicos_service.listar_medicos()
    return render_template("admin/medicos_list.html", items=items)


@admin_bp.route("/medicos/nuevo", methods=["GET", "POST"])
@admin_bp.route("/medicos/<int:item_id>/editar", methods=["GET", "POST"])
@role_required("administrador")
def medico_form(item_id=None):
    item = medicos_service.obtener_medico(item_id) if item_id else {}
    especialidades = catalogos_service.listar_especialidades()
    if request.method == "POST":
        data = {
            "nombre": request.form.get("nombre", "").strip(),
            "apellido": request.form.get("apellido", "").strip(),
            "especialidad_id": request.form.get("especialidad_id"),
            "activo": _bool("activo"),
        }
        res = medicos_service.guardar_medico(data, item_id)
        if res["ok"]:
            flash("Médico guardado.", "success")
            return _redir_list("medicos")
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/medico_form.html", item=item, item_id=item_id, especialidades=especialidades)


@admin_bp.route("/medicos/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def medico_eliminar(item_id):
    medicos_service.eliminar_medico(item_id)
    flash("Médico eliminado.", "success")
    return _redir_list("medicos")


# ---------- Horarios ----------
@admin_bp.route("/horarios")
@role_required("administrador")
def horarios_list():
    medico_id = request.args.get("medico_id", type=int)
    items = medicos_service.listar_horarios(medico_id)
    medicos = medicos_service.listar_medicos()
    return render_template("admin/horarios_list.html", items=items, medicos=medicos, medico_id=medico_id)


@admin_bp.route("/horarios/nuevo", methods=["GET", "POST"])
@admin_bp.route("/horarios/<int:item_id>/editar", methods=["GET", "POST"])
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
        for e in res["errores"]:
            flash(e, "danger")
        item = data
    return render_template("admin/horario_form.html", item=item, item_id=item_id, medicos=medicos)
 

@admin_bp.route("/horarios/<int:item_id>/eliminar", methods=["POST"])
@role_required("administrador")
def horario_eliminar(item_id):
    medicos_service.eliminar_horario(item_id)
    flash("Horario eliminado.", "success")
    return _redir_list("horarios")
