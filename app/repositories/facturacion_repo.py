"""Repositorio de facturacion, cargos y deudas (SQL explicito) para salud_vital.sql.

Tablas del esquema nuevo:
- tipo_consulta(codigo PK, nombre, costo, duracion_minutos)
- factura(numero PK identity, codigo_consulta UNIQUE FK consulta, fecha)
- cargo(codigo_consulta, consecutivo, codigo_servicio, fecha_hora, cantidad, precio_unitario) PK compuesta
- deuda(numero_factura PK FK factura, fecha_registro, valor, estado)
- servicio(codigo PK, nombre, costo)

Compatibilidad:
- factura.id = factura.numero
- cargo.id = "codigo_consulta:consecutivo"
- tarifa = tipo_consulta (alias usados por la UI existente)
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar


# --- Tarifas / Tipo consulta ------------------------------------------------

def listar_tarifas():
    """Lista tipos de consulta (compatibilidad con nombre 'tarifas')."""
    return consultar_todos(
        """
        SELECT
            tc.codigo AS id,
            tc.codigo AS codigo,
            tc.nombre AS tipo_consulta,
            tc.nombre AS nombre,
            'general' AS categoria_paciente,
            tc.costo,
            tc.duracion_minutos,
            ('Duracion: ' || tc.duracion_minutos::text || ' min') AS descripcion
        FROM tipo_consulta tc
        ORDER BY tc.nombre
        """
    )


def obtener_tarifa(tarifa_id):
    """Obtiene un tipo de consulta por codigo."""
    return consultar_uno(
        """
        SELECT
            tc.codigo AS id,
            tc.codigo AS codigo,
            tc.nombre AS tipo_consulta,
            tc.nombre AS nombre,
            'general' AS categoria_paciente,
            tc.costo,
            tc.duracion_minutos,
            ('Duracion: ' || tc.duracion_minutos::text || ' min') AS descripcion
        FROM tipo_consulta tc
        WHERE tc.codigo = %s
        """,
        (str(tarifa_id),),
    )


def crear_tarifa(data):
    """Crea un tipo de consulta."""
    codigo = str(data.get("codigo") or data.get("id") or "").strip()
    nombre = str(data.get("tipo_consulta") or data.get("nombre") or "").strip()
    costo = float(data.get("costo", 0))
    duracion = int(data.get("duracion_minutos") or 20)
    if not codigo:
        codigo = nombre[:10].upper().replace(" ", "_") or "TIPO"
    return consultar_uno(
        """
        INSERT INTO tipo_consulta (codigo, nombre, costo, duracion_minutos)
        VALUES (%s, %s, %s, %s)
        RETURNING codigo AS id, codigo, nombre AS tipo_consulta, nombre, 'general' AS categoria_paciente,
                  costo, duracion_minutos, ('Duracion: ' || duracion_minutos::text || ' min') AS descripcion
        """,
        (codigo, nombre, costo, duracion),
    )


def actualizar_tarifa(tarifa_id, data):
    """Actualiza un tipo de consulta."""
    actual = obtener_tarifa(tarifa_id)
    if not actual:
        return None
    codigo = str(data.get("codigo") or tarifa_id).strip()
    nombre = str(data.get("tipo_consulta") or data.get("nombre") or actual.get("nombre") or "").strip()
    costo = float(data.get("costo", actual.get("costo", 0)))
    duracion = int(data.get("duracion_minutos") or actual.get("duracion_minutos") or 20)
    ejecutar(
        """
        UPDATE tipo_consulta
           SET codigo = %s,
               nombre = %s,
               costo = %s,
               duracion_minutos = %s
         WHERE codigo = %s
        """,
        (codigo, nombre, costo, duracion, str(tarifa_id)),
    )
    return obtener_tarifa(codigo)


def eliminar_tarifa(tarifa_id):
    """Elimina un tipo de consulta."""
    try:
        return ejecutar("DELETE FROM tipo_consulta WHERE codigo = %s", (str(tarifa_id),)) > 0
    except Exception:
        return False


def obtener_tarifa_aplicable(tipo_consulta, categoria_paciente):
    """Busca tipo de consulta por codigo o por nombre.

    La categoria no aplica en el esquema nuevo (el costo esta en tipo_consulta),
    pero se conserva el parametro por compatibilidad de firma.
    """
    fila = consultar_uno(
        """
        SELECT
            tc.codigo AS id,
            tc.codigo AS codigo,
            tc.nombre AS tipo_consulta,
            %s AS categoria_paciente,
            tc.costo,
            tc.duracion_minutos,
            ('Duracion: ' || tc.duracion_minutos::text || ' min') AS descripcion
        FROM tipo_consulta tc
        WHERE tc.codigo = %s
        """,
        (str(categoria_paciente or "general"), str(tipo_consulta)),
    )
    if fila:
        return fila
    return consultar_uno(
        """
        SELECT
            tc.codigo AS id,
            tc.codigo AS codigo,
            tc.nombre AS tipo_consulta,
            %s AS categoria_paciente,
            tc.costo,
            tc.duracion_minutos,
            ('Duracion: ' || tc.duracion_minutos::text || ' min') AS descripcion
        FROM tipo_consulta tc
        WHERE LOWER(tc.nombre) = LOWER(%s)
        ORDER BY tc.codigo
        LIMIT 1
        """,
        (str(categoria_paciente or "general"), str(tipo_consulta)),
    )


# --- Facturas ---------------------------------------------------------------

def listar_facturas():
    """Lista facturas con datos del paciente y totales desde consulta."""
    return consultar_todos(
        """
        SELECT
            f.numero AS id,
            f.numero,
            f.codigo_consulta AS cita_id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            f.fecha,
            c.costo_aplicado AS subtotal,
            c.descuento_aplicado AS descuento_porcentaje,
            ROUND((c.costo_aplicado * c.descuento_aplicado / 100.0), 2) AS descuento_valor,
            ROUND((c.costo_aplicado - (c.costo_aplicado * c.descuento_aplicado / 100.0)), 2) AS total,
            'emitida' AS estado
        FROM factura f
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        ORDER BY f.numero DESC
        """
    )


def obtener_factura(factura_id):
    """Obtiene factura por numero."""
    return consultar_uno(
        """
        SELECT
            f.numero AS id,
            f.numero,
            f.codigo_consulta AS cita_id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            f.fecha,
            c.costo_aplicado AS subtotal,
            c.descuento_aplicado AS descuento_porcentaje,
            ROUND((c.costo_aplicado * c.descuento_aplicado / 100.0), 2) AS descuento_valor,
            ROUND((c.costo_aplicado - (c.costo_aplicado * c.descuento_aplicado / 100.0)), 2) AS total,
            'emitida' AS estado
        FROM factura f
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        WHERE f.numero = %s
        """,
        (int(factura_id),),
    )


def obtener_factura_por_cita(cita_id):
    """Obtiene factura asociada a una consulta (si existe)."""
    return consultar_uno(
        """
        SELECT
            f.numero AS id,
            f.numero,
            f.codigo_consulta AS cita_id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            f.fecha,
            c.costo_aplicado AS subtotal,
            c.descuento_aplicado AS descuento_porcentaje,
            ROUND((c.costo_aplicado * c.descuento_aplicado / 100.0), 2) AS descuento_valor,
            ROUND((c.costo_aplicado - (c.costo_aplicado * c.descuento_aplicado / 100.0)), 2) AS total,
            'emitida' AS estado
        FROM factura f
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        WHERE f.codigo_consulta = %s
        """,
        (int(cita_id),),
    )


def crear_factura(data):
    """Crea factura para una consulta.

    El esquema nuevo guarda costo/descuento en consulta y factura solo referencia la consulta.
    Se actualiza consulta y luego se inserta factura (dos pasos, cada uno transaccional).
    """
    cita_id = int(data.get("cita_id"))
    fecha = data.get("fecha")
    subtotal = float(data.get("subtotal", 0))
    descuento_porcentaje = float(data.get("descuento_porcentaje", 0))
    total = float(data.get("total", subtotal))

    # `costo_aplicado` guarda la base del calculo; el total se deriva en el SELECT
    # aplicando `descuento_aplicado` (SQL estatico).
    ejecutar(
        """
        UPDATE consulta
           SET descuento_aplicado = %s,
               costo_aplicado = %s,
               estado = 'FINALIZADA'
         WHERE codigo_consulta = %s
        """,
        (descuento_porcentaje, subtotal if subtotal > 0 else total, cita_id),
    )
    row = consultar_uno(
        """
        INSERT INTO factura (codigo_consulta, fecha)
        VALUES (%s, %s::date)
        RETURNING numero
        """,
        (cita_id, fecha),
    )
    return obtener_factura(row["numero"]) if row else None


# --- Cargos / servicios adicionales -----------------------------------------

def listar_cargos_por_cita(cita_id):
    """Lista cargos/servicios adicionales de una consulta."""
    return consultar_todos(
        """
        SELECT
            (cg.codigo_consulta::text || ':' || cg.consecutivo::text) AS id,
            cg.codigo_consulta AS cita_id,
            cg.codigo_servicio AS servicio_id,
            s.nombre AS servicio_nombre,
            cg.cantidad,
            cg.precio_unitario,
            (cg.cantidad * cg.precio_unitario) AS total,
            cg.fecha_hora
        FROM cargo cg
        JOIN servicio s ON s.codigo = cg.codigo_servicio
        WHERE cg.codigo_consulta = %s
        ORDER BY cg.consecutivo
        """,
        (int(cita_id),),
    )


def agregar_cargo(data):
    """Agrega un cargo a una consulta."""
    cita_id = int(data.get("cita_id"))
    servicio_id = str(data.get("servicio_id"))
    cantidad = int(data.get("cantidad", 1))
    precio_unitario = float(data.get("precio_unitario", 0))

    # Calcula consecutivo siguiente para la PK compuesta (SQL estatico).
    fila = consultar_uno(
        """
        SELECT COALESCE(MAX(consecutivo), 0) + 1 AS next_consecutivo
        FROM cargo
        WHERE codigo_consulta = %s
        """,
        (cita_id,),
    )
    consecutivo = int(fila["next_consecutivo"]) if fila else 1
    consultar_uno(
        """
        INSERT INTO cargo (codigo_consulta, consecutivo, codigo_servicio, fecha_hora, cantidad, precio_unitario)
        VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s, %s)
        RETURNING consecutivo
        """,
        (cita_id, consecutivo, servicio_id, cantidad, precio_unitario),
    )
    return consultar_uno(
        """
        SELECT
            (cg.codigo_consulta::text || ':' || cg.consecutivo::text) AS id,
            cg.codigo_consulta AS cita_id,
            cg.codigo_servicio AS servicio_id,
            s.nombre AS servicio_nombre,
            cg.cantidad,
            cg.precio_unitario,
            (cg.cantidad * cg.precio_unitario) AS total,
            cg.fecha_hora
        FROM cargo cg
        JOIN servicio s ON s.codigo = cg.codigo_servicio
        WHERE cg.codigo_consulta = %s AND cg.consecutivo = %s
        """,
        (cita_id, consecutivo),
    )


# --- Cartera / deudas --------------------------------------------------------

def listar_deudas(paciente_id=None):
    """Lista deudas. En esquema nuevo la deuda se asocia a factura (1:1)."""
    if paciente_id:
        return consultar_todos(
            """
            SELECT
                d.numero_factura AS id,
                c.id_paciente AS paciente_id,
                (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
                d.numero_factura AS factura_id,
                d.valor AS monto,
                LOWER(d.estado) AS estado,
                d.fecha_registro AS fecha
            FROM deuda d
            JOIN factura f ON f.numero = d.numero_factura
            JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
            JOIN paciente p ON p.identificacion = c.id_paciente
            WHERE c.id_paciente = %s
            ORDER BY d.fecha_registro DESC, d.numero_factura DESC
            """,
            (str(paciente_id),),
        )
    return consultar_todos(
        """
        SELECT
            d.numero_factura AS id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            d.numero_factura AS factura_id,
            d.valor AS monto,
            LOWER(d.estado) AS estado,
            d.fecha_registro AS fecha
        FROM deuda d
        JOIN factura f ON f.numero = d.numero_factura
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        ORDER BY d.fecha_registro DESC, d.numero_factura DESC
        """
    )


def crear_deuda(data):
    """Registra o actualiza una deuda asociada a una factura."""
    factura_id = data.get("factura_id")
    if not factura_id:
        return None
    factura_id = int(factura_id)
    monto = float(data.get("monto", 0))
    estado = str(data.get("estado") or "PENDIENTE").upper()
    fecha = data.get("fecha") or "2026-01-01"
    consultar_uno(
        """
        INSERT INTO deuda (numero_factura, fecha_registro, valor, estado)
        VALUES (%s, %s::date, %s, %s)
        ON CONFLICT (numero_factura) DO UPDATE
           SET valor = EXCLUDED.valor,
               estado = EXCLUDED.estado,
               fecha_registro = EXCLUDED.fecha_registro
        RETURNING numero_factura
        """,
        (factura_id, fecha, monto, estado),
    )
    return consultar_uno(
        """
        SELECT
            d.numero_factura AS id,
            c.id_paciente AS paciente_id,
            (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
            d.numero_factura AS factura_id,
            d.valor AS monto,
            LOWER(d.estado) AS estado,
            d.fecha_registro AS fecha
        FROM deuda d
        JOIN factura f ON f.numero = d.numero_factura
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        JOIN paciente p ON p.identificacion = c.id_paciente
        WHERE d.numero_factura = %s
        """,
        (factura_id,),
    )
