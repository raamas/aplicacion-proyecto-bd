-- ============================================================================
-- Centro Médico "Salud Vital" - Datos de prueba (esquema salud_vital.sql)
-- ============================================================================
-- Requiere: salud_vital.sql cargado.
-- Uso:  psql -h localhost -U postgres -d salud_vital -f salud_vital_datos.sql
--
-- Cubre las 21 tablas del esquema:
--   Catálogos      : aseguradora, empresa, tipo_consulta, especialidad, servicio
--   Personas       : paciente, medico (+ tablas multivaluadas de teléfono)
--   Dependientes   : afiliado, paciente_convenio, convenio, convenio_beneficio,
--                    descuento_convenio
--   Clínica        : horario, consulta, cargo
--   Facturación    : factura, deuda
--
-- Las PK son códigos (VARCHAR) o claves compuestas; solo `consulta` y `factura`
-- son identity, por eso se insertan con OVERRIDING SYSTEM VALUE y al final se
-- reajusta la secuencia.
-- ============================================================================

BEGIN;

DELETE FROM deuda;
DELETE FROM factura;
DELETE FROM cargo;
DELETE FROM consulta;
DELETE FROM horario;
DELETE FROM descuento_convenio;
DELETE FROM convenio_beneficio;
DELETE FROM paciente_convenio;
DELETE FROM afiliado;
DELETE FROM paciente_telefono;
DELETE FROM paciente;
DELETE FROM medico_especialidad;
DELETE FROM medico_telefono;
DELETE FROM convenio;
DELETE FROM empresa_telefono;
DELETE FROM empresa;
DELETE FROM medico;
DELETE FROM servicio;
DELETE FROM especialidad;
DELETE FROM tipo_consulta;
DELETE FROM aseguradora;

-- --- Catálogos -------------------------------------------------------------
INSERT INTO aseguradora (codigo, nombre) VALUES
    ('ASEG01', 'SaludTotal EPS'),
    ('ASEG02', 'VidaSana Seguros'),
    ('ASEG03', 'Medimás');

INSERT INTO empresa (nit, nombre) VALUES
    ('900123456-1', 'Alimentos del Valle SAS'),
    ('900987654-2', 'Transportes Tuluá SA');

INSERT INTO empresa_telefono (nit, telefono) VALUES
    ('900123456-1', '6022740001'),
    ('900123456-1', '3100000001'),
    ('900987654-2', '6022745500');

-- Cuatro tipos de consulta del enunciado: general, especializada, odontológica
-- y urgencias. El costo base vive aquí (3FN: no se repite en cada consulta).
INSERT INTO tipo_consulta (codigo, nombre, costo, duracion_minutos) VALUES
    ('GENERAL', 'General', 40000, 20),
    ('ESPEC', 'Especializada', 80000, 30),
    ('ODONTO', 'Odontológica', 55000, 30),
    ('URGENCIA', 'Urgencias', 100000, 45);

INSERT INTO especialidad (codigo, nombre) VALUES
    ('MEDGEN', 'Medicina General'),
    ('PEDIA', 'Pediatría'),
    ('CARDI', 'Cardiología'),
    ('DERMA', 'Dermatología'),
    ('ODO', 'Odontología');

INSERT INTO servicio (codigo, nombre, costo) VALUES
    ('LAB', 'Laboratorio clínico', 25000),
    ('RAY', 'Radiografía', 60000),
    ('ECG', 'Electrocardiograma', 45000),
    ('CUR', 'Curación', 15000),
    ('FISI', 'Fisioterapia', 35000);

-- --- Médicos (relación reflexiva: id_supervisor) ---------------------------
INSERT INTO medico (identificacion, nombres, apellidos, registro_medico, id_supervisor) VALUES
    ('11001', 'Laura', 'Gómez', 'RM-10001', NULL),
    ('11002', 'Pedro', 'Ruiz', 'RM-10002', '11001'),
    ('11003', 'Sofía', 'Martínez', 'RM-10003', '11001'),
    ('11004', 'Andrés', 'Vargas', 'RM-10004', NULL);

INSERT INTO medico_telefono (id_medico, telefono) VALUES
    ('11001', '3101110001'),
    ('11002', '3101110002'),
    ('11003', '3101110003'),
    ('11004', '3101110004');

