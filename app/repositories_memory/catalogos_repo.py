"""Repositorio de catálogos administrativos (versión en memoria)."""
from copy import deepcopy
from app.repositories_memory.store import (
    especialidades, aseguradoras, convenios, descuentos, servicios, next_id
)


def _get(lista, item_id):
    item_id = int(item_id)
    for item in lista:
        if item["id"] == item_id:
            return item
    return None


def _nombre_aseguradora(aseguradora_id):
    if aseguradora_id is None:
        return None
    a = _get(aseguradoras, aseguradora_id)
    return a["nombre"] if a else None


# --- Especialidades ---

def listar_especialidades():
    """Lista especialidades.

    Returns:
        list[dict]: id, nombre, descripcion, activa.
    """
    return [deepcopy(x) for x in especialidades]


def obtener_especialidad(especialidad_id):
    """Obtiene una especialidad por id."""
    item = _get(especialidades, especialidad_id)
    return deepcopy(item) if item else None


def crear_especialidad(data):
    """Crea una especialidad.

    Args:
        data (dict): nombre, descripcion, activa.
    Returns:
        dict.
    """
    item = {"id": next_id("especialidad"), "nombre": data.get("nombre", "").strip(),
            "descripcion": data.get("descripcion", "").strip(), "activa": bool(data.get("activa", True))}
    especialidades.append(item)
    return deepcopy(item)


def actualizar_especialidad(especialidad_id, data):
    """Actualiza una especialidad."""
    item = _get(especialidades, especialidad_id)
    if not item:
        return None
    for k in ["nombre", "descripcion", "activa"]:
        if k in data:
            item[k] = data[k]
    return deepcopy(item)


def eliminar_especialidad(especialidad_id):
    """Elimina una especialidad.

    Returns:
        bool.
    """
    item = _get(especialidades, especialidad_id)
    if not item:
        return False
    especialidades.remove(item)
    return True


# --- Aseguradoras ---

def listar_aseguradoras():
    """Lista aseguradoras.

    Returns:
        list[dict]: id, nombre, telefono, activa.
    """
    return [deepcopy(x) for x in aseguradoras]


def obtener_aseguradora(aseguradora_id):
    """Obtiene una aseguradora por id."""
    item = _get(aseguradoras, aseguradora_id)
    return deepcopy(item) if item else None


def crear_aseguradora(data):
    """Crea una aseguradora.

    Args:
        data (dict): nombre, telefono, activa.
    Returns:
        dict.
    """
    item = {"id": next_id("aseguradora"), "nombre": data.get("nombre", "").strip(),
            "telefono": data.get("telefono", "").strip(), "activa": bool(data.get("activa", True))}
    aseguradoras.append(item)
    return deepcopy(item)


def actualizar_aseguradora(aseguradora_id, data):
    """Actualiza una aseguradora."""
    item = _get(aseguradoras, aseguradora_id)
    if not item:
        return None
    for k in ["nombre", "telefono", "activa"]:
        if k in data:
            item[k] = data[k]
    return deepcopy(item)


def eliminar_aseguradora(aseguradora_id):
    """Elimina una aseguradora.

    Returns:
        bool.
    """
    item = _get(aseguradoras, aseguradora_id)
    if not item:
        return False
    aseguradoras.remove(item)
    return True


# --- Convenios ---

def listar_convenios():
    """Lista convenios.

    Returns:
        list[dict]: id, nombre, aseguradora_id, aseguradora_nombre,
        descuento_porcentaje, condiciones, activo.
    """
    res = []
    for c in convenios:
        row = deepcopy(c)
        row["aseguradora_nombre"] = _nombre_aseguradora(c.get("aseguradora_id"))
        res.append(row)
    return res


def obtener_convenio(convenio_id):
    """Obtiene un convenio por id."""
    item = _get(convenios, convenio_id)
    if not item:
        return None
    row = deepcopy(item)
    row["aseguradora_nombre"] = _nombre_aseguradora(item.get("aseguradora_id"))
    return row


