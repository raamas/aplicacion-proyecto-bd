# Funciones SQL (implementadas)

Estas funciones están definidas en `app/repositories/` con su firma y
docstring (datos que recibe y devuelve). Sus cuerpos fueron completados con
PostgreSQL (psycopg2) mediante consultas parametrizadas. El DDL, los índices y
los datos de prueba están en `sql/schema.sql`.

> Nota histórica del enunciado: "no se debe usar IA para escribir SQL". Este
> archivo conserva el listado original de funciones; el SQL propiamente dicho
> vive en los módulos de `app/repositories/` y en `sql/schema.sql`.

Para activarlas, cargar `sql/schema.sql` en la base de datos y cambiar
`DATA_BACKEND=postgres` en `.env` para que la aplicación use estos
repositorios en lugar de los de memoria.

## app/repositories/pacientes_repo.py
- `listar_pacientes()`
- `obtener_paciente(paciente_id)`
- `buscar_paciente_por_identificacion(identificacion)`
- `crear_paciente(data)`
- `actualizar_paciente(paciente_id, data)`

## app/repositories/medicos_repo.py
- `listar_medicos()`
- `obtener_medico(medico_id)`
- `crear_medico(data)`
- `actualizar_medico(medico_id, data)`
- `eliminar_medico(medico_id)`
- `listar_medicos_por_especialidad(especialidad_id)`
- `listar_disponibles(especialidad_id, fecha, hora)`
- `listar_horarios(medico_id=None)`
- `obtener_horario(horario_id)`
- `crear_horario(data)`
- `actualizar_horario(horario_id, data)`
- `eliminar_horario(horario_id)`

## app/repositories/citas_repo.py
- `listar_citas(filtros=None)`
- `obtener_cita(cita_id)`
- `crear_cita(data)`
- `actualizar_estado_cita(cita_id, estado)`
- `cancelar_cita(cita_id, motivo=None)`
- `existe_cruce_medico(medico_id, fecha, hora, excluir_cita_id=None)`
- `existe_turno_dia(paciente_id, fecha, excluir_cita_id=None)`
- `listar_citas_por_paciente(paciente_id, fecha=None, estado=None)`
- `crear_turno(data)`

## app/repositories/facturacion_repo.py
- `listar_tarifas()`
- `obtener_tarifa(tarifa_id)`
- `crear_tarifa(data)`
- `actualizar_tarifa(tarifa_id, data)`
- `eliminar_tarifa(tarifa_id)`
- `obtener_tarifa_aplicable(tipo_consulta, categoria_paciente)`
- `listar_facturas()`
- `obtener_factura(factura_id)`
- `obtener_factura_por_cita(cita_id)`
- `crear_factura(data)`
- `listar_cargos_por_cita(cita_id)`
- `agregar_cargo(data)`
- `listar_deudas(paciente_id=None)`
- `crear_deuda(data)`

## app/repositories/catalogos_repo.py
- `listar_especialidades()`
- `obtener_especialidad(especialidad_id)`
- `crear_especialidad(data)`
- `actualizar_especialidad(especialidad_id, data)`
- `eliminar_especialidad(especialidad_id)`
- `listar_aseguradoras()`
- `obtener_aseguradora(aseguradora_id)`
- `crear_aseguradora(data)`
- `actualizar_aseguradora(aseguradora_id, data)`
- `eliminar_aseguradora(aseguradora_id)`
- `listar_convenios()`
- `obtener_convenio(convenio_id)`
- `crear_convenio(data)`
- `actualizar_convenio(convenio_id, data)`
- `eliminar_convenio(convenio_id)`
- `listar_descuentos()`
- `obtener_descuento(descuento_id)`
- `crear_descuento(data)`
- `actualizar_descuento(descuento_id, data)`
- `eliminar_descuento(descuento_id)`
- `listar_servicios()`
- `obtener_servicio(servicio_id)`
- `crear_servicio(data)`
- `actualizar_servicio(servicio_id, data)`
- `eliminar_servicio(servicio_id)`

## app/repositories/reportes_repo.py
- `citas_por_paciente(paciente_id, fecha_desde=None, fecha_hasta=None, estado=None)`
- `ingresos_mensuales_servicios(anio, mes)`
- `ocupacion_medicos(fecha_desde=None, fecha_hasta=None)`
- `servicios_mas_solicitados(fecha_desde=None, fecha_hasta=None, limite=10)`
- `tasa_cancelacion(fecha_desde=None, fecha_hasta=None)`

## Conexión
- `app/repositories/connection.py` -> `get_connection()` (lee variables de entorno y retorna conexión psycopg2).
- `app/repositories/_helpers.py` -> ejecución parametrizada, COMMIT/ROLLBACK y normalización de `DATE`/`TIME`/`NUMERIC`.
