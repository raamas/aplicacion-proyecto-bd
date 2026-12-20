"""Lógica de negocio para médicos y horarios (esquema salud_vital.sql).

`medico.identificacion` es PK y `horario` tiene PK compuesta
(`id_medico`, `consecutivo`), por lo que los identificadores viajan como texto
o como id compuesto "medico:consecutivo" en el caso de horarios.
"""
from app.repo_provider import repo


def listar_medicos():
    return repo("medicos").listar_medicos()


def obtener_medico(medico_id):
    return repo("medicos").obtener_medico(medico_id)


def guardar_medico(data, medico_id=None):
    errores = []
    if not (data.get("identificacion") or medico_id):
        errores.append("La identificación del médico es obligatoria.")
    if not (data.get("nombre") or data.get("nombres")):
        errores.append("El nombre es obligatorio.")
    if not (data.get("apellido") or data.get("apellidos")):
        errores.append("El apellido es obligatorio.")
    if not data.get("especialidad_id"):
        errores.append("La especialidad es obligatoria.")
    if errores:
        return {"ok": False, "errores": errores}
    if medico_id:
        return {"ok": True, "item": repo("medicos").actualizar_medico(medico_id, data)}
    return {"ok": True, "item": repo("medicos").crear_medico(data)}


def eliminar_medico(medico_id):
    return repo("medicos").eliminar_medico(medico_id)


def listar_horarios(medico_id=None):
    return repo("medicos").listar_horarios(medico_id)


def obtener_horario(horario_id):
    return repo("medicos").obtener_horario(horario_id)


def guardar_horario(data, horario_id=None):
    errores = []
    if not data.get("medico_id"):
        errores.append("El médico es obligatorio.")
    if data.get("dia_semana") is None or data.get("dia_semana") == "":
        errores.append("El día es obligatorio.")
    if not data.get("hora_inicio"):
        errores.append("La hora de inicio es obligatoria.")
    if not data.get("hora_fin"):
        errores.append("La hora de fin es obligatoria.")
    if data.get("hora_inicio") and data.get("hora_fin") and data["hora_inicio"] >= data["hora_fin"]:
        errores.append("La hora de inicio debe ser menor que la hora de fin.")
    if errores:
        return {"ok": False, "errores": errores}
    payload = {
        "medico_id": str(data["medico_id"]),
        "dia_semana": int(data["dia_semana"]),
        "hora_inicio": data["hora_inicio"],
        "hora_fin": data["hora_fin"],
    }
    if horario_id:
        return {"ok": True, "item": repo("medicos").actualizar_horario(horario_id, payload)}
    return {"ok": True, "item": repo("medicos").crear_horario(payload)}
