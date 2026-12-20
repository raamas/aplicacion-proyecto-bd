"""Repositorio de facturacion, cargos y deudas (SQL explicito, salud_vital.sql).

Tablas que interviene:
  - tipo_consulta (codigo PK, nombre, costo, duracion_minutos)  -> "tarifas" de la UI
  - factura       (numero identity, codigo_consulta UNIQUE, fecha)
  - cargo         (codigo_consulta+consecutivo, codigo_servicio, fecha_hora,
                   cantidad, precio_unitario)
  - deuda         (numero_factura PK/FK 1:1 con factura, valor, estado)

Como se calcula cuanto paga el paciente (importantes para sustentar):
  - `factura` NO guarda importes: el esquema los deriva. Entonces:
      costo_consulta = consulta.costo_aplicado        (base antes de descuento)
      total_cargos   = SUM(cargo.cantidad * cargo.precio_unitario)
      subtotal       = costo_consulta + total_cargos
      descuento_valor= subtotal * consulta.descuento_aplicado / 100
      total          = subtotal - descuento_valor
    Todo se resuelve en la BD con LEFT JOIN LATERAL para no calcular el SUM
    dos veces.
  - `deuda` es 1:1 con `factura`: si no hay deuda registrada la factura se
    considera pagada; si la hay, se expone su estado.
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

_BASE_FACTURA = """
    SELECT
        f.numero AS id,
        f.numero,
        f.codigo_consulta AS cita_id,
        c.id_paciente AS paciente_id,
        (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
        f.fecha,
        c.costo_aplicado AS costo_consulta,
        cg.cargos AS total_cargos,
        ROUND(c.costo_aplicado + cg.cargos, 2) AS subtotal,
        c.descuento_aplicado AS descuento_porcentaje,
        ROUND((c.costo_aplicado + cg.cargos) * c.descuento_aplicado / 100.0, 2) AS descuento_valor,
        ROUND((c.costo_aplicado + cg.cargos) * (1 - c.descuento_aplicado / 100.0), 2) AS total,
        COALESCE(LOWER(d.estado), 'pagada') AS estado,
        d.numero_factura AS deuda_id
    FROM factura f
    JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
    JOIN paciente p ON p.identificacion = c.id_paciente
    LEFT JOIN deuda d ON d.numero_factura = f.numero
    LEFT JOIN LATERAL (
        SELECT COALESCE(SUM(cg2.cantidad * cg2.precio_unitario), 0) AS cargos
          FROM cargo cg2
         WHERE cg2.codigo_consulta = f.codigo_consulta
    ) cg ON TRUE
"""

_BASE_CARGO = """
    SELECT
        (cg.codigo_consulta::text || ':' || cg.consecutivo::text) AS id,
        cg.codigo_consulta AS cita_id,
        cg.codigo_servicio AS servicio_id,
        s.nombre AS servicio_nombre,
        cg.cantidad,
        cg.precio_unitario,
        cg.cantidad * cg.precio_unitario AS total,
        cg.fecha_hora,
        cg.consecutivo
    FROM cargo cg
    JOIN servicio s ON s.codigo = cg.codigo_servicio
"""

_BASE_TARIFA = """
    SELECT
        tc.codigo AS id,
        tc.codigo,
        tc.nombre,
        tc.nombre AS tipo_consulta,
        tc.costo,
        tc.duracion_minutos
    FROM tipo_consulta tc
"""


def _float(valor, por_defecto=0.0):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return por_defecto


# --- Tipos de consulta (tarifas) --------------------------------------------

def listar_tarifas():
    """Lista los tipos de consulta con su costo base y duracion."""
    return consultar_todos(_BASE_TARIFA + " ORDER BY tc.nombre")


def obtener_tarifa(tarifa_id):
    """Obtiene un tipo de consulta por codigo."""
    return consultar_uno(_BASE_TARIFA + " WHERE tc.codigo = %s", (str(tarifa_id),))


def crear_tarifa(data):
    """Crea un tipo de consulta (costo > 0 por CHECK de la BD)."""
    codigo = str(data.get("codigo") or "").strip()
    nombre = str(data.get("nombre") or data.get("tipo_consulta") or "").strip()
    costo = _float(data.get("costo"))
    duracion = int(_float(data.get("duracion_minutos"), 20))
    if not codigo or not nombre or costo <= 0 or duracion <= 0:
        return None
    try:
        return consultar_uno(
            """
            INSERT INTO tipo_consulta (codigo, nombre, costo, duracion_minutos)
            VALUES (%s, %s, %s, %s)
            RETURNING codigo AS id, codigo, nombre, nombre AS tipo_consulta,
                      costo, duracion_minutos
            """,
            (codigo, nombre, costo, duracion),
        )
    except psycopg2.IntegrityError:
        return None


def actualizar_tarifa(tarifa_id, data):
    """Actualiza nombre/costo/duracion de un tipo de consulta."""
    codigo = str(tarifa_id).strip()
    actual = obtener_tarifa(codigo)
    if not actual:
        return None
    nombre = str(data.get("nombre") or data.get("tipo_consulta") or actual.get("nombre") or "").strip()
    costo = _float(data.get("costo"), actual.get("costo") or 0)
    duracion = int(_float(data.get("duracion_minutos"), actual.get("duracion_minutos") or 20))
    if not nombre or costo <= 0 or duracion <= 0:
        return None
    try:
        ejecutar(
            """
            UPDATE tipo_consulta
               SET nombre = %s, costo = %s, duracion_minutos = %s
             WHERE codigo = %s
            """,
            (nombre, costo, duracion, codigo),
        )
    except psycopg2.IntegrityError:
        return None
    return obtener_tarifa(codigo)


def eliminar_tarifa(tarifa_id):
    """Elimina un tipo de consulta. False si ya tiene consultas o descuentos."""
    try:
        return ejecutar(
            "DELETE FROM tipo_consulta WHERE codigo = %s", (str(tarifa_id),)
        ) > 0
    except psycopg2.IntegrityError:
        return False


def obtener_tarifa_aplicable(tipo_consulta, categoria_paciente=None):
    """Busca el tipo de consulta por codigo o por nombre.

    En este esquema el costo base depende solo del tipo de consulta; la
    categoria del paciente no cambia el costo, lo que cambia es el descuento
    (descuento_convenio). `categoria_paciente` se conserva en la firma por
    compatibilidad con la capa de servicios.
    """
    fila = consultar_uno(_BASE_TARIFA + " WHERE tc.codigo = %s", (str(tipo_consulta),))
    if fila:
        return fila
    return consultar_uno(
        _BASE_TARIFA + " WHERE LOWER(tc.nombre) = LOWER(%s) ORDER BY tc.codigo LIMIT 1",
        (str(tipo_consulta),),
    )


# --- Facturas ---------------------------------------------------------------

def listar_facturas():
    """Lista facturas con su total derivado (consulta + cargos - descuento)."""
    return consultar_todos(_BASE_FACTURA + " ORDER BY f.numero DESC")


def obtener_factura(factura_id):
    """Obtiene una factura por numero."""
    return consultar_uno(_BASE_FACTURA + " WHERE f.numero = %s", (int(factura_id),))


def obtener_factura_por_cita(cita_id):
    """Obtiene la factura de una consulta (UNIQUE: a lo sumo una)."""
    return consultar_uno(
        _BASE_FACTURA + " WHERE f.codigo_consulta = %s", (int(cita_id),)
    )


def crear_factura(data):
    """Cierra la consulta y emite su factura en UNA sola transaccion.

    `factura` solo referencia la consulta: los importes se derivan de
    consulta.costo_aplicado, consulta.descuento_aplicado y los cargos. Por eso
    aqui se guardan el costo base y el descuento en `consulta` y luego se
    inserta la factura. Si el INSERT fallara, el UPDATE de la consulta se
    revierte (no queda una consulta facturada sin factura).

    Args:
        data (dict): cita_id, costo_consulta (base de la consulta),
            descuento_porcentaje, fecha.
    Returns:
        dict | None: None si la consulta no existe o ya tiene factura.
    """
    cita_id = int(data["cita_id"])
    costo_consulta = _float(data.get("costo_consulta"))
    descuento = _float(data.get("descuento_porcentaje"))
    fecha = data.get("fecha")
    if costo_consulta <= 0 or descuento < 0 or descuento > 100:
        return None
    try:
        with transaccion() as conn:
            # Estado FINALIZADA + base de calculo. El CHECK ck_consulta_costo
            # exige costo_aplicado > 0.
            modificado = consultar_uno_en(
                conn,
                """
                UPDATE consulta
                   SET estado = 'FINALIZADA',
                       costo_aplicado = %s,
                       descuento_aplicado = %s
                 WHERE codigo_consulta = %s
                RETURNING codigo_consulta
                """,
                (costo_consulta, descuento, cita_id),
            )
            if not modificado:
                return None
            fila = consultar_uno_en(
                conn,
                """
                INSERT INTO factura (codigo_consulta, fecha)
                VALUES (%s, COALESCE(%s::date, CURRENT_DATE))
                RETURNING numero
                """,
                (cita_id, fecha),
            )
    except psycopg2.IntegrityError:
        # UNIQUE(factura.codigo_consulta): la consulta ya estaba facturada.
        return None
    return obtener_factura(fila["numero"])


# --- Cargos / servicios adicionales -----------------------------------------

def listar_cargos_por_cita(cita_id):
    """Lista los servicios adicionales cargados a una consulta."""
    return consultar_todos(
        _BASE_CARGO + " WHERE cg.codigo_consulta = %s ORDER BY cg.consecutivo",
        (int(cita_id),),
    )


def agregar_cargo(data):
    """Agrega un servicio a una consulta.

    `consecutivo` completa la PK compuesta (codigo_consulta, consecutivo) y la
    BD no lo genera: se toma MAX+1 dentro de la misma transaccion del INSERT,
    para que dos cargas concurrentes no calculen el mismo numero.
    """
    cita_id = int(data["cita_id"])
    servicio_id = str(data["servicio_id"]).strip()
    cantidad = int(_float(data.get("cantidad"), 1))
    precio = _float(data.get("precio_unitario"))
    if cantidad <= 0 or precio <= 0:
        return None
    try:
        with transaccion() as conn:
            # BLOQUEO: serializa los cargos de la misma consulta.
            consultar_uno_en(
                conn,
                """
                SELECT pg_advisory_xact_lock(hashtext(%s)) AS bloqueo
                """,
                ("cargo:" + str(cita_id),),
            )
            fila = consultar_uno_en(
                conn,
                """
                SELECT COALESCE(MAX(consecutivo), 0) + 1 AS consecutivo
                  FROM cargo
                 WHERE codigo_consulta = %s
                """,
                (cita_id,),
            )
            consecutivo = int(fila["consecutivo"])
            consultar_uno_en(
                conn,
                """
                INSERT INTO cargo
                    (codigo_consulta, consecutivo, codigo_servicio, fecha_hora,
                     cantidad, precio_unitario)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s, %s)
                RETURNING consecutivo
                """,
                (cita_id, consecutivo, servicio_id, cantidad, precio),
            )
    except psycopg2.IntegrityError:
        # Consulta o servicio inexistentes.
        return None
    return consultar_uno(
        _BASE_CARGO + " WHERE cg.codigo_consulta = %s AND cg.consecutivo = %s",
        (cita_id, consecutivo),
    )


# --- Cartera / deudas --------------------------------------------------------

def listar_deudas(paciente_id=None):
    """Lista las deudas registradas sobre facturas.

    En este esquema la deuda nace de una factura (numero_factura es PK y FK),
    por lo que no puede existir deuda sin factura.
    """
    if paciente_id:
        return consultar_todos(
            _BASE_DEUDA + " WHERE c.id_paciente = %s ORDER BY d.fecha_registro DESC, d.numero_factura DESC",
            (str(paciente_id),),
        )
    return consultar_todos(_BASE_DEUDA + " ORDER BY d.fecha_registro DESC, d.numero_factura DESC")


_BASE_DEUDA = """
    SELECT
        d.numero_factura AS id,
        d.numero_factura AS factura_id,
        c.id_paciente AS paciente_id,
        (p.nombres || ' ' || p.apellidos) AS paciente_nombre,
        d.valor AS monto,
        LOWER(d.estado) AS estado,
        d.fecha_registro AS fecha
    FROM deuda d
    JOIN factura f ON f.numero = d.numero_factura
    JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
    JOIN paciente p ON p.identificacion = c.id_paciente
