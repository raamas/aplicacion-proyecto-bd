"""Repositorio de reportes para dirección (versión en memoria)."""
from app.repositories_memory.store import citas, cargos, servicios, medicos
from app.repositories_memory.citas_repo import listar_citas


def _en_rango(fecha, fecha_desde, fecha_hasta):
    if not fecha:
        return False
    if fecha_desde and fecha < fecha_desde:
        return False
    if fecha_hasta and fecha > fecha_hasta:
        return False
    return True


def citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None):
    """Retorna citas de un paciente con filtros por fecha y estado.

    Args:
        paciente_id: identificador del paciente.
        fecha_desde: fecha inicial (YYYY-MM-DD, opcional).
        fecha_hasta: fecha final (YYYY-MM-DD, opcional).
        estado: estado de la cita (opcional).
    Returns:
        list[dict]: citas que cumplen los filtros.
    """
    paciente_id = int(paciente_id)
    res = []
    for c in listar_citas({"paciente_id": paciente_id}):
        if fecha_desde and c["fecha"] < fecha_desde:
            continue
        if fecha_hasta and c["fecha"] > fecha_hasta:
            continue
        if estado and c["estado"] != estado:
            continue
        res.append(c)
    return res


def ingresos_mensuales_servicios(anio, mes):
    """Calcula ingresos mensuales por servicios adicionales.

    Args:
        anio: año (int).
        mes: mes (1-12).
    Returns:
        dict: {'anio', 'mes', 'total', 'detalle': [{'servicio_nombre', 'cantidad', 'total'}]}.
    """
    anio = int(anio)
    mes = int(mes)
    pref = f"{anio:04d}-{mes:02d}-"
    # indexar citas por id para obtener fecha
    cita_fecha = {c["id"]: c.get("fecha", "") for c in citas}
    detalle_map = {}
    for cargo in cargos:
        fecha = cita_fecha.get(cargo["cita_id"], "")
        if not fecha.startswith(pref):
            continue
        sid = cargo["servicio_id"]
        nombre = None
        for s in servicios:
            if s["id"] == sid:
                nombre = s["nombre"]
                break
        nombre = nombre or f"Servicio {sid}"
        if sid not in detalle_map:
            detalle_map[sid] = {"servicio_nombre": nombre, "cantidad": 0, "total": 0.0}
        detalle_map[sid]["cantidad"] += int(cargo.get("cantidad", 0))
        detalle_map[sid]["total"] += float(cargo.get("cantidad", 0)) * float(cargo.get("precio_unitario", 0))
    detalle = list(detalle_map.values())
    total = sum(d["total"] for d in detalle)
    return {"anio": anio, "mes": mes, "total": total, "detalle": detalle}


def ocupacion_medicos(fecha_desde=None, fecha_hasta=None):
    """Calcula ocupación de médicos en un rango de fechas.

    Args:
        fecha_desde: fecha inicial (YYYY-MM-DD, opcional).
        fecha_hasta: fecha final (YYYY-MM-DD, opcional).
    Returns:
        list[dict]: por médico: medico_id, medico_nombre, total_citas,
        atendidas, canceladas, en_curso.
    """
    stats = {}
    for m in medicos:
        nombre = f"{m['nombre']} {m['apellido']}"
        stats[m["id"]] = {
            "medico_id": m["id"],
            "medico_nombre": nombre,
            "total_citas": 0,
            "atendidas": 0,
            "canceladas": 0,
            "en_curso": 0,
        }
    for c in citas:
        if fecha_desde and c["fecha"] < fecha_desde:
            continue
        if fecha_hasta and c["fecha"] > fecha_hasta:
            continue
        mid = c["medico_id"]
        if mid not in stats:
            stats[mid] = {"medico_id": mid, "medico_nombre": f"Médico {mid}", "total_citas": 0, "atendidas": 0, "canceladas": 0, "en_curso": 0}
        stats[mid]["total_citas"] += 1
        if c["estado"] == "atendida" or c["estado"] == "facturada":
            stats[mid]["atendidas"] += 1
        elif c["estado"] == "cancelada":
            stats[mid]["canceladas"] += 1
        elif c["estado"] == "en_curso":
            stats[mid]["en_curso"] += 1
    return list(stats.values())


def servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10):
    """Retorna los servicios adicionales más solicitados.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
        limite: máximo de resultados.
    Returns:
        list[dict]: servicio_id, servicio_nombre, cantidad, total.
    """
    cita_fecha = {c["id"]: c.get("fecha", "") for c in citas}
    mapa = {}
    for cargo in cargos:
        fecha = cita_fecha.get(cargo["cita_id"], "")
        if fecha_desde and fecha < fecha_desde:
            continue
        if fecha_hasta and fecha > fecha_hasta:
            continue
        sid = cargo["servicio_id"]
        nombre = None
        for s in servicios:
            if s["id"] == sid:
                nombre = s["nombre"]
                break
        nombre = nombre or f"Servicio {sid}"
        if sid not in mapa:
            mapa[sid] = {"servicio_id": sid, "servicio_nombre": nombre, "cantidad": 0, "total": 0.0}
        mapa[sid]["cantidad"] += int(cargo.get("cantidad", 0))
        mapa[sid]["total"] += float(cargo.get("cantidad", 0)) * float(cargo.get("precio_unitario", 0))
    res = sorted(mapa.values(), key=lambda x: x["cantidad"], reverse=True)
    return res[: int(limite)]


def tasa_cancelacion(fecha_desde=None, fecha_hasta=None):
    """Calcula la tasa de cancelación de citas.

    Args:
        fecha_desde: fecha inicial (opcional).
        fecha_hasta: fecha final (opcional).
    Returns:
        dict: total_citas, canceladas, tasa_porcentaje.
    """
    total = 0
    canceladas = 0
    for c in citas:
        if fecha_desde and c["fecha"] < fecha_desde:
            continue
        if fecha_hasta and c["fecha"] > fecha_hasta:
            continue
        total += 1
        if c["estado"] == "cancelada":
            canceladas += 1
    tasa = (canceladas / total * 100) if total else 0
    return {"total_citas": total, "canceladas": canceladas, "tasa_porcentaje": round(tasa, 2)}