-- M:N médico <-> especialidad (11001 atiende general y pediatría).
INSERT INTO medico_especialidad (id_medico, codigo_especialidad) VALUES
    ('11001', 'MEDGEN'),
    ('11001', 'PEDIA'),
    ('11002', 'PEDIA'),
    ('11003', 'CARDI'),
    ('11004', 'ODO');

-- horario: PK (id_medico, consecutivo); dia 1 = lunes ... 7 = domingo.
INSERT INTO horario (id_medico, consecutivo, dia, hora_inicio, hora_fin) VALUES
    ('11001', 1, 1, '08:00', '12:00'),
    ('11001', 2, 1, '14:00', '18:00'),
    ('11001', 3, 3, '08:00', '12:00'),
    ('11002', 1, 2, '09:00', '13:00'),
    ('11002', 2, 4, '09:00', '13:00'),
    ('11003', 1, 1, '10:00', '16:00'),
    ('11003', 2, 5, '08:00', '12:00'),
    ('11004', 1, 2, '14:00', '18:00');

-- --- Pacientes (relación reflexiva: id_codeudor) ---------------------------
INSERT INTO paciente (identificacion, nombres, apellidos, fecha_nacimiento, calle, barrio, ciudad, categoria, id_codeudor) VALUES
    ('1001', 'Juan', 'Pérez', '1985-04-12', 'Calle 30 #23-10', 'Centro', 'Tuluá', 'AFILIADO', NULL),
    ('1002', 'María', 'López', '1992-09-25', 'Carrera 21 #45-08', 'Simón Bolívar', 'Tuluá', 'PARTICULAR', NULL),
    ('1003', 'Carlos', 'Ramírez', '1978-01-30', 'Calle 44 #10-05', 'La Floresta', 'Tuluá', 'CONVENIO', NULL),
    ('1004', 'Lucía', 'Ramírez', '2015-06-18', 'Calle 44 #10-05', 'La Floresta', 'Tuluá', 'PARTICULAR', '1003');

INSERT INTO paciente_telefono (id_paciente, telefono) VALUES
    ('1001', '3100000001'),
    ('1001', '3200000011'),
    ('1002', '3100000002'),
    ('1003', '3100000003');

-- Entidad débil de paciente: afiliación a EPS (subtipo AFILIADO).
INSERT INTO afiliado (id_paciente, codigo_aseguradora, numero_afiliacion) VALUES
    ('1001', 'ASEG01', 'AF-2026-0001');

-- --- Convenios y descuentos ------------------------------------------------
INSERT INTO convenio (codigo, nit_empresa, fecha_inicio, fecha_fin) VALUES
    ('CONV01', '900123456-1', '2026-01-01', '2026-12-31'),
    ('CONV02', '900987654-2', '2026-03-01', '2026-11-30');

INSERT INTO convenio_beneficio (codigo_convenio, beneficio) VALUES
    ('CONV01', 'Descuento en laboratorio clínico'),
    ('CONV01', 'Cita prioritaria'),
    ('CONV02', 'Bonos de fisioterapia');

-- Descuento por (convenio, tipo de consulta).
INSERT INTO descuento_convenio (codigo_convenio, codigo_tipo, porcentaje) VALUES
    ('CONV01', 'GENERAL', 15.00),
    ('CONV01', 'ESPEC', 20.00),
    ('CONV01', 'URGENCIA', 10.00),
    ('CONV02', 'GENERAL', 8.00);

INSERT INTO paciente_convenio (id_paciente, codigo_convenio, codigo_carnet) VALUES
    ('1003', 'CONV01', 'CAR-0001');

-- --- Consultas (citas) -----------------------------------------------------
-- 'facturada' no existe como estado: se deriva de la existencia de factura.
-- Se usan fechas relativas a CURRENT_DATE para que el demo siempre tenga datos.
INSERT INTO consulta (codigo_consulta, fecha, hora, estado, numero_turno, hora_llegada,
                      descuento_aplicado, costo_aplicado, id_paciente, id_medico, codigo_tipo)
