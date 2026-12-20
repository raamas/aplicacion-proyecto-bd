import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_connection():
    """Crea y retorna una conexión a PostgreSQL usando variables de entorno.

    Variables esperadas:
        DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD.

    Returns:
        Conexión psycopg2 con cursor tipo diccionario (RealDictCursor).
    """
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "salud_vital"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        cursor_factory=RealDictCursor,
    )
