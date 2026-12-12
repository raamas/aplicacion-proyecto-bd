"""Repositorio de tarifas, facturación, cargos y deudas (versión en memoria)."""
from copy import deepcopy
from app.repositories_memory.store import tarifas, facturas, cargos, deudas, pacientes, servicios, next_id


def _paciente_nombre(paciente_id):
    for p in pacientes:
        if p["id"] == paciente_id:
            return f"{p['nombre']} {p['apellido']}"
    return None


def _servicio_nombre(servicio_id):
    for s in servicios:
        if s["id"] == servicio_id:
            return s["nombre"]
    return None


def listar_tarifas():
    """Lista tarifas configuradas.

    Returns:
        list[dict]: id, tipo_consulta, categoria_paciente, costo, descripcion.
    """
    return [deepcopy(t) for t in tarifas]


def obtener_tarifa(tarifa_id):
    """Obtiene una tarifa por id.

    Args:
        tarifa_id: identificador.
    Returns:
        dict | None.
    """
    tarifa_id = int(tarifa_id)
    for t in tarifas:
        if t["id"] == tarifa_id:
            return deepcopy(t)
    return None


def crear_tarifa(data):
    """Crea una tarifa.

    Args:
        data (dict): tipo_consulta, categoria_paciente, costo, descripcion.
    Returns:
        dict: tarifa creada.
    """
    item = {
        "id": next_id("tarifa"),
        "tipo_consulta": data.get("tipo_consulta", "").strip(),
        "categoria_paciente": data.get("categoria_paciente", "particular"),
        "costo": float(data.get("costo", 0)),
        "descripcion": data.get("descripcion", "").strip(),
    }
    tarifas.append(item)
    return deepcopy(item)


def actualizar_tarifa(tarifa_id, data):
    """Actualiza una tarifa.

    Args:
        tarifa_id: identificador.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    tarifa_id = int(tarifa_id)
    for t in tarifas:
        if t["id"] == tarifa_id:
            for k in ["tipo_consulta", "categoria_paciente", "costo", "descripcion"]:
                if k in data:
                    t[k] = data[k]
            return deepcopy(t)
    return None


def eliminar_tarifa(tarifa_id):
    """Elimina una tarifa.

    Args:
        tarifa_id: identificador.
    Returns:
        bool.
    """
    tarifa_id = int(tarifa_id)
    for i, t in enumerate(tarifas):
        if t["id"] == tarifa_id:
            tarifas.pop(i)
            return True
    return False


def obtener_tarifa_aplicable(tipo_consulta, categoria_paciente):
    """Busca la tarifa que aplica para un tipo de consulta y categoría.

    Args:
        tipo_consulta: tipo/nombre de consulta.
        categoria_paciente: 'afiliado', 'particular' o 'convenio'.
    Returns:
        dict | None: tarifa aplicable.
    """
    for t in tarifas:
        if t["tipo_consulta"].lower() == str(tipo_consulta).lower() and t["categoria_paciente"] == categoria_paciente:
            return deepcopy(t)
    return None


def _factura_row(f):
    row = deepcopy(f)
    row["paciente_nombre"] = _paciente_nombre(f.get("paciente_id"))
    return row


def listar_facturas():
    """Lista facturas.

    Returns:
        list[dict]: facturas con id, cita_id, paciente_id, paciente_nombre,
        fecha, subtotal, descuento_porcentaje, descuento_valor, total, estado.
    """
    return [_factura_row(f) for f in facturas]


def obtener_factura(factura_id):
    """Obtiene una factura por id.

    Args:
        factura_id: identificador.
    Returns:
        dict | None.
    """
    factura_id = int(factura_id)
    for f in facturas:
        if f["id"] == factura_id:
            return _factura_row(f)
    return None


def obtener_factura_por_cita(cita_id):
    """Obtiene la factura asociada a una cita (si existe).

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    cita_id = int(cita_id)
    for f in facturas:
        if f["cita_id"] == cita_id:
            return _factura_row(f)
    return None


def crear_factura(data):
    """Crea una factura para una consulta.

    Args:
        data (dict): cita_id, paciente_id, fecha, subtotal,
            descuento_porcentaje, descuento_valor, total, estado.
    Returns:
        dict: factura creada.
    """
    item = {
        "id": next_id("factura"),
        "cita_id": int(data["cita_id"]),
        "paciente_id": int(data["paciente_id"]),
        "fecha": data["fecha"],
        "subtotal": float(data.get("subtotal", 0)),
        "descuento_porcentaje": float(data.get("descuento_porcentaje", 0)),
        "descuento_valor": float(data.get("descuento_valor", 0)),
        "total": float(data.get("total", 0)),
        "estado": data.get("estado", "emitida"),
    }
    facturas.append(item)
    return _factura_row(item)


def listar_cargos_por_cita(cita_id):
    """Lista cargos/servicios adicionales de una cita.

    Args:
        cita_id: identificador de la cita.
    Returns:
        list[dict]: cargos con id, cita_id, servicio_id, servicio_nombre,
        cantidad, precio_unitario, total.
    """
    cita_id = int(cita_id)
    res = []
    for c in cargos:
        if c["cita_id"] == cita_id:
            row = deepcopy(c)
            row["servicio_nombre"] = _servicio_nombre(c.get("servicio_id"))
            row["total"] = float(c["cantidad"]) * float(c["precio_unitario"])
            res.append(row)
    return res


def agregar_cargo(data):
    """Agrega un cargo/servicio a una cita.

    Args:
        data (dict): cita_id, servicio_id, cantidad, precio_unitario.
    Returns:
        dict: cargo creado.
    """
    item = {
        "id": next_id("cargo"),
        "cita_id": int(data["cita_id"]),
        "servicio_id": int(data["servicio_id"]),
        "cantidad": int(data.get("cantidad", 1)),
        "precio_unitario": float(data.get("precio_unitario", 0)),
    }
    cargos.append(item)
    row = deepcopy(item)
    row["servicio_nombre"] = _servicio_nombre(item["servicio_id"])
    row["total"] = float(item["cantidad"]) * float(item["precio_unitario"])
    return row


def listar_deudas(paciente_id=None):
    """Lista deudas, opcionalmente por paciente.

    Args:
        paciente_id: filtro opcional.
    Returns:
        list[dict]: deudas con id, paciente_id, paciente_nombre, factura_id,
        monto, estado, fecha.
    """
    res = []
    for d in deudas:
        if paciente_id is not None and d["paciente_id"] != int(paciente_id):
            continue
        row = deepcopy(d)
        row["paciente_nombre"] = _paciente_nombre(d.get("paciente_id"))
        res.append(row)
    return res


def crear_deuda(data):
    """Registra una deuda.

    Args:
        data (dict): paciente_id, factura_id, monto, estado, fecha.
    Returns:
        dict: deuda creada.
    """
    item = {
        "id": next_id("deuda"),
        "paciente_id": int(data["paciente_id"]),
        "factura_id": int(data["factura_id"]) if data.get("factura_id") else None,
        "monto": float(data.get("monto", 0)),
        "estado": data.get("estado", "pendiente"),
        "fecha": data.get("fecha"),
    }
    deudas.append(item)
    row = deepcopy(item)
    row["paciente_nombre"] = _paciente_nombre(item["paciente_id"])
    return row
