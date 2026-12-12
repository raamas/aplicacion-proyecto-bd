"""Repositorio de citas y turnos (pendiente de SQL)."""


def listar_citas(filtros=None):
    """Lista citas con filtros opcionales.

    Args:
        filtros (dict | None): puede incluir paciente_id, medico_id, fecha,
            estado, fecha_desde, fecha_hasta.
    Returns:
        list[dict]: citas con id, paciente_id, paciente_nombre, medico_id,
        medico_nombre, fecha, hora, tipo_consulta, estado, motivo, es_turno.
    """
    pass


def obtener_cita(cita_id):
    """Obtiene una cita por id.

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    pass


def crear_cita(data):
    """Crea una cita agendada.

    Args:
        data (dict): paciente_id, medico_id, fecha, hora, tipo_consulta,
            motivo, estado (por defecto 'agendada'), es_turno (bool).
    Returns:
        dict: cita creada con id.
    """
    pass


def actualizar_estado_cita(cita_id, estado):
    """Actualiza el estado de una cita.

    Args:
        cita_id: identificador de la cita.
        estado: nuevo estado ('agendada','en_curso','cancelada','atendida','facturada').
    Returns:
        dict | None: cita actualizada o None.
    """
    pass


def cancelar_cita(cita_id, motivo=None):
    """Cancela una cita.

    Args:
        cita_id: identificador de la cita.
        motivo: motivo de cancelación (opcional).
    Returns:
        dict | None: cita actualizada o None.
    """
    pass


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
    pass


def existe_turno_dia(paciente_id, fecha, excluir_cita_id=None):
    """Verifica si el paciente ya tiene un turno/cita activo ese día.

    Args:
        paciente_id: identificador del paciente.
        fecha: fecha YYYY-MM-DD.
        excluir_cita_id: id a ignorar.
    Returns:
        bool: True si ya tiene turno ese día.
    """
    pass


def listar_citas_por_paciente(paciente_id, fecha=None, estado=None):
    """Lista citas de un paciente con filtros opcionales.

    Args:
        paciente_id: identificador del paciente.
        fecha: filtro por fecha (opcional).
        estado: filtro por estado (opcional).
    Returns:
        list[dict]: citas del paciente.
    """
    pass


def crear_turno(data):
    """Registra un turno sin cita previa (walk-in).

    Args:
        data (dict): paciente_id, medico_id, fecha, hora, tipo_consulta,
            motivo.
    Returns:
        dict: turno/cita creado con id y es_turno=True.
    """
    pass
