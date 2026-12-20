"""Utilidades compartidas para la capa de acceso a datos (PostgreSQL/psycopg2).

Reglas de esta capa (defendibles en sustentacion):
- No se usa ORM: SQL explicito en cada repositorio.
- Todos los valores del usuario viajan como parametros %s (sentencias preparadas).
- No se concatena SQL con datos externos ni se arman fragmentos dinamicos.
- Cada operacion abre conexion, ejecuta dentro de transaccion y cierra conexion.
  El contexto `with conn:` hace commit si todo sale bien y rollback si hay error.
"""

from contextlib import contextmanager
from datetime import date, datetime, time
from decimal import Decimal

from app.repositories.connection import get_connection


def _normalizar_valor(valor):
    """Convierte tipos de PostgreSQL a tipos simples para plantillas/servicios."""
    if isinstance(valor, Decimal):
        # NUMERIC -> float para calculos y formato en Jinja.
        return float(valor)
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, time):
        # TIME -> HH:MM para inputs HTML.
        return valor.strftime("%H:%M")
    return valor


def _normalizar_fila(fila):
    """Normaliza una fila RealDictRow a dict plano."""
    if fila is None:
        return None
    return {clave: _normalizar_valor(valor) for clave, valor in dict(fila).items()}


def consultar_todos(sql, params=()):
    """Ejecuta un SELECT y retorna lista de dicts (puede quedar vacia)."""
    conn = get_connection()
    try:
        # Transaccion explicita: commit/rollback automatico al salir del bloque.
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                filas = cur.fetchall()
                return [_normalizar_fila(fila) for fila in filas]
    finally:
        # Cierre de conexion siempre, incluso si ocurre error.
        conn.close()


def consultar_uno(sql, params=()):
    """Ejecuta un SELECT y retorna un dict o None."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                fila = cur.fetchone()
                return _normalizar_fila(fila)
    finally:
        conn.close()


def ejecutar(sql, params=()):
    """Ejecuta INSERT/UPDATE/DELETE y retorna filas afectadas."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.rowcount
    finally:
        conn.close()


@contextmanager
def transaccion():
    """Agrupa varias sentencias en UNA sola transaccion de PostgreSQL.

    Se usa en operaciones que tocan mas de una tabla (paciente + telefonos +
    afiliado, convenio + empresa + beneficios, consulta + factura). Si alguna
    sentencia falla, NO queda ninguna: la BD hace ROLLBACK completo.

    Uso:
        with transaccion() as conn:
            ejecutar_en(conn, "INSERT ...", (...))
            consultar_uno_en(conn, "INSERT ... RETURNING id", (...))
    """
    conn = get_connection()
    try:
        # `with conn:` = BEGIN implicito, COMMIT al salir bien, ROLLBACK si hay
        # excepcion. Asi la unidad de trabajo es la operacion de negocio.
        with conn:
            yield conn
    finally:
        conn.close()


def consultar_todos_en(conn, sql, params=()):
    """SELECT dentro de una transaccion abierta por el llamador."""
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return [_normalizar_fila(fila) for fila in cur.fetchall()]


def consultar_uno_en(conn, sql, params=()):
    """SELECT de una fila dentro de una transaccion abierta por el llamador."""
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return _normalizar_fila(cur.fetchone())


def ejecutar_en(conn, sql, params=()):
    """INSERT/UPDATE/DELETE dentro de una transaccion abierta por el llamador."""
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount
