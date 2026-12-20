import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuracion de la aplicacion cargada desde variables de entorno."""

    # La clave secreta debe venir del entorno. Se permite respaldo solo en desarrollo local.
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY:
        SECRET_KEY = "dev-secret-change-me"

    # Conexion PostgreSQL (usada con DATA_BACKEND=postgres)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "salud_vital")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    # "memory" = datos de prueba en memoria; "postgres" = repositorios SQL
    # Por defecto postgres porque el esquema oficial es salud_vital.sql.
    DATA_BACKEND = os.getenv("DATA_BACKEND", "postgres")
