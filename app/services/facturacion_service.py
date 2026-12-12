"""Lógica de negocio para facturación, cargos y deudas."""
from datetime import date
from app.repo_provider import repo


def listar_tarifas():
    return repo("facturacion").listar_tarifas()


def listar_facturas():
    return repo("facturacion").listar_facturas()


def obtener_factura(factura_id):
    factura = repo("facturacion").obtener_factura(factura_id)
    if not factura:
        return None
    factura["cargos"] = repo("facturacion").listar_cargos_por_cita(factura["cita_id"])
    return factura


def consultar_costos_descuentos():
    """Retorna tarifas, descuentos y convenios para consulta del recepcionista."""
    return {
        "tarifas": repo("facturacion").listar_tarifas(),
        "descuentos": repo("catalogos").listar_descuentos(),
        "convenios": repo("catalogos").listar_convenios(),
    }


def calcular_total(identificacion, tipo_consulta):
    """Calcula el total estimado para un paciente según su categoría.

    Args:
        identificacion: identificación del paciente.
        tipo_consulta: tipo de consulta.
    Returns:
        dict con ok/errores o el desglose del cálculo.
    """
    paciente = repo("pacientes").buscar_paciente_por_identificacion(identificacion)
    if not paciente:
        return {"ok": False, "errores": ["No se encontró un paciente con esa identificación."]}

    tarifa = repo("facturacion").obtener_tarifa_aplicable(tipo_consulta, paciente["categoria"])
    if not tarifa:
        return {"ok": False, "errores": [f"No hay tarifa configurada para '{tipo_consulta}' y categoría '{paciente['categoria']}'."]}

    costo = float(tarifa["costo"])
    descuento_porcentaje = 0.0
    descuento_nombre = None

    # Si es convenio, aplicar descuento del convenio activo (si existe) o el mejor descuento aplicable.
    if paciente["categoria"] == "convenio":
        convenios = repo("catalogos").listar_convenios()
        # tomar convenio activo con mayor descuento (simple)
        activos = [c for c in convenios if c.get("activo")]
        if activos:
            mejor = max(activos, key=lambda c: float(c.get("descuento_porcentaje", 0)))
            descuento_porcentaje = float(mejor.get("descuento_porcentaje", 0))
            descuento_nombre = mejor.get("nombre")

    # Descuentos/beneficios aplicables a la categoría
    for d in repo("catalogos").listar_descuentos():
        if d.get("activo") and d.get("categoria_aplicable") == paciente["categoria"]:
            if float(d.get("porcentaje", 0)) > descuento_porcentaje:
                descuento_porcentaje = float(d["porcentaje"])
                descuento_nombre = d["nombre"]

    if descuento_porcentaje < 0 or descuento_porcentaje > 100:
        return {"ok": False, "errores": ["El descuento configurado es inválido (debe estar entre 0 y 100)."]}

    descuento_valor = costo * (descuento_porcentaje / 100.0)
    total = costo - descuento_valor
    return {
        "ok": True,
        "paciente": paciente,
        "tarifa": tarifa,
        "costo": costo,
        "descuento_porcentaje": descuento_porcentaje,
        "descuento_nombre": descuento_nombre,
        "descuento_valor": round(descuento_valor, 2),
        "total": round(total, 2),
    }


def agregar_cargo_cita(cita_id, servicio_id, cantidad):
    """Agrega un servicio/cargo a una cita. No permite si la cita ya fue facturada."""
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}

    factura = repo("facturacion").obtener_factura_por_cita(cita_id)
    if factura:
        return {"ok": False, "errores": ["No se pueden agregar cargos a una consulta facturada."]}
    if cita.get("estado") == "facturada":
        return {"ok": False, "errores": ["No se pueden agregar cargos a una consulta facturada."]}

    servicio = repo("catalogos").obtener_servicio(servicio_id)
    if not servicio:
        return {"ok": False, "errores": ["El servicio no existe."]}
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        return {"ok": False, "errores": ["La cantidad debe ser un número entero."]}
    if cantidad <= 0:
        return {"ok": False, "errores": ["La cantidad debe ser mayor que cero."]}

    costo = float(servicio["costo"])
    if costo <= 0:
        return {"ok": False, "errores": ["El costo del servicio debe ser mayor que cero."]}

    cargo = repo("facturacion").agregar_cargo({
        "cita_id": int(cita_id),
        "servicio_id": int(servicio_id),
        "cantidad": cantidad,
        "precio_unitario": costo,
    })
    return {"ok": True, "cargo": cargo}


def generar_factura(cita_id, descuento_porcentaje=0):
    """Genera factura para una cita. Una sola factura por consulta."""
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}

    existente = repo("facturacion").obtener_factura_por_cita(cita_id)
    if existente:
        return {"ok": False, "errores": ["La consulta ya tiene una factura."]}

    paciente = repo("pacientes").obtener_paciente(cita["paciente_id"])
    if not paciente:
        return {"ok": False, "errores": ["El paciente de la cita no existe."]}

    tarifa = repo("facturacion").obtener_tarifa_aplicable(cita.get("tipo_consulta"), paciente.get("categoria"))
    costo_consulta = float(tarifa["costo"]) if tarifa else 0.0

    cargos = repo("facturacion").listar_cargos_por_cita(cita_id)
    total_cargos = sum(float(c.get("total", 0)) for c in cargos)
    subtotal = costo_consulta + total_cargos

    try:
        descuento_porcentaje = float(descuento_porcentaje)
    except (TypeError, ValueError):
        return {"ok": False, "errores": ["El descuento debe ser un número."]}
    if descuento_porcentaje < 0 or descuento_porcentaje > 100:
        return {"ok": False, "errores": ["El descuento debe estar entre 0 y 100."]}

    descuento_valor = subtotal * (descuento_porcentaje / 100.0)
    total = subtotal - descuento_valor

    factura = repo("facturacion").crear_factura({
        "cita_id": int(cita_id),
        "paciente_id": int(cita["paciente_id"]),
        "fecha": date.today().isoformat(),
        "subtotal": round(subtotal, 2),
        "descuento_porcentaje": descuento_porcentaje,
        "descuento_valor": round(descuento_valor, 2),
        "total": round(total, 2),
        "estado": "emitida",
    })
    repo("citas").actualizar_estado_cita(cita_id, "facturada")
    return {"ok": True, "factura": factura}


def registrar_deuda(paciente_id, factura_id, monto, fecha=None):
    """Registra una deuda para un paciente."""
    paciente = repo("pacientes").obtener_paciente(paciente_id)
    if not paciente:
        return {"ok": False, "errores": ["El paciente no existe."]}
    try:
        monto = float(monto)
    except (TypeError, ValueError):
        return {"ok": False, "errores": ["El monto debe ser un número."]}
    if monto <= 0:
        return {"ok": False, "errores": ["El monto debe ser mayor que cero."]}
    if factura_id:
        factura = repo("facturacion").obtener_factura(factura_id)
        if not factura:
            return {"ok": False, "errores": ["La factura no existe."]}
    deuda = repo("facturacion").crear_deuda({
        "paciente_id": int(paciente_id),
        "factura_id": int(factura_id) if factura_id else None,
        "monto": monto,
        "estado": "pendiente",
        "fecha": fecha or date.today().isoformat(),
    })
    return {"ok": True, "deuda": deuda}


def listar_deudas(paciente_id=None):
    return repo("facturacion").listar_deudas(paciente_id=paciente_id)


def listar_cargos_cita(cita_id):
    return repo("facturacion").listar_cargos_por_cita(cita_id)
