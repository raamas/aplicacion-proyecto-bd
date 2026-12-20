"""Repositorio de reportes para dirección (implementación SQL).

Los agregados (SUM, COUNT, ROUND, FILTER) se calculan en PostgreSQL: la red
solo transporta el resultado ya consolidado. Los filtros opcionales de fecha
se resuelven con ``(%s::date IS NULL OR ... )`` para poder reutilizar la misma
sentencia con o sin rango, siempre con parámetros enlazados.
"""

from app.repositories._helpers import consultar_todos, consultar_uno
from app.repositories.citas_repo import listar_citas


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
    filtros = {"paciente_id": paciente_id}
    if fecha_desde:
        filtros["fecha_desde"] = fecha_desde
    if fecha_hasta:
        filtros["fecha_hasta"] = fecha_hasta
    if estado:
        filtros["estado"] = estado
    return listar_citas(filtros)


def ingresos_mensuales_servicios(anio, mes):
    """Calcula ingresos mensuales por servicios adicionales.

    Args:
        anio: año (int).
        mes: mes (1-12).
    Returns:
        dict: {'anio', 'mes', 'total', 'detalle': [{'servicio_nombre', 'cantidad', 'total'}]}.
    """
    anio = int(anio)
    mes = int(mes)
    detalle = consultar_todos(
        """
        SELECT s.nombre AS servicio_nombre,
               SUM(c.cantidad) AS cantidad,
               SUM(c.cantidad * c.precio_unitario) AS total
          FROM cargos c
          JOIN citas ci ON ci.id = c.cita_id
          LEFT JOIN servicios s ON s.id = c.servicio_id
         WHERE EXTRACT(YEAR FROM ci.fecha) = %s::int
           AND EXTRACT(MONTH FROM ci.fecha) = %s::int
         GROUP BY s.id, s.nombre
         ORDER BY total DESC, s.id
        """,
        (anio, mes),
    )
    total = sum(float(fila["total"]) for fila in detalle)
    return {"anio": anio, "mes": mes, "total": total, "detalle": detalle}


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None):
    """Calcula ocupación de médicos en un rango de fechas.

    Args:
        fecha_desde: fecha inicial (YYYY-MM-DD, opcional).
        fecha_hasta: fecha final (YYYY-MM-DD, opcional).
    Returns:
        list[dict]: por médico: medico_id, medico_nombre, total_citas,
        atendidas, canceladas, en_curso.
    """
    return consultar_todos(
        """
        SELECT m.id AS medico_id,
               CONCAT(m.nombre, ' ', m.apellido) AS medico_nombre,
               COUNT(c.id) AS total_citas,
               COUNT(c.id) FILTER (WHERE c.estado IN ('atendida', 'facturada')) AS atendidas,
               COUNT(c.id) FILTER (WHERE c.estado = 'cancelada') AS canceladas,
               COUNT(c.id) FILTER (WHERE c.estado = 'en_curso') AS en_curso
          FROM medicos m
          LEFT JOIN citas c
                 ON c.medico_id = m.id
                AND (%s::date IS NULL OR c.fecha >= %s::date)
                AND (%s::date IS NULL OR c.fecha <= %s::date)
         GROUP BY m.id, m.nombre, m.apellido
         ORDER BY m.id
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta),
    )


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    """Retorna los servicios adicionales más solicitados.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
        limite: máximo de resultados.
    Returns:
        list[dict]: servicio_id, servicio_nombre, cantidad, total.
    """
    return consultar_todos(
        """
        SELECT s.id AS servicio_id,
               s.nombre AS servicio_nombre,
               SUM(c.cantidad) AS cantidad,
               SUM(c.cantidad * c.precio_unitario) AS total
          FROM cargos c
          JOIN citas ci ON ci.id = c.cita_id
          LEFT JOIN servicios s ON s.id = c.servicio_id
         WHERE (%s::date IS NULL OR ci.fecha >= %s::date)
           AND (%s::date IS NULL OR ci.fecha <= %s::date)
         GROUP BY s.id, s.nombre
         ORDER BY cantidad DESC, s.id
         LIMIT %s
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta, int(limite)),
    )


def tasa_cancelacion(fecha_desde=None, fecha_hasta=None):
    """Calcula la tasa de cancelación de citas.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
    Returns:
        dict: total_citas, canceladas, tasa_porcentaje.
    """
    return consultar_uno(
        """
        SELECT COUNT(*) AS total_citas,
               COUNT(*) FILTER (WHERE estado = 'cancelada') AS canceladas,
               ROUND(
                   COALESCE(
                       (COUNT(*) FILTER (WHERE estado = 'cancelada'))::numeric
                       / NULLIF(COUNT(*), 0),
                       0
                   ) * 100,
                   2
               ) AS tasa_porcentaje
          FROM citas
         WHERE (%s::date IS NULL OR fecha >= %s::date)
           AND (%s::date IS NULL OR fecha <= %s::date)
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta),
    )
