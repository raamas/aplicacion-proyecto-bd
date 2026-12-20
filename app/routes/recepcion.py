from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.auth import role_required
from app.services import pacientes_service, citas_service, facturacion_service, catalogos_service
from app.repo_provider import repo

recepcion_bp = Blueprint("recepcion", __name__)


@recepcion_bp.route("/")
@role_required("recepcionista")
def dashboard():
    hoy = date.today().isoformat()
    citas_hoy = citas_service.listar_citas({"fecha": hoy})
    resumen = citas_service.resumen_del_dia(hoy)
    return render_template("recepcion/dashboard.html", citas_hoy=citas_hoy, hoy=hoy, resumen=resumen)


# --- Pacientes ---

@recepcion_bp.route("/pacientes")
@role_required("recepcionista")
def pacientes_list():
    q = request.args.get("q", "").strip()
    pacientes = pacientes_service.listar_pacientes()
    if q:
        ql = q.lower()
        pacientes = [p for p in pacientes if ql in str(p.get("identificacion", "")).lower()
                     or ql in str(p.get("nombre", "")).lower()
                     or ql in str(p.get("apellido", "")).lower()]
    return render_template("recepcion/pacientes_list.html", pacientes=pacientes, q=q)


@recepcion_bp.route("/pacientes/nuevo", methods=["GET", "POST"])
@role_required("recepcionista")
def paciente_nuevo():
    aseguradoras = catalogos_service.listar_aseguradoras()
    convenios = catalogos_service.listar_convenios()
    if request.method == "POST":
        data = _paciente_form()
        res = pacientes_service.crear_paciente(data)
        if res["ok"]:
            flash("Paciente registrado correctamente.", "success")
            return redirect(url_for("recepcion.pacientes_list"))
        for e in res["errores"]:
            flash(e, "danger")
        return render_template("recepcion/paciente_form.html", paciente=data,
                               aseguradoras=aseguradoras, convenios=convenios, modo="nuevo")
    return render_template("recepcion/paciente_form.html", paciente={},
                           aseguradoras=aseguradoras, convenios=convenios, modo="nuevo")


@recepcion_bp.route("/pacientes/<paciente_id>/editar", methods=["GET", "POST"])
@role_required("recepcionista")
def paciente_editar(paciente_id):
    paciente = pacientes_service.obtener_paciente(paciente_id)
    aseguradoras = catalogos_service.listar_aseguradoras()
    convenios = catalogos_service.listar_convenios()
    if not paciente:
        flash("Paciente no encontrado.", "warning")
        return redirect(url_for("recepcion.pacientes_list"))
    if request.method == "POST":
        data = _paciente_form()
        res = pacientes_service.actualizar_paciente(paciente_id, data)
        if res["ok"]:
            flash("Paciente actualizado.", "success")
            return redirect(url_for("recepcion.pacientes_list"))
        for e in res["errores"]:
            flash(e, "danger")
        data["id"] = paciente_id
        return render_template("recepcion/paciente_form.html", paciente=data,
                               aseguradoras=aseguradoras, convenios=convenios, modo="editar")
    return render_template("recepcion/paciente_form.html", paciente=paciente,
                           aseguradoras=aseguradoras, convenios=convenios, modo="editar")


def _paciente_form():
    """Campos de `paciente` + subtipos del esquema salud_vital.sql.

    No se envian correo ni activo: esa columna no existe en el modelo.
    """
    return {
        "identificacion": request.form.get("identificacion", "").strip(),
        "nombre": request.form.get("nombre", "").strip(),
        "apellido": request.form.get("apellido", "").strip(),
        "fecha_nacimiento": request.form.get("fecha_nacimiento", "").strip() or None,
        "calle": request.form.get("calle", "").strip(),
        "barrio": request.form.get("barrio", "").strip(),
        "ciudad": request.form.get("ciudad", "").strip(),
        "categoria": request.form.get("categoria", "").strip().lower(),
        "id_codeudor": request.form.get("id_codeudor", "").strip() or None,
        "telefono": request.form.get("telefono", "").strip(),
        "aseguradora_id": request.form.get("aseguradora_id", "").strip() or None,
        "numero_afiliacion": request.form.get("numero_afiliacion", "").strip() or None,
        "codigo_convenio": request.form.get("codigo_convenio", "").strip() or None,
        "codigo_carnet": request.form.get("codigo_carnet", "").strip() or None,
    }


# --- Disponibilidad de médicos ---

@recepcion_bp.route("/disponibilidad")
@role_required("recepcionista")
def disponibilidad():
    especialidades = catalogos_service.listar_especialidades()
    especialidad_id = request.args.get("especialidad_id") or None
    fecha = request.args.get("fecha", "")
    hora = request.args.get("hora", "")
    medicos = []
    buscado = False
    if especialidad_id and fecha and hora:
        medicos = citas_service.listar_medicos_disponibles(especialidad_id, fecha, hora)
        buscado = True
    return render_template("recepcion/disponibilidad.html",
                           especialidades=especialidades,
                           especialidad_id=especialidad_id,
                           fecha=fecha, hora=hora, medicos=medicos, buscado=buscado)


