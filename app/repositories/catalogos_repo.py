"""Repositorio de catalogos administrativos (SQL explicito) para salud_vital.sql.

Tablas del esquema nuevo usadas:
- especialidad(codigo PK, nombre)
- aseguradora(codigo PK, nombre)
- empresa(nit PK, nombre) y convenio(codigo PK, nit_empresa, fecha_inicio, fecha_fin)
- descuento_convenio(codigo_convenio, codigo_tipo, porcentaje) PK compuesta
- servicio(codigo PK, nombre, costo)

Notas de compatibilidad:
- La UI antigua usaba id numerico y campos como activa/telefono/condiciones.
  Se exponen alias compatibles (id=codigo, activa=True, etc.).
- No hay SQL dinamico: valores van por parametros %s.
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar


# --- Especialidades ---------------------------------------------------------

def listar_especialidades():
    """Lista especialidades."""
    return consultar_todos(
        """
        SELECT e.codigo AS id, e.codigo AS codigo, e.nombre, ''::text AS descripcion, TRUE AS activa
        FROM especialidad e
        ORDER BY e.nombre
        """
    )


def obtener_especialidad(especialidad_id):
    """Obtiene una especialidad por codigo."""
    return consultar_uno(
        """
        SELECT e.codigo AS id, e.codigo AS codigo, e.nombre, ''::text AS descripcion, TRUE AS activa
        FROM especialidad e
        WHERE e.codigo = %s
        """,
        (str(especialidad_id),),
    )


def crear_especialidad(data):
    """Crea una especialidad."""
    codigo = str(data.get("codigo") or data.get("id") or "").strip()
    nombre = str(data.get("nombre", "")).strip()
    if not codigo:
        # genera codigo corto desde nombre (solo para compatibilidad de formulario viejo)
        codigo = nombre[:10].upper().replace(" ", "_") or "ESP"
    return consultar_uno(
        """
        INSERT INTO especialidad (codigo, nombre)
        VALUES (%s, %s)
        RETURNING codigo AS id, codigo, nombre, ''::text AS descripcion, TRUE AS activa
        """,
        (codigo, nombre),
    )


def actualizar_especialidad(especialidad_id, data):
    """Actualiza una especialidad."""
    codigo = str(data.get("codigo") or especialidad_id).strip()
    nombre = str(data.get("nombre", "")).strip()
    ejecutar(
        """
        UPDATE especialidad
           SET codigo = %s,
               nombre = %s
         WHERE codigo = %s
        """,
        (codigo, nombre, str(especialidad_id)),
    )
    return obtener_especialidad(codigo)


def eliminar_especialidad(especialidad_id):
    """Elimina una especialidad."""
    try:
        return ejecutar("DELETE FROM especialidad WHERE codigo = %s", (str(especialidad_id),)) > 0
    except Exception:
        return False


# --- Aseguradoras -----------------------------------------------------------

def listar_aseguradoras():
    """Lista aseguradoras."""
    return consultar_todos(
        """
        SELECT a.codigo AS id, a.codigo AS codigo, a.nombre, ''::text AS telefono, TRUE AS activa
        FROM aseguradora a
        ORDER BY a.nombre
        """
    )


def obtener_aseguradora(aseguradora_id):
    """Obtiene aseguradora por codigo."""
    return consultar_uno(
        """
        SELECT a.codigo AS id, a.codigo AS codigo, a.nombre, ''::text AS telefono, TRUE AS activa
        FROM aseguradora a
        WHERE a.codigo = %s
        """,
        (str(aseguradora_id),),
    )


def crear_aseguradora(data):
    """Crea aseguradora."""
    codigo = str(data.get("codigo") or data.get("id") or "").strip()
    nombre = str(data.get("nombre", "")).strip()
    if not codigo:
        codigo = nombre[:10].upper().replace(" ", "_") or "ASEG"
    return consultar_uno(
        """
        INSERT INTO aseguradora (codigo, nombre)
        VALUES (%s, %s)
        RETURNING codigo AS id, codigo, nombre, ''::text AS telefono, TRUE AS activa
        """,
        (codigo, nombre),
    )


def actualizar_aseguradora(aseguradora_id, data):
    """Actualiza aseguradora."""
    codigo = str(data.get("codigo") or aseguradora_id).strip()
    nombre = str(data.get("nombre", "")).strip()
    ejecutar(
        """
        UPDATE aseguradora
           SET codigo = %s,
               nombre = %s
         WHERE codigo = %s
        """,
        (codigo, nombre, str(aseguradora_id)),
    )
    return obtener_aseguradora(codigo)


def eliminar_aseguradora(aseguradora_id):
    """Elimina aseguradora."""
    try:
        return ejecutar("DELETE FROM aseguradora WHERE codigo = %s", (str(aseguradora_id),)) > 0
    except Exception:
        return False


# --- Convenios --------------------------------------------------------------

def listar_convenios():
    """Lista convenios con datos de empresa."""
    return consultar_todos(
        """
        SELECT
            c.codigo AS id,
            c.codigo AS codigo,
            e.nombre AS nombre,
            c.nit_empresa,
            e.nombre AS empresa_nombre,
            c.fecha_inicio,
            c.fecha_fin,
            0::numeric AS descuento_porcentaje,
            ''::text AS condiciones,
            TRUE AS activo
        FROM convenio c
        JOIN empresa e ON e.nit = c.nit_empresa
        ORDER BY c.codigo
        """
    )


def obtener_convenio(convenio_id):
    """Obtiene convenio por codigo."""
    return consultar_uno(
        """
        SELECT
            c.codigo AS id,
            c.codigo AS codigo,
            e.nombre AS nombre,
            c.nit_empresa,
            e.nombre AS empresa_nombre,
            c.fecha_inicio,
            c.fecha_fin,
            0::numeric AS descuento_porcentaje,
            ''::text AS condiciones,
            TRUE AS activo
        FROM convenio c
        JOIN empresa e ON e.nit = c.nit_empresa
        WHERE c.codigo = %s
        """,
        (str(convenio_id),),
    )


def crear_convenio(data):
    """Crea convenio. Si la empresa no existe, la crea/actualiza."""
    codigo = str(data.get("codigo") or data.get("id") or "").strip()
    nit_empresa = str(data.get("nit_empresa") or data.get("aseguradora_id") or "SIN-NIT").strip()
    nombre_empresa = str(data.get("nombre") or data.get("empresa_nombre") or "EMPRESA").strip()
    fecha_inicio = data.get("fecha_inicio") or "2026-01-01"
    fecha_fin = data.get("fecha_fin") or "2026-12-31"
    if not codigo:
        codigo = ("CONV-" + nit_empresa[:6]).upper()
    # Upsert de empresa (PK nit).
    ejecutar(
        """
        INSERT INTO empresa (nit, nombre)
        VALUES (%s, %s)
        ON CONFLICT (nit) DO UPDATE SET nombre = EXCLUDED.nombre
        """,
        (nit_empresa, nombre_empresa),
    )
    consultar_uno(
        """
        INSERT INTO convenio (codigo, nit_empresa, fecha_inicio, fecha_fin)
        VALUES (%s, %s, %s::date, %s::date)
        RETURNING codigo
        """,
        (codigo, nit_empresa, fecha_inicio, fecha_fin),
    )
    return obtener_convenio(codigo)


def actualizar_convenio(convenio_id, data):
    """Actualiza convenio."""
    actual = obtener_convenio(convenio_id)
    if not actual:
        return None
    codigo = str(data.get("codigo") or convenio_id).strip()
    nit_empresa = str(data.get("nit_empresa") or actual.get("nit_empresa") or "SIN-NIT").strip()
    nombre_empresa = str(data.get("nombre") or actual.get("empresa_nombre") or "EMPRESA").strip()
    fecha_inicio = data.get("fecha_inicio") or actual.get("fecha_inicio")
    fecha_fin = data.get("fecha_fin") or actual.get("fecha_fin")
    ejecutar(
        """
        INSERT INTO empresa (nit, nombre)
        VALUES (%s, %s)
        ON CONFLICT (nit) DO UPDATE SET nombre = EXCLUDED.nombre
        """,
        (nit_empresa, nombre_empresa),
    )
    ejecutar(
        """
        UPDATE convenio
           SET codigo = %s,
               nit_empresa = %s,
               fecha_inicio = %s::date,
               fecha_fin = %s::date
         WHERE codigo = %s
        """,
        (codigo, nit_empresa, fecha_inicio, fecha_fin, str(convenio_id)),
    )
    return obtener_convenio(codigo)


def eliminar_convenio(convenio_id):
    """Elimina convenio y dependencias directas."""
    try:
        ejecutar("DELETE FROM descuento_convenio WHERE codigo_convenio = %s", (str(convenio_id),))
        ejecutar("DELETE FROM convenio_beneficio WHERE codigo_convenio = %s", (str(convenio_id),))
        ejecutar("DELETE FROM paciente_convenio WHERE codigo_convenio = %s", (str(convenio_id),))
        return ejecutar("DELETE FROM convenio WHERE codigo = %s", (str(convenio_id),)) > 0
    except Exception:
        return False


# --- Descuentos / Beneficios (mapeados a descuento_convenio) ----------------

def listar_descuentos():
    """Lista descuentos por convenio y tipo de consulta."""
    return consultar_todos(
        """
        SELECT
            (dc.codigo_convenio || ':' || dc.codigo_tipo) AS id,
            dc.codigo_convenio,
            dc.codigo_tipo,
            tc.nombre AS nombre,
            dc.porcentaje,
            dc.porcentaje AS valor,
            'convenio' AS categoria_aplicable,
            TRUE AS activo
        FROM descuento_convenio dc
        JOIN tipo_consulta tc ON tc.codigo = dc.codigo_tipo
        ORDER BY dc.codigo_convenio, dc.codigo_tipo
        """
    )


def obtener_descuento(descuento_id):
    """Obtiene descuento por id compuesto convenio:tipo."""
    texto = str(descuento_id)
    if ":" not in texto:
        return None
    codigo_convenio, codigo_tipo = texto.split(":", 1)
    return consultar_uno(
        """
        SELECT
            (dc.codigo_convenio || ':' || dc.codigo_tipo) AS id,
            dc.codigo_convenio,
            dc.codigo_tipo,
            tc.nombre AS nombre,
            dc.porcentaje,
            dc.porcentaje AS valor,
            'convenio' AS categoria_aplicable,
            TRUE AS activo
        FROM descuento_convenio dc
        JOIN tipo_consulta tc ON tc.codigo = dc.codigo_tipo
        WHERE dc.codigo_convenio = %s AND dc.codigo_tipo = %s
        """,
        (codigo_convenio, codigo_tipo),
    )


def crear_descuento(data):
    """Crea descuento_convenio."""
    codigo_convenio = str(data.get("codigo_convenio") or data.get("convenio_id") or "").strip()
    codigo_tipo = str(data.get("codigo_tipo") or data.get("tipo_consulta_id") or data.get("nombre") or "").strip()
    porcentaje = float(data.get("porcentaje") or data.get("valor") or 0)
    consultar_uno(
        """
        INSERT INTO descuento_convenio (codigo_convenio, codigo_tipo, porcentaje)
        VALUES (%s, %s, %s)
        RETURNING codigo_convenio
        """,
        (codigo_convenio, codigo_tipo, porcentaje),
    )
    return obtener_descuento(f"{codigo_convenio}:{codigo_tipo}")


def actualizar_descuento(descuento_id, data):
    """Actualiza descuento_convenio."""
    texto = str(descuento_id)
    if ":" not in texto:
        return None
    codigo_convenio, codigo_tipo = texto.split(":", 1)
    nuevo_convenio = str(data.get("codigo_convenio") or codigo_convenio).strip()
    nuevo_tipo = str(data.get("codigo_tipo") or codigo_tipo).strip()
    porcentaje = float(data.get("porcentaje") or data.get("valor") or 0)
    if nuevo_convenio != codigo_convenio or nuevo_tipo != codigo_tipo:
        ejecutar(
            "DELETE FROM descuento_convenio WHERE codigo_convenio = %s AND codigo_tipo = %s",
            (codigo_convenio, codigo_tipo),
        )
        consultar_uno(
            """
            INSERT INTO descuento_convenio (codigo_convenio, codigo_tipo, porcentaje)
            VALUES (%s, %s, %s)
            RETURNING codigo_convenio
            """,
            (nuevo_convenio, nuevo_tipo, porcentaje),
        )
        return obtener_descuento(f"{nuevo_convenio}:{nuevo_tipo}")
    ejecutar(
        """
        UPDATE descuento_convenio
           SET porcentaje = %s
         WHERE codigo_convenio = %s AND codigo_tipo = %s
        """,
        (porcentaje, codigo_convenio, codigo_tipo),
    )
    return obtener_descuento(descuento_id)


def eliminar_descuento(descuento_id):
    """Elimina descuento_convenio."""
    texto = str(descuento_id)
    if ":" not in texto:
        return False
    codigo_convenio, codigo_tipo = texto.split(":", 1)
    return ejecutar(
        "DELETE FROM descuento_convenio WHERE codigo_convenio = %s AND codigo_tipo = %s",
        (codigo_convenio, codigo_tipo),
    ) > 0


def obtener_descuento_para_paciente(paciente_id, codigo_tipo):
    """Descuento vigente del convenio del paciente para un tipo de consulta.

    Consulta estatica con parametros: usa la relacion paciente_convenio y
    descuento_convenio del esquema oficial. No se arma SQL dinamico.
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


