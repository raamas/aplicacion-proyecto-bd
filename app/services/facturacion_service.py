"""Lógica de negocio para facturación, cargos y deudas (salud_vital.sql).

Cómo se llega al total a pagar:
  1. El costo base lo da `tipo_consulta.costo` (no existe una tabla de tarifas
     por categoría: en este modelo el precio es del tipo de consulta).
  2. El descuento lo da `descuento_convenio` cuando el paciente tiene convenio
     vigente (`paciente_convenio`) y existe descuento para ese tipo de consulta.
  3. Los servicios adicionales se suman desde `cargo`.
  4. La `factura` no almacena importes: se derivan de consulta + cargo. Por eso
     al facturar solo se guardan `costo_aplicado` y `descuento_aplicado` en la
     consulta, dentro de la misma transacción del INSERT de la factura.
"""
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
    """Retorna tipos de consulta, descuentos y convenios para recepción."""
    return {
        "tarifas": repo("facturacion").listar_tarifas(),
        "descuentos": repo("catalogos").listar_descuentos(),
        "convenios": repo("catalogos").listar_convenios(),
    }


def calcular_total(identificacion, tipo_consulta):
    """Cotiza una consulta para un paciente según su convenio."""
    paciente = repo("pacientes").buscar_paciente_por_identificacion(identificacion)
    if not paciente:
        return {"ok": False, "errores": ["No se encontró un paciente con esa identificación."]}

    tarifa = repo("facturacion").obtener_tarifa_aplicable(tipo_consulta, paciente["categoria"])
    if not tarifa:
        return {"ok": False, "errores": [f"No existe el tipo de consulta '{tipo_consulta}'."]}

    costo = float(tarifa["costo"])
    descuento_porcentaje = 0.0
    descuento_nombre = None

    # El descuento es propio del convenio del paciente (tabla descuento_convenio).
    if str(paciente.get("categoria") or "").lower() == "convenio":
        descuento = repo("catalogos").obtener_descuento_para_paciente(
            paciente["id"], tarifa["codigo"]
        )
        if descuento:
            descuento_porcentaje = float(descuento.get("porcentaje", 0))
            descuento_nombre = descuento.get("codigo_convenio")
        else:
            # Paciente de convenio sin descuento configurado: se cobra la tarifa plena.
            descuento_nombre = "sin descuento configurado"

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
        "pendiente": repo("facturacion").total_pendiente(paciente["id"]),
    }


def agregar_cargo_cita(cita_id, servicio_id, cantidad):
    """Carga un servicio adicional a la consulta (no si ya fue facturada)."""
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}

    if repo("facturacion").obtener_factura_por_cita(cita_id):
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

    # El precio del servicio se congela en el cargo: si mañana cambia el catálogo,
    # la factura histórica no se modifica (dato dependiente de la transacción).
    cargo = repo("facturacion").agregar_cargo({
        "cita_id": int(cita_id),
        "servicio_id": str(servicio_id),
        "cantidad": cantidad,
        "precio_unitario": costo,
    })
    if not cargo:
        return {"ok": False, "errores": ["No se pudo registrar el cargo."]}
    return {"ok": True, "cargo": cargo}


def generar_factura(cita_id, descuento_porcentaje=0):
    """Emite la factura de una consulta: una sola factura por consulta.

    Se guarda el costo base de la consulta (tipo_consulta) y el descuento; la
    BD suma los cargos al calcular el total.
    """
    cita = repo("citas").obtener_cita(cita_id)
    if not cita:
        return {"ok": False, "errores": ["La cita no existe."]}

    if repo("facturacion").obtener_factura_por_cita(cita_id):
        return {"ok": False, "errores": ["La consulta ya tiene una factura."]}

    paciente = repo("pacientes").obtener_paciente(cita["paciente_id"])
    if not paciente:
        return {"ok": False, "errores": ["El paciente de la cita no existe."]}

    tarifa = repo("facturacion").obtener_tarifa_aplicable(cita.get("tipo_consulta"))
    if not tarifa:
        return {"ok": False, "errores": ["No existe el tipo de consulta registrado en la cita."]}
    costo_consulta = float(tarifa["costo"])

    try:
        descuento_porcentaje = float(descuento_porcentaje)
    except (TypeError, ValueError):
        return {"ok": False, "errores": ["El descuento debe ser un número."]}
    if descuento_porcentaje < 0 or descuento_porcentaje > 100:
        return {"ok": False, "errores": ["El descuento debe estar entre 0 y 100."]}

    factura = repo("facturacion").crear_factura({
        "cita_id": int(cita_id),
        "paciente_id": str(cita["paciente_id"]),
        "costo_consulta": round(costo_consulta, 2),
        "descuento_porcentaje": descuento_porcentaje,
        "fecha": date.today().isoformat(),
    })
    if not factura:
        return {"ok": False, "errores": ["No se pudo generar la factura."]}
    return {"ok": True, "factura": factura}


def registrar_deuda(factura_id, monto, fecha=None, paciente_id=None):
    """Registra la deuda de una factura (el paciente se fue sin pagar).

    En `salud_vital.sql` deuda.numero_factura es PK y FK: no puede haber deuda
    sin factura. Por eso la factura es obligatoria aquí.
    """
    if not factura_id:
        return {"ok": False, "errores": ["La factura es obligatoria: la deuda se registra sobre una factura."]}
    factura = repo("facturacion").obtener_factura(factura_id)
    if not factura:
        return {"ok": False, "errores": ["La factura no existe."]}
    if paciente_id and str(paciente_id) != str(factura["paciente_id"]):
        return {"ok": False, "errores": ["La factura no pertenece al paciente indicado."]}
    try:
        monto = float(monto)
    except (TypeError, ValueError):
        return {"ok": False, "errores": ["El monto debe ser un número."]}
    if monto <= 0:
        return {"ok": False, "errores": ["El monto debe ser mayor que cero (ck_deuda_valor)."]}

    deuda = repo("facturacion").crear_deuda({
        "paciente_id": str(factura["paciente_id"]),
        "factura_id": int(factura_id),
        "monto": monto,
        "estado": "pendiente",
        "fecha": fecha or date.today().isoformat(),
    })
    if not deuda:
        return {"ok": False, "errores": ["No se pudo registrar la deuda."]}
    return {"ok": True, "deuda": deuda}


def marcar_deuda_pagada(factura_id):
    """Pasa una deuda a PAGADA (cierre de cartera)."""
    if not factura_id:
        return {"ok": False, "errores": ["Seleccione la factura de la deuda."]}
    deuda = repo("facturacion").marcar_deuda_pagada(factura_id)
    if not deuda:
        return {"ok": False, "errores": ["La deuda no existe."]}
    return {"ok": True, "deuda": deuda}


def listar_deudas(paciente_id=None):
    return repo("facturacion").listar_deudas(paciente_id=paciente_id)


def listar_cargos_cita(cita_id):
    return repo("facturacion").listar_cargos_por_cita(cita_id)


def cartera_pendiente():
    return repo("reportes").cartera_pendiente()