# --- Citas / consultas ---

@recepcion_bp.route("/citas")
@role_required("recepcionista")
def citas_list():
    filtros = {
        "fecha": request.args.get("fecha") or None,
        "estado": request.args.get("estado") or None,
        "paciente_id": request.args.get("paciente_id") or None,
        "medico_id": request.args.get("medico_id") or None,
    }
    filtros = {k: v for k, v in filtros.items() if v}
    citas = citas_service.listar_citas(filtros)
    medicos = repo("medicos").listar_medicos()
    return render_template("recepcion/citas_list.html", citas=citas, filtros=filtros, medicos=medicos)


@recepcion_bp.route("/citas/agendar", methods=["GET", "POST"])
@role_required("recepcionista")
def cita_agendar():
    pacientes = pacientes_service.listar_pacientes()
    medicos = repo("medicos").listar_medicos()
    tipos_consulta = facturacion_service.listar_tarifas()
    if request.method == "POST":
        data = _cita_form()
        res = citas_service.agendar_cita(data)
        if res["ok"]:
            flash("Cita agendada correctamente.", "success")
            return redirect(url_for("recepcion.citas_list"))
        for e in res["errores"]:
            flash(e, "danger")
        return render_template("recepcion/cita_form.html", cita=data, pacientes=pacientes,
                               medicos=medicos, tipos_consulta=tipos_consulta, modo="agendar")
    cita = {"fecha": date.today().isoformat()}
    return render_template("recepcion/cita_form.html", cita=cita, pacientes=pacientes,
                           medicos=medicos, tipos_consulta=tipos_consulta, modo="agendar")


@recepcion_bp.route("/citas/turno", methods=["GET", "POST"])
@role_required("recepcionista")
def cita_turno():
    pacientes = pacientes_service.listar_pacientes()
    medicos = repo("medicos").listar_medicos()
    tipos_consulta = facturacion_service.listar_tarifas()
    if request.method == "POST":
        data = _cita_form()
        res = citas_service.asignar_turno(data)
        if res["ok"]:
            flash("Turno asignado. La consulta quedó EN CURSO.", "success")
            return redirect(url_for("recepcion.citas_list"))
        for e in res["errores"]:
            flash(e, "danger")
        return render_template("recepcion/cita_form.html", cita=data, pacientes=pacientes,
                               medicos=medicos, tipos_consulta=tipos_consulta, modo="turno")
    cita = {"fecha": date.today().isoformat()}
    return render_template("recepcion/cita_form.html", cita=cita, pacientes=pacientes,
                           medicos=medicos, tipos_consulta=tipos_consulta, modo="turno")


def _cita_form():
    """`motivo` no existe en el esquema salud_vital.sql, por eso no se recoge."""
    return {
        "paciente_id": request.form.get("paciente_id"),
        "medico_id": request.form.get("medico_id"),
        "fecha": request.form.get("fecha", "").strip(),
        "hora": request.form.get("hora", "").strip(),
        "tipo_consulta": request.form.get("tipo_consulta", "").strip(),
    }


@recepcion_bp.route("/citas/<int:cita_id>/cancelar", methods=["POST"])
@role_required("recepcionista")
def cita_cancelar(cita_id):
    res = citas_service.cancelar_cita(cita_id)
    if res["ok"]:
        flash("Cita cancelada.", "success")
    else:
        for e in res["errores"]:
            flash(e, "danger")
    return redirect(url_for("recepcion.citas_list"))


@recepcion_bp.route("/citas/<int:cita_id>/llegada", methods=["POST"])
@role_required("recepcionista")
def cita_llegada(cita_id):
    res = citas_service.registrar_llegada(cita_id)
    if res["ok"]:
        flash("Llegada registrada. La consulta está en curso.", "success")
    else:
        for e in res["errores"]:
            flash(e, "danger")
    return redirect(url_for("recepcion.citas_list"))


@recepcion_bp.route("/citas/<int:cita_id>/atendida", methods=["POST"])
@role_required("recepcionista")
def cita_atendida(cita_id):
    res = citas_service.marcar_atendida(cita_id)
    if res["ok"]:
        flash("Consulta marcada como atendida.", "success")
    else:
        for e in res["errores"]:
            flash(e, "danger")
    return redirect(url_for("recepcion.citas_list"))


# --- Costos y descuentos / cálculo ---

@recepcion_bp.route("/costos")
@role_required("recepcionista")
def costos():
    datos = facturacion_service.consultar_costos_descuentos()
    return render_template("recepcion/costos.html", **datos)


