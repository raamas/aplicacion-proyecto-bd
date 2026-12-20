"""Repositorio de citas/consultas (SQL explicito, esquema salud_vital.sql).

El esquema modela la cita como `consulta`:
  consulta(codigo_consulta identity, fecha, hora, estado, numero_turno,
           hora_llegada, descuento_aplicado, costo_aplicado, id_paciente,
           id_medico, codigo_tipo, UNIQUE (fecha, numero_turno))

Reglas de negocio soportadas aqui:
  - Estados en mayusculas (CHECK): PROGRAMADA, EN_CURSO, FINALIZADA, CANCELADA.
    La UI habla en minusculas; la traduccion es estatica (CASE en el SELECT y
    mapa fijo al escribir).
  - "facturada" NO es un estado de la BD: se deriva de existir factura sobre la
    consulta. Se expone en la UI como estado comodo, pero la columna real
    siempre se puede leer en `estado_bd`.
  - Un turno (walk-in) es una consulta con numero_turno NOT NULL y estado
    EN_CURSO desde que se asigna; la cita agendada tiene numero_turno NULL.
  - No hay columna `motivo` en el esquema, por lo que no se inventa.

Concurrencia: para impedir que dos consultas activas del mismo medico se
solapen (segun tipo_consulta.duracion_minutos) se usa pg_advisory_xact_lock
sobre (medico, fecha) + NOT EXISTS dentro del mismo INSERT
(INSERT ... SELECT ... WHERE NOT EXISTS ... RETURNING). Si otro usuario gano la
franja, el INSERT no inserta nada y la funcion devuelve None.
"""

import psycopg2

from app.repositories._helpers import (
    consultar_todos,
    consultar_uno,
    ejecutar,
    transaccion,
    consultar_uno_en,
)

_ESTADO_UI_A_BD = {
    "agendada": "PROGRAMADA",
    "en_curso": "EN_CURSO",
    "cancelada": "CANCELADA",
    "atendida": "FINALIZADA",
    "facturada": "FINALIZADA",
}

_ESTADO_BD_A_UI = {
    "PROGRAMADA": "agendada",
    "EN_CURSO": "en_curso",
    "CANCELADA": "cancelada",
    "FINALIZADA": "atendida",
}

# Proyeccion comun de consulta. El estado se traduce con CASE (sin funciones
# dinamicas) y se conserva el valor literal de la BD en `estado_bd`.
_BASE_CONSULTA = """
    SELECT
        c.codigo_consulta AS id,
        c.codigo_consulta,
        c.id_paciente AS paciente_id,
        (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
        p.categoria AS paciente_categoria,
        c.id_medico AS medico_id,
        (m.nombres || ' ' || m.apellidos) AS medico_nombre,
        c.fecha,
        c.hora,
        c.codigo_tipo AS tipo_consulta,
        tc.nombre AS tipo_nombre,
        tc.costo AS tipo_costo,
        c.estado AS estado_bd,
        CASE
            WHEN c.estado = 'FINALIZADA' AND f.numero IS NOT NULL THEN 'facturada'
            WHEN c.estado = 'PROGRAMADA' THEN 'agendada'
            WHEN c.estado = 'EN_CURSO'    THEN 'en_curso'
            WHEN c.estado = 'CANCELADA'   THEN 'cancelada'
            WHEN c.estado = 'FINALIZADA'  THEN 'atendida'
            ELSE LOWER(c.estado)
        END AS estado,
        (c.numero_turno IS NOT NULL) AS es_turno,
        c.numero_turno,
        c.hora_llegada,
        c.descuento_aplicado,
        c.costo_aplicado,
        (f.numero IS NOT NULL) AS facturada,
        f.numero AS factura_id
    FROM consulta c
    JOIN paciente p ON p.identificacion = c.id_paciente
    JOIN medico m ON m.identificacion = c.id_medico
    JOIN tipo_consulta tc ON tc.codigo = c.codigo_tipo
    LEFT JOIN factura f ON f.codigo_consulta = c.codigo_consulta
"""

