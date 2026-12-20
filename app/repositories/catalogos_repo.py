"""Repositorio de catálogos administrativos (implementación SQL).

Cubre: especialidades, aseguradoras, convenios, descuentos/beneficios, servicios.
Todas las proyecciones y órdenes son constantes definidas aquí; los valores de
entrada siempre se enlazan con ``%s``.
"""

from app.repositories._helpers import (
    actualizar_fila,
    consultar_todos,
    consultar_uno,
    ejecutar,
)

_SELECCION_ESPECIALIDAD = "SELECT id, nombre, descripcion, activa FROM especialidades"
_SELECCION_ASEGURADORA = "SELECT id, nombre, telefono, activa FROM aseguradoras"
_SELECCION_CONVENIO = """
    SELECT c.id, c.nombre, c.aseguradora_id,
           a.nombre AS aseguradora_nombre,
           c.descuento_porcentaje, c.condiciones, c.activo
      FROM convenios c
      LEFT JOIN aseguradoras a ON a.id = c.aseguradora_id
"""
_SELECCION_DESCUENTO = """
    SELECT id, nombre, porcentaje, categoria_aplicable, activo FROM descuentos
"""
_SELECCION_SERVICIO = "SELECT id, nombre, costo, activo FROM servicios"


# --- Especialidades ---------------------------------------------------------

def listar_especialidades():
    """Lista especialidades.

    Returns:
        list[dict]: id, nombre, descripcion, activa.
    """
    return consultar_todos(_SELECCION_ESPECIALIDAD + " ORDER BY id")


def obtener_especialidad(especialidad_id):
    """Obtiene una especialidad por id."""
    return consultar_uno(
        _SELECCION_ESPECIALIDAD + " WHERE id = %s", (especialidad_id,)
    )


def crear_especialidad(data):
    """Crea una especialidad.

    Args:
        data (dict): nombre, descripcion, activa.
    Returns:
        dict.
    """
    return consultar_uno(
        """
        INSERT INTO especialidades (nombre, descripcion, activa)
        VALUES (%s, %s, %s)
        RETURNING id, nombre, descripcion, activa
        """,
        (
            str(data.get("nombre", "")).strip(),
            str(data.get("descripcion", "")).strip(),
            bool(data.get("activa", True)),
        ),
    )


def actualizar_especialidad(especialidad_id, data):
    """Actualiza una especialidad."""
    actualizar_fila(
        "especialidades", "id", especialidad_id, data,
        ("nombre", "descripcion", "activa"),
    )
    return obtener_especialidad(especialidad_id)


def eliminar_especialidad(especialidad_id):
    """Elimina una especialidad.

    Returns:
        bool.
    """
    return ejecutar(
        "DELETE FROM especialidades WHERE id = %s", (especialidad_id,)
    ) > 0


# --- Aseguradoras -----------------------------------------------------------

def listar_aseguradoras():
    """Lista aseguradoras.

    Returns:
        list[dict]: id, nombre, telefono, activa.
    """
    return consultar_todos(_SELECCION_ASEGURADORA + " ORDER BY id")


def obtener_aseguradora(aseguradora_id):
    """Obtiene una aseguradora por id."""
    return consultar_uno(
        _SELECCION_ASEGURADORA + " WHERE id = %s", (aseguradora_id,)
    )


def crear_aseguradora(data):
    """Crea una aseguradora.

    Args:
        data (dict): nombre, telefono, activa.
    Returns:
        dict.
    """
    return consultar_uno(
        """
        INSERT INTO aseguradoras (nombre, telefono, activa)
        VALUES (%s, %s, %s)
        RETURNING id, nombre, telefono, activa
        """,
        (
            str(data.get("nombre", "")).strip(),
            str(data.get("telefono", "")).strip(),
            bool(data.get("activa", True)),
        ),
    )


def actualizar_aseguradora(aseguradora_id, data):
    """Actualiza una aseguradora."""
    actualizar_fila(
        "aseguradoras", "id", aseguradora_id, data,
        ("nombre", "telefono", "activa"),
    )
    return obtener_aseguradora(aseguradora_id)


def eliminar_aseguradora(aseguradora_id):
    """Elimina una aseguradora.

    Returns:
        bool.
    """
    return ejecutar(
        "DELETE FROM aseguradoras WHERE id = %s", (aseguradora_id,)
    ) > 0


# --- Convenios --------------------------------------------------------------

def listar_convenios():
    """Lista convenios.

    Returns:
        list[dict]: id, nombre, aseguradora_id, aseguradora_nombre,
        descuento_porcentaje, condiciones, activo.
    """
    return consultar_todos(_SELECCION_CONVENIO + " ORDER BY c.id")