def crear_convenio(data):
    """Crea un convenio.

    Args:
        data (dict): nombre, aseguradora_id, descuento_porcentaje, condiciones, activo.
    Returns:
        dict.
    """
    item = {
        "id": next_id("convenio"),
        "nombre": data.get("nombre", "").strip(),
        "aseguradora_id": data.get("aseguradora_id"),
        "descuento_porcentaje": float(data.get("descuento_porcentaje", 0)),
        "condiciones": data.get("condiciones", "").strip(),
        "activo": bool(data.get("activo", True)),
    }
    convenios.append(item)
    row = deepcopy(item)
    row["aseguradora_nombre"] = _nombre_aseguradora(item.get("aseguradora_id"))
    return row


def actualizar_convenio(convenio_id, data):
    """Actualiza un convenio."""
    item = _get(convenios, convenio_id)
    if not item:
        return None
    for k in ["nombre", "aseguradora_id", "descuento_porcentaje", "condiciones", "activo"]:
        if k in data:
            item[k] = data[k]
    row = deepcopy(item)
    row["aseguradora_nombre"] = _nombre_aseguradora(item.get("aseguradora_id"))
    return row


def eliminar_convenio(convenio_id):
    """Elimina un convenio.

    Returns:
        bool.
    """
    item = _get(convenios, convenio_id)
    if not item:
        return False
    convenios.remove(item)
    return True


# --- Descuentos / Beneficios ---

def listar_descuentos():
    """Lista descuentos/beneficios.

    Returns:
        list[dict]: id, nombre, porcentaje, categoria_aplicable, activo.
    """
    return [deepcopy(x) for x in descuentos]


def obtener_descuento(descuento_id):
    """Obtiene un descuento por id."""
    item = _get(descuentos, descuento_id)
    return deepcopy(item) if item else None


def crear_descuento(data):
    """Crea un descuento/beneficio.

    Args:
        data (dict): nombre, porcentaje, categoria_aplicable, activo.
    Returns:
        dict.
    """
    item = {
        "id": next_id("descuento"),
        "nombre": data.get("nombre", "").strip(),
        "porcentaje": float(data.get("porcentaje", 0)),
        "categoria_aplicable": data.get("categoria_aplicable", "particular"),
        "activo": bool(data.get("activo", True)),
    }
    descuentos.append(item)
    return deepcopy(item)


def actualizar_descuento(descuento_id, data):
    """Actualiza un descuento."""
    item = _get(descuentos, descuento_id)
    if not item:
        return None
    for k in ["nombre", "porcentaje", "categoria_aplicable", "activo"]:
        if k in data:
            item[k] = data[k]
    return deepcopy(item)


def eliminar_descuento(descuento_id):
    """Elimina un descuento.

    Returns:
        bool.
    """
    item = _get(descuentos, descuento_id)
    if not item:
        return False
    descuentos.remove(item)
    return True


# --- Servicios ---

def listar_servicios():
    """Lista servicios adicionales.

    Returns:
        list[dict]: id, nombre, costo, activo.
    """
    return [deepcopy(x) for x in servicios]


def obtener_servicio(servicio_id):
    """Obtiene un servicio por id."""
    item = _get(servicios, servicio_id)
    return deepcopy(item) if item else None


def crear_servicio(data):
    """Crea un servicio.

    Args:
        data (dict): nombre, costo, activo.
    Returns:
        dict.
    """
    item = {
        "id": next_id("servicio"),
        "nombre": data.get("nombre", "").strip(),
        "costo": float(data.get("costo", 0)),
        "activo": bool(data.get("activo", True)),
    }
    servicios.append(item)
    return deepcopy(item)


def actualizar_servicio(servicio_id, data):
    """Actualiza un servicio."""
    item = _get(servicios, servicio_id)
    if not item:
        return None
    for k in ["nombre", "costo", "activo"]:
        if k in data:
            item[k] = data[k]
    return deepcopy(item)


def eliminar_servicio(servicio_id):
    """Elimina un servicio.

    Returns:
        bool.
    """
    item = _get(servicios, servicio_id)
    if not item:
        return False
    servicios.remove(item)
    return True
