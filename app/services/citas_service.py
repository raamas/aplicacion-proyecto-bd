"""Lógica de negocio para citas/consultas (esquema salud_vital.sql).

La BD modela todo en la tabla `consulta` con estados PROGRAMADA / EN_CURSO /
FINALIZADA / CANCELADA. La capa de negocio habla en minúsculas y usa un estado
derivado más, "facturada", que no se almacena: existe cuando la consulta tiene
fila en `factura`.

Reglas:
  - Dos consultas activas del mismo médico no pueden solaparse: cada una ocupa
    [hora, hora + tipo_consulta.duracion_minutos).
  - La consulta debe caber completa en una franja de `horario` del médico.
  - Un paciente tiene derecho a una sola atención activa por día.
  - Solo se cancela una cita PROGRAMADA; solo se finaliza una consulta EN_CURSO.
  - La llegada solo aplica a una cita PROGRAMADA y registra `hora_llegada`.
"""
from datetime import date, datetime
from app.repo_provider import repo

ESTADOS = {"agendada", "en_curso", "cancelada", "atendida", "facturada"}


def listar_citas(filtros=None):
    return repo("citas").listar_citas(filtros or {})


def obtener_cita(cita_id):
    return repo("citas").obtener_cita(cita_id)


def resumen_del_dia(fecha):
    """Conteos del día para el tablero de recepción."""
    return repo("citas").resumen_dia(fecha)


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
    for campo, fmt, label in [("fecha", "%Y-%m-%d", "fecha"), ("hora", "%H:%M", "hora")]:
        val = data.get(campo)
        if val:
            try:
                datetime.strptime(val, fmt)
            except ValueError:
                errores.append(f"La {label} no tiene un formato válido.")
    return errores


def _validar_partes(data):
    """Paciente y médico deben existir; el tipo de consulta debe estar en el catálogo."""
    errores = []
    if not repo("pacientes").obtener_paciente(data["paciente_id"]):
        errores.append("El paciente no existe.")
    medico = repo("medicos").obtener_medico(data["medico_id"])
    if not medico:
        errores.append("El médico no existe.")
    elif not (medico.get("especialidades") or medico.get("especialidad_id")):
        # Sin medico_especialidad el médico no aparece en disponibilidad.
        errores.append("El médico no tiene especialidad asignada; asígnela en Administración.")
    if not errores and not repo("facturacion").obtener_tarifa_aplicable(data["tipo_consulta"]):
        errores.append(f"El tipo de consulta '{data['tipo_consulta']}' no existe en el catálogo.")
    return errores


def _validar_agenda(data):
    if not repo("medicos").medico_atiende(
        data["medico_id"], data["fecha"], data["hora"], data["tipo_consulta"]
    ):
        return ["El médico no atiende en esa fecha y hora según su horario registrado "
                "(la consulta debe caber completa en una franja)."]
    if repo("citas").existe_cruce_medico(
        data["medico_id"], data["fecha"], data["hora"], data["tipo_consulta"]
    ):
        return ["El médico ya tiene una consulta que se cruza con esa hora."]
    if repo("citas").existe_turno_dia(data["paciente_id"], data["fecha"]):
        return ["El paciente ya tiene un turno/cita activo ese día."]
    return []


def agendar_cita(data):
    """Agenda una consulta (cita previa)."""
    errores = _validar_datos_cita(data)
    if errores:
        return {"ok": False, "errores": errores}
    errores = _validar_partes(data)
    if errores:
        return {"ok": False, "errores": errores}

    if data["fecha"] < date.today().isoformat():
        return {"ok": False, "errores": ["No se puede agendar una cita en una fecha pasada."]}
    errores = _validar_agenda(data)
    if errores:
        return {"ok": False, "errores": errores}

    cita = repo("citas").crear_cita(data)
    if not cita:
        # El INSERT ... WHERE NOT EXISTS también protege el cruce: cubre la
        # condición de carrera entre dos recepcionistas.
        return {"ok": False, "errores": ["No se pudo agendar: la hora fue tomada o el tipo de consulta es inválido."]}
    return {"ok": True, "cita": cita}


def cancelar_cita(cita_id, motivo=None):
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}
    if cita["estado"] != "agendada":
        return {"ok": False, "errores": ["Solo se puede cancelar una cita agendada."]}
    cita = repo("citas").cancelar_cita(cita_id, motivo)
    return {"ok": True, "cita": cita}


def registrar_llegada(cita_id):
    """Registra la llegada del paciente: verifica reserva y pasa a 'en curso'.

    `numero_turno` se reserva para las atenciones sin cita; la cita agendada
    conserva su hora como referencia y recibe `hora_llegada`.
    """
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
    if cita["estado"] != "en_curso":
        return {"ok": False, "errores": ["Solo se puede finalizar una consulta en curso (registre primero la llegada)."]}
    cita = repo("citas").actualizar_estado_cita(cita_id, "atendida")
    return {"ok": True, "cita": cita}


def asignar_turno(data):
    """Atención sin cita previa: verifica disponibilidad y asigna turno."""
    errores = _validar_datos_cita(data)
    if errores:
        return {"ok": False, "errores": errores}
    errores = _validar_partes(data)
    if errores:
        return {"ok": False, "errores": errores}

    errores = _validar_agenda(data)
    if errores:
        return {"ok": False, "errores": errores}

    turno = repo("citas").crear_turno(data)
    if not turno:
        return {"ok": False, "errores": ["No se pudo asignar el turno (hora tomada o clave de turno duplicada)."]}
    return {"ok": True, "cita": turno}


def listar_por_paciente(paciente_id, fecha=None, estado=None):
    return repo("citas").listar_citas_por_paciente(paciente_id, fecha=fecha, estado=estado)
