"""Selecciona el modulo de repositorio activo por dominio.

Unica fuente de verdad: PostgreSQL con el esquema oficial `salud_vital.sql`.
Antes existio un backend en memoria (`app/repositories_memory/`) que modelaba
una version anterior del esquema (tabla `tarifas`, `cita.motivo`,
`paciente.correo`). Se elimino para que no hubiera dos modelos conviviendo:
ahora las pantallas solo pueden mostrar lo que la BD realmente guarda.

Para datos de demo use `salud_vital_datos.sql`.
"""

_repos = {}


def configure(backend_name=None):
    """Carga los repositorios SQL de app/repositories/.

    Args:
        backend_name: ignorado; se conserva para no romper llamadores antiguos.
    """
    global _repos
    from app.repositories import (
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
    """Retorna el modulo de repositorio activo por nombre.

    Args:
        name: uno de 'pacientes', 'medicos', 'citas', 'facturacion',
            'catalogos', 'reportes'.
    Returns:
        Módulo con las funciones del repositorio solicitado.
    """
    if not _repos:
        configure()
    return _repos[name]
