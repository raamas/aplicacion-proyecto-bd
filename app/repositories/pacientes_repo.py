"""Repositorio de pacientes (implementación SQL con PostgreSQL, sin ORM).

Cada función define la interfaz que usa la capa de servicios.
Todos los valores se enlazan con marcadores ``%s`` (psycopg2); no hay
concatenación de datos del usuario en las sentencias.
"""

from app.repositories._helpers import (
    actualizar_fila,
    consultar_todos,
    consultar_uno,
)

# Proyección canónica: coincide con las llaves que esperan servicios y vistas.
_SELECCION = """
    SELECT id, identificacion, nombre, apellido, telefono, correo,
           categoria, aseguradora_id, activo
      FROM pacientes
"""
_CAMPOS = (
    "identificacion", "nombre", "apellido", "telefono", "correo",
    "categoria", "aseguradora_id", "activo",
)


def listar_pacientes():
    """Retorna la lista de pacientes registrados.

    Returns:
        list[dict]: pacientes con llaves como id, identificacion, nombre,
        apellido, telefono, correo, categoria, aseguradora_id, activo.
    """
    return consultar_todos(_SELECCION + " ORDER BY id")


def obtener_paciente(paciente_id):
    """Obtiene un paciente por su identificador interno.

    Args:
        paciente_id: identificador del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    return consultar_uno(_SELECCION + " WHERE id = %s", (paciente_id,))


def buscar_paciente_por_identificacion(identificacion):
    """Busca un paciente por su número de identificación.

    Args:
        identificacion: documento/identificación del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    return consultar_uno(
        _SELECCION + " WHERE identificacion = %s",
        (str(identificacion).strip(),),
    )


def crear_paciente(data):
    """Registra un nuevo paciente.

    Args:
        data (dict): identificacion, nombre, apellido, telefono, correo,
            categoria ('afiliado'|'particular'|'convenio'), aseguradora_id,
            activo.
    Returns:
        dict: paciente creado con su id asignado.
    """
    sql = """
        INSERT INTO pacientes
            (identificacion, nombre, apellido, telefono, correo,
             categoria, aseguradora_id, activo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id, identificacion, nombre, apellido, telefono, correo,
                  categoria, aseguradora_id, activo
    """
    valores = (
        str(data.get("identificacion", "")).strip(),
        str(data.get("nombre", "")).strip(),
        str(data.get("apellido", "")).strip(),
        str(data.get("telefono", "")).strip(),
        str(data.get("correo", "")).strip(),
        data.get("categoria", "particular"),
        data.get("aseguradora_id"),
        bool(data.get("activo", True)),
    )
    return consultar_uno(sql, valores)


def actualizar_paciente(paciente_id, data):
    """Actualiza los datos de un paciente existente.

    Args:
        paciente_id: identificador del paciente.
        data (dict): campos a actualizar (mismos que crear_paciente).
    Returns:
        dict | None: paciente actualizado o None si no existe.
    """
    actualizar_fila("pacientes", "id", paciente_id, data, _CAMPOS)
    return obtener_paciente(paciente_id)
