import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuración de la aplicación cargada desde variables de entorno."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")

    # Conexión PostgreSQL (para el repositorio SQL pendiente)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "salud_vital")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    # "memory" = datos de prueba en memoria; "postgres" = repositorios SQL (pendientes)
    DATA_BACKEND = os.getenv("DATA_BACKEND", "memory")
