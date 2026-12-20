"""Repositorio de catalogos administrativos (SQL explicito, salud_vital.sql).

Tablas que interviene:
  - especialidad        (codigo PK, nombre)
  - aseguradora         (codigo PK, nombre)
  - empresa             (nit PK, nombre) + empresa_telefono (multivaluado)
  - convenio            (codigo PK, nit_empresa, vigencia)
  - convenio_beneficio  (beneficios del convenio, multivaluado)
  - descuento_convenio  (descuento por convenio Y tipo de consulta)
  - servicio            (codigo PK, nombre, costo)

Claves del modelo:
  - Todas las PK son codigos VARCHAR; no se inventan ids numericos.
  - Un convenio NO tiene un porcentaje unico: los descuentos viven por tipo de
    consulta en descuento_convenio. `descuento_porcentaje` que se expone es el
    MEJOR descuento vigente (MAX), calculado en la BD.
  - Las escrituras que tocan empresa + convenio + beneficios + telefonos van en
    UNA transaccion.
"""

import psycopg2

from app.repositories._helpers import (
    consultar_todos,
    consultar_uno,
    ejecutar,
    transaccion,
    consultar_uno_en,
    ejecutar_en,
)

_BASE_CONVENIO = """
    SELECT
        c.codigo AS id,
        c.codigo,
        c.nit_empresa,
        e.nombre AS nombre,
        e.nombre AS empresa_nombre,
        c.fecha_inicio,
        c.fecha_fin,
        COALESCE((SELECT MAX(dc.porcentaje)
                    FROM descuento_convenio dc
                   WHERE dc.codigo_convenio = c.codigo), 0) AS descuento_porcentaje,
        ARRAY(SELECT dc.porcentaje
                FROM descuento_convenio dc
               WHERE dc.codigo_convenio = c.codigo
               ORDER BY dc.codigo_tipo) AS descuentos_tipos,
        ARRAY(SELECT cb.beneficio
                FROM convenio_beneficio cb
               WHERE cb.codigo_convenio = c.codigo
               ORDER BY cb.beneficio) AS beneficios,
        ARRAY(SELECT et.telefono
                FROM empresa_telefono et
               WHERE et.nit = c.nit_empresa
               ORDER BY et.telefono) AS telefonos,
        (SELECT COUNT(*) FROM paciente_convenio pc WHERE pc.codigo_convenio = c.codigo) AS total_pacientes,
        (c.fecha_inicio <= CURRENT_DATE AND c.fecha_fin >= CURRENT_DATE) AS vigente
    FROM convenio c
    JOIN empresa e ON e.nit = c.nit_empresa
"""


# --- Especialidades ---------------------------------------------------------

def listar_especialidades():
    """Lista especialidades con cuantos medicos la atienden."""
    return consultar_todos(
        """
        SELECT esp.codigo AS id,
               esp.codigo,
               esp.nombre,
               (SELECT COUNT(*) FROM medico_especialidad me
                 WHERE me.codigo_especialidad = esp.codigo) AS total_medicos
        FROM especialidad esp
        ORDER BY esp.nombre
        """
    )


def obtener_especialidad(especialidad_id):
    """Obtiene una especialidad por codigo."""
    return consultar_uno(
        """
        SELECT esp.codigo AS id, esp.codigo, esp.nombre,
               (SELECT COUNT(*) FROM medico_especialidad me
                 WHERE me.codigo_especialidad = esp.codigo) AS total_medicos
        FROM especialidad esp
        WHERE esp.codigo = %s
        """,
        (str(especialidad_id),),
    )


def crear_especialidad(data):
    """Crea una especialidad. Devuelve None si el codigo o el nombre se repiten."""
    codigo = str(data.get("codigo") or "").strip()
    nombre = str(data.get("nombre") or "").strip()
    if not codigo or not nombre:
        return None
    try:
        return consultar_uno(
            """
            INSERT INTO especialidad (codigo, nombre)
            VALUES (%s, %s)
            RETURNING codigo AS id, codigo, nombre
            """,
            (codigo, nombre),
        )
    except psycopg2.IntegrityError:
        return None


def actualizar_especialidad(especialidad_id, data):
    """Actualiza el nombre de una especialidad (la PK codigo no se modifica)."""
    codigo = str(especialidad_id).strip()
    nombre = str(data.get("nombre") or "").strip()
    if not nombre:
        return None
    try:
        ejecutar(
            "UPDATE especialidad SET nombre = %s WHERE codigo = %s", (nombre, codigo)
        )
    except psycopg2.IntegrityError:
        return None
    return obtener_especialidad(codigo)


