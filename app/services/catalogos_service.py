"""Lógica de negocio para catálogos administrativos.

Modelo oficial: salud_vital.sql. Convenios usan empresa/nit y los descuentos
viven en `descuento_convenio(convenio, tipo_consulta, porcentaje)`.
"""
from app.repo_provider import repo


def _validar_porcentaje(valor, nombre_campo="descuento"):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return f"El {nombre_campo} debe ser un número."
    if v < 0 or v > 100:
        return f"El {nombre_campo} debe estar entre 0 y 100."
    return None


def _validar_costo(valor):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return "El costo debe ser un número."
    if v <= 0:
        return "El costo debe ser mayor que cero."
    return None


# --- Especialidades ---
def listar_especialidades():
    return repo("catalogos").listar_especialidades()


def obtener_especialidad(eid):
    return repo("catalogos").obtener_especialidad(eid)


def guardar_especialidad(data, eid=None):
    if not data.get("nombre"):
        return {"ok": False, "errores": ["El nombre es obligatorio."]}
    if eid:
        return {"ok": True, "item": repo("catalogos").actualizar_especialidad(eid, data)}
    return {"ok": True, "item": repo("catalogos").crear_especialidad(data)}


def eliminar_especialidad(eid):
    return repo("catalogos").eliminar_especialidad(eid)


# --- Aseguradoras ---
def listar_aseguradoras():
    return repo("catalogos").listar_aseguradoras()


def obtener_aseguradora(aid):
    return repo("catalogos").obtener_aseguradora(aid)


def guardar_aseguradora(data, aid=None):
    if not data.get("nombre"):
        return {"ok": False, "errores": ["El nombre es obligatorio."]}
    if aid:
        return {"ok": True, "item": repo("catalogos").actualizar_aseguradora(aid, data)}
    return {"ok": True, "item": repo("catalogos").crear_aseguradora(data)}


def eliminar_aseguradora(aid):
    return repo("catalogos").eliminar_aseguradora(aid)


# --- Convenios ---
def listar_convenios():
    return repo("catalogos").listar_convenios()


def obtener_convenio(cid):
    return repo("catalogos").obtener_convenio(cid)


def guardar_convenio(data, cid=None):
    errores = []
    if not data.get("nombre"):
        errores.append("El nombre de la empresa es obligatorio.")
    if not data.get("nit_empresa"):
        errores.append("El NIT de la empresa es obligatorio.")
    if not data.get("fecha_inicio") or not data.get("fecha_fin"):
        errores.append("Las fechas de inicio y fin son obligatorias.")
    elif data["fecha_fin"] < data["fecha_inicio"]:
        errores.append("La fecha fin debe ser mayor o igual a la fecha de inicio.")
    if errores:
        return {"ok": False, "errores": errores}
    if cid:
        return {"ok": True, "item": repo("catalogos").actualizar_convenio(cid, data)}
    return {"ok": True, "item": repo("catalogos").crear_convenio(data)}


def eliminar_convenio(cid):
    return repo("catalogos").eliminar_convenio(cid)


# --- Descuentos por convenio y tipo de consulta ---
def listar_descuentos():
    return repo("catalogos").listar_descuentos()


def obtener_descuento(did):
    return repo("catalogos").obtener_descuento(did)


def guardar_descuento(data, did=None):
    errores = []
    if not data.get("codigo_convenio"):
        errores.append("El convenio es obligatorio.")
    if not data.get("codigo_tipo"):
        errores.append("El tipo de consulta es obligatorio.")
    err = _validar_porcentaje(data.get("porcentaje"), "porcentaje")
    if err:
        errores.append(err)
    if errores:
        return {"ok": False, "errores": errores}
    data["porcentaje"] = float(data["porcentaje"])
    if did:
        return {"ok": True, "item": repo("catalogos").actualizar_descuento(did, data)}
    return {"ok": True, "item": repo("catalogos").crear_descuento(data)}


def eliminar_descuento(did):
    return repo("catalogos").eliminar_descuento(did)


# --- Servicios ---
def listar_servicios(activos_solo=False):
    items = repo("catalogos").listar_servicios()
    if activos_solo:
        items = [s for s in items if s.get("activo")]
    return items


def obtener_servicio(sid):
    return repo("catalogos").obtener_servicio(sid)


def guardar_servicio(data, sid=None):
    errores = []
    if not data.get("nombre"):
        errores.append("El nombre es obligatorio.")
    err = _validar_costo(data.get("costo"))
    if err:
        errores.append(err)
    if errores:
        return {"ok": False, "errores": errores}
    data["costo"] = float(data["costo"])
    if sid:
        return {"ok": True, "item": repo("catalogos").actualizar_servicio(sid, data)}
    return {"ok": True, "item": repo("catalogos").crear_servicio(data)}


def eliminar_servicio(sid):
    return repo("catalogos").eliminar_servicio(sid)


# --- Tipos de consulta (antes "tarifas") ---
def listar_tarifas():
    return repo("facturacion").listar_tarifas()


def obtener_tarifa(tid):
    return repo("facturacion").obtener_tarifa(tid)


def guardar_tarifa(data, tid=None):
    errores = []
    if not (data.get("tipo_consulta") or data.get("nombre")):
        errores.append("El tipo de consulta es obligatorio.")
    err = _validar_costo(data.get("costo"))
    if err:
        errores.append(err)
    if errores:
        return {"ok": False, "errores": errores}
    data["costo"] = float(data["costo"])
    if tid:
        return {"ok": True, "item": repo("facturacion").actualizar_tarifa(tid, data)}
    return {"ok": True, "item": repo("facturacion").crear_tarifa(data)}


def eliminar_tarifa(tid):
    return repo("facturacion").eliminar_tarifa(tid)
