# Centro Médico "Salud Vital" — Aplicación web

Aplicación web (proyecto universitario de Bases de Datos) para la gestión
operativa del Centro Médico **Salud Vital**.

## Tecnologías

- Python + Flask
- Plantillas Jinja2
- Bootstrap 5 (CDN)
- psycopg2 (conector PostgreSQL) — conexión preparada por variables de entorno
- Sin ORM, sin SQLite

## Estructura del proyecto

```
app/
  __init__.py              # fábrica de la app Flask
  auth.py                  # autenticación (usuarios de prueba en archivo de config)
  repo_provider.py         # selecciona backend: memoria o postgres
  routes/                  # capa de rutas (controladores HTTP)
    auth_routes.py
    recepcion.py
    admin.py
    direccion.py
  services/                # capa de lógica de negocio y reglas
    pacientes_service.py
    citas_service.py
    facturacion_service.py
    catalogos_service.py
    medicos_service.py
    reportes_service.py
  repositories/            # capa de acceso a datos (SQL PENDIENTE - firmas + docstrings)
    connection.py
    pacientes_repo.py
    medicos_repo.py
    citas_repo.py
    facturacion_repo.py
    catalogos_repo.py
    reportes_repo.py
  repositories_memory/     # implementación en memoria (misma interfaz) para navegar la app
    store.py
    pacientes_repo.py
    medicos_repo.py
    citas_repo.py
    facturacion_repo.py
    catalogos_repo.py
    reportes_repo.py
  templates/               # vistas Jinja
  static/css/styles.css
config.py                  # configuración por variables de entorno
users_config.json          # usuarios de prueba (contraseñas cifradas)
run.py                     # punto de entrada
PENDIENTES_SQL.md          # lista de funciones SQL pendientes
```

## Arquitectura

- **Rutas** (`app/routes/`): reciben solicitudes HTTP y renderizan vistas.
- **Servicios** (`app/services/`): aplican reglas de negocio.
- **Repositorios** (`app/repositories/`): acceso a datos. Cada función tiene
  nombre claro, parámetros y docstring (qué recibe y qué devuelve). El
  cuerpo está vacío (`pass`) para que el equipo implemente el SQL.
- **Repositorios en memoria** (`app/repositories_memory/`): misma interfaz,
  con datos de prueba, para que la aplicación funcione antes de implementar SQL.
- El backend activo se selecciona con `DATA_BACKEND` (`memory` o `postgres`).

## Reglas de negocio implementadas (capa de servicios)

- Categorías de paciente válidas: `afiliado`, `particular`, `convenio`.
- No se permiten cruces de horario para un médico (misma fecha y hora).
- Turno único por día para un paciente (no se agenda/asigna si ya tiene uno activo ese día).
- No se pueden agregar cargos a una consulta facturada.
- Una sola factura por consulta.
- Descuento entre 0 y 100%.
- Costos mayores que cero.

## Usuarios de prueba

Las contraseñas están almacenadas cifradas (hash) en `users_config.json`.
No hay tabla de usuarios en el modelo de datos.

| Rol | Usuario | Contraseña |
|---|---|---|
| Recepcionista | `recepcion` | `recepcion123` |
| Administrador | `admin` | `admin123` |
| Dirección | `direccion` | `direccion123` |

## Instalación y ejecución

1. Crear y activar un entorno virtual (recomendado):

   ```bash
   python -m venv .venv
   # Windows (cmd)
   .venv\Scripts\activate
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   ```

2. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```

3. Configurar variables de entorno (opcional para modo memoria):

   ```bash
   copy .env.example .env
   ```

   Variables relevantes:

   - `DATA_BACKEND=memory` (por defecto) usa datos de prueba en memoria.
   - `DATA_BACKEND=postgres` usa `app/repositories/` (requiere implementar SQL).
   - `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` para PostgreSQL.
   - `SECRET_KEY` clave de sesión Flask.

4. Ejecutar la aplicación:

   ```bash
   python run.py
   ```

5. Abrir en el navegador: [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Funcionalidades por perfil

### Recepcionista
- Registrar y actualizar pacientes.
- Listar médicos disponibles por especialidad, fecha y hora.
- Consultar costos y descuentos.
- Calcular total por identificación y tipo de consulta.
- Agendar y cancelar citas.
- Registrar llegada (estado "en curso").
- Asignar turno sin cita.
- Cargar servicios a una consulta.
- Generar factura.
- Registrar deuda.

### Administrador
- CRUD de tarifas, convenios, descuentos/beneficios, médicos, horarios,
  especialidades, aseguradoras y servicios.

### Dirección
- Consulta de servicios y especialidades.
- Citas por paciente (filtro por fecha y estado).
- Ingresos mensuales por servicios adicionales.
- Ocupación de médicos.
- Servicios más solicitados.
- Tasa de cancelación.

## Funciones pendientes de SQL

Ver el archivo [`PENDIENTES_SQL.md`](PENDIENTES_SQL.md) con el listado
completo de funciones de `app/repositories/` que el equipo debe implementar.

## Nota sobre el SQL

Por regla del curso, este proyecto **no incluye** consultas SQL (ni DDL,
ni DML, ni ejemplos). Las funciones de `app/repositories/` están
intencionalmente vacías para que el equipo las complete.