"""


def crear_deuda(data):
    """Registra (o reemplaza) la deuda de una factura en una transaccion.

    El enunciado pide "registrar deuda si el paciente se retira sin pagar": aqui
    la deuda se apoya en la factura ya emitida, que es lo que permite el esquema.
    """
    factura_id = data.get("factura_id")
    if not factura_id:
        return None
    factura_id = int(factura_id)
    valor = _float(data.get("monto"))
    estado = str(data.get("estado") or "pendiente").strip().upper()
    if valor <= 0:
        return None
    try:
        with transaccion() as conn:
            fila = consultar_uno_en(
                conn,
                """
                INSERT INTO deuda (numero_factura, fecha_registro, valor, estado)
                VALUES (%s, COALESCE(%s::date, CURRENT_DATE), %s, %s)
                ON CONFLICT (numero_factura) DO UPDATE
                   SET valor = EXCLUDED.valor,
                       estado = EXCLUDED.estado,
                       fecha_registro = EXCLUDED.fecha_registro
                RETURNING numero_factura
                """,
                (
                    factura_id,
                    data.get("fecha"),
                    valor,
                    estado if estado in ("PENDIENTE", "PAGADA") else "PENDIENTE",
                ),
            )
            if not fila:
                return None
            # Si la deuda queda PAGADA, la factura ya no aparece pendiente.
            return consultar_uno_en(
                conn, _BASE_DEUDA + " WHERE d.numero_factura = %s", (factura_id,)
            )
    except psycopg2.IntegrityError:
        # La factura no existe (FK).
        return None


def marcar_deuda_pagada(factura_id):
    """Pasa una deuda a PAGADA. Devuelve la deuda actualizada o None."""
    if not factura_id:
        return None
    try:
        ejecutar(
            "UPDATE deuda SET estado = 'PAGADA' WHERE numero_factura = %s",
            (int(factura_id),),
        )
    except psycopg2.IntegrityError:
        return None
    return consultar_uno(_BASE_DEUDA + " WHERE d.numero_factura = %s", (int(factura_id),))


def total_pendiente(paciente_id):
    """Suma la cartera pendiente de un paciente (para avisar al facturar)."""
    fila = consultar_uno(
        """
        SELECT COALESCE(SUM(d.valor), 0) AS pendiente
        FROM deuda d
        JOIN factura f ON f.numero = d.numero_factura
        JOIN consulta c ON c.codigo_consulta = f.codigo_consulta
        WHERE c.id_paciente = %s
          AND d.estado = 'PENDIENTE'
        """,
        (str(paciente_id),),
    )
    return float(fila["pendiente"]) if fila else 0.0
