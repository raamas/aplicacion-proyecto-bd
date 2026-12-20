"""Repositorio de pacientes (SQL explicito, PostgreSQL/psycopg2).

Esquema oficial: salud_vital.sql. Tablas que interviene:
  - paciente           (PK = identificacion; subtipo por categoria)
  - paciente_telefono  (multivaluado: un paciente puede tener N telefonos)
  - afiliado           (subtipo AFILIADO: aseguradora + numero de afiliacion)
  - paciente_convenio  (subtipo CONVENIO: convenio + codigo de carnet)

Decisiones de diseno:
  - `identificacion` es la PK, asi que funciona como id de negocio y NO se
    modifica en los UPDATE (cambiar una PK romperia las FK de las tablas hijas).
  - CATEGORIA es un dominio en mayusculas (CHECK de la BD). La UI trabaja en
    minusculas: se normaliza al escribir y se proyecta en minusculas al leer.
  - Las tablas multivaluadas y los subtipos se escriben en UNA transaccion:
    o se guarda el paciente completo, o no se guarda nada.
  - `correo` y `activo` no existen en el esquema, por lo que no se inventan.
"""

import psycopg2

from app.repositories._helpers import (
    consultar_todos,
    consultar_uno,
    transaccion,
    consultar_uno_en,
    ejecutar_en,
)

# Proyeccion unica para todas las lecturas de paciente. Los telefonos se
# agregan con ARRAY(...) y los subtipos con LEFT JOIN: un solo viaje a la BD.
_BASE = """
    SELECT
        p.identificacion AS id,
        p.identificacion,
        p.nombres,
        p.apellidos,
        p.nombres AS nombre,
        p.apellidos AS apellido,
        LOWER(p.categoria) AS categoria,
        p.fecha_nacimiento,
        p.calle,
        p.barrio,
        p.ciudad,
        p.id_codeudor,
        (SELECT pt.telefono
             FROM paciente_telefono pt
            WHERE pt.id_paciente = p.identificacion
            ORDER BY pt.telefono
            LIMIT 1) AS telefono,
        ARRAY(SELECT pt.telefono
                FROM paciente_telefono pt
               WHERE pt.id_paciente = p.identificacion
               ORDER BY pt.telefono) AS telefonos,
        af.codigo_aseguradora AS aseguradora_id,
        asg.nombre AS aseguradora_nombre,
        af.numero_afiliacion,
        pc.codigo_convenio,
        emp.nombre AS convenio_nombre,
        pc.codigo_carnet
    FROM paciente p
    LEFT JOIN afiliado af ON af.id_paciente = p.identificacion
    LEFT JOIN aseguradora asg ON asg.codigo = af.codigo_aseguradora
    LEFT JOIN paciente_convenio pc ON pc.id_paciente = p.identificacion
    LEFT JOIN convenio cv ON cv.codigo = pc.codigo_convenio
    LEFT JOIN empresa emp ON emp.nit = cv.nit_empresa
"""


def _categoria_bd(valor):
    """Normaliza la categoria al dominio del CHECK de la BD (mayusculas)."""
    c = str(valor or "").strip().upper()
    return c if c in ("AFILIADO", "PARTICULAR", "CONVENIO") else "PARTICULAR"


def _lista_telefonos(data):
    """Telefonos a guardar: acepta `telefonos` (lista) o `telefono` (uno solo)."""
    telefonos = data.get("telefonos")
    if telefonos is None and data.get("telefono"):
        telefonos = [data.get("telefono")]
    if not telefonos:
        return []
    limpia = []
    for t in telefonos:
        t = str(t or "").strip()[:15]
        if t and t not in limpia:
            limpia.append(t)
    return limpia


def listar_pacientes():
    """Retorna todos los pacientes registrados."""
    return consultar_todos(_BASE + " ORDER BY p.apellidos, p.nombres")


def obtener_paciente(paciente_id):
    """Obtiene un paciente por su identificacion (PK)."""
    return consultar_uno(_BASE + " WHERE p.identificacion = %s", (str(paciente_id),))


