"""Repositorio de tarifas, facturación, cargos y deudas (implementación SQL).

Las sumas y los totales se calculan en la base de datos, pero se exponen con
las mismas llaves que el backend memoria para que los servicios y las vistas
no tengan que cambiar al alternar ``DATA_BACKEND``.
"""

from app.repositories._helpers import (
    actualizar_fila,
    consultar_todos,
    consultar_uno,
    ejecutar,
)

_SELECCION_TARIFA = """
    SELECT id, tipo_consulta, categoria_paciente, costo, descripcion
      FROM tarifas
"""

_SELECCION_FACTURA = """
    SELECT f.id, f.cita_id, f.paciente_id,
           CONCAT(p.nombre, ' ', p.apellido) AS paciente_nombre,
           f.fecha, f.subtotal, f.descuento_porcentaje, f.descuento_valor,
           f.total, f.estado
      FROM facturas f
      JOIN pacientes p ON p.id = f.paciente_id
"""

_SELECCION_CARGO = """
    SELECT cg.id, cg.cita_id, cg.servicio_id,
           s.nombre AS servicio_nombre,
           cg.cantidad, cg.precio_unitario,
           (cg.cantidad * cg.precio_unitario) AS total
      FROM cargos cg
      LEFT JOIN servicios s ON s.id = cg.servicio_id
"""

_SELECCION_DEUDA = """
    SELECT d.id, d.paciente_id,
           CONCAT(p.nombre, ' ', p.apellido) AS paciente_nombre,
           d.factura_id, d.monto, d.estado, d.fecha
      FROM deudas d
      JOIN pacientes p ON p.id = d.paciente_id
"""


# --- Tarifas ----------------------------------------------------------------

def listar_tarifas():
    """Lista tarifas configuradas.

    Returns:
        list[dict]: id, tipo_consulta, categoria_paciente, costo, descripcion.
    """
    return consultar_todos(_SELECCION_TARIFA + " ORDER BY id")


def obtener_tarifa(tarifa_id):
    """Obtiene una tarifa por id.

    Args:
        tarifa_id: identificador.
    Returns:
        dict | None.
    """
    return consultar_uno(_SELECCION_TARIFA + " WHERE id = %s", (tarifa_id,))


def crear_tarifa(data):
    """Crea una tarifa.

    Args:
        data (dict): tipo_consulta, categoria_paciente, costo, descripcion.
    Returns:
        dict: tarifa creada.
    """
    return consultar_uno(
        """
        INSERT INTO tarifas (tipo_consulta, categoria_paciente, costo, descripcion)
        VALUES (%s, %s, %s, %s)
        RETURNING id, tipo_consulta, categoria_paciente, costo, descripcion
        """,
        (
            str(data.get("tipo_consulta", "")).strip(),
            data.get("categoria_paciente", "particular"),
            float(data.get("costo", 0)),
            str(data.get("descripcion", "")).strip(),
        ),
    )


def actualizar_tarifa(tarifa_id, data):
    """Actualiza una tarifa.

    Args:
        tarifa_id: identificador.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    actualizar_fila(
        "tarifas", "id", tarifa_id, data,
        ("tipo_consulta", "categoria_paciente", "costo", "descripcion"),
    )
    return obtener_tarifa(tarifa_id)


def eliminar_tarifa(tarifa_id):
    """Elimina una tarifa.

    Args:
        tarifa_id: identificador.
    Returns:
        bool.
    """
    return ejecutar("DELETE FROM tarifas WHERE id = %s", (tarifa_id,)) > 0


def obtener_tarifa_aplicable(tipo_consulta, categoria_paciente):
    """Busca la tarifa que aplica para un tipo de consulta y categoría.

    Args:
        tipo_consulta: tipo/nombre de consulta.
        categoria_paciente: 'afiliado', 'particular' o 'convenio'.
    Returns:
        dict | None: tarifa aplicable.
    """
    return consultar_uno(
        _SELECCION_TARIFA
        + " WHERE LOWER(tipo_consulta) = LOWER(%s)"
          " AND categoria_paciente = %s"
          " ORDER BY id LIMIT 1",
        (str(tipo_consulta), categoria_paciente),
    )


# --- Facturas ---------------------------------------------------------------

def listar_facturas():
    """Lista facturas.

    Returns:
        list[dict]: facturas con id, cita_id, paciente_id, paciente_nombre,
        fecha, subtotal, descuento_porcentaje, descuento_valor, total, estado.
    """
    return consultar_todos(_SELECCION_FACTURA + " ORDER BY f.id")


def obtener_factura(factura_id):
    """Obtiene una factura por id.

    Args:
        factura_id: identificador.
    Returns:
        dict | None.
    """
    return consultar_uno(_SELECCION_FACTURA + " WHERE f.id = %s", (factura_id,))


def obtener_factura_por_cita(cita_id):
    """Obtiene la factura asociada a una cita (si existe).

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    return consultar_uno(
        _SELECCION_FACTURA + " WHERE f.cita_id = %s ORDER BY f.id LIMIT 1",
        (cita_id,),
    )