# Filtros opcionales resueltos con (%s IS NULL OR ...): una sola sentencia
# estatica sirve para todas las combinaciones de filtros.
_SQL_LISTAR = (
    _BASE_CONSULTA
    + """
    WHERE (%s::text IS NULL OR c.id_paciente = %s)
      AND (%s::text IS NULL OR c.id_medico = %s)
      AND (%s::date IS NULL OR c.fecha = %s::date)
      AND (%s::text IS NULL OR c.estado = %s)
      AND (%s::boolean IS NULL OR (f.numero IS NOT NULL) = %s::boolean)
      AND (%s::date IS NULL OR c.fecha >= %s::date)
      AND (%s::date IS NULL OR c.fecha <= %s::date)
    ORDER BY c.fecha DESC, c.hora DESC, c.codigo_consulta DESC
    """
)


def _estado_bd(valor):
    if not valor:
        return None
    return _ESTADO_UI_A_BD.get(str(valor).strip().lower(), str(valor).strip().upper())


def listar_citas(filtros=None):
    """Lista consultas con filtros opcionales.

    Args:
        filtros (dict | None): paciente_id, medico_id, fecha, estado,
            fecha_desde, fecha_hasta.
    Returns:
        list[dict]: consultas con los datos de paciente, medico y estado.
    """
    filtros = filtros or {}
    paciente_id = str(filtros["paciente_id"]) if filtros.get("paciente_id") else None
    medico_id = str(filtros["medico_id"]) if filtros.get("medico_id") else None
    fecha = filtros.get("fecha") or None
    estado = _estado_bd(filtros.get("estado")) if filtros.get("estado") else None
    estado_ui = str(filtros.get("estado") or "").strip().lower()
    facturada = {"facturada": True, "atendida": False}.get(estado_ui)
    desde = filtros.get("fecha_desde") or None
    hasta = filtros.get("fecha_hasta") or None
    return consultar_todos(
        _SQL_LISTAR,
        (
            paciente_id, paciente_id,
            medico_id, medico_id,
            fecha, fecha,
            estado, estado,
            facturada, facturada,
            desde, desde,
            hasta, hasta,
        ),
    )


def obtener_cita(cita_id):
    """Obtiene una consulta por su codigo."""
    return consultar_uno(_BASE_CONSULTA + " WHERE c.codigo_consulta = %s", (int(cita_id),))


def crear_cita(data):
    """Agenda una consulta aplicando las reglas del modelo en un solo INSERT.

    El INSERT ... SELECT hace tres cosas a la vez, todas dentro de la misma
    transaccion:
      1. Toma el costo base de `tipo_consulta` (3FN: no se hardcodea).
      2. Toma el descuento del convenio vigente del paciente para ese tipo
         (`descuento_convenio`), o 0 si no tiene.
      3. Rechaza la insercion si la franja [hora, hora + duracion) se cruza con
         otra consulta activa del medico.

    Returns:
        dict | None: None si el tipo de consulta no existe, si el medico esta
        ocupado o si falta alguna FK.
    """
    paciente_id = str(data.get("paciente_id") or "").strip()
    medico_id = str(data.get("medico_id") or "").strip()
    fecha = data.get("fecha")
    hora = data.get("hora")
    tipo = str(data.get("tipo_consulta") or data.get("codigo_tipo") or "").strip()
    estado = _estado_bd(data.get("estado") or "agendada") or "PROGRAMADA"
    if not (paciente_id and medico_id and fecha and hora and tipo):
        return None

    try:
        with transaccion() as conn:
            # Canda el espacio (medico, fecha, hora) mientras dura la transaccion.
            consultar_uno_en(
                conn,
                "SELECT pg_advisory_xact_lock(hashtext(%s)) AS bloqueo",
                ("espacio:" + medico_id + ":" + str(fecha),),
            )
            fila = consultar_uno_en(
                conn,
                """
                INSERT INTO consulta
                    (fecha, hora, estado, numero_turno, hora_llegada,
                     descuento_aplicado, costo_aplicado, id_paciente, id_medico, codigo_tipo)
                SELECT %s::date, %s::time, %s, NULL, NULL,
                       COALESCE((
                           SELECT dc.porcentaje
                             FROM paciente_convenio pc
                             JOIN convenio c ON c.codigo = pc.codigo_convenio
                             JOIN descuento_convenio dc ON dc.codigo_convenio = c.codigo
                            WHERE pc.id_paciente = %s
                              AND dc.codigo_tipo = tc.codigo
                              AND CURRENT_DATE BETWEEN c.fecha_inicio AND c.fecha_fin
                            ORDER BY dc.porcentaje DESC, c.codigo
                            LIMIT 1
                       ), 0),
                       tc.costo, %s, %s, tc.codigo
                  FROM tipo_consulta tc
                 WHERE (tc.codigo = %s OR LOWER(tc.nombre) = LOWER(%s))
                   AND NOT EXISTS (
                        SELECT 1
                          FROM consulta c2
                          JOIN tipo_consulta tc2 ON tc2.codigo = c2.codigo_tipo
                         WHERE c2.id_medico = %s
                           AND c2.fecha = %s::date
                           AND c2.estado <> 'CANCELADA'
                           AND c2.hora < %s::time + make_interval(mins => tc.duracion_minutos)
                           AND %s::time < c2.hora + make_interval(mins => tc2.duracion_minutos)
                   )
                RETURNING codigo_consulta
                """,
                (
                    fecha, hora, estado,
                    paciente_id,
                    paciente_id, medico_id,
                    tipo, tipo,
                    medico_id, fecha, hora, hora,
                ),
            )
    except psycopg2.IntegrityError:
        return None
    if not fila:
        return None
    return obtener_cita(fila["codigo_consulta"])


