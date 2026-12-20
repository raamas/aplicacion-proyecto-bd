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
    _helpers.py            # %s, transaccion multiple, cierre y normalizacion
    pacientes_repo.py
    medicos_repo.py
    citas_repo.py
    facturacion_repo.py
    catalogos_repo.py
    reportes_repo.py
  templates/               # vistas Jinja
  static/css/styles.css
salud_vital.sql            # UNICO esquema oficial (DDL de 21 tablas)
salud_vital_datos.sql      # datos de prueba realistas (las 21 tablas)
config.py                  # configuración por variables de entorno
users_config.json          # usuarios de prueba con contraseñas cifradas
run.py                     # punto de entrada
```

> No existe ya un segundo modelo de datos. Se eliminó
> `app/repositories_memory/` porque replicaba una versión anterior del esquema
> (`tarifas`, `cita.motivo`, `paciente.correo`) y hacía que la aplicación y el
> PDF describieran modelos distintos. La única fuente de verdad es
> `salud_vital.sql`.

## Arquitectura

- **Rutas** (`app/routes/`): reciben HTTP, validan formularios y renderizan vistas.
- **Servicios** (`app/services/`): concentran las reglas de negocio.
- **Repositorios** (`app/repositories/`): SQL estático escrito a mano, sin ORM.
- `_helpers.py` abre la conexión con `RealDictCursor`, ejecuta dentro de
  `with conn:` (COMMIT/ROLLBACK) y cierra siempre en `finally`. Normaliza
  `NUMERIC`, `DATE`, `TIME` y `TIMESTAMP` a tipos que consumen las plantillas.
- `transaccion()` permite agrupar **varias** sentencias en una sola unidad de
  trabajo: es lo que necesitan las operaciones que tocan varias tablas a la vez
  (paciente + teléfonos + afiliado, convenio + empresa + beneficios, consulta +
  factura). Si un paso falla, no queda ninguno.
- PostgreSQL es la única fuente de datos: no hay modo "memoria".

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
- Cada consulta ocupa `[hora, hora + tipo_consulta.duracion_minutos)`: dos
  consultas activas del mismo médico no pueden solaparse.
- Una consulta (cita o turno) solo se agenda si cabe completa en una franja de
  `horario` del médico, y las citas no se agendan en fechas pasadas.
- Las franjas de `horario` de un médico no se cruzan dentro del mismo día.
- Un paciente no puede tener dos consultas activas el mismo día.
- Disponibilidad: horario del médico por día (`1=lunes..7=domingo`) y sin cruce
  con consultas activas.
- Ciclo de estados: solo se cancela una cita `PROGRAMADA`; la llegada la pasa a
  `EN_CURSO`; solo se finaliza o factura una consulta en curso o atendida.
- Solo se cargan servicios a consultas en curso o atendidas y nunca a una ya
  facturada; una consulta tiene como máximo una factura.
- El descuento del convenio se calcula al agendar (`descuento_aplicado`) y se
  aplica solo al costo de la consulta, igual que en la cotización.
- La deuda no puede superar el total de la factura.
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

   - `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
   - `SECRET_KEY`: clave de sesión; debe definirse en el entorno.
   - `FLASK_DEBUG=1` activa el modo depuración; por defecto está desactivado.

4. Crear la base y cargar el esquema oficial:

   ```bash
   createdb -h localhost -U postgres salud_vital
   psql -h localhost -U postgres -d salud_vital -f salud_vital.sql
   ```

   `salud_vital.sql` es solo DDL, dentro de `BEGIN; ... COMMIT;`: crea las 21
   tablas con sus PK (incluidas las compuestas), FK, `CHECK` y `UNIQUE`.

