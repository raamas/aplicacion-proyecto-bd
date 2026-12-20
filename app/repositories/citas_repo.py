"""Repositorio de citas/consultas (SQL explicito) alineado a salud_vital.sql.

Esquema nuevo:
- consulta(codigo_consulta PK identity, fecha, hora, estado, numero_turno, hora_llegada,
  descuento_aplicado, costo_aplicado, id_paciente, id_medico, codigo_tipo)

Compatibilidad con la app existente:
- id = codigo_consulta
- paciente_id/medico_id = id_paciente/id_medico
- tipo_consulta = codigo_tipo
- estado se expone en minusculas para la UI; en BD se guarda en MAYUSCULAS.
- es_turno = (numero_turno IS NOT NULL)

Nota: no se construye SQL dinamico; los filtros usan el patron estatico
(%s IS NULL OR columna = %s) con parametros.
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar

_ESTADOS_UI_A_BD = {
    "agendada": "PROGRAMADA",
    "en_curso": "EN_CURSO",
    "cancelada": "CANCELADA",
    "atendida": "FINALIZADA",
    "facturada": "FINALIZADA",  # no existe en esquema; se conserva con factura
}

_ESTADOS_BD_A_UI = {
    "PROGRAMADA": "agendada",
    "EN_CURSO": "en_curso",
    "CANCELADA": "cancelada",
    "FINALIZADA": "atendida",
}


def _estado_ui(valor):
    if not valor:
        return "agendada"
    v = str(valor).upper()
    return _ESTADOS_BD_A_UI.get(v, str(valor).lower())


def _estado_bd(valor):
    if not valor:
        return "PROGRAMADA"
    v = str(valor).strip().lower()
    return _ESTADOS_UI_A_BD.get(v, str(valor).upper())


# Sentencias completas y estaticas: no se ensamblan fragmentos con datos.
# Los filtros opcionales usan (%s IS NULL OR columna = %s).
_SQL_LISTAR_CITAS = """
    SELECT
        c.codigo_consulta AS id,
        c.id_paciente AS paciente_id,
        (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
        c.id_medico AS medico_id,
        (m.nombres || ' ' || m.apellidos) AS medico_nombre,
        c.fecha,
        c.hora,
        c.codigo_tipo AS tipo_consulta,
        c.estado AS estado_raw,
        (c.numero_turno IS NOT NULL) AS es_turno,
        c.numero_turno,
        c.hora_llegada,
        c.descuento_aplicado,
        c.costo_aplicado,
        NULL::text AS motivo
    FROM consulta c
    JOIN paciente p ON p.identificacion = c.id_paciente
    JOIN medico m ON m.identificacion = c.id_medico
    WHERE (%s::text IS NULL OR c.id_paciente = %s)
      AND (%s::text IS NULL OR c.id_medico = %s)
      AND (%s::date IS NULL OR c.fecha = %s::date)
      AND (%s::text IS NULL OR c.estado = %s)
      AND (%s::date IS NULL OR c.fecha >= %s::date)
      AND (%s::date IS NULL OR c.fecha <= %s::date)
    ORDER BY c.fecha DESC, c.hora DESC, c.codigo_consulta DESC
"""

_SQL_OBTENER_CITA = """
    SELECT
        c.codigo_consulta AS id,
        c.id_paciente AS paciente_id,
        (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
        c.id_medico AS medico_id,
        (m.nombres || ' ' || m.apellidos) AS medico_nombre,
        c.fecha,
        c.hora,
        c.codigo_tipo AS tipo_consulta,
        c.estado AS estado_raw,
        (c.numero_turno IS NOT NULL) AS es_turno,
        c.numero_turno,
        c.hora_llegada,
        c.descuento_aplicado,
        c.costo_aplicado,
        NULL::text AS motivo
    FROM consulta c
    JOIN paciente p ON p.identificacion = c.id_paciente
    JOIN medico m ON m.identificacion = c.id_medico
    WHERE c.codigo_consulta = %s
"""


def _normalizar_cita(row):
    if not row:
        return None
    row = dict(row)
    estado_raw = row.get("estado_raw")
    row["estado"] = _estado_ui(estado_raw)
    row.pop("estado_raw", None)
    return row


def _marcar_facturadas(rows):
    # Marca como facturada en UI si tiene factura (estado FINALIZADA + factura existe).
    if not rows:
        return rows
    ids = [r["id"] for r in rows]
    if not ids:
        return rows
    fact = consultar_todos(
        """
        SELECT codigo_consulta
        FROM factura
        WHERE codigo_consulta = ANY(%s)
        """,
        (ids,),
    )
    fact_ids = {f["codigo_consulta"] for f in fact}
    for r in rows:
        if r.get("id") in fact_ids and r.get("estado") == "atendida":
            r["estado"] = "facturada"
    return rows


def listar_citas(filtros=None):
    """Lista citas/consultas con filtros opcionales.

    Filtros soportados: paciente_id, medico_id, fecha, estado, fecha_desde, fecha_hasta.
    Consulta estatica: cada filtro opcional usa (%s IS NULL OR ...).
    """
    filtros = filtros or {}
    paciente_id = str(filtros["paciente_id"]) if filtros.get("paciente_id") else None
    medico_id = str(filtros["medico_id"]) if filtros.get("medico_id") else None
    fecha = filtros.get("fecha") or None
    estado = filtros.get("estado") or None
    fecha_desde = filtros.get("fecha_desde") or None
    fecha_hasta = filtros.get("fecha_hasta") or None
    estado_bd = _estado_bd(estado) if estado else None

    # Sentencia completa y estatica (sin concatenacion dinamica).
    sql = _SQL_LISTAR_CITAS
    params = (
        paciente_id, paciente_id,
        medico_id, medico_id,
        fecha, fecha,
        estado_bd, estado_bd,
        fecha_desde, fecha_desde,
        fecha_hasta, fecha_hasta,
    )
    rows = consultar_todos(sql, params)
    rows = [_normalizar_cita(r) for r in rows]
    return _marcar_facturadas(rows)


def obtener_cita(cita_id):
    """Obtiene una consulta por codigo."""
    row = consultar_uno(_SQL_OBTENER_CITA, (int(cita_id),))
    row = _normalizar_cita(row)
    if not row:
        return None
    fact = consultar_uno("SELECT numero FROM factura WHERE codigo_consulta = %s", (int(cita_id),))
    if fact and row.get("estado") == "atendida":
        row["estado"] = "facturada"
    return row


def _obtener_costo_tipo(codigo_tipo):
    fila = consultar_uno("SELECT costo FROM tipo_consulta WHERE codigo = %s", (str(codigo_tipo),))
    if fila:
        return float(fila["costo"])
    return 0.0


def crear_cita(data):
    """Crea una consulta (cita agendada)."""
    paciente_id = str(data.get("paciente_id"))
    medico_id = str(data.get("medico_id"))
    fecha = data.get("fecha")
    hora = data.get("hora")
    tipo = str(data.get("tipo_consulta") or data.get("codigo_tipo") or "GENERAL")
    estado = _estado_bd(data.get("estado") or "agendada")
    costo = _obtener_costo_tipo(tipo)
    if costo <= 0:
        costo = 1.0
    row = consultar_uno(
        """
        INSERT INTO consulta
            (fecha, hora, estado, numero_turno, hora_llegada, descuento_aplicado, costo_aplicado,
             id_paciente, id_medico, codigo_tipo)
        VALUES (%s::date, %s::time, %s, NULL, NULL, 0, %s, %s, %s, %s)
        RETURNING codigo_consulta
        """,
        (fecha, hora, estado, costo, paciente_id, medico_id, tipo),
    )
    return obtener_cita(row["codigo_consulta"]) if row else None


def actualizar_estado_cita(cita_id, estado):
    """Actualiza el estado de una consulta."""
    estado_bd = _estado_bd(estado)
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
    return obtener_cita(cita_id)


def cancelar_cita(cita_id, motivo=None):
    """Cancela una consulta. (motivo no existe en esquema nuevo, se ignora)."""
    ejecutar(
        "UPDATE consulta SET estado = 'CANCELADA' WHERE codigo_consulta = %s",
        (int(cita_id),),
    )
    return obtener_cita(cita_id)


def existe_cruce_medico(medico_id, fecha, hora, excluir_cita_id=None):
    """Verifica cruce de agenda para un medico (SQL estatico por caso)."""
    if excluir_cita_id:
        row = consultar_uno(
            """
            SELECT 1 AS existe
            FROM consulta
            WHERE id_medico = %s
              AND fecha = %s::date
              AND hora = %s::time
              AND estado <> 'CANCELADA'
              AND codigo_consulta <> %s
            LIMIT 1
            """,
            (str(medico_id), fecha, hora, int(excluir_cita_id)),
        )
    else:
        row = consultar_uno(
            """
            SELECT 1 AS existe
            FROM consulta
            WHERE id_medico = %s
              AND fecha = %s::date
              AND hora = %s::time
              AND estado <> 'CANCELADA'
            LIMIT 1
            """,
            (str(medico_id), fecha, hora),
        )
    return bool(row)


def existe_turno_dia(paciente_id, fecha, excluir_cita_id=None):
    """Verifica si el paciente ya tiene consulta activa ese dia."""
    if excluir_cita_id:
        row = consultar_uno(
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
        row = consultar_uno(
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
    return bool(row)


def listar_citas_por_paciente(paciente_id, fecha=None, estado=None):
    """Lista citas de un paciente con filtros opcionales."""
    filtros = {"paciente_id": paciente_id}
    if fecha:
        filtros["fecha"] = fecha
    if estado:
        filtros["estado"] = estado
    return listar_citas(filtros)


def crear_turno(data):
    """Registra turno sin cita previa (walk-in)."""
    paciente_id = str(data.get("paciente_id"))
    medico_id = str(data.get("medico_id"))
    fecha = data.get("fecha")
    hora = data.get("hora")
    tipo = str(data.get("tipo_consulta") or data.get("codigo_tipo") or "GENERAL")
    costo = _obtener_costo_tipo(tipo)
    if costo <= 0:
        costo = 1.0
    # numero_turno consecutivo por fecha.
    fila = consultar_uno(
        """
        SELECT COALESCE(MAX(numero_turno), 0) + 1 AS next_turno
        FROM consulta
        WHERE fecha = %s::date
        """,
        (fecha,),
    )
    next_turno = int(fila["next_turno"]) if fila else 1
    row = consultar_uno(
        """
        INSERT INTO consulta
            (fecha, hora, estado, numero_turno, hora_llegada, descuento_aplicado, costo_aplicado,
             id_paciente, id_medico, codigo_tipo)
        VALUES (%s::date, %s::time, 'EN_CURSO', %s, CURRENT_TIME, 0, %s, %s, %s, %s)
        RETURNING codigo_consulta
        """,
        (fecha, hora, next_turno, costo, paciente_id, medico_id, tipo),
    )
    return obtener_cita(row["codigo_consulta"]) if row else None
