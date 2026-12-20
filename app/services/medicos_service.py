"""Lógica de negocio para médicos y horarios (esquema salud_vital.sql).

Reglas que salen del modelo:
  - `medico.identificacion` es PK: obligatoria, única e inmutable.
  - `registro_medico` es NOT NULL y UNIQUE.
  - `id_supervisor` es reflexiva: no puede ser uno mismo y debe existir.
  - La disponibilidad se apoya en `medico_especialidad` (M:N): un médico sin
    especialidad asignada nunca aparece como disponible.
  - `horario` tiene PK compuesta (id_medico, consecutivo) y UNIQUE
    (id_medico, dia, hora_inicio) / (id_medico, dia, hora_fin); `dia` va de 1
    (lunes) a 7 (domingo). La UI usa 0..6 y el repositorio convierte.
  - Las franjas de un mismo médico y día no pueden solaparse.
"""
from app.repo_provider import repo

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def listar_medicos():
    return repo("medicos").listar_medicos()


def obtener_medico(medico_id):
    return repo("medicos").obtener_medico(medico_id)


def validar_medico(data, medico_id=None):
    errores = []
    identificacion = str(data.get("identificacion") or "").strip()
    if medico_id:
        if identificacion and identificacion != str(medico_id):
            errores.append("La identificación del médico es la clave y no se puede modificar.")
    elif not identificacion:
        errores.append("La identificación del médico es obligatoria.")
    if not (data.get("nombre") or data.get("nombres")):
        errores.append("El nombre es obligatorio.")
    if not (data.get("apellido") or data.get("apellidos")):
        errores.append("El apellido es obligatorio.")
    if not str(data.get("registro_medico") or "").strip():
        errores.append("El registro médico es obligatorio.")
    if not (data.get("especialidad_id") or data.get("especialidades")):
        errores.append("Debe asignar al menos una especialidad.")
    supervisor = str(data.get("id_supervisor") or "").strip()
    if supervisor:
        if supervisor == (identificacion or str(medico_id or "")):
            errores.append("Un médico no puede supervisarse a sí mismo.")
        elif not repo("medicos").obtener_medico(supervisor):
            errores.append("El supervisor indicado no existe.")
    for codigo in data.get("especialidades") or [data.get("especialidad_id")]:
        if codigo and not repo("catalogos").obtener_especialidad(codigo):
            errores.append(f"La especialidad {codigo} no existe.")
    return errores


def guardar_medico(data, medico_id=None):
    """Crea o actualiza un médico con sus especialidades y teléfonos."""
    errores = validar_medico(data, medico_id)
    if errores:
        return {"ok": False, "errores": errores}
    if not medico_id and repo("medicos").obtener_medico(data.get("identificacion")):
        return {"ok": False, "errores": ["Ya existe un médico con esa identificación."]}
    if medico_id:
        item = repo("medicos").actualizar_medico(medico_id, data)
        if not item:
            return {"ok": False, "errores": ["No se pudo guardar el médico (registro duplicado)."]}
        return {"ok": True, "item": item}
    item = repo("medicos").crear_medico(data)
    if not item:
        return {"ok": False, "errores": ["No se pudo crear el médico (identificación o registro médico duplicado)."]}
    return {"ok": True, "item": item}


def eliminar_medico(medico_id):
    """Elimina un médico. Bloqueado si tiene consultas registradas (FK)."""
    if repo("citas").listar_citas({"medico_id": medico_id}):
        return {
            "ok": False,
            "errores": [
                "El médico tiene consultas registradas: desactívelo eliminando sus "
                "horarios en lugar de borrarlo."
            ],
        }
    if not repo("medicos").eliminar_medico(medico_id):
        return {"ok": False, "errores": ["El médico no se pudo eliminar."]}
    return {"ok": True}


def listar_horarios(medico_id=None):
    return repo("medicos").listar_horarios(medico_id)


def obtener_horario(horario_id):
    return repo("medicos").obtener_horario(horario_id)


def guardar_horario(data, horario_id=None):
    """Crea o actualiza un horario del médico.

    Valida en la capa de negocio lo que el CHECK de la BD también protege
    (ck_horario_horas) para poder devolver un mensaje comprensible.
    """
    errores = []
    if not data.get("medico_id"):
        errores.append("El médico es obligatorio.")
    elif not repo("medicos").obtener_medico(data["medico_id"]):
        errores.append("El médico indicado no existe.")
    if data.get("dia_semana") in (None, ""):
        errores.append("El día es obligatorio.")
    else:
        try:
            dia = int(data["dia_semana"])
            if dia < 0 or dia > 6:
                errores.append("El día debe estar entre lunes y domingo.")
        except (TypeError, ValueError):
            errores.append("El día debe ser un número.")
    if not data.get("hora_inicio"):
        errores.append("La hora de inicio es obligatoria.")
    if not data.get("hora_fin"):
        errores.append("La hora de fin es obligatoria.")
    if data.get("hora_inicio") and data.get("hora_fin") and data["hora_inicio"] >= data["hora_fin"]:
        errores.append("La hora de inicio debe ser menor que la hora de fin.")
    if errores:
        return {"ok": False, "errores": errores}
    if repo("medicos").existe_cruce_horario(
        data["medico_id"], int(data["dia_semana"]) + 1,
        data["hora_inicio"], data["hora_fin"], horario_id,
    ):
        return {"ok": False, "errores": ["La franja se cruza con otro horario del médico ese día."]}

    payload = {
        "medico_id": str(data["medico_id"]),
        "dia_semana": int(data["dia_semana"]),
        "hora_inicio": data["hora_inicio"],
        "hora_fin": data["hora_fin"],
    }
    if horario_id:
        item = repo("medicos").actualizar_horario(horario_id, payload)
    else:
        item = repo("medicos").crear_horario(payload)
    if not item:
        return {
            "ok": False,
            "errores": ["El horario no se pudo guardar: ya existe otro horario del médico a esa hora."],
        }
    return {"ok": True, "item": item}


def eliminar_horario(horario_id):
    if not repo("medicos").eliminar_horario(horario_id):
        return {"ok": False, "errores": ["El horario no existía."]}
    return {"ok": True}
