from datetime import date
from flask import Blueprint, render_template, request
from app.auth import role_required
from app.services import reportes_service, catalogos_service, pacientes_service

direccion_bp = Blueprint("direccion", __name__)


@direccion_bp.route("/")
@role_required("direccion")
def dashboard():
    tasa = reportes_service.tasa_cancelacion()
    hoy = date.today()
    ingresos = reportes_service.ingresos_mensuales_servicios(hoy.year, hoy.month)
    cartera = reportes_service.cartera_pendiente()
    total_cartera = sum(float(c["total_pendiente"]) for c in cartera)
    return render_template("direccion/dashboard.html", tasa=tasa, ingresos=ingresos, hoy=hoy,
                           cartera=cartera, total_cartera=total_cartera)


@direccion_bp.route("/servicios")
@role_required("direccion")
def servicios():
    items = catalogos_service.listar_servicios()
    return render_template("direccion/servicios.html", items=items)


@direccion_bp.route("/especialidades")
@role_required("direccion")
def especialidades():
    items = catalogos_service.listar_especialidades()
    return render_template("direccion/especialidades.html", items=items)


@direccion_bp.route("/citas-paciente")
@role_required("direccion")
def citas_paciente():
    pacientes = pacientes_service.listar_pacientes()
    paciente_id = request.args.get("paciente_id") or None
    fecha_desde = request.args.get("fecha_desde") or None
    fecha_hasta = request.args.get("fecha_hasta") or None
    estado = request.args.get("estado") or None
    citas = []
    paciente = None
    if paciente_id:
        paciente = pacientes_service.obtener_paciente(paciente_id)
        citas = reportes_service.citas_por_paciente(paciente_id, fecha_desde, fecha_hasta, estado)
    return render_template("direccion/citas_paciente.html",
                           pacientes=pacientes, paciente=paciente, citas=citas,
                           paciente_id=paciente_id, fecha_desde=fecha_desde,
                           fecha_hasta=fecha_hasta, estado=estado)


@direccion_bp.route("/ingresos-servicios")
@role_required("direccion")
def ingresos_servicios():
    hoy = date.today()
    anio = request.args.get("anio", default=hoy.year, type=int)
    mes = request.args.get("mes", default=hoy.month, type=int)
    reporte = reportes_service.ingresos_mensuales_servicios(anio, mes)
    return render_template("direccion/ingresos_servicios.html", reporte=reporte)


@direccion_bp.route("/ocupacion-medicos")
@role_required("direccion")
def ocupacion_medicos():
    fecha_desde = request.args.get("fecha_desde") or None
    fecha_hasta = request.args.get("fecha_hasta") or None
    especialidad_id = request.args.get("especialidad_id") or None
    filas = reportes_service.ocupacion_medicos(fecha_desde, fecha_hasta, especialidad_id)
    return render_template("direccion/ocupacion_medicos.html", filas=filas,
                           fecha_desde=fecha_desde, fecha_hasta=fecha_hasta,
                           especialidad_id=especialidad_id,
                           especialidades=catalogos_service.listar_especialidades())


@direccion_bp.route("/servicios-solicitados")
@role_required("direccion")
def servicios_solicitados():
    fecha_desde = request.args.get("fecha_desde") or None
    fecha_hasta = request.args.get("fecha_hasta") or None
    limite = request.args.get("limite", default=10, type=int)
    filas = reportes_service.servicios_mas_solicitados(fecha_desde, fecha_hasta, limite)
    return render_template("direccion/servicios_solicitados.html", filas=filas,
                           fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, limite=limite)


@direccion_bp.route("/tasa-cancelacion")
@role_required("direccion")
def tasa_cancelacion():
    fecha_desde = request.args.get("fecha_desde") or None
    fecha_hasta = request.args.get("fecha_hasta") or None
    reporte = reportes_service.tasa_cancelacion(fecha_desde, fecha_hasta)
    return render_template("direccion/tasa_cancelacion.html", reporte=reporte,
                           fecha_desde=fecha_desde, fecha_hasta=fecha_hasta)
