"""Utilidades compartidas por la capa de acceso a datos SQL (PostgreSQL).

Decisiones de diseño (ver MODELS.MD):
  * No se usa ORM: las sentencias son SQL escrito explícitamente.
  * Los valores siempre viajan como parámetros ``%s`` de psycopg2. Nunca se
    interpolan datos del usuario en el texto de la consulta.
  * Cada función de repositorio abre y cierra su propia conexión. El bloque
    ``with conn:`` hace explícita la transacción: COMMIT si todo sale bien y
    ROLLBACK automático si psycopg2 lanza una excepción.
  * Se normalizan los tipos de PostgreSQL a los tipos que ya consumen los
    servicios y las plantillas (que fueron escritos para el backend memoria):
      - DATE/TIMESTAMP  -> cadena ``YYYY-MM-DD`` / ISO
      - TIME            -> cadena ``HH:MM``
      - NUMERIC         -> ``float``
"""

from datetime import date, datetime, time
from decimal import Decimal

from app.repositories.connection import get_connection


def _normalizar_valor(valor):
    """Convierte tipos propios de PostgreSQL a tipos Python "planos"."""
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, time):
        return valor.strftime("%H:%M")
    return valor


def _normalizar_fila(fila):
    """Convierte un RealDictRow en un dict con valores normalizados."""
    if fila is None:
        return None
    return {clave: _normalizar_valor(valor) for clave, valor in dict(fila).items()}


def consultar_todos(sql, params=()):
    """Ejecuta un SELECT y devuelve todas las filas como lista de dict.

    Args:
        sql (str): sentencia con marcadores ``%s``.
        params (tuple): valores en el mismo orden que los marcadores.
    Returns:
        list[dict]: filas normalizadas (lista vacía si no hay resultados).
    """
    conn = get_connection()
    try:
        with conn:  # transactional: commit / rollback explícitos
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return [_normalizar_fila(fila) for fila in cur.fetchall()]
    finally:
        conn.close()


def consultar_uno(sql, params=()):
    """Ejecuta un SELECT y devuelve la primera fila o ``None``."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return _normalizar_fila(cur.fetchone())
    finally:
        conn.close()


def ejecutar(sql, params=()):
    """Ejecuta INSERT/UPDATE/DELETE y devuelve el número de filas afectadas."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.rowcount
    finally:
        conn.close()


def actualizar_fila(tabla, columna_id, item_id, data, campos_permitidos):
    """Construye un UPDATE parcial de forma segura.

    Los únicos fragmentos que se concatenan al SQL son identificadores
    FIJOS definidos por quien llama (tabla, columna_id y campos_permitidos);
    nunca provienen de ``data``. Los valores de ``data`` siempre se pasan
    como parámetros enlazados.

    Returns:
        int: filas afectadas (0 si el registro no existe o no hay cambios).
    """
    asignaciones = []
    valores = []
    for campo in campos_permitidos:
        if campo in data:
            asignaciones.append("{} = %s".format(campo))
            valores.append(data[campo])

    if not asignaciones:
        return 0

    sql = "UPDATE {} SET {} WHERE {} = %s".format(
        tabla, ", ".join(asignaciones), columna_id
    )
    valores.append(item_id)
    return ejecutar(sql, tuple(valores))
