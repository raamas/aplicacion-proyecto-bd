"""Repositorio de pacientes (pendiente de implementación SQL).

Cada función define la interfaz que usa la capa de servicios.
El equipo debe completar el cuerpo con acceso a PostgreSQL usando
get_connection() de connection.py. No usar ORM.
"""


def listar_pacientes():
    """Retorna la lista de pacientes registrados.

    Returns:
        list[dict]: pacientes con llaves como id, identificacion, nombre,
        apellido, telefono, correo, categoria, aseguradora_id, activo.
    """
    pass


def obtener_paciente(paciente_id):
    """Obtiene un paciente por su identificador interno.

    Args:
        paciente_id: identificador del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    pass


def buscar_paciente_por_identificacion(identificacion):
    """Busca un paciente por su número de identificación.

    Args:
        identificacion: documento/identificación del paciente.
    Returns:
        dict | None: datos del paciente o None si no existe.
    """
    pass


def crear_paciente(data):
    """Registra un nuevo paciente.

    Args:
        data (dict): identificacion, nombre, apellido, telefono, correo,
            categoria ('afiliado'|'particular'|'convenio'), aseguradora_id,
            activo.
    Returns:
        dict: paciente creado con su id asignado.
    """
    pass


def actualizar_paciente(paciente_id, data):
    """Actualiza los datos de un paciente existente.

    Args:
        paciente_id: identificador del paciente.
        data (dict): campos a actualizar (mismos que crear_paciente).
    Returns:
        dict | None: paciente actualizado o None si no existe.
    """
    pass