5. Cargar los datos de prueba (recomendado para el demo):

   ```bash
   psql -h localhost -U postgres -d salud_vital -f salud_vital_datos.sql
   ```

   `salud_vital_datos.sql` inserta filas en **las 21 tablas** (aseguradoras,
   empresas, tipos de consulta, especialidades, servicios, pacientes con
   teléfonos/aseguradora/convenio, médicos con supervisor/especialidades/
   horarios, convenios con beneficios y descuentos, consultas en los cuatro
   estados, cargos, facturas y una deuda pendiente). Empieza con `DELETE` de
   todas las tablas, así que se puede volver a ejecutar. Las fechas de algunas
   consultas usan `CURRENT_DATE` para que el panel del día siempre tenga datos.

6. Ejecutar la aplicación:

   ```bash
   python run.py
   ```

7. Abrir [http://127.0.0.1:5000](http://127.0.0.1:5000).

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
  servicios, tipos de consulta, médicos (con varias especialidades) y horarios
  con PK compuesta.

### Dirección

- Consulta de servicios y especialidades.
- Consultas por paciente con filtros de fecha y estado.
- Ingresos mensuales por servicios adicionales.
- Ocupación de médicos (filtro por periodo y especialidad), servicios más
  solicitados y tasa de cancelación.

## Implementación SQL y seguridad

- **Sin concatenación dinámica**: todas las sentencias son completas y estáticas;
  cada valor viaja como parámetro `%s`. Los filtros opcionales usan el patrón
  `(%s IS NULL OR columna = %s)` y los `UPDATE` siempre nombran sus columnas.
  Ya no existe `actualizar_fila()` ni mapas de fragmentos SQL.
- **Transacciones por operación de negocio**: `_helpers.transaccion()` agrupa
  varias sentencias en una sola unidad de trabajo (COMMIT al final, ROLLBACK si
  algo falla). Se usa en `crear_paciente`, `actualizar_paciente`,
  `crear_medico`, `actualizar_medico`, `eliminar_medico`, `crear_convenio`,
  `actualizar_convenio`, `eliminar_convenio`, `crear_factura`, `agregar_cargo`,
  `crear_deuda`, `crear_cita` y `crear_turno`.
- **Facturación atómica**: `crear_factura` pasa la consulta a
  `estado='FINALIZADA'` (solo si estaba `EN_CURSO` o `FINALIZADA`) e inserta
  `factura` en la **misma** transacción. Es imposible quedar con una consulta
  cerrada sin factura, o con factura sobre una consulta en otro estado. El
  costo y el descuento no se reescriben: se usan los congelados al agendar.
- **Concurrencia de agenda**: `crear_cita` y `crear_turno` toman
  `pg_advisory_xact_lock(hashtext(...))` sobre el espacio (médico/fecha/hora) o
  sobre la fecha de los turnos, y el `INSERT ... SELECT ... WHERE NOT EXISTS`
  no inserta nada si la hora ya fue tomada. `numero_turno` se calcula con
  `MAX+1` dentro de esa transacción, respetando `UNIQUE (fecha, numero_turno)`.
- **Errores de integridad convertidos en mensajes**: los repositorios capturan
  `psycopg2.IntegrityError` y devuelven `None`/`False`; los servicios traducen
  eso a un texto comprensible ("código repetido", "el médico tiene consultas
  registradas"). La BD manda: la aplicación no borra datos que las FK protegen.
- **Integridad en BD**: las FK y los `CHECK`/`UNIQUE` de `salud_vital.sql`
  respaldan las reglas de negocio; la capa de servicios valida antes solo para
  dar mejor experiencia de usuario.

### Cobertura de las 21 tablas

| Repositorio | Tablas que lee y/o escribe |
|---|---|
| `pacientes_repo` | `paciente`, `paciente_telefono`, `afiliado`, `paciente_convenio` (+ joins a `aseguradora`, `convenio`, `empresa`) |
| `medicos_repo` | `medico`, `medico_telefono`, `medico_especialidad`, `horario`, `especialidad`, `consulta` |
| `citas_repo` | `consulta`, `tipo_consulta`, `paciente`, `medico`, `factura`, `paciente_convenio`, `convenio`, `descuento_convenio` |
| `facturacion_repo` | `tipo_consulta`, `factura`, `cargo`, `deuda`, `servicio`, `consulta`, `paciente` |
| `catalogos_repo` | `especialidad`, `aseguradora`, `empresa`, `empresa_telefono`, `convenio`, `convenio_beneficio`, `descuento_convenio`, `paciente_convenio`, `servicio`, `cargo`, `medico_especialidad` |
| `reportes_repo` | `consulta`, `factura`, `deuda`, `cargo`, `servicio`, `tipo_consulta`, `horario`, `medico`, `paciente` |

Las 21 relaciones del esquema están cubiertas por la aplicación: no hay tablas
"decorativas" que el PDF mencione y el código ignore.

## Verificación

Pruebas ejecutadas contra **PostgreSQL 18.6 real** (esquema + datos cargados):

- `salud_vital.sql` crea las 21 tablas sin errores; `salud_vital_datos.sql`
  inserta en las 21 y se puede volver a ejecutar.
- 48 lecturas de repositorio (listar/obtener/filtros/reportes) sin fallos.
- 39 escrituras: alta y baja de paciente con subtipos, médico con especialidad
  y teléfono, horario, convenio con beneficios, descuento, servicio, tipo de
  consulta, ciclo completo cita → llegada → cargo → atendida → factura → deuda
  → pago.
- 52 GET y 21 POST a través del cliente de pruebas de Flask, en los tres roles,
  sin errores HTTP ni flashes de peligro inesperados.
- Cálculo de la factura, derivado por la BD: consulta `ESPEC` (80.000) con
  20% de convenio (−16.000) + cargos `ECG` y `LAB` (70.000) = **134.000**
  (factura 4 de los datos de prueba).
- Bloqueos de integridad comprobados: borrar un médico con consultas o un
  convenio con pacientes asignados es rechazado por la FK y la UI lo informa;
  facturar dos veces la misma consulta se rechaza; agendar una hora ocupada se
  rechaza.
- Seguridad: ruta protegida sin sesión → 302; POST sin `_csrf_token` → 400;
  dirección no accede a recepción.

Comprobaciones rápidas:

```bash
python -m compileall -q app config.py run.py
python -c "from app import create_app; app=create_app(); print(len(list(app.url_map.iter_rules())))"
psql -h localhost -U postgres -d salud_vital -f salud_vital.sql
psql -h localhost -U postgres -d salud_vital -f salud_vital_datos.sql
```

## Guion breve para sustentación (demo ≤ 10 min)

1. Abrir `salud_vital.sql`: 21 tablas, PK naturales y compuestas, `CHECK`,
   `UNIQUE`, relaciones reflexivas (codeudor, supervisor) y subtipos de paciente.
2. Cargar esquema + datos y mostrar que todas las tablas tienen filas.
3. Recepcionista: paciente 1001 → se ven sus **dos teléfonos** y su aseguradora
   (`paciente_telefono`, `afiliado`); paciente 1003 → convenio y carnet.
4. Recepcionista: cotizar `GENERAL` al paciente 1003 → 15% porque tiene
   convenio vigente (`descuento_convenio` + `paciente_convenio`).
5. Disponibilidad: buscar médicos por especialidad un lunes y explicar
   `EXTRACT(ISODOW)` vs `horario.dia` (1=lunes..7=domingo).
6. Agendar cita, registrar llegada (`hora_llegada`), cargar un servicio,
   marcar atendida y facturar: mostrar que la factura **no guarda importes**,
   se derivan de `consulta` + `cargo`.
7. Administrador: intentar borrar un médico con consultas → la FK lo impide y
   la aplicación lo explica. Editar el descuento de un convenio y ver el cambio
   en la cotización.
8. Dirección: ocupación con `generate_series` (minutos de agenda vs minutos
   agendados), ingresos del mes, servicios más solicitados, tasa de cancelación
   y cartera pendiente.
9. Señalar en `_helpers.py` el `with conn:` y en `pacientes_repo` el
   `with transaccion():` para defender atomicidad; señalar un `%s` para
   defender la parametrización.

## Tabla de correcciones de la primera entrega

| Qué se corrigió | Por qué | Ubicación |
|---|---|---|
| Existían dos esquemas (`sql/schema.sql` de 13 tablas y `salud_vital.sql` de 21) y los repositorios usaban el primero | El PDF describía un modelo y la aplicación usaba otro | Se borró `sql/schema.sql`; todos los repos apuntan a `salud_vital.sql` |
| Se eliminó `app/repositories_memory/` | Duplicaba una versión antigua del modelo (tarifas, `cita.motivo`, `paciente.correo`) | `app/repo_provider.py`, `config.py`, `.env.example` |
| `obtener_paciente` devolvía `telefono=NULL` y no exponía aseguradora | Ignoraba `paciente_telefono` y `afiliado`, dos tablas del esquema | `app/repositories/pacientes_repo.py` |
| Los convenios mostraban `descuento_porcentaje = 0` siempre | El dato estaba hardcodeado en el SELECT en vez de leer `descuento_convenio` | `catalogos_repo.listar_convenios/obtener_convenio` |
| Alta de paciente no guardaba teléfonos ni subtipo | Escritura incompleta del modelo; ahora es una transacción | `pacientes_repo.crear_paciente/actualizar_paciente` |
| Alta de convenio no creaba `empresa`, `convenio_beneficio` ni `empresa_telefono` | Tablas del esquema sin uso | `catalogos_repo.crear_convenio/actualizar_convenio` |
| `eliminar_medico` podía dejar al médico sin horarios, teléfonos ni especialidades y aun así fallar | Ejecutaba cada `DELETE` en su propia transacción | `medicos_repo.eliminar_medico` (una sola transacción + chequeo de consultas) |
| `crear_medico` generaba una identificación aleatoria si venía vacía | La PK es un dato de negocio: no se inventa | `medicos_repo.crear_medico`, `medicos_service.validar_medico` |
| Los catálogos derivaban el `codigo` del nombre (`nombre[:10]`), chocando con la PK | Provocaba `UniqueViolation` en pantalla; el código ahora es obligatorio | `catalogos_repo`, `admin.py`, plantillas de admin |
| El reporte de ocupación no daba porcentaje y sus contadores ignoraban el rango de fechas | "Porcentaje de ocupación" es un requisito del enunciado | `reportes_repo.ocupacion_medicos` (`generate_series` + `EXTRACT(ISODOW)` + rango en el `JOIN`) |
| `consulta` no tiene columna `motivo` y `paciente` no tiene `correo`; los formularios los pedían y los datos se perdían | Formularios desalineados con el esquema | `recepcion/cita_form.html`, `recepcion/paciente_form.html`, `routes/recepcion.py` |
| La factura se creaba en dos pasos no atómicos y el estado `facturada` se guardaba | El esquema no tiene ese estado: se deriva de la existencia de `factura` | `facturacion_repo.crear_factura`, `citas_repo._BASE_CONSULTA` |
| Eliminar registros bloqueados por FK mostraba "eliminado correctamente" | La interfaz mentía sobre el resultado real | `routes/admin.py` + servicios (`{"ok": False, "errores": [...]}`) |
| El total de la factura duplicaba los cargos dentro de `costo_aplicado` | Double counting: `cargo` ya existe como detalle | `facturacion_repo._BASE_FACTURA` (subtotal = `costo_aplicado` + `SUM(cargo)`) |
| Sin `seeds` | No se podía demostrar el flujo completo | `salud_vital_datos.sql` (nuevo) |

## Preguntas probables de sustentación

1. **¿Por qué claves naturales (`VARCHAR`) y no un `id` numérico en todo?**
   Porque el documento, el NIT y el código de catálogo identifican al objeto en
   el mundo real; agregar un número artificial repetiría la llave y obligaría a
   mantener un `UNIQUE` sobre el dato natural de todos modos. Donde no existe
   clave natural (`consulta`, `factura`) se usa `GENERATED ALWAYS AS IDENTITY`.
2. **¿Por qué `deuda.numero_factura` es a la vez PK y FK?** El modelo hace
   deuda 1:1 con factura: una factura genera a lo sumo una deuda y esa deuda es
   única. Por eso no puede existir deuda sin factura, y la aplicación lo
   refleja al exigir la factura en el formulario.
3. **¿Cómo se calcula el total de una factura?** En la BD:
   `consulta.costo_aplicado * (1 - consulta.descuento_aplicado / 100)` +
   `SUM(cargo.cantidad * cargo.precio_unitario)`. El descuento es por tipo de
   consulta (`descuento_convenio`), por eso no afecta a los servicios. Se usa
   `LEFT JOIN LATERAL` para calcular el `SUM` una sola vez. `factura` solo
   guarda la referencia y la fecha.
4. **¿Por qué `cargo` congela `precio_unitario`?** Es un dato dependiente de la
   transacción: si mañana cambia `servicio.costo`, las facturas emitidas no
   deben modificarse. También justifica que `cargo` tenga su propia clave
   compuesta.
5. **¿Dónde está la relación 1:N y la M:N?** `medico_especialidad` resuelve la
   M:N médico/especialidad; `paciente_telefono`, `medico_telefono`,
   `empresa_telefono` y `convenio_beneficio` sacan de la entidad los atributos
   multivaluados (1FN); `horario` y `cargo` son entidades débiles de `medico` y
   `consulta`.
6. **¿Cómo evitan dos citas que se crucen?** Cada consulta dura lo que dice
   `tipo_consulta.duracion_minutos`; dos franjas `[hora, hora + duración)` se
   cruzan si cada una empieza antes de que termine la otra. Doble protección:
   la capa de servicios avisa al usuario y el `INSERT ... WHERE NOT EXISTS`
   bajo `pg_advisory_xact_lock` del médico y la fecha lo garantiza aunque dos
   recepcionistas envíen el formulario a la vez.
7. **¿Qué pasa si se equivoican y borran un catálogo usado?** La FK `RESTRICT`
   lo impide; la aplicación muestra el motivo en lugar de borrar dependencias.
8. **¿Por qué `categoria` está en `paciente` si existen `afiliado` y
   `paciente_convenio`?** `categoria` es el discriminador del subtipo; las tablas
   hijas guardan los atributos propios de ese subtipo (aseguradora y número de
   afiliación, o convenio y carnet). La validación de coherencia está en
   `pacientes_service.validar_datos_paciente` y en el mantenimiento de las
   tablas hijas dentro de la misma transacción.

## Trabajo repartido y trazabilidad en Git

La rúbrica pide que se distinga el aporte de cada integrante. Pendiente por
parte del equipo (no se puede hacer desde una sola cuenta):

- Hacer commits desde la cuenta de **cada** integrante con cambios reales
  (p. ej. un repositorio o una pantalla cada uno), para que `git log` los
  refleje. Los commits de esta entrega son de una sola cuenta.
- Traer la rama `rama_alejandro_lopez` (todavía en el commit inicial) o
  borrarla, para que no quede trabajo huérfano.
- Cada integrante debe poder explicar **cada** línea SQL de su módulo: los
  bloqueos advisory, el `LATERAL`, `EXTRACT(ISODOW)` y las claves compuestas.

## Supuestos

- Motor: PostgreSQL 15+ (probado contra 18.6). Lenguaje/driver: Python + psycopg2.
- Los usuarios de la aplicación siguen en `users_config.json`; el enunciado no
  pide tabla de usuarios y el esquema oficial tampoco la tiene.
- `consulta` modela tanto la cita agendada como el turno sin cita
  (`numero_turno NOT NULL`), porque el esquema no define una entidad separada.
- No hay columnas `activo`/`correo`/`motivo`: lo que la BD no tiene, la
  aplicación ya no lo finge.