def buscar_paciente_por_identificacion(identificacion):
    """Busca un paciente por numero de identificacion."""
    return consultar_uno(
        _BASE + " WHERE p.identificacion = %s", (str(identificacion).strip(),)
    )


def crear_paciente(data):
    """Registra un paciente y sus tablas dependientes en una transaccion.

    Args:
        data (dict): identificacion, nombre(s), apellido(s), fecha_nacimiento,
            calle, barrio, ciudad, categoria, id_codeudor, telefono/telefonos,
            aseguradora_id + numero_afiliacion (si es afiliado),
            codigo_convenio + codigo_carnet (si es convenio).
    Returns:
        dict | None: paciente creado, o None si viola una restriccion.
    """
    identificacion = str(data.get("identificacion", "")).strip()
    categoria = _categoria_bd(data.get("categoria"))
    id_codeudor = str(data.get("id_codeudor") or "").strip() or None
    aseguradora_id = str(data.get("aseguradora_id") or "").strip() or None
    numero_afiliacion = str(data.get("numero_afiliacion") or "").strip() or None
    codigo_convenio = str(data.get("codigo_convenio") or "").strip() or None
    codigo_carnet = str(data.get("codigo_carnet") or "").strip() or None
    telefonos = _lista_telefonos(data)

    try:
        with transaccion() as conn:
            consultar_uno_en(
                conn,
                """
                INSERT INTO paciente
                    (identificacion, nombres, apellidos, fecha_nacimiento,
                     calle, barrio, ciudad, categoria, id_codeudor)
                VALUES (%s, %s, %s, %s::date, %s, %s, %s, %s, %s)
                RETURNING identificacion
                """,
                (
                    identificacion,
                    str(data.get("nombres") or data.get("nombre") or "").strip(),
                    str(data.get("apellidos") or data.get("apellido") or "").strip(),
                    data.get("fecha_nacimiento") or "1990-01-01",
                    str(data.get("calle") or "").strip(),
                    str(data.get("barrio") or "").strip(),
                    str(data.get("ciudad") or "").strip(),
                    categoria,
                    id_codeudor,
                ),
            )
            _guardar_telefonos_en(conn, identificacion, telefonos)
            _guardar_subtipo_en(
                conn, identificacion, categoria, aseguradora_id,
                numero_afiliacion, codigo_convenio, codigo_carnet,
            )
    except psycopg2.IntegrityError:
        # PK repetida, FK inexistente (codeudor/aseguradora/convenio) o CHECK.
        return None
    return obtener_paciente(identificacion)


def actualizar_paciente(paciente_id, data):
    """Actualiza un paciente y sincroniza sus tablas dependientes.

    `identificacion` es la PK y no se cambia: si el usuario edita ese campo se
    revalida que coincida con el registro (ver servicio).
    """
    identificacion = str(paciente_id).strip()
    actual = obtener_paciente(identificacion)
    if not actual:
        return None

    nueva_categoria = _categoria_bd(data.get("categoria") or actual.get("categoria"))
    # Un UPDATE de la PK romperia las FK de paciente_telefono/afiliado/consulta,
    # por eso la identificacion se mantiene fija.
    nueva_identificacion = identificacion
    id_codeudor = (
        str(data.get("id_codeudor") or "").strip() or None
        if "id_codeudor" in data else actual.get("id_codeudor")
    )
    aseguradora_id = (
        str(data.get("aseguradora_id") or "").strip() or None
        if "aseguradora_id" in data else actual.get("aseguradora_id")
    )
    numero_afiliacion = (
        str(data.get("numero_afiliacion") or "").strip() or None
        if "numero_afiliacion" in data else actual.get("numero_afiliacion")
    )
    codigo_convenio = (
        str(data.get("codigo_convenio") or "").strip() or None
        if "codigo_convenio" in data else actual.get("codigo_convenio")
    )
    codigo_carnet = (
        str(data.get("codigo_carnet") or "").strip() or None
        if "codigo_carnet" in data else actual.get("codigo_carnet")
    )

    try:
        with transaccion() as conn:
            ejecutar_en(
                conn,
                """
                UPDATE paciente
                   SET nombres = %s,
                       apellidos = %s,
                       fecha_nacimiento = %s::date,
                       calle = %s,
                       barrio = %s,
                       ciudad = %s,
                       categoria = %s,
                       id_codeudor = %s
                 WHERE identificacion = %s
                """,
                (
                    str(data.get("nombres") or data.get("nombre") or actual.get("nombres") or "").strip(),
                    str(data.get("apellidos") or data.get("apellido") or actual.get("apellidos") or "").strip(),
                    data.get("fecha_nacimiento") or actual.get("fecha_nacimiento") or "1990-01-01",
                    str(data.get("calle") or actual.get("calle") or "").strip(),
                    str(data.get("barrio") or actual.get("barrio") or "").strip(),
                    str(data.get("ciudad") or actual.get("ciudad") or "").strip(),
                    nueva_categoria,
                    id_codeudor,
                    nueva_identificacion,
                ),
            )
            # Los telefonos solo se reemplazan si el formulario los envio.
            if "telefonos" in data or "telefono" in data:
                _guardar_telefonos_en(
                    conn, nueva_identificacion, _lista_telefonos(data)
                )
            _guardar_subtipo_en(
                conn, nueva_identificacion, nueva_categoria, aseguradora_id,
                numero_afiliacion, codigo_convenio, codigo_carnet,
            )
    except psycopg2.IntegrityError:
        return None
    return obtener_paciente(nueva_identificacion)


