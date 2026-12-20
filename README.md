# Centro Médico "Salud Vital" — Aplicación web

Aplicación web (proyecto universitario de Bases de Datos) para la gestión
operativa del Centro Médico **Salud Vital**.

## Tecnologías

- Python + Flask
- Plantillas Jinja2 y Bootstrap 5 (CDN)
- PostgreSQL 15+ y psycopg2 (driver nativo, sin ORM)
- Esquema oficial: `salud_vital.sql` (DDL de 21 tablas)

## Estructura del proyecto

```
app/
  __init__.py              # fábrica de la app, CSRF y context processors
  auth.py                  # autenticación por roles
  repo_provider.py         # selecciona el backend de repositorios
  routes/                  # controladores HTTP (auth, recepcion, admin, direccion)
  services/                # reglas de negocio
  repositories/            # acceso a datos PostgreSQL con SQL explícito
    connection.py          # get_connection() desde variables de entorno
    _helpers.py            # %s, transacción y cierre de conexión
    pacientes_repo.py
    medicos_repo.py
    citas_repo.py
    facturacion_repo.py
    catalogos_repo.py
    reportes_repo.py
  repositories_memory/     # backend opcional con datos de prueba (misma interfaz)
  templates/               # vistas Jinja
  static/css/styles.css
salud_vital.sql            # único esquema oficial (21 tablas)
config.py                  # configuración por variables de entorno
users_config.json          # usuarios de prueba con contraseñas cifradas
run.py                     # punto de entrada
```

## Arquitectura

- **Rutas** (`app/routes/`): reciben HTTP, validan formularios y renderizan vistas.
- **Servicios** (`app/services/`): concentran las reglas de negocio.
- **Repositorios** (`app/repositories/`): SQL estático escrito a mano, sin ORM.
- `_helpers.py` abre la conexión con `RealDictCursor`, ejecuta dentro de
  `with conn:` (COMMIT/ROLLBACK) y cierra siempre en `finally`. Normaliza
  `NUMERIC`, `DATE`, `TIME` y `TIMESTAMP` a tipos que consumen las plantillas.
- El backend por defecto es `postgres` (`DATA_BACKEND=postgres`). El backend
  `memory` solo sirve para navegar la interfaz sin levantar PostgreSQL; el
  modelo de datos oficial sigue siendo `salud_vital.sql`.

## Modelo de datos: 21 tablas

| Tabla | Clave primaria | Relaciones / restricciones principales |
|---|---|---|
| `aseguradora` | `codigo` | `nombre UNIQUE` |
| `empresa` | `nit` | `nombre NOT NULL` |
| `tipo_consulta` | `codigo` | `nombre UNIQUE`; `costo > 0`; `duracion_minutos > 0` |
| `especialidad` | `codigo` | `nombre UNIQUE` |
| `servicio` | `codigo` | `nombre UNIQUE`; `costo > 0` |
| `paciente` | `identificacion` | `categoria IN ('AFILIADO','PARTICULAR','CONVENIO')`; `id_codeudor` → `paciente` |
| `medico` | `identificacion` | `registro_medico UNIQUE`; `id_supervisor` → `medico` |
| `empresa_telefono` | `(nit, telefono)` | PK compuesta; `nit` → `empresa` |
| `convenio` | `codigo` | `nit_empresa` → `empresa`; `fecha_fin >= fecha_inicio` |
| `paciente_telefono` | `(id_paciente, telefono)` | PK compuesta; `id_paciente` → `paciente` |
| `afiliado` | `id_paciente` | `codigo_aseguradora` → `aseguradora`; `UNIQUE(codigo_aseguradora, numero_afiliacion)` |
| `medico_telefono` | `(id_medico, telefono)` | PK compuesta; `id_medico` → `medico` |
| `medico_especialidad` | `(id_medico, codigo_especialidad)` | PK compuesta; tabla puente médico/especialidad |
| `horario` | `(id_medico, consecutivo)` | PK compuesta; `dia` 1..7; `hora_fin > hora_inicio`; `UNIQUE(id_medico, dia, hora_inicio)` y `UNIQUE(id_medico, dia, hora_fin)` |
| `convenio_beneficio` | `(codigo_convenio, beneficio)` | PK compuesta; `codigo_convenio` → `convenio` |
| `descuento_convenio` | `(codigo_convenio, codigo_tipo)` | PK compuesta; `porcentaje` 0..100 |
| `paciente_convenio` | `id_paciente` | `codigo_convenio` → `convenio`; `UNIQUE(codigo_convenio, codigo_carnet)` |
| `consulta` | `codigo_consulta` (IDENTITY) | `estado IN ('PROGRAMADA','EN_CURSO','FINALIZADA','CANCELADA')`; `UNIQUE(fecha, numero_turno)`; FK a paciente, médico y tipo de consulta |
| `cargo` | `(codigo_consulta, consecutivo)` | PK compuesta; `cantidad > 0`; `precio_unitario > 0` |
| `factura` | `numero` (IDENTITY) | `codigo_consulta UNIQUE` → `consulta` |
| `deuda` | `numero_factura` | PK y FK → `factura`; `valor > 0`; `estado IN ('PENDIENTE','PAGADA')` |