def eliminar_especialidad(especialidad_id):
    """Elimina una especialidad. None si esta asignada a algun medico (FK)."""
    try:
        return ejecutar(
            "DELETE FROM especialidad WHERE codigo = %s", (str(especialidad_id),)
        ) > 0
    except psycopg2.IntegrityError:
        return False


# --- Aseguradoras -----------------------------------------------------------

def listar_aseguradoras():
    """Lista aseguradoras con cuantos pacientes tienen afiliados."""
    return consultar_todos(
        """
        SELECT a.codigo AS id,
               a.codigo,
               a.nombre,
               (SELECT COUNT(*) FROM afiliado af
                 WHERE af.codigo_aseguradora = a.codigo) AS total_afiliados
        FROM aseguradora a
        ORDER BY a.nombre
        """
    )


def obtener_aseguradora(aseguradora_id):
    """Obtiene una aseguradora por codigo."""
    return consultar_uno(
        """
        SELECT a.codigo AS id, a.codigo, a.nombre,
               (SELECT COUNT(*) FROM afiliado af
                 WHERE af.codigo_aseguradora = a.codigo) AS total_afiliados
        FROM aseguradora a
        WHERE a.codigo = %s
        """,
        (str(aseguradora_id),),
    )


def crear_aseguradora(data):
    """Crea una aseguradora. Devuelve None si el codigo o nombre se repiten."""
    codigo = str(data.get("codigo") or "").strip()
    nombre = str(data.get("nombre") or "").strip()
    if not codigo or not nombre:
        return None
    try:
        return consultar_uno(
            """
            INSERT INTO aseguradora (codigo, nombre)
            VALUES (%s, %s)
            RETURNING codigo AS id, codigo, nombre
            """,
            (codigo, nombre),
        )
    except psycopg2.IntegrityError:
        return None


def actualizar_aseguradora(aseguradora_id, data):
    """Actualiza el nombre de una aseguradora."""
    codigo = str(aseguradora_id).strip()
    nombre = str(data.get("nombre") or "").strip()
    if not nombre:
        return None
    try:
        ejecutar("UPDATE aseguradora SET nombre = %s WHERE codigo = %s", (nombre, codigo))
    except psycopg2.IntegrityError:
        return None
    return obtener_aseguradora(codigo)


def eliminar_aseguradora(aseguradora_id):
    """Elimina una aseguradora. False si tiene afiliados (FK)."""
    try:
        return ejecutar(
            "DELETE FROM aseguradora WHERE codigo = %s", (str(aseguradora_id),)
        ) > 0
    except psycopg2.IntegrityError:
        return False


# --- Convenios --------------------------------------------------------------

def listar_convenios():
    """Lista convenios con empresa, descuentos y beneficios."""
    return consultar_todos(_BASE_CONVENIO + " ORDER BY c.codigo")


def obtener_convenio(convenio_id):
    """Obtiene un convenio por codigo."""
    return consultar_uno(_BASE_CONVENIO + " WHERE c.codigo = %s", (str(convenio_id),))


def crear_convenio(data):
    """Crea empresa + convenio + telefonos + beneficios en una transaccion.

    Args:
        data (dict): codigo, nit_empresa, nombre (empresa), fecha_inicio,
            fecha_fin, beneficios (lista), telefonos (lista).
    Returns:
        dict | None: None si falta un dato obligatorio o viola una restriccion.
    """
    codigo = str(data.get("codigo") or "").strip()
    nit = str(data.get("nit_empresa") or "").strip()
    nombre_empresa = str(data.get("nombre") or "").strip()
    if not codigo or not nit or not nombre_empresa:
        return None
    beneficios = _lista_simple(data.get("beneficios"))
    telefonos = [t[:15] for t in _lista_simple(data.get("telefonos"))]

    try:
        with transaccion() as conn:
            # La empresa es referencia del convenio: si el NIT no existe se crea.
            consultar_uno_en(
                conn,
                """
                INSERT INTO empresa (nit, nombre)
                VALUES (%s, %s)
                ON CONFLICT (nit) DO UPDATE SET nombre = EXCLUDED.nombre
                RETURNING nit
                """,
                (nit, nombre_empresa),
            )
            for telefono in telefonos:
                ejecutar_en(
                    conn,
                    """
                    INSERT INTO empresa_telefono (nit, telefono)
                    VALUES (%s, %s)
                    ON CONFLICT (nit, telefono) DO NOTHING
                    """,
                    (nit, telefono),
                )
            consultar_uno_en(
                conn,
                """
                INSERT INTO convenio (codigo, nit_empresa, fecha_inicio, fecha_fin)
                VALUES (%s, %s, %s::date, %s::date)
                RETURNING codigo
                """,
                (codigo, nit, data.get("fecha_inicio"), data.get("fecha_fin")),
            )
            for beneficio in beneficios:
                ejecutar_en(
                    conn,
                    """
                    INSERT INTO convenio_beneficio (codigo_convenio, beneficio)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING
                    """,
                    (codigo, beneficio),
                )
    except psycopg2.IntegrityError:
        return None
    return obtener_convenio(codigo)


