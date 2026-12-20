"""Lógica de negocio de los catálogos administrativos (esquema salud_vital.sql).

En este modelo las claves primarias son códigos de negocio (VARCHAR), no
autogenerados: por eso el formulario debe enviar `codigo` y el servicio debe
validar que no se repita. No se inventan códigos.

Jerarquía de convenios:
  empresa (nit) --convenio (codigo, vigencia)--> descuento_convenio
      (codigo_convenio, codigo_tipo, porcentaje)
  Los "descuentos" de la UI son filas de descuento_convenio, identificadas por
  la clave compuesta "convenio:tipo".
"""
from app.repo_provider import repo

NOMBRE_CLAVE = "El código es obligatorio y no puede modificarse (es la clave del registro)."


def _validar_codigo(data):
    codigo = str(data.get("codigo") or "").strip()
    if not codigo:
        return ["El código es obligatorio."]
    if len(codigo) > 10:
        return ["El código no puede superar 10 caracteres."]
    return []


def _validar_porcentaje(valor, nombre_campo="descuento"):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return [f"El {nombre_campo} debe ser un número."]
    if v < 0 or v > 100:
        return [f"El {nombre_campo} debe estar entre 0 y 100."]
    return []


def _validar_costo(valor):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return ["El costo debe ser un número."]
    if v <= 0:
        return ["El costo debe ser mayor que cero (la BD lo exige)."]
    return []


# --- Especialidades ---
def listar_especialidades():
    return repo("catalogos").listar_especialidades()


def obtener_especialidad(eid):
    return repo("catalogos").obtener_especialidad(eid)


def guardar_especialidad(data, eid=None):
    errores = [] if (data.get("nombre") or "").strip() else ["El nombre es obligatorio."]
    if not eid:
        errores += _validar_codigo(data)
    if errores:
        return {"ok": False, "errores": errores}
    if eid:
        item = repo("catalogos").actualizar_especialidad(eid, data)
    else:
        item = repo("catalogos").crear_especialidad(data)
    if not item:
        return {"ok": False, "errores": ["Especialidad no guardada: código o nombre repetido."]}
    return {"ok": True, "item": item}


def eliminar_especialidad(eid):
    """Bloqueada si la especialidad está asignada a algún médico (FK)."""
    if not repo("medicos").listar_medicos_por_especialidad(eid):
        if repo("catalogos").eliminar_especialidad(eid):
            return {"ok": True}
        return {"ok": False, "errores": ["La especialidad no existe."]}
    return {
        "ok": False,
        "errores": ["No se puede eliminar: hay médicos asignados a esta especialidad."],
    }


# --- Aseguradoras ---
def listar_aseguradoras():
    return repo("catalogos").listar_aseguradoras()


def obtener_aseguradora(aid):
    return repo("catalogos").obtener_aseguradora(aid)


def guardar_aseguradora(data, aid=None):
    errores = [] if (data.get("nombre") or "").strip() else ["El nombre es obligatorio."]
    if not aid:
        errores += _validar_codigo(data)
    if errores:
        return {"ok": False, "errores": errores}
    if aid:
        item = repo("catalogos").actualizar_aseguradora(aid, data)
    else:
        item = repo("catalogos").crear_aseguradora(data)
    if not item:
        return {"ok": False, "errores": ["Aseguradora no guardada: código o nombre repetido."]}
    return {"ok": True, "item": item}


def eliminar_aseguradora(aid):
    if repo("catalogos").eliminar_aseguradora(aid):
        return {"ok": True}
    return {
        "ok": False,
        "errores": ["No se puede eliminar: la aseguradora tiene pacientes afiliados o no existe."],
    }


# --- Convenios ---
def listar_convenios():
    return repo("catalogos").listar_convenios()


def obtener_convenio(cid):
    return repo("catalogos").obtener_convenio(cid)