def obtener_convenio(convenio_id):
    """Obtiene un convenio por id."""
    return consultar_uno(
        _SELECCION_CONVENIO + " WHERE c.id = %s", (convenio_id,)
    )


def crear_convenio(data):
    """Crea un convenio.

    Args:
        data (dict): nombre, aseguradora_id, descuento_porcentaje, condiciones, activo.
    Returns:
        dict.
    """
    fila = consultar_uno(
        """
        INSERT INTO convenios
            (nombre, aseguradora_id, descuento_porcentaje, condiciones, activo)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            str(data.get("nombre", "")).strip(),
            int(data["aseguradora_id"]) if data.get("aseguradora_id") else None,
            float(data.get("descuento_porcentaje", 0)),
            str(data.get("condiciones", "")).strip(),
            bool(data.get("activo", True)),
        ),
    )
    return obtener_convenio(fila["id"])


def actualizar_convenio(convenio_id, data):
    """Actualiza un convenio."""
    actualizar_fila(
        "convenios", "id", convenio_id, data,
        ("nombre", "aseguradora_id", "descuento_porcentaje", "condiciones", "activo"),
    )
    return obtener_convenio(convenio_id)


def eliminar_convenio(convenio_id):
    """Elimina un convenio.

    Returns:
        bool.
    """
    return ejecutar("DELETE FROM convenios WHERE id = %s", (convenio_id,)) > 0


# --- Descuentos / Beneficios ------------------------------------------------

def listar_descuentos():
    """Lista descuentos/beneficios.

    Returns:
        list[dict]: id, nombre, porcentaje, categoria_aplicable, activo.
    """
    return consultar_todos(_SELECCION_DESCUENTO + " ORDER BY id")


def obtener_descuento(descuento_id):
    """Obtiene un descuento por id."""
    return consultar_uno(
        _SELECCION_DESCUENTO + " WHERE id = %s", (descuento_id,)
    )


def crear_descuento(data):
    """Crea un descuento/beneficio.

    Args:
        data (dict): nombre, porcentaje, categoria_aplicable, activo.
    Returns:
        dict.
    """
    return consultar_uno(
        """
        INSERT INTO descuentos (nombre, porcentaje, categoria_aplicable, activo)
        VALUES (%s, %s, %s, %s)
        RETURNING id, nombre, porcentaje, categoria_aplicable, activo
        """,
        (
            str(data.get("nombre", "")).strip(),
            float(data.get("porcentaje", 0)),
            data.get("categoria_aplicable", "particular"),
            bool(data.get("activo", True)),
        ),
    )


def actualizar_descuento(descuento_id, data):
    """Actualiza un descuento."""
    actualizar_fila(
        "descuentos", "id", descuento_id, data,
        ("nombre", "porcentaje", "categoria_aplicable", "activo"),
    )
    return obtener_descuento(descuento_id)


def eliminar_descuento(descuento_id):
    """Elimina un descuento.

    Returns:
        bool.
    """
    return ejecutar(
        "DELETE FROM descuentos WHERE id = %s", (descuento_id,)
    ) > 0


# --- Servicios ---------------------------------------------------------------

def listar_servicios():
    """Lista servicios adicionales.

    Returns:
        list[dict]: id, nombre, costo, activo.
    """
    return consultar_todos(_SELECCION_SERVICIO + " ORDER BY id")


def obtener_servicio(servicio_id):
    """Obtiene un servicio por id."""
    return consultar_uno(
        _SELECCION_SERVICIO + " WHERE id = %s", (servicio_id,)
    )


def crear_servicio(data):
    """Crea un servicio.

    Args:
        data (dict): nombre, costo, activo.
    Returns:
        dict.
    """
    return consultar_uno(
        """
        INSERT INTO servicios (nombre, costo, activo)
        VALUES (%s, %s, %s)
        RETURNING id, nombre, costo, activo
        """,
        (
            str(data.get("nombre", "")).strip(),
            float(data.get("costo", 0)),
            bool(data.get("activo", True)),
        ),
    )


def actualizar_servicio(servicio_id, data):
    """Actualiza un servicio."""
    actualizar_fila(
        "servicios", "id", servicio_id, data,
        ("nombre", "costo", "activo"),
    )
    return obtener_servicio(servicio_id)


def eliminar_servicio(servicio_id):
    """Elimina un servicio.

    Returns:
        bool.
    """
    return ejecutar("DELETE FROM servicios WHERE id = %s", (servicio_id,)) > 0
