"""Repositorio de pacientes (versión en memoria para pruebas)."""
from copy import deepcopy
from app.repositories_memory.store import pacientes, next_id


def listar_pacientes():
    """Retorna la lista de pacientes registrados.

    Returns:
        list[dict]: pacientes con llaves como id, identificacion, nombre,
        apellido, telefono, correo, categoria, aseguradora_id, activo.
    """
    return [deepcopy(p) for p in pacientes]


def obtener_paciente(paciente_id):
    """Obtiene un paciente por su identificador interno.

    Args:
        paciente_id: identificador del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    paciente_id = int(paciente_id)
    for p in pacientes:
        if p["id"] == paciente_id:
            return deepcopy(p)
    return None


def buscar_paciente_por_identificacion(identificacion):
    """Busca un paciente por su número de identificación.

    Args:
        identificacion: documento/identificación del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    identificacion = str(identificacion).strip()
    for p in pacientes:
        if str(p["identificacion"]) == identificacion:
            return deepcopy(p)
    return None


def crear_paciente(data):
    """Registra un nuevo paciente.

    Args:
        data (dict): identificacion, nombre, apellido, telefono, correo,
            categoria ('afiliado'|'particular'|'convenio'), aseguradora_id,
            activo.
    Returns:
        dict: paciente creado con su id asignado.
    """
    nuevo = {
        "id": next_id("paciente"),
        "identificacion": str(data.get("identificacion", "")).strip(),
        "nombre": data.get("nombre", "").strip(),
        "apellido": data.get("apellido", "").strip(),
        "telefono": data.get("telefono", "").strip(),
        "correo": data.get("correo", "").strip(),
        "categoria": data.get("categoria", "particular"),
        "aseguradora_id": data.get("aseguradora_id"),
        "activo": bool(data.get("activo", True)),
    }
    pacientes.append(nuevo)
    return deepcopy(nuevo)


def actualizar_paciente(paciente_id, data):
    """Actualiza los datos de un paciente existente.

    Args:
        paciente_id: identificador del paciente.
        data (dict): campos a actualizar (mismos que crear_paciente).
    Returns:
        dict | None: paciente actualizado o None si no existe.
    """
    paciente_id = int(paciente_id)
    for p in pacientes:
        if p["id"] == paciente_id:
            for k in ["identificacion", "nombre", "apellido", "telefono", "correo", "categoria", "aseguradora_id", "activo"]:
                if k in data:
                    p[k] = data[k]
            return deepcopy(p)
    return None