def actualizar_estado_cita(cita_id, estado):
    """Cambia el estado de la consulta.

    Al pasar a EN_CURSO se registra `hora_llegada` (el esquema la tiene) solo la
    primera vez, con COALESCE.
    """
    estado_bd = _estado_bd(estado)
    if estado_bd is None:
        return None
    try:
        if estado_bd == "EN_CURSO":
            ejecutar(
                """
                UPDATE consulta
                   SET estado = %s,
                       hora_llegada = COALESCE(hora_llegada, CURRENT_TIME)
                 WHERE codigo_consulta = %s
                """,
                (estado_bd, int(cita_id)),
            )
        else:
            ejecutar(
                "UPDATE consulta SET estado = %s WHERE codigo_consulta = %s",
                (estado_bd, int(cita_id)),
            )
    except psycopg2.IntegrityError:
        return None
    return obtener_cita(cita_id)


def cancelar_cita(cita_id, motivo=None):
    """Cancela una consulta.

    El esquema no tiene columna para el motivo de cancelacion, por lo que el
    parametro se conserva en la firma pero no se almacena.
    """
    try:
        ejecutar(
            "UPDATE consulta SET estado = 'CANCELADA' WHERE codigo_consulta = %s",
            (int(cita_id),),
        )
    except psycopg2.IntegrityError:
        return None
    return obtener_cita(cita_id)


def existe_cruce_medico(medico_id, fecha, hora, tipo_consulta):
    """True si la nueva consulta se solapa con otra activa del mismo medico."""
    fila = consultar_uno(
        """
        SELECT 1 AS existe
          FROM consulta c
          JOIN tipo_consulta tc ON tc.codigo = c.codigo_tipo
          JOIN tipo_consulta nuevo
            ON nuevo.codigo = %s OR LOWER(nuevo.nombre) = LOWER(%s)
         WHERE c.id_medico = %s
           AND c.fecha = %s::date
           AND c.estado <> 'CANCELADA'
           AND c.hora < %s::time + make_interval(mins => nuevo.duracion_minutos)
           AND %s::time < c.hora + make_interval(mins => tc.duracion_minutos)
         LIMIT 1
        """,
        (str(tipo_consulta), str(tipo_consulta), str(medico_id), fecha, hora, hora),
    )
    return bool(fila)


def existe_turno_dia(paciente_id, fecha, excluir_cita_id=None):
    """True si el paciente ya tiene consulta activa ese dia."""
    if excluir_cita_id:
        fila = consultar_uno(
            """
            SELECT 1 AS existe
              FROM consulta
             WHERE id_paciente = %s
               AND fecha = %s::date
               AND estado <> 'CANCELADA'
               AND codigo_consulta <> %s
             LIMIT 1
            """,
            (str(paciente_id), fecha, int(excluir_cita_id)),
        )
    else:
        fila = consultar_uno(
            """
            SELECT 1 AS existe
              FROM consulta
             WHERE id_paciente = %s
               AND fecha = %s::date
               AND estado <> 'CANCELADA'
             LIMIT 1
            """,
            (str(paciente_id), fecha),
        )
    return bool(fila)


