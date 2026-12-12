"""Repositorio de citas y turnos (versión en memoria)."""
from copy import deepcopy
from app.repositories_memory.store import citas, pacientes, medicos, next_id


def _paciente_nombre(paciente_id):
    for p in pacientes:
        if p["id"] == paciente_id:
            return f"{p['nombre']} {p['apellido']}"
    return None


def _medico_nombre(medico_id):
    for m in medicos:
        if m["id"] == medico_id:
            return f"{m['nombre']} {m['apellido']}"
    return None


def _cita_row(c):
    row = deepcopy(c)
    row["paciente_nombre"] = _paciente_nombre(c.get("paciente_id"))
    row["medico_nombre"] = _medico_nombre(c.get("medico_id"))
    return row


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
    res = []
    for c in citas:
        if filtros.get("paciente_id") and c["paciente_id"] != int(filtros["paciente_id"]):
            continue
        if filtros.get("medico_id") and c["medico_id"] != int(filtros["medico_id"]):
            continue
        if filtros.get("fecha") and c["fecha"] != filtros["fecha"]:
            continue
        if filtros.get("estado") and c["estado"] != filtros["estado"]:
            continue
        if filtros.get("fecha_desde") and c["fecha"] < filtros["fecha_desde"]:
            continue
        if filtros.get("fecha_hasta") and c["fecha"] > filtros["fecha_hasta"]:
            continue
        res.append(_cita_row(c))
    # ordenar por fecha/hora desc
    res.sort(key=lambda x: (x.get("fecha", ""), x.get("hora", "")), reverse=True)
    return res


def obtener_cita(cita_id):
    """Obtiene una cita por id.

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    cita_id = int(cita_id)
    for c in citas:
        if c["id"] == cita_id:
            return _cita_row(c)
    return None


def crear_cita(data):
    """Crea una cita agendada.

    Args:
        data (dict): paciente_id, medico_id, fecha, hora, tipo_consulta,
            motivo, estado (por defecto 'agendada'), es_turno (bool).
    Returns:
        dict: cita creada con id.
    """
    item = {
        "id": next_id("cita"),
        "paciente_id": int(data["paciente_id"]),
        "medico_id": int(data["medico_id"]),
        "fecha": data["fecha"],
        "hora": data["hora"],
        "tipo_consulta": data.get("tipo_consulta", "General"),
        "estado": data.get("estado", "agendada"),
        "motivo": data.get("motivo", ""),
        "es_turno": bool(data.get("es_turno", False)),
    }
    citas.append(item)
    return _cita_row(item)


def actualizar_estado_cita(cita_id, estado):
    """Actualiza el estado de una cita.

    Args:
        cita_id: identificador de la cita.
        estado: nuevo estado ('agendada','en_curso','cancelada','atendida','facturada').
    Returns:
        dict | None: cita actualizada o None.
    """
    cita_id = int(cita_id)
    for c in citas:
        if c["id"] == cita_id:
            c["estado"] = estado
            return _cita_row(c)
    return None


def cancelar_cita(cita_id, motivo=None):
    """Cancela una cita.

    Args:
        cita_id: identificador de la cita.
        motivo: motivo de cancelación (opcional).
    Returns:
        dict | None: cita actualizada o None.
    """
    cita_id = int(cita_id)
    for c in citas:
        if c["id"] == cita_id:
            c["estado"] = "cancelada"
            if motivo:
                c["motivo_cancelacion"] = motivo
            return _cita_row(c)
    return None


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
    medico_id = int(medico_id)
    excluir = int(excluir_cita_id) if excluir_cita_id else None
    for c in citas:
        if c["id"] == excluir:
            continue
        if c["medico_id"] == medico_id and c["fecha"] == fecha and c["hora"] == hora:
            if c["estado"] not in ("cancelada",):
                return True
    return False


def existe_turno_dia(paciente_id, fecha, excluir_cita_id=None):
    """Verifica si el paciente ya tiene un turno/cita activo ese día.

    Args:
        paciente_id: identificador del paciente.
        fecha: fecha YYYY-MM-DD.
        excluir_cita_id: id a ignorar.
    Returns:
        bool: True si ya tiene turno ese día.
    """
    paciente_id = int(paciente_id)
    excluir = int(excluir_cita_id) if excluir_cita_id else None
    for c in citas:
        if c["id"] == excluir:
            continue
        if c["paciente_id"] == paciente_id and c["fecha"] == fecha:
            if c["estado"] not in ("cancelada",):
                return True
    return False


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
