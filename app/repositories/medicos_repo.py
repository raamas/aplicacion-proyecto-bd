"""Repositorio de médicos, horarios y disponibilidad (implementación SQL).

La disponibilidad se resuelve en la base de datos (EXISTS / NOT EXISTS) para
no traer filas innecesarias a Python. Se usa ``EXTRACT(ISODOW ...) - 1`` para
convertir el día de la fecha (lunes = 1 en ISO) al criterio ``dia_semana``
del modelo (lunes = 0), que es el mismo que usa ``datetime.weekday()``.
"""

from app.repositories._helpers import (
    actualizar_fila,
    consultar_todos,
    consultar_uno,
    ejecutar,
)

_SELECCION_MEDICO = """
    SELECT m.id, m.nombre, m.apellido, m.especialidad_id,
           e.nombre AS especialidad_nombre, m.activo
      FROM medicos m
      LEFT JOIN especialidades e ON e.id = m.especialidad_id
"""

_SELECCION_HORARIO = """
    SELECT h.id, h.medico_id,
           CONCAT(m.nombre, ' ', m.apellido) AS medico_nombre,
           h.dia_semana, h.hora_inicio, h.hora_fin
      FROM horarios h
      JOIN medicos m ON m.id = h.medico_id
"""


def listar_medicos():
    """Retorna todos los médicos.

    Returns:
        list[dict]: médicos con id, nombre, apellido, especialidad_id,
        especialidad_nombre, activo.
    """
    return consultar_todos(_SELECCION_MEDICO + " ORDER BY m.id")


def obtener_medico(medico_id):
    """Obtiene un médico por id.

    Args:
        medico_id: identificador del médico.
    Returns:
        dict | None: datos del médico o None.
    """
    return consultar_uno(_SELECCION_MEDICO + " WHERE m.id = %s", (medico_id,))


def crear_medico(data):
    """Crea un médico.

    Args:
        data (dict): nombre, apellido, especialidad_id, activo.
    Returns:
        dict: médico creado con id.
    """
    fila = consultar_uno(
        """
        INSERT INTO medicos (nombre, apellido, especialidad_id, activo)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (
            str(data.get("nombre", "")).strip(),
            str(data.get("apellido", "")).strip(),
            int(data["especialidad_id"]) if data.get("especialidad_id") else None,
            bool(data.get("activo", True)),
        ),
    )
    return obtener_medico(fila["id"])


def actualizar_medico(medico_id, data):
    """Actualiza un médico.

    Args:
        medico_id: identificador del médico.
        data (dict): campos a actualizar.
    Returns:
        dict | None: médico actualizado o None.
    """
    actualizar_fila(
        "medicos", "id", medico_id, data,
        ("nombre", "apellido", "especialidad_id", "activo"),
    )
    return obtener_medico(medico_id)


def eliminar_medico(medico_id):
    """Elimina o desactiva un médico.

    Se DESACTIVA en lugar de borrar la fila: el médico puede tener citas e
    horarios históricos protegidos por FK. Es el comportamiento que permite
    la propia firma ("Elimina o desactiva") sin destruir el histórico.

    Args:
        medico_id: identificador del médico.
    Returns:
        bool: True si se eliminó/desactivó, False si no existía.
    """
    return ejecutar(
        "UPDATE medicos SET activo = FALSE WHERE id = %s", (medico_id,)
    ) > 0


def listar_medicos_por_especialidad(especialidad_id):
    """Lista médicos activos de una especialidad.

    Args:
        especialidad_id: identificador de la especialidad.
    Returns:
        list[dict]: médicos de la especialidad.
    """
    return consultar_todos(
        _SELECCION_MEDICO
        + " WHERE m.especialidad_id = %s AND m.activo = TRUE ORDER BY m.id",
        (especialidad_id,),
    )


def listar_disponibles(especialidad_id, fecha, hora):
    """Lista médicos disponibles por especialidad, fecha y hora.

    Args:
        especialidad_id: identificador de la especialidad.
        fecha: fecha de la cita (cadena YYYY-MM-DD).
        hora: hora de la cita (cadena HH:MM).
    Returns:
        list[dict]: médicos que atienden esa especialidad y no tienen
        cruce en la fecha/hora indicada.
    """
    sql = _SELECCION_MEDICO + """
        WHERE m.especialidad_id = %s
          AND m.activo = TRUE
          -- Debe existir un horario que cubra ese día y esa hora
          AND EXISTS (
                SELECT 1
                  FROM horarios h
                 WHERE h.medico_id = m.id
                   AND h.dia_semana = (EXTRACT(ISODOW FROM %s::date)::int - 1)
                   AND h.hora_inicio <= %s::time
                   AND %s::time < h.hora_fin
          )
          -- Y no debe tener una cita activa en ese espacio (canceladas no cuentan)
          AND NOT EXISTS (
                SELECT 1
                  FROM citas c
                 WHERE c.medico_id = m.id
                   AND c.fecha = %s::date
                   AND c.hora = %s::time
                   AND c.estado <> 'cancelada'
          )
        ORDER BY m.id
    """
    return consultar_todos(sql, (especialidad_id, fecha, hora, hora, fecha, hora))


def listar_horarios(medico_id=None):
    """Lista horarios, opcionalmente filtrados por médico.

    Args:
        medico_id: identificador del médico (opcional).
    Returns:
        list[dict]: horarios con id, medico_id, medico_nombre, dia_semana,
        hora_inicio, hora_fin.
    """
    sql = _SELECCION_HORARIO
    params = ()
    if medico_id is not None:
        sql += " WHERE h.medico_id = %s"
        params = (medico_id,)
    return consultar_todos(sql + " ORDER BY h.id", params)


def obtener_horario(horario_id):
    """Obtiene un horario por id.

    Args:
        horario_id: identificador del horario.
    Returns:
        dict | None.
    """
    return consultar_uno(
        _SELECCION_HORARIO + " WHERE h.id = %s", (horario_id,)
    )


def crear_horario(data):
    """Crea un horario para un médico.

    Args:
        data (dict): medico_id, dia_semana (0=lunes..6=domingo),
            hora_inicio (HH:MM), hora_fin (HH:MM).
    Returns:
        dict: horario creado con id.
    """
    fila = consultar_uno(
        """
        INSERT INTO horarios (medico_id, dia_semana, hora_inicio, hora_fin)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (
            int(data["medico_id"]),
            int(data["dia_semana"]),
            data["hora_inicio"],
            data["hora_fin"],
        ),
    )
    return obtener_horario(fila["id"])


def actualizar_horario(horario_id, data):
    """Actualiza un horario.

    Args:
        horario_id: identificador del horario.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    actualizar_fila(
        "horarios", "id", horario_id, data,
        ("medico_id", "dia_semana", "hora_inicio", "hora_fin"),
    )
    return obtener_horario(horario_id)


def eliminar_horario(horario_id):
    """Elimina un horario.

    Args:
        horario_id: identificador del horario.
    Returns:
        bool: True si se eliminó.
    """
    return ejecutar("DELETE FROM horarios WHERE id = %s", (horario_id,)) > 0
