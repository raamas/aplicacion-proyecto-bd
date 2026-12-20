"""Repositorio de reportes para direccion (SQL explicito) - esquema salud_vital.sql.

Los agregados se calculan en PostgreSQL. Filtros opcionales se resuelven con
patron estatico: (%s IS NULL OR columna = %s), sin concatenar SQL dinamico.
"""

from app.repositories._helpers import consultar_todos, consultar_uno


def citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None):
    """Retorna citas/consultas de un paciente con filtros por fecha y estado."""
    estado_bd = None
    if estado:
        mapa = {
            "agendada": "PROGRAMADA",
            "en_curso": "EN_CURSO",
            "cancelada": "CANCELADA",
            "atendida": "FINALIZADA",
            "facturada": "FINALIZADA",
        }
        estado_bd = mapa.get(str(estado).lower(), str(estado).upper())
    return consultar_todos(
        """
        SELECT
            c.codigo_consulta AS id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            c.id_medico AS medico_id,
            (m.nombres || ' ' || m.apellidos) AS medico_nombre,
            c.fecha,
            c.hora,
            c.codigo_tipo AS tipo_consulta,
            CASE
                WHEN c.estado = 'PROGRAMADA' THEN 'agendada'
                WHEN c.estado = 'EN_CURSO' THEN 'en_curso'
                WHEN c.estado = 'CANCELADA' THEN 'cancelada'
                WHEN c.estado = 'FINALIZADA' AND f.numero IS NOT NULL THEN 'facturada'
                WHEN c.estado = 'FINALIZADA' THEN 'atendida'
                ELSE LOWER(c.estado)
            END AS estado,
            (c.numero_turno IS NOT NULL) AS es_turno
        FROM consulta c
        JOIN paciente p ON p.identificacion = c.id_paciente
        JOIN medico m ON m.identificacion = c.id_medico
        LEFT JOIN factura f ON f.codigo_consulta = c.codigo_consulta
        WHERE c.id_paciente = %s
          AND (%s::date IS NULL OR c.fecha >= %s::date)
          AND (%s::date IS NULL OR c.fecha <= %s::date)
          AND (%s::text IS NULL OR c.estado = %s)
        ORDER BY c.fecha DESC, c.hora DESC
        """,
        (str(paciente_id), fecha_desde, fecha_desde, fecha_hasta, fecha_hasta, estado_bd, estado_bd),
    )


def ingresos_mensuales_servicios(anio, mes):
    """Calcula ingresos mensuales por servicios adicionales (cargos)."""
    detalle = consultar_todos(
        """
        SELECT
            s.nombre AS servicio_nombre,
            SUM(cg.cantidad) AS cantidad,
            SUM(cg.cantidad * cg.precio_unitario) AS total
        FROM cargo cg
        JOIN consulta c ON c.codigo_consulta = cg.codigo_consulta
        JOIN servicio s ON s.codigo = cg.codigo_servicio
        WHERE EXTRACT(YEAR FROM c.fecha) = %s::int
          AND EXTRACT(MONTH FROM c.fecha) = %s::int
        GROUP BY s.codigo, s.nombre
        ORDER BY total DESC, s.nombre
        """,
        (int(anio), int(mes)),
    )
    total = sum(float(fila.get("total") or 0) for fila in detalle)
    return {"anio": int(anio), "mes": int(mes), "total": total, "detalle": detalle}


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None):
    """Calcula ocupacion de medicos en un rango de fechas."""
    return consultar_todos(
        """
        SELECT
            m.identificacion AS medico_id,
            (m.nombres || ' ' || m.apellidos) AS medico_nombre,
            COUNT(c.codigo_consulta) AS total_citas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'FINALIZADA') AS atendidas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'CANCELADA') AS canceladas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'EN_CURSO') AS en_curso
        FROM medico m
        LEFT JOIN consulta c
               ON c.id_medico = m.identificacion
              AND (%s::date IS NULL OR c.fecha >= %s::date)
              AND (%s::date IS NULL OR c.fecha <= %s::date)
        GROUP BY m.identificacion, m.nombres, m.apellidos
        ORDER BY m.apellidos, m.nombres
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta),
    )


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    """Retorna servicios adicionales mas solicitados."""
    return consultar_todos(
        """
        SELECT
            s.codigo AS servicio_id,
            s.nombre AS servicio_nombre,
            SUM(cg.cantidad) AS cantidad,
            SUM(cg.cantidad * cg.precio_unitario) AS total
        FROM cargo cg
        JOIN consulta c ON c.codigo_consulta = cg.codigo_consulta
        JOIN servicio s ON s.codigo = cg.codigo_servicio
        WHERE (%s::date IS NULL OR c.fecha >= %s::date)
          AND (%s::date IS NULL OR c.fecha <= %s::date)
        GROUP BY s.codigo, s.nombre
        ORDER BY cantidad DESC, total DESC, s.nombre
        LIMIT %s
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta, int(limite)),
    )


def tasa_cancelacion(fecha_desde=None, fecha_hasta=None):
    """Calcula tasa de cancelacion de consultas."""
    return consultar_uno(
        """
        SELECT
            COUNT(*) AS total_citas,
            COUNT(*) FILTER (WHERE estado = 'CANCELADA') AS canceladas,
            ROUND(
                COALESCE(
                    (COUNT(*) FILTER (WHERE estado = 'CANCELADA'))::numeric
                    / NULLIF(COUNT(*), 0),
                    0
                ) * 100,
                2
            ) AS tasa_porcentaje
        FROM consulta
        WHERE (%s::date IS NULL OR fecha >= %s::date)
          AND (%s::date IS NULL OR fecha <= %s::date)
        """,
        (fecha_desde, fecha_desde, fecha_hasta, fecha_hasta),
    )
