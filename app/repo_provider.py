"""Selecciona el backend de repositorios (memoria o SQL pendiente).

Los servicios usan `repo('pacientes')` etc. para obtener el módulo activo.
Esto permite que la app funcione con datos de prueba en memoria y que el
equipo cambie a PostgreSQL implementando las funciones en app/repositories/.
"""

_repos = {}


def configure(backend_name="memory"):
    """Configura el backend activo.

    Args:
        backend_name: "memory" para datos de prueba en memoria,
            "postgres" para usar los módulos SQL pendientes en app/repositories/.
    """
    global _repos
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

    _repos = {
        "pacientes": pacientes_repo,
        "medicos": medicos_repo,
        "citas": citas_repo,
        "facturacion": facturacion_repo,
        "catalogos": catalogos_repo,
        "reportes": reportes_repo,
    }


def repo(name):
    """Retorna el módulo de repositorio activo por nombre.

    Args:
        name: uno de 'pacientes', 'medicos', 'citas', 'facturacion',
            'catalogos', 'reportes'.
    Returns:
        Módulo con las funciones del repositorio solicitado.
    """
    if not _repos:
        configure("memory")
    return _repos[name]