def actualizar_convenio(convenio_id, data):
    """Actualiza un convenio y sincroniza beneficios/telefonos si vinieron."""
    codigo = str(convenio_id).strip()
    actual = obtener_convenio(codigo)
    if not actual:
        return None

    nit = str(data.get("nit_empresa") or actual.get("nit_empresa") or "").strip()
    nombre_empresa = str(data.get("nombre") or actual.get("empresa_nombre") or "").strip()
    fecha_inicio = data.get("fecha_inicio") or actual.get("fecha_inicio")
    fecha_fin = data.get("fecha_fin") or actual.get("fecha_fin")

    try:
        with transaccion() as conn:
            consultar_uno_en(
                conn,
                """
                INSERT INTO empresa (nit, nombre)
                VALUES (%s, %s)
                ON CONFLICT (nit) DO UPDATE SET nombre = EXCLUDED.nombre
                RETURNING nit
                """,
                (nit, nombre_empresa),
            )
            if "telefonos" in data:
                ejecutar_en(conn, "DELETE FROM empresa_telefono WHERE nit = %s", (nit,))
                for telefono in [t[:15] for t in _lista_simple(data.get("telefonos"))]:
                    ejecutar_en(
                        conn,
                        """
                        INSERT INTO empresa_telefono (nit, telefono)
                        VALUES (%s, %s) ON CONFLICT (nit, telefono) DO NOTHING
                        """,
                        (nit, telefono),
                    )
            ejecutar_en(
                conn,
                """
                UPDATE convenio
                   SET nit_empresa = %s,
                       fecha_inicio = %s::date,
                       fecha_fin = %s::date
                 WHERE codigo = %s
                """,
                (nit, fecha_inicio, fecha_fin, codigo),
            )
            if "beneficios" in data:
                ejecutar_en(
                    conn, "DELETE FROM convenio_beneficio WHERE codigo_convenio = %s", (codigo,)
                )
                for beneficio in _lista_simple(data.get("beneficios")):
                    ejecutar_en(
                        conn,
                        """
                        INSERT INTO convenio_beneficio (codigo_convenio, beneficio)
                        VALUES (%s, %s) ON CONFLICT DO NOTHING
                        """,
                        (codigo, beneficio),
                    )
    except psycopg2.IntegrityError:
        return None
    return obtener_convenio(codigo)


def eliminar_convenio(convenio_id):
    """Elimina un convenio con sus dependencias, en una transaccion.

    False si tiene pacientes asignados (la FK de paciente_convenio lo impide:
    no se puede borrar el convenio de alguien que esta cubierto por el).
    """
    codigo = str(convenio_id).strip()
    try:
        with transaccion() as conn:
            ejecutar_en(
                conn,
                "DELETE FROM descuento_convenio WHERE codigo_convenio = %s", (codigo,),
            )
            ejecutar_en(
                conn,
                "DELETE FROM convenio_beneficio WHERE codigo_convenio = %s", (codigo,),
            )
            return ejecutar_en(
                conn, "DELETE FROM convenio WHERE codigo = %s", (codigo,)
            ) > 0
    except psycopg2.IntegrityError:
        return False


# --- Descuentos (convenio x tipo de consulta) --------------------------------

