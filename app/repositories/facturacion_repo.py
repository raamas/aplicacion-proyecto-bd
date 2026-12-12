"""Repositorio de tarifas, facturación, cargos y deudas (pendiente de SQL)."""


def listar_tarifas():
    """Lista tarifas configuradas.

    Returns:
        list[dict]: id, tipo_consulta, categoria_paciente, costo, descripcion.
    """
    pass


def obtener_tarifa(tarifa_id):
    """Obtiene una tarifa por id.

    Args:
        tarifa_id: identificador.
    Returns:
        dict | None.
    """
    pass


def crear_tarifa(data):
    """Crea una tarifa.

    Args:
        data (dict): tipo_consulta, categoria_paciente, costo, descripcion.
    Returns:
        dict: tarifa creada.
    """
    pass


def actualizar_tarifa(tarifa_id, data):
    """Actualiza una tarifa.

    Args:
        tarifa_id: identificador.
        data (dict): campos a actualizar.
    Returns:
        dict | None.
    """
    pass


def eliminar_tarifa(tarifa_id):
    """Elimina una tarifa.

    Args:
        tarifa_id: identificador.
    Returns:
        bool.
    """
    pass


def obtener_tarifa_aplicable(tipo_consulta, categoria_paciente):
    """Busca la tarifa que aplica para un tipo de consulta y categoría.

    Args:
        tipo_consulta: tipo/nombre de consulta.
        categoria_paciente: 'afiliado', 'particular' o 'convenio'.
    Returns:
        dict | None: tarifa aplicable.
    """
    pass


def listar_facturas():
    """Lista facturas.

    Returns:
        list[dict]: facturas con id, cita_id, paciente_id, paciente_nombre,
        fecha, subtotal, descuento_porcentaje, descuento_valor, total, estado.
    """
    pass


def obtener_factura(factura_id):
    """Obtiene una factura por id.

    Args:
        factura_id: identificador.
    Returns:
        dict | None.
    """
    pass


def obtener_factura_por_cita(cita_id):
    """Obtiene la factura asociada a una cita (si existe).

    Args:
        cita_id: identificador de la cita.
    Returns:
        dict | None.
    """
    pass


def crear_factura(data):
    """Crea una factura para una consulta.

    Args:
        data (dict): cita_id, paciente_id, fecha, subtotal,
            descuento_porcentaje, descuento_valor, total, estado.
    Returns:
        dict: factura creada.
    """
    pass


def listar_cargos_por_cita(cita_id):
    """Lista cargos/servicios adicionales de una cita.

    Args:
        cita_id: identificador de la cita.
    Returns:
        list[dict]: cargos con id, cita_id, servicio_id, servicio_nombre,
        cantidad, precio_unitario, total.
    """
    pass


def agregar_cargo(data):
    """Agrega un cargo/servicio a una cita.

    Args:
        data (dict): cita_id, servicio_id, cantidad, precio_unitario.
    Returns:
        dict: cargo creado.
    """
    pass


def listar_deudas(paciente_id=None):
    """Lista deudas, opcionalmente por paciente.

    Args:
        paciente_id: filtro opcional.
    Returns:
        list[dict]: deudas con id, paciente_id, paciente_nombre, factura_id,
        monto, estado, fecha.
    """
    pass


def crear_deuda(data):
    """Registra una deuda.

    Args:
        data (dict): paciente_id, factura_id, monto, estado, fecha.
    Returns:
        dict: deuda creada.
    """
    pass