# --- Servicios ---------------------------------------------------------------

def listar_servicios():
    """Lista servicios adicionales."""
    return consultar_todos(
        """
        SELECT s.codigo AS id, s.codigo AS codigo, s.nombre, s.costo, TRUE AS activo
        FROM servicio s
        ORDER BY s.nombre
        """
    )


def obtener_servicio(servicio_id):
    """Obtiene servicio por codigo."""
    return consultar_uno(
        """
        SELECT s.codigo AS id, s.codigo AS codigo, s.nombre, s.costo, TRUE AS activo
        FROM servicio s
        WHERE s.codigo = %s
        """,
        (str(servicio_id),),
    )


def crear_servicio(data):
    """Crea servicio."""
    codigo = str(data.get("codigo") or data.get("id") or "").strip()
    nombre = str(data.get("nombre", "")).strip()
    costo = float(data.get("costo", 0))
    if not codigo:
        codigo = nombre[:10].upper().replace(" ", "_") or "SRV"
    return consultar_uno(
        """
        INSERT INTO servicio (codigo, nombre, costo)
        VALUES (%s, %s, %s)
        RETURNING codigo AS id, codigo, nombre, costo, TRUE AS activo
        """,
        (codigo, nombre, costo),
    )


def actualizar_servicio(servicio_id, data):
    """Actualiza servicio."""
    codigo = str(data.get("codigo") or servicio_id).strip()
    nombre = str(data.get("nombre", "")).strip()
    costo = float(data.get("costo", 0))
    ejecutar(
        """
        UPDATE servicio
           SET codigo = %s,
               nombre = %s,
               costo = %s
         WHERE codigo = %s
        """,
        (codigo, nombre, costo, str(servicio_id)),
    )
    return obtener_servicio(codigo)


def eliminar_servicio(servicio_id):
    """Elimina servicio."""
    try:
        return ejecutar("DELETE FROM servicio WHERE codigo = %s", (str(servicio_id),)) > 0
    except Exception:
        return False