def listar_descuentos():
    """Lista los descuentos configurados por convenio y tipo de consulta."""
    return consultar_todos(
        """
        SELECT
            (dc.codigo_convenio || ':' || dc.codigo_tipo) AS id,
            dc.codigo_convenio,
            c.nit_empresa,
            e.nombre AS empresa_nombre,
            dc.codigo_tipo,
            tc.nombre AS nombre,
            dc.porcentaje,
            dc.porcentaje AS valor
        FROM descuento_convenio dc
        JOIN convenio c ON c.codigo = dc.codigo_convenio
        JOIN empresa e ON e.nit = c.nit_empresa
        JOIN tipo_consulta tc ON tc.codigo = dc.codigo_tipo
        ORDER BY dc.codigo_convenio, dc.codigo_tipo
        """
    )


def obtener_descuento(descuento_id):
    """Obtiene un descuento por su clave compuesta "convenio:tipo"."""
    partes = _partes_descuento(descuento_id)
    if not partes:
        return None
    return consultar_uno(
        """
        SELECT
            (dc.codigo_convenio || ':' || dc.codigo_tipo) AS id,
            dc.codigo_convenio,
            c.nit_empresa,
            e.nombre AS empresa_nombre,
            dc.codigo_tipo,
            tc.nombre AS nombre,
            dc.porcentaje,
            dc.porcentaje AS valor
        FROM descuento_convenio dc
        JOIN convenio c ON c.codigo = dc.codigo_convenio
        JOIN empresa e ON e.nit = c.nit_empresa
        JOIN tipo_consulta tc ON tc.codigo = dc.codigo_tipo
        WHERE dc.codigo_convenio = %s AND dc.codigo_tipo = %s
        """,
        partes,
    )


def crear_descuento(data):
    """Configura el descuento de un convenio para un tipo de consulta."""
    codigo_convenio = str(data.get("codigo_convenio") or data.get("convenio_id") or "").strip()
    codigo_tipo = str(data.get("codigo_tipo") or "").strip()
    porcentaje = _float(data.get("porcentaje"), 0.0)
    if not codigo_convenio or not codigo_tipo:
        return None
    try:
        consultar_uno(
            """
            INSERT INTO descuento_convenio (codigo_convenio, codigo_tipo, porcentaje)
            VALUES (%s, %s, %s)
            RETURNING codigo_convenio
            """,
            (codigo_convenio, codigo_tipo, porcentaje),
        )
    except psycopg2.IntegrityError:
        # Convenio/tipo inexistente, duplicate PK o ck (0..100).
        return None
    return obtener_descuento(f"{codigo_convenio}:{codigo_tipo}")


def actualizar_descuento(descuento_id, data):
    """Actualiza el porcentaje de un descuento (su clave compuesta no se mueve).

    Si cambia convenio o tipo, se reemplaza la fila completa en una transaccion.
    """
    partes = _partes_descuento(descuento_id)
    if not partes:
        return None
    codigo_convenio, codigo_tipo = partes
    nuevo_convenio = str(data.get("codigo_convenio") or codigo_convenio).strip()
    nuevo_tipo = str(data.get("codigo_tipo") or codigo_tipo).strip()
    porcentaje = _float(data.get("porcentaje"), 0.0)

    try:
        if (nuevo_convenio, nuevo_tipo) != (codigo_convenio, codigo_tipo):
            with transaccion() as conn:
                ejecutar_en(
                    conn,
                    "DELETE FROM descuento_convenio WHERE codigo_convenio = %s AND codigo_tipo = %s",
                    (codigo_convenio, codigo_tipo),
                )
                ejecutar_en(
                    conn,
                    """
                    INSERT INTO descuento_convenio (codigo_convenio, codigo_tipo, porcentaje)
                    VALUES (%s, %s, %s)
                    """,
                    (nuevo_convenio, nuevo_tipo, porcentaje),
                )
            return obtener_descuento(f"{nuevo_convenio}:{nuevo_tipo}")
        ejecutar(
            """
            UPDATE descuento_convenio SET porcentaje = %s
             WHERE codigo_convenio = %s AND codigo_tipo = %s
            """,
            (porcentaje, codigo_convenio, codigo_tipo),
        )
    except psycopg2.IntegrityError:
        return None
    return obtener_descuento(descuento_id)


def eliminar_descuento(descuento_id):
    """Elimina un descuento por convenio."""
    partes = _partes_descuento(descuento_id)
    if not partes:
        return False
    return ejecutar(
        "DELETE FROM descuento_convenio WHERE codigo_convenio = %s AND codigo_tipo = %s",
        partes,
    ) > 0


