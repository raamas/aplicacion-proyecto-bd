"""Repositorio de reportes para direccion (SQL explicito, salud_vital.sql).

Todos los agregados se calculan en PostgreSQL. No se arma SQL dinamico: los
filtros opcionales usan el patron estatico (%s IS NULL OR ...), de modo que la
misma sentencia sirve con y sin rango de fechas.

Las CITAS se leen a traves de citas_repo.listar_citas para que el reporte y la
pantalla de recepcion no puedan diverger en como se interpreta `estado`.
"""

from app.repositories._helpers import consultar_todos, consultar_uno
from app.repositories.citas_repo import listar_citas


def citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None):
    """Consultas de un paciente con filtros de fecha y estado.

    Returns:
        list[dict]: mismas columnas que la lista de recepcion (incluye el
        estado derivado 'facturada' cuando la consulta ya tiene factura).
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
    """Consolidado mensual de ingresos por servicios adicionales (`cargo`).

    Se agrupan por servicio la cantidad vendida y el importe (cantidad x
    precio_unitario, precio congelado en el cargo para que sea historico).
    EXTRACT(YEAR/MONTH FROM consulta.fecha) define el mes de la consulta, no la
    fecha del cargo, que es el criterio de reconocimiento del ingreso.
    """
    anio = int(anio)
    mes = int(mes)
    detalle = consultar_todos(
        """
        SELECT
            s.codigo AS servicio_id,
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
        (anio, mes),
    )
    total = sum(float(fila.get("total") or 0) for fila in detalle)
    return {"anio": anio, "mes": mes, "total": total, "detalle": detalle}


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None, especialidad_id=None):
    """Porcentaje de ocupacion de cada medico en un rango de fechas.

    Definicion usada (documentada para la sustentacion):
      minutos_disponibles = suma de las franjas de `horario` multiplicadas por
                            los dias del rango que caen en ese dia de la semana
                            (generate_series + EXTRACT(ISODOW)).
      minutos_agendados   = suma de `tipo_consulta.duracion_minutos` de las
                            consultas no canceladas del rango.
      porcentaje          = agendados / disponibles * 100.
    Si no se indica rango, se toma el rango completo de consultas existentes.
    Los medicos sin horario registrado salen con disponible = 0 y porcentaje 0
    (no se inventa ocupacion sin agenda). Con `especialidad_id` solo se listan
    los medicos que atienden esa especialidad (medico_especialidad).
    """
    return consultar_todos(
        """
        WITH rango AS (
            SELECT COALESCE(%s::date, (SELECT MIN(fecha) FROM consulta)) AS desde,
                   COALESCE(%s::date, (SELECT MAX(fecha) FROM consulta)) AS hasta
        ),
        dias AS (
            SELECT EXTRACT(ISODOW FROM d)::int AS iso
              FROM rango r
             CROSS JOIN generate_series(r.desde, r.hasta, INTERVAL '1 day') AS d
             WHERE r.desde IS NOT NULL AND r.hasta IS NOT NULL
        ),
        disponible AS (
            SELECT h.id_medico,
                   SUM(EXTRACT(EPOCH FROM (h.hora_fin - h.hora_inicio)) / 60.0) AS minutos
            FROM horario h
            JOIN dias dd ON dd.iso = h.dia
            GROUP BY h.id_medico
        ),
        agendado AS (
            SELECT c.id_medico,
                   SUM(tc.duracion_minutos) AS minutos
            FROM consulta c
            JOIN tipo_consulta tc ON tc.codigo = c.codigo_tipo
            CROSS JOIN rango r
            WHERE c.estado <> 'CANCELADA'
              AND (r.desde IS NULL OR c.fecha >= r.desde)
              AND (r.hasta IS NULL OR c.fecha <= r.hasta)
            GROUP BY c.id_medico
        )
        SELECT
            m.identificacion AS medico_id,
            (m.nombres || ' ' || m.apellidos) AS medico_nombre,
            COUNT(c.codigo_consulta) AS total_citas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'FINALIZADA') AS atendidas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'CANCELADA') AS canceladas,
            COUNT(c.codigo_consulta) FILTER (WHERE c.estado = 'EN_CURSO') AS en_curso,
            COALESCE(MAX(di.minutos), 0)::int AS minutos_disponibles,
            COALESCE(MAX(ag.minutos), 0)::int AS minutos_agendados,
            ROUND(
                COALESCE(
                    (MAX(ag.minutos)::numeric / NULLIF(MAX(di.minutos), 0)) * 100,
                    0
                ),
                2
            ) AS porcentaje_ocupacion
        FROM medico m
        CROSS JOIN rango r
        LEFT JOIN consulta c
               ON c.id_medico = m.identificacion
              AND (r.desde IS NULL OR c.fecha >= r.desde)
              AND (r.hasta IS NULL OR c.fecha <= r.hasta)
        LEFT JOIN disponible di ON di.id_medico = m.identificacion
        LEFT JOIN agendado ag ON ag.id_medico = m.identificacion
        WHERE (%s::text IS NULL OR EXISTS (
                SELECT 1
                  FROM medico_especialidad me
                 WHERE me.id_medico = m.identificacion
                   AND me.codigo_especialidad = %s
              ))
        GROUP BY m.identificacion, m.nombres, m.apellidos, di.minutos, ag.minutos
        ORDER BY porcentaje_ocupacion DESC, m.apellidos, m.nombres
        """,
        (fecha_desde, fecha_hasta, especialidad_id, especialidad_id),
    )


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    """Servicios adicionales mas solicitados (por cantidad vendida)."""
    return consultar_todos(
        """
        SELECT
            s.codigo AS servicio_id,
            s.nombre AS servicio_nombre,
            SUM(cg.cantidad) AS cantidad,
            SUM(cg.cantidad * cg.precio_unitario) AS total,
            COUNT(DISTINCT cg.codigo_consulta) AS consultas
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
    """Tasa de cancelacion de las consultas del rango."""
    return consultar_uno(
        """
        SELECT
            COUNT(*) AS total_citas,
            COUNT(*) FILTER (WHERE estado = 'CANCELADA') AS canceladas,
            COUNT(*) FILTER (WHERE numero_turno IS NOT NULL) AS turnos,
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


def cartera_pendiente():
    """Cartera por paciente con deudas pendientes (reporte de apoyo)."""
    return consultar_todos(
        """
        SELECT
            p.identificacion AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            COUNT(d.numero_factura) AS deudas,
            SUM(d.valor) AS total_pendiente,
            MAX(d.fecha_registro) AS ultima_fecha
        FROM deuda d
        JOIN factura f ON f.numero = d.numero_factura
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        WHERE d.estado = 'PENDIENTE'
        GROUP BY p.identificacion, p.nombres, p.apellidos
        ORDER BY total_pendiente DESC
        """
    )
