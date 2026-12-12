"""Repositorio de catálogos administrativos (pendiente de SQL).

Cubre: especialidades, aseguradoras, convenios, descuentos/beneficios, servicios.
"""


# --- Especialidades ---

def listar_especialidades():
    """Lista especialidades.

    Returns:
        list[dict]: id, nombre, descripcion, activa.
    """
    pass


def obtener_especialidad(especialidad_id):
    """Obtiene una especialidad por id."""
    pass


def crear_especialidad(data):
    """Crea una especialidad.

    Args:
        data (dict): nombre, descripcion, activa.
    Returns:
        dict.
    """
    pass


def actualizar_especialidad(especialidad_id, data):
    """Actualiza una especialidad."""
    pass


def eliminar_especialidad(especialidad_id):
    """Elimina una especialidad.

    Returns:
        bool.
    """
    pass


# --- Aseguradoras ---

def listar_aseguradoras():
    """Lista aseguradoras.

    Returns:
        list[dict]: id, nombre, telefono, activa.
    """
    pass


def obtener_aseguradora(aseguradora_id):
    """Obtiene una aseguradora por id."""
    pass


def crear_aseguradora(data):
    """Crea una aseguradora.

    Args:
        data (dict): nombre, telefono, activa.
    Returns:
        dict.
    """
    pass


def actualizar_aseguradora(aseguradora_id, data):
    """Actualiza una aseguradora."""
    pass


def eliminar_aseguradora(aseguradora_id):
    """Elimina una aseguradora.

    Returns:
        bool.
    """
    pass


# --- Convenios ---

def listar_convenios():
    """Lista convenios.

    Returns:
        list[dict]: id, nombre, aseguradora_id, aseguradora_nombre,
        descuento_porcentaje, condiciones, activo.
    """
    pass


def obtener_convenio(convenio_id):
    """Obtiene un convenio por id."""
    pass


def crear_convenio(data):
    """Crea un convenio.

    Args:
        data (dict): nombre, aseguradora_id, descuento_porcentaje, condiciones, activo.
    Returns:
        dict.
    """
    pass


def actualizar_convenio(convenio_id, data):
    """Actualiza un convenio."""
    pass


def eliminar_convenio(convenio_id):
    """Elimina un convenio.

    Returns:
        bool.
    """
    pass


# --- Descuentos / Beneficios ---

def listar_descuentos():
    """Lista descuentos/beneficios.

    Returns:
        list[dict]: id, nombre, porcentaje, categoria_aplicable, activo.
    """
    pass


def obtener_descuento(descuento_id):
    """Obtiene un descuento por id."""
    pass


def crear_descuento(data):
    """Crea un descuento/beneficio.

    Args:
        data (dict): nombre, porcentaje, categoria_aplicable, activo.
    Returns:
        dict.
    """
    pass


def actualizar_descuento(descuento_id, data):
    """Actualiza un descuento."""
    pass


def eliminar_descuento(descuento_id):
    """Elimina un descuento.

    Returns:
        bool.
    """
    pass


# --- Servicios ---

def listar_servicios():
    """Lista servicios adicionales.

    Returns:
        list[dict]: id, nombre, costo, activo.
    """
    pass


def obtener_servicio(servicio_id):
    """Obtiene un servicio por id."""
    pass


def crear_servicio(data):
    """Crea un servicio.

    Args:
        data (dict): nombre, costo, activo.
    Returns:
        dict.
    """
    pass


def actualizar_servicio(servicio_id, data):
    """Actualiza un servicio."""
    pass


def eliminar_servicio(servicio_id):
    """Elimina un servicio.

    Returns:
        bool.
    """
    pass
