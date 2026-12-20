"""Lógica de negocio para pacientes (esquema salud_vital.sql).

La PK es `paciente.identificacion`, por eso los identificadores se comparan
como texto y no como números.
"""
from app.repo_provider import repo

CATEGORIAS_VALIDAS = {"afiliado", "particular", "convenio"}


def listar_pacientes():
    return repo("pacientes").listar_pacientes()


def obtener_paciente(paciente_id):
    return repo("pacientes").obtener_paciente(paciente_id)


def buscar_por_identificacion(identificacion):
    return repo("pacientes").buscar_paciente_por_identificacion(identificacion)


def validar_datos_paciente(data):
    errores = []
    if not data.get("identificacion"):
        errores.append("La identificación es obligatoria.")
    if not (data.get("nombre") or data.get("nombres")):
        errores.append("El nombre es obligatorio.")
    if not (data.get("apellido") or data.get("apellidos")):
        errores.append("El apellido es obligatorio.")
    categoria = data.get("categoria")
    if categoria not in CATEGORIAS_VALIDAS:
        errores.append("La categoría debe ser afiliado, particular o convenio.")
    return errores


def crear_paciente(data):
    errores = validar_datos_paciente(data)
    if errores:
        return {"ok": False, "errores": errores}
    existente = repo("pacientes").buscar_paciente_por_identificacion(data.get("identificacion"))
    if existente:
        return {"ok": False, "errores": ["Ya existe un paciente con esa identificación."]}
    paciente = repo("pacientes").crear_paciente(data)
    return {"ok": True, "paciente": paciente}


def actualizar_paciente(paciente_id, data):
    errores = validar_datos_paciente(data)
    if errores:
        return {"ok": False, "errores": errores}
    actual = repo("pacientes").obtener_paciente(paciente_id)
    if not actual:
        return {"ok": False, "errores": ["Paciente no encontrado."]}
    otra = repo("pacientes").buscar_paciente_por_identificacion(data.get("identificacion"))
    if otra and str(otra["id"]) != str(paciente_id):
        return {"ok": False, "errores": ["Otra persona ya tiene esa identificación."]}
    paciente = repo("pacientes").actualizar_paciente(paciente_id, data)
    return {"ok": True, "paciente": paciente}
