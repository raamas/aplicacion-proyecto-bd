"""Repositorio de citas y turnos (implementación SQL, sin ORM).

Los filtros dinámicos se construyen con un mapa fijo de cláusulas: solo se
concatenan fragmentos SQL escritos en este archivo; los valores de ``filtros``
siempre viajan como parámetros. Las verificaciones de cruce/turno se hacen con
``SELECT 1 ... LIMIT 1`` para que la BD haga el trabajo y la app solo reciba un
booleano. En ``existe_cruce_medico`` y ``existe_turno_dia`` se excluyen las
citas canceladas, igual que la capa de servicios.
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar

_SELECCION_CITAS = """
    SELECT c.id, c.paciente_id,
           CONCAT(p.nombre, ' ', p.apellido) AS paciente_nombre,
           c.medico_id,
           CONCAT(m.nombre, ' ', m.apellido) AS medico_nombre,
           c.fecha, c.hora, c.tipo_consulta, c.estado, c.motivo, c.es_turno,
           c.motivo_cancelacion
      FROM citas c
      JOIN pacientes p ON p.id = c.paciente_id
      JOIN medicos m ON m.id = c.medico_id
"""

# Whitelist de filtros: clave pública -> condición SQL (identificadores fijos).
_FILTROS = {
    "paciente_id": "c.paciente_id = %s",
    "medico_id": "c.medico_id = %s",
    "fecha": "c.fecha = %s::date",
    "estado": "c.estado = %s",
    "fecha_desde": "c.fecha >= %s::date",
    "fecha_hasta": "c.fecha <= %s::date",
}


def listar_citas(filtros=None):
    """Lista citas con filtros opcionales.

    Args:
        filtros (dict | None): puede incluir paciente_id, medico_id, fecha,
            estado, fecha_desde, fecha_hasta.
    Returns:
        list[dict]: citas con id, paciente_id, paciente_nombre, medico_id,
        medico_nombre, fecha, hora, tipo_consulta, estado, motivo, es_turno.
    """
    filtros = filtros or {}
    condiciones = []
    valores = []
    for clave, condicion in _FILTROS.items():
        valor = filtros.get(clave)
        if valor:  # se ignoran filtros vacíos, igual que en el backend memoria
            condiciones.append(condicion)
            valores.append(valor)

    sql = _SELECCION_CITAS
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    # Mismo criterio de orden que el backend memoria: fecha/hora descendente.
    sql += " ORDER BY c.fecha DESC, c.hora DESC, c.id DESC"
    return consultar_todos(sql, tuple(valores))


def obtener_cita(cita_id):
    """Obtiene una cita por id.

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    return consultar_uno(
        _SELECCION_CITAS + " WHERE c.id = %s", (cita_id,)
    )


def crear_cita(data):
    """Crea una cita agendada.

    Args:
        data (dict): paciente_id, medico_id, fecha, hora, tipo_consulta,
            motivo, estado (por defecto 'agendada'), es_turno (bool).
    Returns:
        dict: cita creada con id.
    """
    fila = consultar_uno(
        """
        INSERT INTO citas
            (paciente_id, medico_id, fecha, hora, tipo_consulta,
             estado, motivo, es_turno)
        VALUES (%s, %s, %s::date, %s::time, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            int(data["paciente_id"]),
            int(data["medico_id"]),
            data["fecha"],
            data["hora"],
            data.get("tipo_consulta", "General"),
            data.get("estado", "agendada"),
            data.get("motivo", ""),
            bool(data.get("es_turno", False)),
        ),
    )
    return obtener_cita(fila["id"])


def actualizar_estado_cita(cita_id, estado):
    """Actualiza el estado de una cita.

    Args:
        cita_id: identificador de la cita.
        estado: nuevo estado ('agendada','en_curso','cancelada','atendida','facturada').
    Returns:
        dict | None: cita actualizada o None.
    """
    ejecutar("UPDATE citas SET estado = %s WHERE id = %s", (estado, cita_id))
    return obtener_cita(cita_id)


def cancelar_cita(cita_id, motivo=None):
    """Cancela una cita.

    Args:
        cita_id: identificador de la cita.
        motivo: motivo de cancelación (opcional).
    Returns:
        dict | None: cita actualizada o None.
    """
    if motivo:
        ejecutar(
            "UPDATE citas SET estado = 'cancelada', motivo_cancelacion = %s "
            "WHERE id = %s",
            (motivo, cita_id),
        )
    else:
        ejecutar(
            "UPDATE citas SET estado = 'cancelada' WHERE id = %s",
            (cita_id,),
        )
    return obtener_cita(cita_id)


def existe_cruce_medico(medico_id, fecha, hora, excluir_cita_id=None):
    """Verifica si el médico ya tiene una cita en la misma fecha y hora.

    Args:
        medico_id: identificador del médico.
        fecha: fecha YYYY-MM-DD.
        hora: hora HH:MM.
        excluir_cita_id: id de cita a ignorar (útil al reprogramar).
    Returns:
        bool: True si existe cruce.
    """
    sql = """
        SELECT 1
          FROM citas
         WHERE medico_id = %s
           AND fecha = %s::date
           AND hora = %s::time
           AND estado <> 'cancelada'
    """
    valores = [medico_id, fecha, hora]
    if excluir_cita_id:
        sql += " AND id <> %s"
        valores.append(excluir_cita_id)
    sql += " LIMIT 1"
    return consultar_uno(sql, tuple(valores)) is not None


def existe_turno_dia(paciente_id, fecha, excluir_cita_id=None):
    """Verifica si el paciente ya tiene un turno/cita activo ese día.

    Args:
        paciente_id: identificador del paciente.
        fecha: fecha YYYY-MM-DD.
        excluir_cita_id: id a ignorar.
    Returns:
        bool: True si ya tiene turno ese día.
    """
    sql = """
        SELECT 1
          FROM citas
         WHERE paciente_id = %s
           AND fecha = %s::date
           AND estado <> 'cancelada'
    """
    valores = [paciente_id, fecha]
    if excluir_cita_id:
        sql += " AND id <> %s"
        valores.append(excluir_cita_id)
    sql += " LIMIT 1"
    return consultar_uno(sql, tuple(valores)) is not None


def listar_citas_por_paciente(paciente_id, fecha=None, estado=None):
    """Lista citas de un paciente con filtros opcionales.

    Args:
        paciente_id: identificador del paciente.
        fecha: filtro por fecha (opcional).
        estado: filtro por estado (opcional).
    Returns:
        list[dict]: citas del paciente.
    """
    filtros = {"paciente_id": paciente_id}
    if fecha:
        filtros["fecha"] = fecha
    if estado:
        filtros["estado"] = estado
    return listar_citas(filtros)


def crear_turno(data):
    """Registra un turno sin cita previa (walk-in).

    Args:
        data (dict): paciente_id, medico_id, fecha, hora, tipo_consulta,
            motivo.
    Returns:
        dict: turno/cita creado con id y es_turno=True.
    """
    payload = dict(data)
    payload["es_turno"] = True
    payload.setdefault("estado", "agendada")
    return crear_cita(payload)
