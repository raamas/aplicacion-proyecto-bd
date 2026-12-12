"""Repositorio de reportes para dirección (pendiente de SQL)."""


def citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None):
    """Retorna citas de un paciente con filtros por fecha y estado.

    Args:
        paciente_id: identificador del paciente.
        fecha_desde: fecha inicial (YYYY-MM-DD, opcional).
        fecha_hasta: fecha final (YYYY-MM-DD, opcional).
        estado: estado de la cita (opcional).
    Returns:
        list[dict]: citas que cumplen los filtros.
    """
    pass


def ingresos_mensuales_servicios(anio, mes):
    """Calcula ingresos mensuales por servicios adicionales.

    Args:
        anio: año (int).
        mes: mes (1-12).
    Returns:
        dict: {'anio', 'mes', 'total', 'detalle': [{'servicio_nombre', 'cantidad', 'total'}]}.
    """
    pass


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None):
    """Calcula ocupación de médicos en un rango de fechas.

    Args:
        fecha_desde: fecha inicial (YYYY-MM-DD, opcional).
        fecha_hasta: fecha final (YYYY-MM-DD, opcional).
    Returns:
        list[dict]: por médico: medico_id, medico_nombre, total_citas,
        atendidas, canceladas, en_curso.
    """
    pass


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    """Retorna los servicios adicionales más solicitados.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
        limite: máximo de resultados.
    Returns:
        list[dict]: servicio_id, servicio_nombre, cantidad, total.
    """
    pass


def tasa_cancelacion(fecha_desde=None, fecha_hasta=None):
    """Calcula la tasa de cancelación de citas.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
    Returns:
        dict: total_citas, canceladas, tasa_porcentaje.
    """
    pass