@recepcion_bp.route("/cotizar", methods=["GET", "POST"])
@role_required("recepcionista")
def cotizar():
    tipos_consulta = facturacion_service.listar_tarifas()
    resultado = None
    identificacion = ""
    tipo_consulta = tipos_consulta[0]["codigo"] if tipos_consulta else ""
    if request.method == "POST":
        identificacion = request.form.get("identificacion", "").strip()
        tipo_consulta = request.form.get("tipo_consulta", "").strip()
        resultado = facturacion_service.calcular_total(identificacion, tipo_consulta)
        if not resultado["ok"]:
            for e in resultado["errores"]:
                flash(e, "danger")
    return render_template("recepcion/cotizar.html", resultado=resultado,
                           identificacion=identificacion, tipo_consulta=tipo_consulta,
                           tipos_consulta=tipos_consulta)


# --- Facturación / cargos / deudas ---

@recepcion_bp.route("/facturacion")
@role_required("recepcionista")
def facturacion():
    facturas = facturacion_service.listar_facturas()
    citas = citas_service.listar_citas()
    candidatas = [c for c in citas if c.get("estado") in ("atendida", "en_curso")]
    return render_template("recepcion/facturacion.html", facturas=facturas, citas=candidatas)


@recepcion_bp.route("/facturacion/generar", methods=["POST"])
@role_required("recepcionista")
def factura_generar():
    cita_id = request.form.get("cita_id")
    if not str(cita_id or "").isdigit():
        flash("Seleccione una consulta válida.", "danger")
        return redirect(url_for("recepcion.facturacion"))
    res = facturacion_service.generar_factura(cita_id)
    if res["ok"]:
        flash("Factura generada correctamente.", "success")
        return redirect(url_for("recepcion.factura_detalle", factura_id=res["factura"]["id"]))
    for e in res["errores"]:
        flash(e, "danger")
    return redirect(url_for("recepcion.facturacion"))


@recepcion_bp.route("/facturacion/<int:factura_id>")
@role_required("recepcionista")
def factura_detalle(factura_id):
    factura = facturacion_service.obtener_factura(factura_id)
    if not factura:
        flash("Factura no encontrada.", "warning")
        return redirect(url_for("recepcion.facturacion"))
    return render_template("recepcion/factura_detalle.html", factura=factura)


@recepcion_bp.route("/citas/<int:cita_id>/cargos", methods=["GET", "POST"])
@role_required("recepcionista")
def cita_cargos(cita_id):
    cita = citas_service.obtener_cita(cita_id)
    if not cita:
        flash("Cita no encontrada.", "warning")
        return redirect(url_for("recepcion.citas_list"))
    servicios = catalogos_service.listar_servicios()
    if request.method == "POST":
        servicio_id = request.form.get("servicio_id")
        cantidad = request.form.get("cantidad", 1)
        res = facturacion_service.agregar_cargo_cita(cita_id, servicio_id, cantidad)
        if res["ok"]:
            flash("Servicio agregado a la consulta.", "success")
        else:
            for e in res["errores"]:
                flash(e, "danger")
        return redirect(url_for("recepcion.cita_cargos", cita_id=cita_id))
    cargos = facturacion_service.listar_cargos_cita(cita_id)
    factura = repo("facturacion").obtener_factura_por_cita(cita_id)
    return render_template("recepcion/cargos.html", cita=cita, servicios=servicios,
                           cargos=cargos, factura=factura)


@recepcion_bp.route("/deudas", methods=["GET", "POST"])
@role_required("recepcionista")
def deudas():
    facturas = facturacion_service.listar_facturas()
    if request.method == "POST":
        if request.form.get("accion") == "pagar":
            res = facturacion_service.marcar_deuda_pagada(request.form.get("factura_id"))
            mensaje = "Deuda marcada como pagada."
        else:
            res = facturacion_service.registrar_deuda(
                factura_id=request.form.get("factura_id"),
                monto=request.form.get("monto"),
                fecha=request.form.get("fecha") or None,
            )
            mensaje = "Deuda registrada."
        if res["ok"]:
            flash(mensaje, "success")
            return redirect(url_for("recepcion.deudas"))
        for e in res["errores"]:
            flash(e, "danger")
    paciente_id = request.args.get("paciente_id") or None
    deudas_list = facturacion_service.listar_deudas(paciente_id=paciente_id)
    pacientes = pacientes_service.listar_pacientes()
    # Las facturas sin deuda registrada son las que se pueden cobrar después.
    con_deuda = {d["factura_id"] for d in facturacion_service.listar_deudas()}
    facturillas = [f for f in facturas if f["id"] not in con_deuda]
    return render_template("recepcion/deudas.html", deudas=deudas_list, pacientes=pacientes,
                           facturas=facturillas, paciente_id_filtro=paciente_id)
