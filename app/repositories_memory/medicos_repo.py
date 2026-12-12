"""Repositorio de médicos, horarios y disponibilidad (versión en memoria)."""
from copy import deepcopy
from datetime import datetime
from app.repositories_memory.store import medicos, horarios, especialidades, citas, next_id


def _especialidad_nombre(especialidad_id):
    for e in especialidades:
        if e["id"] == especialidad_id:
            return e["nombre"]
    return None


def _medico_row(m):
    row = deepcopy(m)
    row["especialidad_nombre"] = _especialidad_nombre(m.get("especialidad_id"))
    return row


def listar_medicos():
    """Retorna todos los médicos.

    Returns:
        list[dict]: médicos con id, nombre, apellido, especialidad_id,
        especialidad_nombre, activo.
    """
    return [_medico_row(m) for m in medicos]


def obtener_medico(medico_id):
    """Obtiene un médico por id.

    Args:
        medico_id: identificador del médico.
    Returns:
        dict | None: datos del médico o None.
    """
    medico_id = int(medico_id)
    for m in medicos:
        if m["id"] == medico_id:
            return _medico_row(m)
    return None


def crear_medico(data):
    """Crea un médico.

    Args:
        data (dict): nombre, apellido, especialidad_id, activo.
    Returns:
        dict: médico creado con id.
    """
    item = {
        "id": next_id("medico"),
        "nombre": data.get("nombre", "").strip(),
        "apellido": data.get("apellido", "").strip(),
        "especialidad_id": int(data["especialidad_id"]) if data.get("especialidad_id") else None,
        "activo": bool(data.get("activo", True)),
    }
    medicos.append(item)
    return _medico_row(item)


def actualizar_medico(medico_id, data):
    """Actualiza un médico.

    Args:
        medico_id: identificador del médico.
        data (dict): campos a actualizar.
    Returns:
        dict | None: médico actualizado o None.
    """
    medico_id = int(medico_id)
    for m in medicos:
        if m["id"] == medico_id:
            for k in ["nombre", "apellido", "especialidad_id", "activo"]:
                if k in data:
                    m[k] = data[k]
            return _medico_row(m)
    return None


def eliminar_medico(medico_id):
    """Elimina o desactiva un médico.

    Args:
        medico_id: identificador del médico.
    Returns:
        bool: True si se eliminó/desactivó, False si no existía.
    """
    medico_id = int(medico_id)
    for i, m in enumerate(medicos):
        if m["id"] == medico_id:
            medicos.pop(i)
            return True
    return False


def listar_medicos_por_especialidad(especialidad_id):
    """Lista médicos activos de una especialidad.

    Args:
        especialidad_id: identificador de la especialidad.
    Returns:
        list[dict]: médicos de la especialidad.
    """
    especialidad_id = int(especialidad_id)
    return [_medico_row(m) for m in medicos if m.get("especialidad_id") == especialidad_id and m.get("activo", True)]


def _hora_en_rango(hora, inicio, fin):
    return inicio <= hora < fin


def _medico_tiene_horario(medico_id, fecha, hora):
    try:
        dia = datetime.strptime(fecha, "%Y-%m-%d").weekday()
    except Exception:
        return False
    for h in horarios:
        if h["medico_id"] == medico_id and h["dia_semana"] == dia:
            if _hora_en_rango(hora, h["hora_inicio"], h["hora_fin"]):
                return True
    return False


def _medico_tiene_cruce(medico_id, fecha, hora):
    for c in citas:
        if c["medico_id"] == medico_id and c["fecha"] == fecha and c["hora"] == hora:
            if c["estado"] not in ("cancelada",):
                return True
    return False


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
    especialidad_id = int(especialidad_id)
    resultado = []
    for m in medicos:
        if m.get("especialidad_id") != especialidad_id or not m.get("activo", True):
            continue
        if not _medico_tiene_horario(m["id"], fecha, hora):
            continue
        if _medico_tiene_cruce(m["id"], fecha, hora):
            continue
        resultado.append(_medico_row(m))
    return resultado


def listar_horarios(medico_id=None):
    """Lista horarios, opcionalmente filtrados por médico.

    Args:
        medico_id: identificador del médico (opcional).
    Returns:
        list[dict]: horarios con id, medico_id, medico_nombre, dia_semana,
        hora_inicio, hora_fin.
    """
    res = []
    for h in horarios:
        if medico_id is not None and h["medico_id"] != int(medico_id):
            continue
        row = deepcopy(h)
        med = obtener_medico(h["medico_id"])
        row["medico_nombre"] = f"{med['nombre']} {med['apellido']}" if med else None
        res.append(row)
    return res


def obtener_horario(horario_id):
    """Obtiene un horario por id.

    Args:
        horario_id: identificador del horario.
    Returns:
        dict | None.
    """
    horario_id = int(horario_id)
    for h in horarios:
        if h["id"] == horario_id:
            row = deepcopy(h)
            med = obtener_medico(h["medico_id"])
            row["medico_nombre"] = f"{med['nombre']} {med['apellido']}" if med else None
            return row
    return None


def crear_horario(data):
    """Crea un horario para un médico.

    Args:
        data (dict): medico_id, dia_semana (0=lunes..6=domingo),
            hora_inicio (HH:MM), hora_fin (HH:MM).
    Returns:
        dict: horario creado con id.
    """
    item = {
        "id": next_id("horario"),
        "medico_id": int(data["medico_id"]),
        "dia_semana": int(data["dia_semana"]),
        "hora_inicio": data["hora_inicio"],
        "hora_fin": data["hora_fin"],
    }
    horarios.append(item)
    return obtener_horario(item["id"])


def actualizar_horario(horario_id, data):
    """Actualiza un horario.

    Args:
        horario_id: identificador del horario.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    horario_id = int(horario_id)
    for h in horarios:
        if h["id"] == horario_id:
            for k in ["medico_id", "dia_semana", "hora_inicio", "hora_fin"]:
                if k in data:
                    h[k] = data[k]
            return obtener_horario(horario_id)
    return None


def eliminar_horario(horario_id):
    """Elimina un horario.

    Args:
        horario_id: identificador del horario.
    Returns:
        bool: True si se eliminó.
    """
    horario_id = int(horario_id)
    for i, h in enumerate(horarios):
        if h["id"] == horario_id:
            horarios.pop(i)
            return True
    return False
