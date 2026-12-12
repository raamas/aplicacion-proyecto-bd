"""Capa de acceso a datos.

Por defecto la aplicación usa `app.repositories_memory` (datos de prueba).
Las funciones en este paquete son la interfaz canónica pendiente de
implementación SQL por el equipo (ver PENDIENTES_SQL.md).
"""

from app.repositories import (
    pacientes_repo,
    medicos_repo,
    citas_repo,
    facturacion_repo,
    catalogos_repo,
    reportes_repo,
)

# Mapa de nombre -> módulo para selección por backend.
SQL_REPOS = {
    "pacientes": pacientes_repo,
    "medicos": medicos_repo,
    "citas": citas_repo,
    "facturacion": facturacion_repo,
    "catalogos": catalogos_repo,
    "reportes": reportes_repo,
}


def init_repositories(backend_name):
    """Selecciona el backend activo. 'memory' usa datos de prueba; cualquier
    otro valor deja disponibles los módulos SQL pendientes (no funcionales
    hasta que el equipo los implemente)."""
    # La selección real la consumen los servicios a través de get_repos().
    # Se guarda el nombre para referencia.
    return backend_name


def get_repos(backend_name=None):
    """Retorna el paquete de repositorios activo según el backend."""
    if backend_name == "postgres":
        from app.repositories import (
            pacientes_repo,
            medicos_repo,
            citas_repo,
            facturacion_repo,
            catalogos_repo,
            reportes_repo,
        )
    else:
        from app.repositories_memory import (
            pacientes_repo,
            medicos_repo,
            citas_repo,
            facturacion_repo,
            catalogos_repo,
            reportes_repo,
        )
    return {
        "pacientes": pacientes_repo,
        "medicos": medicos_repo,
        "citas": citas_repo,
        "facturacion": facturacion_repo,
        "catalogos": catalogos_repo,
        "reportes": reportes_repo,
    }
