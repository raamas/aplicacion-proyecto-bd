"""Lógica de negocio para pacientes (esquema salud_vital.sql).

Reglas que salen del propio modelo de datos:
  - `identificacion` es la PK: es obligatoria, única e inmutable. Cambiarla
    rompería las FK de paciente_telefono, afiliado, paciente_convenio y consulta.
  - `categoria` define un subtipo y por tanto datos adicionales obligatorios:
      AFILIADO   -> requiere aseguradora (tabla afiliado)
      CONVENIO   -> requiere convenio (tabla paciente_convenio)
      PARTICULAR -> no requiere ninguno
  - `fecha_nacimiento`, `calle`, `barrio` y `ciudad` son NOT NULL en la BD.
  - `id_codeudor` es una relación reflexiva: no puede ser uno mismo y debe
    existir.
"""
from app.repo_provider import repo

CATEGORIAS_VALIDAS = {"afiliado", "particular", "convenio"}


def listar_pacientes():
    return repo("pacientes").listar_pacientes()


def obtener_paciente(paciente_id):
    return repo("pacientes").obtener_paciente(paciente_id)


def buscar_por_identificacion(identificacion):
    return repo("pacientes").buscar_paciente_por_identificacion(identificacion)


def validar_datos_paciente(data, paciente_id=None):
    """Valida contra el esquema nuevo. Devuelve la lista de errores."""
    errores = []
    identificacion = str(data.get("identificacion") or "").strip()
    if not identificacion:
        errores.append("La identificación es obligatoria.")
    if len(identificacion) > 20:
        errores.append("La identificación no puede superar 20 caracteres.")
    if paciente_id and identificacion and identificacion != str(paciente_id):
        # La PK no se edita: el paciente se crea de nuevo si cambia el documento.
        errores.append(
            "La identificación es la clave del paciente y no se puede modificar."
        )
    if not (data.get("nombre") or data.get("nombres")):
        errores.append("El nombre es obligatorio.")
    if not (data.get("apellido") or data.get("apellidos")):
        errores.append("El apellido es obligatorio.")
    if not data.get("fecha_nacimiento"):
        errores.append("La fecha de nacimiento es obligatoria.")

    categoria = str(data.get("categoria") or "").strip().lower()
    if categoria not in CATEGORIAS_VALIDAS:
        errores.append("La categoría debe ser afiliado, particular o convenio.")
    else:
        # Coherencia con las tablas de subtipo del modelo.
        if categoria == "afiliado" and not data.get("aseguradora_id"):
            errores.append("Un paciente afiliado debe tener aseguradora.")
        if categoria == "convenio" and not data.get("codigo_convenio"):
            errores.append("Un paciente con convenio debe tener un convenio asignado.")

    # Direccion: NOT NULL en el esquema.
    for campo, etiqueta in [("calle", "calle"), ("barrio", "barrio"), ("ciudad", "ciudad")]:
        if not str(data.get(campo) or "").strip():
            errores.append(f"La {etiqueta} es obligatoria.")

    codeudor = str(data.get("id_codeudor") or "").strip()
    if codeudor:
        if codeudor == identificacion:
            errores.append("El paciente no puede ser su propio codeudor.")
        elif not repo("pacientes").obtener_paciente(codeudor):
            errores.append("El codeudor indicado no existe.")

    if data.get("aseguradora_id") and not repo("catalogos").obtener_aseguradora(
        data["aseguradora_id"]
    ):
        errores.append("La aseguradora indicada no existe.")
    if data.get("codigo_convenio") and not repo("catalogos").obtener_convenio(
        data["codigo_convenio"]
    ):
        errores.append("El convenio indicado no existe.")
    return errores


def crear_paciente(data):
    """Registra un paciente junto con sus teléfonos y subtipo."""
    errores = validar_datos_paciente(data)
    if errores:
        return {"ok": False, "errores": errores}
    if repo("pacientes").buscar_paciente_por_identificacion(data.get("identificacion")):
        return {"ok": False, "errores": ["Ya existe un paciente con esa identificación."]}
    paciente = repo("pacientes").crear_paciente(data)
    if not paciente:
        return {"ok": False, "errores": ["No se pudo registrar el paciente."]}
    return {"ok": True, "paciente": paciente}


def actualizar_paciente(paciente_id, data):
    """Actualiza un paciente. La identificación (PK) permanece fija."""
    errores = validar_datos_paciente(data, paciente_id)
    if errores:
        return {"ok": False, "errores": errores}
    if not repo("pacientes").obtener_paciente(paciente_id):
        return {"ok": False, "errores": ["Paciente no encontrado."]}
    # Se fuerza la PK para que el repositorio nunca intente modificarla.
    data = dict(data)
    data["identificacion"] = str(paciente_id)
    paciente = repo("pacientes").actualizar_paciente(paciente_id, data)
    if not paciente:
        return {"ok": False, "errores": ["No se pudo actualizar el paciente."]}
    return {"ok": True, "paciente": paciente}