def obtener_descuento_para_paciente(paciente_id, codigo_tipo):
    """Descuento vigente del convenio del paciente para un tipo de consulta.

    Cruza paciente_convenio -> convenio (vigencia) -> descuento_convenio.
    """
    return consultar_uno(
        """
        SELECT
            (dc.codigo_convenio || ':' || dc.codigo_tipo) AS id,
            dc.codigo_convenio,
            dc.codigo_tipo,
            tc.nombre,
            dc.porcentaje,
            c.fecha_inicio,
            c.fecha_fin
        FROM paciente_convenio pc
        JOIN convenio c ON c.codigo = pc.codigo_convenio
        JOIN descuento_convenio dc ON dc.codigo_convenio = c.codigo
        JOIN tipo_consulta tc ON tc.codigo = dc.codigo_tipo
        WHERE pc.id_paciente = %s
          AND dc.codigo_tipo = %s
          AND CURRENT_DATE BETWEEN c.fecha_inicio AND c.fecha_fin
        ORDER BY dc.porcentaje DESC, c.codigo
        LIMIT 1
        """,
        (str(paciente_id), str(codigo_tipo)),
    )


# --- Servicios --------------------------------------------------------------

def listar_servicios():
    """Lista los servicios adicionales."""
    return consultar_todos(
        """
        SELECT s.codigo AS id, s.codigo, s.nombre, s.costo,
               (SELECT COUNT(*) FROM cargo cg WHERE cg.codigo_servicio = s.codigo) AS veces_facturado
        FROM servicio s
        ORDER BY s.nombre
        """
    )


def obtener_servicio(servicio_id):
    """Obtiene un servicio por codigo."""
    return consultar_uno(
        """
        SELECT s.codigo AS id, s.codigo, s.nombre, s.costo
        FROM servicio s
        WHERE s.codigo = %s
        """,
        (str(servicio_id),),
    )


def crear_servicio(data):
    """Crea un servicio adicional. None si el codigo/nombre se repite."""
    codigo = str(data.get("codigo") or "").strip()
    nombre = str(data.get("nombre") or "").strip()
    costo = _float(data.get("costo"), 0.0)
    if not codigo or not nombre or costo <= 0:
        return None
    try:
        return consultar_uno(
            """
            INSERT INTO servicio (codigo, nombre, costo)
            VALUES (%s, %s, %s)
            RETURNING codigo AS id, codigo, nombre, costo
            """,
            (codigo, nombre, costo),
        )
    except psycopg2.IntegrityError:
        return None


def actualizar_servicio(servicio_id, data):
    """Actualiza nombre/costo de un servicio (el codigo es PK inmutable)."""
    codigo = str(servicio_id).strip()
    nombre = str(data.get("nombre") or "").strip()
    costo = _float(data.get("costo"), 0.0)
    if not nombre or costo <= 0:
        return None
    try:
        ejecutar(
            "UPDATE servicio SET nombre = %s, costo = %s WHERE codigo = %s",
            (nombre, costo, codigo),
        )
    except psycopg2.IntegrityError:
        return None
    return obtener_servicio(codigo)


def eliminar_servicio(servicio_id):
    """Elimina un servicio. False si ya fue facturado (FK de cargo)."""
    try:
        return ejecutar(
            "DELETE FROM servicio WHERE codigo = %s", (str(servicio_id),)
        ) > 0
    except psycopg2.IntegrityError:
        return False


# --- helpers -----------------------------------------------------------------

def _partes_descuento(descuento_id):
    """Separa la clave compuesta "codigo_convenio:codigo_tipo"."""
    texto = str(descuento_id or "")
    if ":" not in texto:
        return None
    convenio, tipo = texto.split(":", 1)
    return convenio.strip(), tipo.strip()


def _lista_simple(valor):
    """Acepta una lista o un texto separado por comas y devuelve itens limpios."""
    if valor is None:
        return []
    if isinstance(valor, str):
        elementos = valor.replace("\r\n", ",").split(",")
    else:
        elementos = list(valor)
    resultado = []
    for elemento in elementos:
        elemento = str(elemento).strip()
        if elemento and elemento not in resultado:
            resultado.append(elemento)
    return resultado


def _float(valor, por_defecto):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return por_defecto