### Adaptación entre la UI y el esquema

- Las claves textuales (`codigo`, `identificacion`, `numero`) se manejan como
  cadenas; solo `codigo_consulta` y `factura.numero` son enteros.
- La UI expone alias compatibles: `id = codigo/identificacion/numero`,
  `nombre/nombres`, `apellido/apellidos`.
- IDs compuestos para la interfaz: `horario.id = "id_medico:consecutivo"`,
  `descuento.id = "codigo_convenio:codigo_tipo"`,
  `cargo.id = "codigo_consulta:consecutivo"`.
- Estados de `consulta` en BD (MAYÚSCULAS) se muestran en minúsculas:
  `PROGRAMADA → agendada`, `EN_CURSO → en_curso`,
  `FINALIZADA → atendida` (o `facturada` si existe factura),
  `CANCELADA → cancelada`.
- El precio de la consulta vive en `tipo_consulta`; los descuentos de convenio
  viven en `descuento_convenio` y se aplican según `paciente_convenio` y la
  vigencia de `convenio`.

## Reglas de negocio implementadas

- Categorías de paciente válidas: `AFILIADO`, `PARTICULAR`, `CONVENIO`.
- Un médico no puede tener dos consultas activas en la misma fecha y hora.
- Un paciente no puede tener dos consultas activas el mismo día.
- Disponibilidad: horario del médico por día (`1=lunes..7=domingo`) y sin cruce
  con consultas activas.
- No se pueden agregar cargos a una consulta ya facturada; una consulta tiene
  como máximo una factura.
- La deuda se asocia obligatoriamente a una factura (`deuda.numero_factura`).
- Porcentajes entre 0 y 100; costos, cantidades y montos mayores que cero.

## Usuarios de prueba

Las contraseñas están cifradas (hash) en `users_config.json`. No hay tabla de
usuarios en `salud_vital.sql`.

| Rol | Usuario | Contraseña |
|---|---|---|
| Recepcionista | `recepcion` | `recepcion123` |
| Administrador | `admin` | `admin123` |
| Dirección | `direccion` | `direccion123` |

## Instalación y ejecución

1. Crear y activar un entorno virtual (recomendado):

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows (cmd)
   .venv\Scripts\Activate.ps1      # Windows (PowerShell)
   ```

2. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```

