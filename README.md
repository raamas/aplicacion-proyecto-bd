# Centro Médico "Salud Vital" — Aplicación web

Aplicación web (proyecto universitario de Bases de Datos) para la gestión
operativa del Centro Médico **Salud Vital**.

## Tecnologías

- Python + Flask
- Plantillas Jinja2
- Bootstrap 5 (CDN)
- PostgreSQL 15+ y psycopg2 (driver nativo)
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
  repositories/            # capa de acceso a datos (PostgreSQL/psycopg2, sin ORM)
    connection.py          # get_connection(): lee variables de entorno
    _helpers.py            # parámetros %s, commit/rollback y normalización de tipos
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
sql/schema.sql             # DDL + datos de prueba + ajuste de secuencias
PENDIENTES_SQL.md          # listado de funciones (hoy implementadas)
```

## Arquitectura

- **Rutas** (`app/routes/`): reciben solicitudes HTTP y renderizan vistas.
- **Servicios** (`app/services/`): aplican reglas de negocio.
- **Repositorios** (`app/repositories/`): acceso a datos con SQL escrito a mano.
  Cada función conserva su firma y docstring originales.
- **Repositorios en memoria** (`app/repositories_memory/`): misma interfaz,
  con datos de prueba, para navegar la app sin levantar PostgreSQL.
- El backend activo se selecciona con `DATA_BACKEND` (`memory` o `postgres`).
- `_helpers.py` es el único punto donde se abre la conexión: usa `%s` para
  enlazar valores, `with conn:` para hacer explícita la transacción (COMMIT /
  ROLLBACK) y convierte `DATE`/`TIME`/`NUMERIC` a los tipos que ya consumían
  las vistas del backend memoria.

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

3. Configurar variables de entorno:

   ```bash
   copy .env.example .env
   ```

   Variables relevantes:

   - `DATA_BACKEND=memory` (por defecto) usa datos de prueba en memoria.
   - `DATA_BACKEND=postgres` usa `app/repositories/` (SQL implementado).
   - `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` para PostgreSQL.
   - `SECRET_KEY` clave de sesión Flask.

4. Crear la base de datos y cargar el esquema (solo la primera vez, o para
   reiniciar con datos limpios):

   ```bash
   createdb -h localhost -U postgres salud_vital
   psql -h localhost -U postgres -d salud_vital -f sql/schema.sql
   ```

   El script elimina y recrea las 13 tablas, inserta los datos de prueba del
   backend memoria y corrige las secuencias `SERIAL` para que los próximos
   `INSERT` no colisionen con los id sembrados.

5. Activar el backend SQL en `.env`:

   ```env
   DATA_BACKEND=postgres
   ```

6. Ejecutar la aplicación:

   ```bash
   python run.py
   ```

7. Abrir en el navegador: [http://127.0.0.1:5000](http://127.0.0.1:5000)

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

## Implementación SQL

Las 70 funciones listadas en [`PENDIENTES_SQL.md`](PENDIENTES_SQL.md) quedaron
implementadas en `app/repositories/` con PostgreSQL + psycopg2.

### Seguridad y transacciones

- **Cero concatenación de datos del usuario**: todos los valores viajan como
  parámetros `%s`. Los filtros dinámicos (`listar_citas`) y los `UPDATE`
  parciales (`_helpers.actualizar_fila`) solo concatenan identificadores
  escritos en el propio código (whitelist), nunca texto recibido del exterior.
- **Transacciones explícitas**: cada llamada a un repositorio ejecuta
  `with conn:`, por lo que hace COMMIT al terminar y ROLLBACK si psycopg2 lanza
  una excepción; la conexión se cierra siempre en un bloque `finally`.
- **Operaciones compuestas**: flujos como *factura + cambio de estado* o
  *llegada + turno* se realizan desde la capa de servicios mediante varias
  llamadas atómicas al repositorio. La firma pública de cada función no
  recibe una conexión externa (fue definida así en el enunciado); si se desea
  unir varias sentencias en una sola transacción, el punto de extensión es
  `_helpers.py`, que ya concentra la apertura/cierre de conexiones.
- **Integridad en BD**: el índice único parcial
  `uq_citas_medico_fecha_hora_activas` impide dos citas activas de un médico en
  el mismo espacio, pero permite reagendar una cita cancelada. Las FK usan
  `RESTRICT` donde el histórico no debe borrarse y `ON DELETE SET NULL` donde
  el dato es opcional (aseguradora/especialidad).

### Índices

Además de los índices implícitos de las PK/UNIQUE, `sql/schema.sql` crea
índices sobre `citas(fecha)`, `citas(estado)`, `citas(paciente_id, fecha)`,
`citas(medico_id, fecha)`, `cargos(cita_id)`, `cargos(servicio_id)`,
`facturas(paciente_id)`, `deudas(paciente_id)`, `medicos(especialidad_id)`,
`horarios(medico_id, dia_semana)` y `pacientes(categoria)`. Son exactamente
las columnas que aparecen en los `WHERE`/`JOIN` de repositorios y reportes.

### Normalización (1FN / 2FN / 3FN por relación)

- **1FN**: ninguna celda contiene grupos repetitivos. Los servicios adicionales
  de una consulta no se guardan como una lista en `CITAS`, sino como filas en
  `CARGOS`; las especialidades, aseguradoras y catálogos tienen un valor
  atómico por columna.
- **2FN**: todas las claves primarias son de una sola columna (`id`), así que
  no existen dependencias parciales. En `CARGOS`, el precio se toma de
  `SERVICIOS` y la fecha de `CITAS` en lugar de duplicarse en la tabla.
- **3FN**: los atributos descriptivos se guardan una sola vez y se referencian
  por FK: `MEDICOS.especialidad_id → ESPECIALIDADES`,
  `PACIENTES.aseguradora_id → ASEGURADORAS`,
  `CONVENIOS.aseguradora_id → ASEGURADORAS`,
  `HORARIOS.medico_id → MEDICOS` (entidad débil),
  `CITAS.paciente_id/medico_id → PACIENTES/MEDICOS`,
  `FACTURAS.cita_id → CITAS`, `CARGOS.servicio_id → SERVICIOS`,
  `DEUDAS.factura_id → FACTURAS`. `medico_nombre`, `paciente_nombre` y
  `servicio_nombre` que devuelven los repositorios son **proyecciones calculadas
  en el SELECT** (JOIN), nunca columnas almacenadas.

### Guion breve para la sustentación (demo ≤ 10 min)

1. Mostrar `sql/schema.sql`: tipos, PK/FK, `CHECK`, `UNIQUE`, índices y seeds.
2. Explicar el cambio de `DATA_BACKEND=memory` a `postgres` y recargar la app.
3. Recepcionista: buscar paciente por identificación, consultar disponibilidad,
   agendar cita y registrar llegada.
4. Administrador: cambiar una tarifa y un descuento; verificar que el cálculo
   del recepcionista refleja el cambio.
5. Facturación: cargar un servicio adicional, generar factura y registrar deuda.
6. Dirección: ejecutar los cinco reportes con y sin filtros de fecha.
7. Señalar en `_helpers.py` un `%s` y el `with conn:` para defender
   parametrización y transacciones.

### Mapeo MER → esquema relacional

| Tabla | Columnas (tipo) | PK | FK / UNIQUE / CHECK relevantes |
|---|---|---|---|
| `especialidades` | `id SERIAL`, `nombre VARCHAR(120)`, `descripcion TEXT`, `activa BOOLEAN NOT NULL` | `id` | `nombre UNIQUE` |
| `aseguradoras` | `id SERIAL`, `nombre VARCHAR(120)`, `telefono VARCHAR(30)`, `activa BOOLEAN NOT NULL` | `id` | `nombre UNIQUE` |
| `convenios` | `id SERIAL`, `nombre VARCHAR(120)`, `aseguradora_id INTEGER`, `descuento_porcentaje NUMERIC(5,2)`, `condiciones TEXT`, `activo BOOLEAN NOT NULL` | `id` | FK → `aseguradoras` (`SET NULL`); `CHECK 0..100` |
| `descuentos` | `id SERIAL`, `nombre VARCHAR(120)`, `porcentaje NUMERIC(5,2)`, `categoria_aplicable VARCHAR(20)`, `activo BOOLEAN NOT NULL` | `id` | `CHECK 0..100`; `CHECK categoria IN (...)` |
| `servicios` | `id SERIAL`, `nombre VARCHAR(120)`, `costo NUMERIC(14,2)`, `activo BOOLEAN NOT NULL` | `id` | `nombre UNIQUE`; `CHECK costo >= 0` |
| `medicos` | `id SERIAL`, `nombre VARCHAR(80) NOT NULL`, `apellido VARCHAR(80) NOT NULL`, `especialidad_id INTEGER`, `activo BOOLEAN NOT NULL` | `id` | FK → `especialidades` (`SET NULL`) |
| `horarios` | `id SERIAL`, `medico_id INTEGER NOT NULL`, `dia_semana SMALLINT NOT NULL`, `hora_inicio TIME NOT NULL`, `hora_fin TIME NOT NULL` | `id` | FK → `medicos` (`CASCADE`); `UNIQUE(medico_id,dia_semana,hora_inicio,hora_fin)`; `CHECK 0..6`; `CHECK hora_fin > hora_inicio` |
| `pacientes` | `id SERIAL`, `identificacion VARCHAR(40) NOT NULL`, `nombre/apellido VARCHAR(80) NOT NULL`, `telefono VARCHAR(30)`, `correo VARCHAR(120)`, `categoria VARCHAR(20) NOT NULL`, `aseguradora_id INTEGER`, `activo BOOLEAN NOT NULL` | `id` | `identificacion UNIQUE`; FK → `aseguradoras` (`SET NULL`); `CHECK categoria IN (...)` |
| `tarifas` | `id SERIAL`, `tipo_consulta VARCHAR(40) NOT NULL`, `categoria_paciente VARCHAR(20) NOT NULL`, `costo NUMERIC(14,2) NOT NULL`, `descripcion TEXT` | `id` | `UNIQUE(tipo_consulta,categoria_paciente)`; `CHECK categoria IN (...)`; `CHECK costo >= 0` |
| `citas` | `id SERIAL`, `paciente_id/medico_id INTEGER NOT NULL`, `fecha DATE NOT NULL`, `hora TIME NOT NULL`, `tipo_consulta VARCHAR(40) NOT NULL`, `estado VARCHAR(20) NOT NULL`, `motivo TEXT`, `es_turno BOOLEAN NOT NULL`, `motivo_cancelacion TEXT` | `id` | FK → `pacientes`/`medicos` (`RESTRICT`); `CHECK estado IN (...)`; índice único parcial sobre `(medico_id,fecha,hora)` donde `estado <> 'cancelada'` |
| `facturas` | `id SERIAL`, `cita_id/paciente_id INTEGER NOT NULL`, `fecha DATE NOT NULL`, `subtotal/descuento_valor/total NUMERIC(14,2) NOT NULL`, `descuento_porcentaje NUMERIC(5,2) NOT NULL`, `estado VARCHAR(20) NOT NULL` | `id` | `cita_id UNIQUE`; FK → `citas`/`pacientes` (`RESTRICT`); `CHECK 0..100`; `CHECK estado IN (...)` |
| `cargos` | `id SERIAL`, `cita_id/servicio_id INTEGER NOT NULL`, `cantidad INTEGER NOT NULL`, `precio_unitario NUMERIC(14,2) NOT NULL` | `id` | FK → `citas` (`CASCADE`)/`servicios` (`RESTRICT`); `CHECK cantidad > 0`; `CHECK precio >= 0` |
| `deudas` | `id SERIAL`, `paciente_id INTEGER NOT NULL`, `factura_id INTEGER`, `monto NUMERIC(14,2) NOT NULL`, `estado VARCHAR(20) NOT NULL`, `fecha DATE NOT NULL DEFAULT CURRENT_DATE` | `id` | FK → `pacientes` (`RESTRICT`)/`facturas` (`SET NULL`); `CHECK monto > 0`; `CHECK estado IN (...)` |

### Preguntas probables de sustentación

1. **¿Por qué no usaron ORM?** Es restricción del curso y permite escribir,
   explicar y ajustar cada sentencia: índices, `FILTER`, `EXISTS` y transacciones
   quedan visibles. El driver es el nativo `psycopg2`.
2. **¿Cómo evitan la inyección SQL?** Los valores siempre se enlazan con `%s`.
   Los filtros dinámicos y los `UPDATE` parciales usan whitelist de
   identificadores definidos en el código; el dato del usuario nunca entra al
   texto de la consulta (ver `_helpers.actualizar_fila`).
3. **¿Cómo evitan que un médico tenga dos citas en el mismo espacio?** La capa
   de servicios llama a `existe_cruce_medico` y la BD lo respalda con un índice
   único **parcial** que ignora las canceladas, permitiendo reagendar.
4. **¿Por qué un turno sin cita se guarda en `CITAS`?** Es la misma entidad
   temporal; `es_turno = TRUE` lo distingue. Evita duplicar reglas de cruce y
   turno único en dos tablas.
5. **¿Cómo se calcula el total de una factura?** El servicio toma la tarifa
   vigente por `(tipo_consulta, categoría)`, suma los `CARGOS` de la cita y
   aplica el descuento. Los repositorios solo entregan los datos atómicos; la
   regla de negocio vive en `services/`.
6. **¿Por qué `eliminar_medico` no borra la fila?** Por las FK de `citas` y
   `horarios`: desactivar conserva el histórico. Es lo que permite la firma
   "Elimina o desactiva".
7. **¿Cómo se calculan ocupación y tasa de cancelación?** Con `COUNT(*) FILTER
   (WHERE ...)` en una sola sentencia; los médicos sin citas aparecen con
   ceros gracias al `LEFT JOIN`.
8. **¿Para qué sirven los índices?** Para las columnas usadas en `WHERE` y
   `JOIN`: fecha/estado/paciente/médico en citas, cita/servicio en cargos, etc.

### Correcciones de la primera entrega

> Completar esta tabla con los ajustes reales del equipo (qué se corrigió,
> por qué y en qué archivo). No se inventan entradas: dependen del feedback
> recibido en la primera entrega.

| Qué se corrigió | Por qué | Ubicación |
|---|---|---|
| *(por completar por el equipo)* | | |

### Supuestos

- Motor elegido: **PostgreSQL 15+**; lenguaje/driver: **Python + psycopg2**.
- Credenciales por defecto documentadas en `.env.example`
  (`postgres` / `changeme` / base `salud_vital`); ajustarlas en `.env` local.
- Los usuarios siguen en `users_config.json` (no se creó tabla de usuarios).
- `eliminar_medico` desactiva al médico (`activo = FALSE`) en vez de borrarlo,
  para conservar citas e horarios históricos; el resto de `eliminar_*` sí hacen
  `DELETE` y respetan las FK definidas en el esquema.
- No se dispuso de un servidor PostgreSQL en el entorno de desarrollo: la
  verificación fue estática (compilación + 72 llamadas simuladas con un cursor
  falso que comprueba que ningún valor del usuario aparece en el SQL).