def guardar_convenio(data, cid=None):
    """Convenio = acuerdo de una empresa con el centro médico por una vigencia."""
    errores = []
    if not (data.get("nombre") or "").strip():
        errores.append("El nombre de la empresa es obligatorio.")
    if not (data.get("nit_empresa") or "").strip():
        errores.append("El NIT de la empresa es obligatorio.")
    if not cid:
        errores += _validar_codigo(data)
    if not data.get("fecha_inicio") or not data.get("fecha_fin"):
        errores.append("Las fechas de inicio y fin son obligatorias.")
    elif data["fecha_fin"] < data["fecha_inicio"]:
        # ck_convenio_fechas también lo protege en la BD.
        errores.append("La fecha de fin debe ser mayor o igual a la de inicio.")
    if errores:
        return {"ok": False, "errores": errores}
    if cid:
        item = repo("catalogos").actualizar_convenio(cid, data)
    else:
        item = repo("catalogos").crear_convenio(data)
    if not item:
        return {"ok": False, "errores": ["Convenio no guardado: código repetido o datos inválidos."]}
    return {"ok": True, "item": item}


def eliminar_convenio(cid):
    if repo("catalogos").eliminar_convenio(cid):
        return {"ok": True}
    return {
        "ok": False,
        "errores": ["No se puede eliminar: hay pacientes asignados a este convenio (o no existe)."],
    }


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
    errores += _validar_porcentaje(data.get("porcentaje"), "porcentaje")
    if errores:
        return {"ok": False, "errores": errores}
    if did:
        item = repo("catalogos").actualizar_descuento(did, data)
    else:
        item = repo("catalogos").crear_descuento(data)
    if not item:
        return {
            "ok": False,
            "errores": ["Descuento no guardado: ya existe uno para ese convenio y tipo de consulta."],
        }
    return {"ok": True, "item": item}


def eliminar_descuento(did):
    if repo("catalogos").eliminar_descuento(did):
        return {"ok": True}
    return {"ok": False, "errores": ["El descuento no existe."]}


# --- Servicios ---
def listar_servicios():
    return repo("catalogos").listar_servicios()


def obtener_servicio(sid):
    return repo("catalogos").obtener_servicio(sid)


def guardar_servicio(data, sid=None):
    errores = []
    if not (data.get("nombre") or "").strip():
        errores.append("El nombre es obligatorio.")
    errores += _validar_costo(data.get("costo"))
    if not sid:
        errores += _validar_codigo(data)
    if errores:
        return {"ok": False, "errores": errores}
    if sid:
        item = repo("catalogos").actualizar_servicio(sid, data)
    else:
        item = repo("catalogos").crear_servicio(data)
    if not item:
        return {"ok": False, "errores": ["Servicio no guardado: código repetido o costo inválido."]}
    return {"ok": True, "item": item}


def eliminar_servicio(sid):
    if repo("catalogos").eliminar_servicio(sid):
        return {"ok": True}
    return {
        "ok": False,
        "errores": ["No se puede eliminar: el servicio ya fue cobrado en alguna consulta (o no existe)."],
    }


# --- Tipos de consulta (antes "tarifas") ---
def listar_tarifas():
    return repo("facturacion").listar_tarifas()


def obtener_tarifa(tid):
    return repo("facturacion").obtener_tarifa(tid)


def guardar_tarifa(data, tid=None):
    """Un tipo de consulta lleva su costo base y su duración (3FN)."""
    errores = []
    if not (data.get("tipo_consulta") or data.get("nombre")):
        errores.append("El nombre del tipo de consulta es obligatorio.")
    errores += _validar_costo(data.get("costo"))
    if not tid:
        errores += _validar_codigo(data)
    try:
        duracion = int(data.get("duracion_minutos") or 0)
        if duracion <= 0:
            errores.append("La duración debe ser mayor que cero minutos.")
    except (TypeError, ValueError):
        errores.append("La duración debe ser un número de minutos.")
    if errores:
        return {"ok": False, "errores": errores}
    if tid:
        item = repo("facturacion").actualizar_tarifa(tid, data)
    else:
        item = repo("facturacion").crear_tarifa(data)
    if not item:
        return {"ok": False, "errores": ["Tipo de consulta no guardado: código o nombre repetido."]}
    return {"ok": True, "item": item}


def eliminar_tarifa(tid):
    if repo("facturacion").eliminar_tarifa(tid):
        return {"ok": True}
    return {
        "ok": False,
        "errores": ["No se puede eliminar: hay consultas o descuentos asociados a este tipo."],
    }