# --- helpers internos (siempre dentro de una transaccion) --------------------

def _guardar_telefonos_en(conn, identificacion, telefonos):
    """Reemplaza el conjunto de telefonos del paciente (tabla multivaluada)."""
    ejecutar_en(
        conn, "DELETE FROM paciente_telefono WHERE id_paciente = %s", (identificacion,)
    )
    for telefono in telefonos:
        ejecutar_en(
            conn,
            """
            INSERT INTO paciente_telefono (id_paciente, telefono)
            VALUES (%s, %s)
            ON CONFLICT (id_paciente, telefono) DO NOTHING
            """,
            (identificacion, telefono),
        )


def _guardar_subtipo_en(conn, identificacion, categoria, aseguradora_id,
                        numero_afiliacion, codigo_convenio, codigo_carnet):
    """Mantiene coherentes los subtipos AFILIADO y CONVENIO.

    Si el paciente deja de ser afiliado se borra su fila en `afiliado`; lo mismo
    con `paciente_convenio`. Asi la categoria y sus tablas hijas nunca
    contradicen al modelo (subtipo = categoria).
    """
    if categoria == "AFILIADO" and aseguradora_id:
        consultar_uno_en(
            conn,
            """
            INSERT INTO afiliado (id_paciente, codigo_aseguradora, numero_afiliacion)
            VALUES (%s, %s, %s)
            ON CONFLICT (id_paciente) DO UPDATE
               SET codigo_aseguradora = EXCLUDED.codigo_aseguradora,
                   numero_afiliacion = EXCLUDED.numero_afiliacion
            RETURNING id_paciente
            """,
            (identificacion, aseguradora_id, numero_afiliacion or ("AF-" + identificacion)),
        )
    else:
        ejecutar_en(conn, "DELETE FROM afiliado WHERE id_paciente = %s", (identificacion,))

    if categoria == "CONVENIO" and codigo_convenio:
        consultar_uno_en(
            conn,
            """
            INSERT INTO paciente_convenio (id_paciente, codigo_convenio, codigo_carnet)
            VALUES (%s, %s, %s)
            ON CONFLICT (id_paciente) DO UPDATE
               SET codigo_convenio = EXCLUDED.codigo_convenio,
                   codigo_carnet = EXCLUDED.codigo_carnet
            RETURNING id_paciente
            """,
            (identificacion, codigo_convenio, codigo_carnet or ("CAR-" + identificacion)),
        )
    else:
        ejecutar_en(
            conn, "DELETE FROM paciente_convenio WHERE id_paciente = %s", (identificacion,)
        )
