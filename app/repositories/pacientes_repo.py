"""Repositorio de pacientes (SQL explicito, PostgreSQL/psycopg2).

Esquema oficial: salud_vital.sql (tabla paciente).
Se mantienen las firmas publicas usadas por services/routes.
Se devuelven alias compatibles con la UI existente (id, nombre, apellido)
para no romper plantillas, pero los datos provienen del modelo nuevo.
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar

# Consulta base: adapta columnas del esquema nuevo a nombres que la app ya usa.
# - identificacion funciona como id de negocio (PK en el esquema nuevo).
# - nombres/apellidos se exponen tambien como nombre/apellido por compatibilidad.
# - telefono/correo/aseguradora_id/activo no existen en paciente del esquema nuevo;
#   se exponen con valores compatibles para la UI.
_BASE = """
    SELECT
        p.identificacion AS id,
        p.identificacion AS identificacion,
        p.nombres AS nombres,
        p.apellidos AS apellidos,
        p.nombres AS nombre,
        p.apellidos AS apellido,
        NULL::VARCHAR(15) AS telefono,
        NULL::VARCHAR(120) AS correo,
        LOWER(p.categoria) AS categoria,
        NULL::VARCHAR(10) AS aseguradora_id,
        TRUE AS activo,
        p.fecha_nacimiento,
        p.calle,
        p.barrio,
        p.ciudad,
        p.id_codeudor
    FROM paciente p
"""


def _normalizar_categoria(cat):
    """Normaliza categoria al dominio del CHECK de salud_vital.sql."""
    if not cat:
        return "PARTICULAR"
    c = str(cat).strip().upper()
    if c in ("AFILIADO", "PARTICULAR", "CONVENIO"):
        return c
    return "PARTICULAR"


def listar_pacientes():
    """Lista pacientes registrados."""
    return consultar_todos(_BASE + " ORDER BY p.apellidos, p.nombres")


def obtener_paciente(paciente_id):
    """Obtiene un paciente por su identificacion (PK)."""
    return consultar_uno(_BASE + " WHERE p.identificacion = %s", (str(paciente_id),))


def buscar_paciente_por_identificacion(identificacion):
    """Busca un paciente por numero de identificacion."""
    return consultar_uno(_BASE + " WHERE p.identificacion = %s", (str(identificacion).strip(),))


def crear_paciente(data):
    """Registra un nuevo paciente en el esquema nuevo.

    Campos minimos: identificacion, nombres/nombre, apellidos/apellido.
    Campos de direccion/fecha tienen valores defensivos para compatibilidad
    con formularios existentes; la UI puede enviarlos.
    """
    identificacion = str(data.get("identificacion", "")).strip()
    nombres = str(data.get("nombres") or data.get("nombre") or "").strip()
    apellidos = str(data.get("apellidos") or data.get("apellido") or "").strip()
    fecha_nacimiento = data.get("fecha_nacimiento") or "1990-01-01"
    calle = str(data.get("calle") or "SIN CALLE").strip()
    barrio = str(data.get("barrio") or "SIN BARRIO").strip()
    ciudad = str(data.get("ciudad") or "SIN CIUDAD").strip()
    categoria = _normalizar_categoria(data.get("categoria"))
    id_codeudor = data.get("id_codeudor") or None
    if id_codeudor == "":
        id_codeudor = None

    # Inserta paciente con parametros enlazados (sin concatenar datos).
    sql = """
        INSERT INTO paciente
            (identificacion, nombres, apellidos, fecha_nacimiento, calle, barrio, ciudad, categoria, id_codeudor)
        VALUES (%s, %s, %s, %s::date, %s, %s, %s, %s, %s)
        RETURNING identificacion
    """
    fila = consultar_uno(
        sql,
        (identificacion, nombres, apellidos, fecha_nacimiento, calle, barrio, ciudad, categoria, id_codeudor),
    )
    return obtener_paciente(fila["identificacion"]) if fila else None


def actualizar_paciente(paciente_id, data):
    """Actualiza datos de un paciente existente.

    No usa SQL dinamico: cada combinacion posible se resuelve con sentencias
    estaticas seleccionadas por el conjunto de campos presentes.
    """
    actual = obtener_paciente(paciente_id)
    if not actual:
        return None

    identificacion = str(data.get("identificacion", actual.get("identificacion", ""))).strip()
    nombres = str(data.get("nombres") or data.get("nombre") or actual.get("nombres") or "").strip()
    apellidos = str(data.get("apellidos") or data.get("apellido") or actual.get("apellidos") or "").strip()
    fecha_nacimiento = data.get("fecha_nacimiento") or actual.get("fecha_nacimiento") or "1990-01-01"
    calle = str(data.get("calle") or actual.get("calle") or "SIN CALLE").strip()
    barrio = str(data.get("barrio") or actual.get("barrio") or "SIN BARRIO").strip()
    ciudad = str(data.get("ciudad") or actual.get("ciudad") or "SIN CIUDAD").strip()
    categoria = _normalizar_categoria(data.get("categoria") or actual.get("categoria"))
    id_codeudor = data.get("id_codeudor") if "id_codeudor" in data else actual.get("id_codeudor")
    if id_codeudor == "":
        id_codeudor = None

    # UPDATE completo estatico: actualiza columnas del esquema nuevo.
    sql = """
        UPDATE paciente
           SET identificacion = %s,
               nombres = %s,
               apellidos = %s,
               fecha_nacimiento = %s::date,
               calle = %s,
               barrio = %s,
               ciudad = %s,
               categoria = %s,
               id_codeudor = %s
         WHERE identificacion = %s
    """
    ejecutar(
        sql,
        (
            identificacion,
            nombres,
            apellidos,
            fecha_nacimiento,
            calle,
            barrio,
            ciudad,
            categoria,
            id_codeudor,
            str(paciente_id),
        ),
    )

    # Si cambio la PK (identificacion), devolvemos el nuevo registro.
    return obtener_paciente(identificacion)