def listar_citas_por_paciente(paciente_id, fecha=None, estado=None):
    """Citas de un paciente con filtros opcionales."""
    filtros = {"paciente_id": paciente_id}
    if fecha:
        filtros["fecha"] = fecha
    if estado:
        filtros["estado"] = estado
    return listar_citas(filtros)


def crear_turno(data):
    """Asigna turno sin cita previa (walk-in).

    `numero_turno` es unico por fecha (UNIQUE (fecha, numero_turno) de la BD):
    se calcula MAX+1 bajo pg_advisory_xact_lock de la fecha, de forma que dos
    recepciones no repartan el mismo turno. El turno nace EN_CURSO con su
    hora de llegada.
    """
    paciente_id = str(data.get("paciente_id") or "").strip()
    medico_id = str(data.get("medico_id") or "").strip()
    fecha = data.get("fecha")
    hora = data.get("hora")
    tipo = str(data.get("tipo_consulta") or data.get("codigo_tipo") or "").strip()
    if not (paciente_id and medico_id and fecha and hora and tipo):
        return None

    try:
        with transaccion() as conn:
            consultar_uno_en(
                conn,
                "SELECT pg_advisory_xact_lock(hashtext(%s)) AS bloqueo",
                ("turnos:" + str(fecha),),
            )
            consultar_uno_en(
                conn,
                "SELECT pg_advisory_xact_lock(hashtext(%s)) AS bloqueo",
                ("espacio:" + medico_id + ":" + str(fecha),),
            )
            fila = consultar_uno_en(
                conn,
                """
                INSERT INTO consulta
                    (fecha, hora, estado, numero_turno, hora_llegada,
                     descuento_aplicado, costo_aplicado, id_paciente, id_medico, codigo_tipo)
                SELECT %s::date, %s::time, 'EN_CURSO',
                       (SELECT COALESCE(MAX(c3.numero_turno), 0) + 1
                          FROM consulta c3 WHERE c3.fecha = %s::date),
                       CURRENT_TIME,
                       COALESCE((
                           SELECT dc.porcentaje
                             FROM paciente_convenio pc
                             JOIN convenio c ON c.codigo = pc.codigo_convenio
                             JOIN descuento_convenio dc ON dc.codigo_convenio = c.codigo
                            WHERE pc.id_paciente = %s
                              AND dc.codigo_tipo = tc.codigo
                              AND CURRENT_DATE BETWEEN c.fecha_inicio AND c.fecha_fin
                            ORDER BY dc.porcentaje DESC, c.codigo
                            LIMIT 1
                       ), 0),
                       tc.costo, %s, %s, tc.codigo
                  FROM tipo_consulta tc
                 WHERE (tc.codigo = %s OR LOWER(tc.nombre) = LOWER(%s))
                   AND NOT EXISTS (
                        SELECT 1
                          FROM consulta c2
                          JOIN tipo_consulta tc2 ON tc2.codigo = c2.codigo_tipo
                         WHERE c2.id_medico = %s
                           AND c2.fecha = %s::date
                           AND c2.estado <> 'CANCELADA'
                           AND c2.hora < %s::time + make_interval(mins => tc.duracion_minutos)
                           AND %s::time < c2.hora + make_interval(mins => tc2.duracion_minutos)
                   )
                RETURNING codigo_consulta
                """,
                (
                    fecha, hora, fecha,
                    paciente_id,
                    paciente_id, medico_id,
                    tipo, tipo,
                    medico_id, fecha, hora, hora,
                ),
            )
    except psycopg2.IntegrityError:
        return None
    if not fila:
        return None
    return obtener_cita(fila["codigo_consulta"])


def resumen_dia(fecha):
    """Conteos del dia para el tablero de recepcion (agregados en la BD)."""
    return consultar_uno(
        """
        SELECT COUNT(*) AS total,
               COUNT(*) FILTER (WHERE estado = 'PROGRAMADA') AS programadas,
               COUNT(*) FILTER (WHERE estado = 'EN_CURSO') AS en_curso,
               COUNT(*) FILTER (WHERE estado = 'FINALIZADA') AS finalizadas,
               COUNT(*) FILTER (WHERE estado = 'CANCELADA') AS canceladas,
               COUNT(*) FILTER (WHERE numero_turno IS NOT NULL) AS turnos
          FROM consulta
         WHERE fecha = %s::date
        """,
        (fecha,),
    )
