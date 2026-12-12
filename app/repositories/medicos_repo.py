"""Repositorio de médicos, horarios y disponibilidad (pendiente de SQL)."""


def listar_medicos():
    """Retorna todos los médicos.

    Returns:
        list[dict]: médicos con id, nombre, apellido, especialidad_id,
        especialidad_nombre, activo.
    """
    pass


def obtener_medico(medico_id):
    """Obtiene un médico por id.

    Args:
        medico_id: identificador del médico.
    Returns:
        dict | None: datos del médico o None.
    """
    pass


def crear_medico(data):
    """Crea un médico.

    Args:
        data (dict): nombre, apellido, especialidad_id, activo.
    Returns:
        dict: médico creado con id.
    """
    pass


def actualizar_medico(medico_id, data):
    """Actualiza un médico.

    Args:
        medico_id: identificador del médico.
        data (dict): campos a actualizar.
    Returns:
        dict | None: médico actualizado o None.
    """
    pass


def eliminar_medico(medico_id):
    """Elimina o desactiva un médico.

    Args:
        medico_id: identificador del médico.
    Returns:
        bool: True si se eliminó/desactivó, False si no existía.
    """
    pass


def listar_medicos_por_especialidad(especialidad_id):
    """Lista médicos activos de una especialidad.

    Args:
        especialidad_id: identificador de la especialidad.
    Returns:
        list[dict]: médicos de la especialidad.
    """
    pass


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
    pass


def listar_horarios(medico_id=None):
    """Lista horarios, opcionalmente filtrados por médico.

    Args:
        medico_id: identificador del médico (opcional).
    Returns:
        list[dict]: horarios con id, medico_id, medico_nombre, dia_semana,
        hora_inicio, hora_fin.
    """
    pass


def obtener_horario(horario_id):
    """Obtiene un horario por id.

    Args:
        horario_id: identificador del horario.
    Returns:
        dict | None.
    """
    pass


def crear_horario(data):
    """Crea un horario para un médico.

    Args:
        data (dict): medico_id, dia_semana (0=lunes..6=domingo),
            hora_inicio (HH:MM), hora_fin (HH:MM).
    Returns:
        dict: horario creado con id.
    """
    pass


def actualizar_horario(horario_id, data):
    """Actualiza un horario.

    Args:
        horario_id: identificador del horario.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    pass


def eliminar_horario(horario_id):
    """Elimina un horario.

    Args:
        horario_id: identificador del horario.
    Returns:
        bool: True si se eliminó.
    """
    pass