3. Copiar la configuración de ejemplo y ajustarla:

   ```bash
   copy .env.example .env
   ```

   Variables relevantes:

   - `DATA_BACKEND=postgres` (por defecto) usa `app/repositories/`.
   - `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
   - `SECRET_KEY`: clave de sesión; debe definirse en el entorno.
   - `FLASK_DEBUG=1` activa el modo depuración; por defecto está desactivado.

4. Crear la base y cargar **únicamente** `salud_vital.sql`:

   ```bash
   createdb -h localhost -U postgres salud_vital
   psql -h localhost -U postgres -d salud_vital -f salud_vital.sql
   ```

   El archivo contiene solo DDL dentro de `BEGIN;` / `COMMIT;`: crea las 21
   tablas con sus PK, FK, `CHECK` y `UNIQUE`. No incluye datos semilla; cargue
   catálogos y registros de prueba según su entorno.

5. Ejecutar la aplicación:

   ```bash
   python run.py
   ```

6. Abrir [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Funcionalidades por perfil

### Recepcionista

- Registrar y actualizar pacientes por identificación.
- Buscar médicos disponibles por especialidad, fecha y hora.
- Consultar tipos de consulta, descuentos por convenio y convenios vigentes.
- Calcular el total de una consulta con el descuento del convenio del paciente.
- Agendar consultas, asignar turnos, registrar llegada, cancelar y marcar
  consultas como atendidas.
- Cargar servicios adicionales (`cargo`) y generar facturas.
- Registrar deudas asociadas a facturas.

### Administrador

- CRUD de especialidades, aseguradoras, convenios, descuentos por convenio,
  servicios, tipos de consulta, médicos y horarios con PK compuesta.

### Dirección

- Consulta de servicios y especialidades.
- Consultas por paciente con filtros de fecha y estado.
- Ingresos mensuales por servicios adicionales.
- Ocupación de médicos, servicios más solicitados y tasa de cancelación.

## Implementación SQL y seguridad

- **Sin concatenación dinámica**: todas las sentencias son completas y estáticas;
  cada valor viaja como parámetro `%s`. Los filtros opcionales usan el patrón
  `(%s IS NULL OR columna = %s)`.
- **Transacciones**: `with conn:` hace COMMIT al terminar y ROLLBACK ante error;
  `finally: conn.close()` garantiza el cierre.
- **Operaciones compuestas**: la generación de factura actualiza `consulta`
  (costo/descuento/estado) e inserta `factura` en pasos transaccionales;
  la interfaz conserva las firmas públicas de los repositorios.
- **Integridad en BD**: las FK y los `CHECK`/`UNIQUE` de `salud_vital.sql`
  respaldan las reglas de negocio; no se duplica la lógica en la base.
- **CSRF**: token en sesión, campo oculto `_csrf_token` en todos los formularios
  POST y cabecera `X-CSRF-Token` como alternativa para clientes HTTP.
- **Debug**: `FLASK_DEBUG=1` lo habilita explícitamente; por defecto `False`.
  `SECRET_KEY` se lee del entorno (con respaldo solo para desarrollo local).

## Verificación

```bash
python -m compileall -q app config.py run.py
python -c "from app import create_app; app=create_app(); print(len(list(app.url_map.iter_rules())))"
```

Además, los repositorios se revisan con un cursor falso que comprueba que los
valores de entrada nunca aparecen en el texto SQL. Si `pglast` está instalado,
las sentencias capturadas se validan sintácticamente sustituyendo `%s` por un
literal.

## Guion breve para sustentación (demo ≤ 10 min)

1. Mostrar `salud_vital.sql`: 21 tablas, PK compuestas, `CHECK`, `UNIQUE` y FK.
2. Explicar el cambio a `DATA_BACKEND=postgres` y recargar la aplicación.
3. Recepcionista: buscar paciente, consultar disponibilidad, agendar y registrar
   llegada.
4. Administrador: cambiar un tipo de consulta y un descuento por convenio;
   verificar que el cálculo del recepcionista refleja el cambio.
5. Facturación: cargar un servicio, generar factura y registrar deuda.
6. Dirección: ejecutar los cinco reportes con y sin filtros de fecha.
7. Señalar en `_helpers.py` un `%s` y el `with conn:` para defender
   parametrización y transacciones.
