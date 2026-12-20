"""Lógica de negocio para reportes de dirección."""
from app.repo_provider import repo


def citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None):
    return repo("reportes").citas_por_paciente(paciente_id, fecha_desde, fecha_hasta, estado)


def ingresos_mensuales_servicios(anio, mes):
    return repo("reportes").ingresos_mensuales_servicios(anio, mes)


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None, especialidad_id=None):
    return repo("reportes").ocupacion_medicos(fecha_desde, fecha_hasta, especialidad_id)


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    return repo("reportes").servicios_mas_solicitados(fecha_desde, fecha_hasta, limite)


def tasa_cancelacion(fecha_desde=None, fecha_hasta=None):
    return repo("reportes").tasa_cancelacion(fecha_desde, fecha_hasta)


def cartera_pendiente():
    """Cartera por paciente (deudas PENDIENTES)."""
    return repo("reportes").cartera_pendiente()