OVERRIDING SYSTEM VALUE VALUES
    (1, CURRENT_DATE, '08:00', 'PROGRAMADA', NULL, NULL, 0, 40000, '1001', '11001', 'GENERAL'),
    (2, CURRENT_DATE, '09:00', 'EN_CURSO', 1, '09:05', 0, 80000, '1002', '11003', 'ESPEC'),
    (3, CURRENT_DATE, '10:00', 'CANCELADA', NULL, NULL, 0, 40000, '1003', '11002', 'GENERAL'),
    (4, DATE '2026-11-18', '11:00', 'FINALIZADA', NULL, '11:02', 15, 40000, '1003', '11001', 'GENERAL'),
    (5, DATE '2026-11-17', '14:30', 'FINALIZADA', 1, '14:35', 0, 55000, '1002', '11004', 'ODONTO'),
    (6, DATE '2026-11-02', '08:00', 'FINALIZADA', NULL, '07:55', 0, 40000, '1001', '11001', 'GENERAL'),
    (7, DATE '2026-11-02', '10:00', 'FINALIZADA', NULL, '09:58', 20, 80000, '1003', '11003', 'ESPEC'),
    (8, DATE '2026-11-24', '09:00', 'CANCELADA', NULL, NULL, 0, 40000, '1004', '11002', 'GENERAL'),
    (9, DATE '2026-12-01', '14:00', 'FINALIZADA', NULL, '13:50', 0, 55000, '1001', '11004', 'ODONTO'),
    (10, DATE '2026-12-07', '15:00', 'CANCELADA', NULL, NULL, 0, 40000, '1002', '11001', 'GENERAL'),
    (11, DATE '2026-12-09', '09:00', 'FINALIZADA', NULL, '08:57', 0, 40000, '1004', '11001', 'GENERAL'),
    (12, DATE '2026-12-11', '08:30', 'FINALIZADA', NULL, '08:25', 0, 80000, '1002', '11003', 'ESPEC');

-- Servicios adicionales cargados a las consultas cerradas.
INSERT INTO cargo (codigo_consulta, consecutivo, codigo_servicio, fecha_hora, cantidad, precio_unitario) VALUES
    (4, 1, 'ECG', TIMESTAMP '2026-11-18 11:30:00', 1, 45000),
    (5, 1, 'RAY', TIMESTAMP '2026-11-17 15:00:00', 1, 60000),
    (5, 2, 'CUR', TIMESTAMP '2026-11-17 15:15:00', 1, 15000),
    (6, 1, 'LAB', TIMESTAMP '2026-11-02 08:30:00', 2, 25000),
    (7, 1, 'ECG', TIMESTAMP '2026-11-02 10:40:00', 1, 45000),
    (7, 2, 'LAB', TIMESTAMP '2026-11-02 10:50:00', 1, 25000),
    (9, 1, 'RAY', TIMESTAMP '2026-12-01 14:40:00', 1, 60000),
    (11, 1, 'CUR', TIMESTAMP '2026-12-09 09:25:00', 1, 15000),
    (11, 2, 'FISI', TIMESTAMP '2026-12-09 09:40:00', 2, 35000),
    (12, 1, 'ECG', TIMESTAMP '2026-12-11 09:10:00', 1, 45000);

-- --- Facturación y cartera -------------------------------------------------
INSERT INTO factura (numero, codigo_consulta, fecha) OVERRIDING SYSTEM VALUE VALUES
    (1, 4, DATE '2026-11-18'),
    (2, 5, DATE '2026-11-17'),
    (3, 6, DATE '2026-11-02'),
    (4, 7, DATE '2026-11-02'),
    (5, 9, DATE '2026-12-01'),
    (6, 11, DATE '2026-12-09'),
    (7, 12, DATE '2026-12-11');

-- Deuda: el paciente de la consulta 5 se retiró sin pagar.
INSERT INTO deuda (numero_factura, fecha_registro, valor, estado) VALUES
    (2, DATE '2026-11-17', 130000, 'PENDIENTE'),
    (7, DATE '2026-12-11', 125000, 'PAGADA');

-- Las PK identity quedaron por detrás de los valores insertados.
SELECT setval(pg_get_serial_sequence('consulta', 'codigo_consulta'),
              GREATEST((SELECT COALESCE(MAX(codigo_consulta), 0) FROM consulta), 1));
SELECT setval(pg_get_serial_sequence('factura', 'numero'),
              GREATEST((SELECT COALESCE(MAX(numero), 0) FROM factura), 1));

COMMIT;
