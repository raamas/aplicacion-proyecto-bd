"""Capa de acceso a datos: PostgreSQL (psycopg2) sobre el esquema salud_vital.sql.

Unico backend. Las sentencias estan escritas a mano (sin ORM) y usan
parametros %s. Ver sql helpers en _helpers.py y el esquema en salud_vital.sql.
"""

from app.repositories import (
    pacientes_repo,
    medicos_repo,
    citas_repo,
    facturacion_repo,
    catalogos_repo,
    reportes_repo,
)

# Mapa de nombre -> modulo para seleccion por dominio.
SQL_REPOS = {
    "pacientes": pacientes_repo,
    "medicos": medicos_repo,
    "citas": citas_repo,
    "facturacion": facturacion_repo,
    "catalogos": catalogos_repo,
    "reportes": reportes_repo,
}


def init_repositories(backend_name=None):
    """Referencia historica: hoy no hay alternativas de backend."""
    return backend_name


def get_repos(backend_name=None):
    """Retorna el paquete de repositorios SQL."""
    return dict(SQL_REPOS)
