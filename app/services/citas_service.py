"""Lógica de negocio para citas y turnos."""
from datetime import datetime
from app.repo_provider import repo

ESTADOS = {"agendada", "en_curso", "cancelada", "atendida", "facturada"}


def listar_citas(filtros=None):
    return repo("citas").listar_citas(filtros or {})


def obtener_cita(cita_id):
    return repo("citas").obtener_cita(cita_id)


def listar_medicos_disponibles(especialidad_id, fecha, hora):
    if not (especialidad_id and fecha and hora):
        return []
    return repo("medicos").listar_disponibles(especialidad_id, fecha, hora)


def _validar_datos_cita(data):
    errores = []
    if not data.get("paciente_id"):
        errores.append("El paciente es obligatorio.")
    if not data.get("medico_id"):
        errores.append("El médico es obligatorio.")
    if not data.get("fecha"):
        errores.append("La fecha es obligatoria.")
    if not data.get("hora"):
        errores.append("La hora es obligatoria.")
    if not data.get("tipo_consulta"):
        errores.append("El tipo de consulta es obligatorio.")
    # validar formato básico
    for campo, fmt, label in [("fecha", "%Y-%m-%d", "fecha"), ("hora", "%H:%M", "hora")]:
        val = data.get(campo)
        if val:
            try:
                datetime.strptime(val, fmt)
            except ValueError:
                errores.append(f"La {label} no tiene un formato válido.")
    return errores


def agendar_cita(data):
    errores = _validar_datos_cita(data)
    if errores:
        return {"ok": False, "errores": errores}

    paciente = repo("pacientes").obtener_paciente(data["paciente_id"])
    if not paciente:
        return {"ok": False, "errores": ["El paciente no existe."]}
    medico = repo("medicos").obtener_medico(data["medico_id"])
    if not medico:
        return {"ok": False, "errores": ["El médico no existe."]}

    # Regla: sin cruces de horario para un médico
    if repo("citas").existe_cruce_medico(data["medico_id"], data["fecha"], data["hora"]):
        return {"ok": False, "errores": ["El médico ya tiene una cita en esa fecha y hora."]}

    # Regla: turno único por día para el paciente
    if repo("citas").existe_turno_dia(data["paciente_id"], data["fecha"]):
        return {"ok": False, "errores": ["El paciente ya tiene un turno/cita activo ese día."]}

    cita = repo("citas").crear_cita(data)
    return {"ok": True, "cita": cita}


def cancelar_cita(cita_id, motivo=None):
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}
    if cita["estado"] in ("cancelada", "facturada"):
        return {"ok": False, "errores": ["No se puede cancelar una cita cancelada o facturada."]}
    cita = repo("citas").cancelar_cita(cita_id, motivo)
    return {"ok": True, "cita": cita}


def registrar_llegada(cita_id):
    """Marca la cita como 'en curso' (llegada del paciente)."""
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}
    if cita["estado"] != "agendada":
        return {"ok": False, "errores": ["Solo se puede registrar llegada de una cita agendada."]}
    cita = repo("citas").actualizar_estado_cita(cita_id, "en_curso")
    return {"ok": True, "cita": cita}


def marcar_atendida(cita_id):
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}
    if cita["estado"] not in ("agendada", "en_curso"):
        return {"ok": False, "errores": ["Solo se puede marcar como atendida una cita agendada o en curso."]}
    cita = repo("citas").actualizar_estado_cita(cita_id, "atendida")
    return {"ok": True, "cita": cita}


def asignar_turno(data):
    """Asigna turno sin cita previa (walk-in). Aplica mismas reglas de cruce y turno único."""
    errores = _validar_datos_cita(data)
    if errores:
        return {"ok": False, "errores": errores}

    paciente = repo("pacientes").obtener_paciente(data["paciente_id"])
    if not paciente:
        return {"ok": False, "errores": ["El paciente no existe."]}
    medico = repo("medicos").obtener_medico(data["medico_id"])
    if not medico:
        return {"ok": False, "errores": ["El médico no existe."]}

    if repo("citas").existe_cruce_medico(data["medico_id"], data["fecha"], data["hora"]):
        return {"ok": False, "errores": ["El médico ya tiene una cita en esa fecha y hora."]}
    if repo("citas").existe_turno_dia(data["paciente_id"], data["fecha"]):
        return {"ok": False, "errores": ["El paciente ya tiene un turno/cita activo ese día."]}

    turno = repo("citas").crear_turno(data)
    return {"ok": True, "cita": turno}


def listar_por_paciente(paciente_id, fecha=None, estado=None):
    return repo("citas").listar_citas_por_paciente(paciente_id, fecha=fecha, estado=estado)