def crear_factura(data):
    """Crea una factura para una consulta.

    Args:
        data (dict): cita_id, paciente_id, fecha, subtotal,
            descuento_porcentaje, descuento_valor, total, estado.
    Returns:
        dict: factura creada.
    """
    fila = consultar_uno(
        """
        INSERT INTO facturas
            (cita_id, paciente_id, fecha, subtotal, descuento_porcentaje,
             descuento_valor, total, estado)
        VALUES (%s, %s, %s::date, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            int(data["cita_id"]),
            int(data["paciente_id"]),
            data["fecha"],
            float(data.get("subtotal", 0)),
            float(data.get("descuento_porcentaje", 0)),
            float(data.get("descuento_valor", 0)),
            float(data.get("total", 0)),
            data.get("estado", "emitida"),
        ),
    )
    return obtener_factura(fila["id"])


# --- Cargos / servicios adicionales -----------------------------------------

def listar_cargos_por_cita(cita_id):
    """Lista cargos/servicios adicionales de una cita.

    Args:
        cita_id: identificador de la cita.
    Returns:
        list[dict]: cargos con id, cita_id, servicio_id, servicio_nombre,
        cantidad, precio_unitario, total.
    """
    return consultar_todos(
        _SELECCION_CARGO + " WHERE cg.cita_id = %s ORDER BY cg.id",
        (cita_id,),
    )


def agregar_cargo(data):
    """Agrega un cargo/servicio a una cita.

    Args:
        data (dict): cita_id, servicio_id, cantidad, precio_unitario.
    Returns:
        dict: cargo creado.
    """
    fila = consultar_uno(
        """
        INSERT INTO cargos (cita_id, servicio_id, cantidad, precio_unitario)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (
            int(data["cita_id"]),
            int(data["servicio_id"]),
            int(data.get("cantidad", 1)),
            float(data.get("precio_unitario", 0)),
        ),
    )
    return consultar_uno(
        _SELECCION_CARGO + " WHERE cg.id = %s", (fila["id"],)
    )


# --- Cartera / deudas --------------------------------------------------------

def listar_deudas(paciente_id=None):
    """Lista deudas, opcionalmente por paciente.

    Args:
        paciente_id: filtro opcional.
    Returns:
        list[dict]: deudas con id, paciente_id, paciente_nombre, factura_id,
        monto, estado, fecha.
    """
    sql = _SELECCION_DEUDA
    params = ()
    if paciente_id is not None:
        sql += " WHERE d.paciente_id = %s"
        params = (paciente_id,)
    return consultar_todos(sql + " ORDER BY d.id", params)


def crear_deuda(data):
    """Registra una deuda.

    Args:
        data (dict): paciente_id, factura_id, monto, estado, fecha.
    Returns:
        dict: deuda creada.
    """
    fila = consultar_uno(
        """
        INSERT INTO deudas (paciente_id, factura_id, monto, estado, fecha)
        VALUES (%s, %s, %s, %s, COALESCE(%s::date, CURRENT_DATE))
        RETURNING id
        """,
        (
            int(data["paciente_id"]),
            int(data["factura_id"]) if data.get("factura_id") else None,
            float(data.get("monto", 0)),
            data.get("estado", "pendiente"),
            data.get("fecha"),
        ),
    )
    return consultar_uno(
        _SELECCION_DEUDA + " WHERE d.id = %s", (fila["id"],)
    )
