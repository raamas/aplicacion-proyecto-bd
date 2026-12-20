-- ============================================================================
-- Centro Médico "Salud Vital" — esquema relacional PostgreSQL 15+
-- ============================================================================
-- Script de inicialización LIMPIA: se puede ejecutar las veces que se necesite.
--   psql -h localhost -U postgres -d salud_vital -f sql/schema.sql
--
-- Contiene:
--   1) DDL (CREATE TABLE / CHECK / UNIQUE / FK / índices)
--   2) Datos de prueba equivalentes a app/repositories_memory/store.py
--   3) Ajuste de las secuencias para que los INSERT sin id no colisionen
--
-- No se usa ORM: todas las restricciones se declaran aquí en SQL puro.
-- Normalización aplicada (detalle completo en README/MODELS.MD):
--   1FN: un valor atómico por celda; los multitvaluados (ej. servicios de una
--        consulta) se separan en CARGOS.
--   2FN: las claves son de una sola columna (ID), por lo que no hay
--        dependencias parciales.
--   3FN: los atributos descriptivos viven en su propio catálogo y se referencian
--        por FK (especialidad, aseguradora, servicio, paciente, cita, ...).
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 0) Reinicio controlado del esquema
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS deudas CASCADE;
DROP TABLE IF EXISTS cargos CASCADE;
DROP TABLE IF EXISTS facturas CASCADE;
DROP TABLE IF EXISTS citas CASCADE;
DROP TABLE IF EXISTS horarios CASCADE;
DROP TABLE IF EXISTS tarifas CASCADE;
DROP TABLE IF EXISTS pacientes CASCADE;
DROP TABLE IF EXISTS medicos CASCADE;
DROP TABLE IF EXISTS convenios CASCADE;
DROP TABLE IF EXISTS descuentos CASCADE;
DROP TABLE IF EXISTS servicios CASCADE;
DROP TABLE IF EXISTS aseguradoras CASCADE;
DROP TABLE IF EXISTS especialidades CASCADE;

-- ---------------------------------------------------------------------------
-- 1) Catálogos base (3FN: la descripción no se repite en las tablas que las usan)
-- ---------------------------------------------------------------------------
CREATE TABLE especialidades (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(120)  NOT NULL UNIQUE,
    descripcion TEXT,
    activa      BOOLEAN       NOT NULL DEFAULT TRUE
);

CREATE TABLE aseguradoras (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(120)  NOT NULL UNIQUE,
    telefono VARCHAR(30),
    activa  BOOLEAN       NOT NULL DEFAULT TRUE
);

-- Convenio = relación entre aseguradora y un beneficio comercial.
-- ON DELETE SET NULL conserva el histórico aunque se retire la aseguradora.
CREATE TABLE convenios (
    id                    SERIAL PRIMARY KEY,
    nombre                VARCHAR(120) NOT NULL,
    aseguradora_id        INTEGER REFERENCES aseguradoras(id) ON DELETE SET NULL,
    descuento_porcentaje  NUMERIC(5,2) NOT NULL DEFAULT 0
                          CHECK (descuento_porcentaje BETWEEN 0 AND 100),
    condiciones           TEXT,
    activo                BOOLEAN NOT NULL DEFAULT TRUE
);

-- Beneficios generales por categoría de paciente.
CREATE TABLE descuentos (
    id                  SERIAL PRIMARY KEY,
    nombre              VARCHAR(120) NOT NULL,
    porcentaje          NUMERIC(5,2) NOT NULL DEFAULT 0
                        CHECK (porcentaje BETWEEN 0 AND 100),
    categoria_aplicable VARCHAR(20)  NOT NULL
                        CHECK (categoria_aplicable IN ('afiliado', 'particular', 'convenio')),
    activo              BOOLEAN NOT NULL DEFAULT TRUE
);

-- Servicios adicionales (laboratorio, rayos X, fisioterapia, ...).
CREATE TABLE servicios (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(120) NOT NULL UNIQUE,
    costo   NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (costo >= 0),
    activo  BOOLEAN NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------------------
-- 2) Personas/roles y su jerarquía implícita
-- ---------------------------------------------------------------------------
CREATE TABLE medicos (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(80) NOT NULL,
    apellido        VARCHAR(80) NOT NULL,
    especialidad_id INTEGER REFERENCES especialidades(id) ON DELETE SET NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE
);

-- Entidad débil de MEDICOS: un horario no existe sin su médico.
-- dia_semana: 0 = lunes ... 6 = domingo (mismo criterio que datetime.weekday()).
CREATE TABLE horarios (
    id          SERIAL PRIMARY KEY,
    medico_id   INTEGER NOT NULL REFERENCES medicos(id) ON DELETE CASCADE,
    dia_semana  SMALLINT NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    hora_inicio TIME NOT NULL,
    hora_fin    TIME NOT NULL,
    CHECK (hora_fin > hora_inicio),
    UNIQUE (medico_id, dia_semana, hora_inicio, hora_fin)
);

CREATE TABLE pacientes (
    id              SERIAL PRIMARY KEY,
    identificacion  VARCHAR(40) NOT NULL UNIQUE,
    nombre          VARCHAR(80) NOT NULL,
    apellido        VARCHAR(80) NOT NULL,
    telefono        VARCHAR(30),
    correo          VARCHAR(120),
    categoria       VARCHAR(20) NOT NULL DEFAULT 'particular'
                    CHECK (categoria IN ('afiliado', 'particular', 'convenio')),
    aseguradora_id  INTEGER REFERENCES aseguradoras(id) ON DELETE SET NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE
);

-- Tarifa por (tipo de consulta, categoría): evita repetir el costo en cada cita.
CREATE TABLE tarifas (
    id                  SERIAL PRIMARY KEY,
    tipo_consulta       VARCHAR(40) NOT NULL,
    categoria_paciente  VARCHAR(20) NOT NULL
                        CHECK (categoria_paciente IN ('afiliado', 'particular', 'convenio')),
    costo               NUMERIC(14,2) NOT NULL CHECK (costo >= 0),
    descripcion         TEXT,
    UNIQUE (tipo_consulta, categoria_paciente)
);

-- ---------------------------------------------------------------------------
-- 3) Transacciones operativas
-- ---------------------------------------------------------------------------
CREATE TABLE citas (
    id                  SERIAL PRIMARY KEY,
    paciente_id         INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE RESTRICT,
    medico_id           INTEGER NOT NULL REFERENCES medicos(id)  ON DELETE RESTRICT,
    fecha               DATE NOT NULL,
    hora                TIME NOT NULL,
    tipo_consulta       VARCHAR(40) NOT NULL,
    estado              VARCHAR(20) NOT NULL DEFAULT 'agendada'
                        CHECK (estado IN ('agendada', 'en_curso', 'cancelada',
                                          'atendida', 'facturada')),
    motivo              TEXT,
    es_turno            BOOLEAN NOT NULL DEFAULT FALSE,
    motivo_cancelacion  TEXT
);

CREATE TABLE facturas (
    id                    SERIAL PRIMARY KEY,
    cita_id               INTEGER NOT NULL UNIQUE REFERENCES citas(id) ON DELETE RESTRICT,
    paciente_id           INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE RESTRICT,
    fecha                 DATE NOT NULL,
    subtotal              NUMERIC(14,2) NOT NULL DEFAULT 0,
    descuento_porcentaje  NUMERIC(5,2) NOT NULL DEFAULT 0
                          CHECK (descuento_porcentaje BETWEEN 0 AND 100),
    descuento_valor       NUMERIC(14,2) NOT NULL DEFAULT 0,
    total                 NUMERIC(14,2) NOT NULL DEFAULT 0,
    estado                VARCHAR(20) NOT NULL DEFAULT 'emitida'
                          CHECK (estado IN ('emitida', 'pagada', 'anulada'))
);

-- Detalle de la factura: modelo 3FN de la relación M:N cita <-> servicio.
CREATE TABLE cargos (
    id              SERIAL PRIMARY KEY,
    cita_id         INTEGER NOT NULL REFERENCES citas(id) ON DELETE CASCADE,
    servicio_id     INTEGER NOT NULL REFERENCES servicios(id) ON DELETE RESTRICT,
    cantidad        INTEGER NOT NULL DEFAULT 1 CHECK (cantidad > 0),
    precio_unitario NUMERIC(14,2) NOT NULL CHECK (precio_unitario >= 0)
);

CREATE TABLE deudas (
    id          SERIAL PRIMARY KEY,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE RESTRICT,
    factura_id  INTEGER REFERENCES facturas(id) ON DELETE SET NULL,
    monto       NUMERIC(14,2) NOT NULL CHECK (monto > 0),
    estado      VARCHAR(20) NOT NULL DEFAULT 'pendiente'
                CHECK (estado IN ('pendiente', 'pagada', 'condonada')),
    fecha       DATE NOT NULL DEFAULT CURRENT_DATE
);

-- ---------------------------------------------------------------------------
-- 4) Índices para los filtros más usados por la aplicación y los reportes
-- ---------------------------------------------------------------------------
CREATE INDEX idx_medicos_especialidad   ON medicos(especialidad_id);
CREATE INDEX idx_horarios_medico_dia    ON horarios(medico_id, dia_semana);
CREATE INDEX idx_pacientes_categoria    ON pacientes(categoria);
CREATE INDEX idx_citas_fecha            ON citas(fecha);
CREATE INDEX idx_citas_estado           ON citas(estado);
CREATE INDEX idx_citas_paciente_fecha   ON citas(paciente_id, fecha);
CREATE INDEX idx_citas_medico_fecha     ON citas(medico_id, fecha);
-- Integridad de agenda: un médico no puede tener dos citas ACTIVAS a la misma
-- hora. Las canceladas se excluyen para permitir reagendar ese espacio.
CREATE UNIQUE INDEX uq_citas_medico_fecha_hora_activas
    ON citas(medico_id, fecha, hora) WHERE estado <> 'cancelada';
CREATE INDEX idx_facturas_paciente      ON facturas(paciente_id);
CREATE INDEX idx_cargos_cita            ON cargos(cita_id);
CREATE INDEX idx_cargos_servicio        ON cargos(servicio_id);
CREATE INDEX idx_deudas_paciente        ON deudas(paciente_id);

-- ---------------------------------------------------------------------------
-- 5) Datos de prueba (equivalentes a app/repositories_memory/store.py)
-- ---------------------------------------------------------------------------
INSERT INTO especialidades (id, nombre, descripcion, activa) VALUES
    (1, 'Medicina General', 'Atención primaria', TRUE),
    (2, 'Pediatría', 'Atención infantil', TRUE),
    (3, 'Cardiología', 'Corazón y sistema circulatorio', TRUE),
    (4, 'Dermatología', 'Piel', TRUE);

INSERT INTO aseguradoras (id, nombre, telefono, activa) VALUES
    (1, 'SaludTotal EPS', '3001112233', TRUE),
    (2, 'VidaSana Seguros', '3004445566', TRUE);

INSERT INTO convenios (id, nombre, aseguradora_id, descuento_porcentaje, condiciones, activo) VALUES
    (1, 'Convenio Empresas ABC', 1, 15, 'Empleados activos', TRUE);

INSERT INTO descuentos (id, nombre, porcentaje, categoria_aplicable, activo) VALUES
    (1, 'Adulto mayor', 10, 'particular', TRUE),
    (2, 'Promoción afiliado', 5, 'afiliado', TRUE);

INSERT INTO servicios (id, nombre, costo, activo) VALUES
    (1, 'Laboratorio clínico', 25000, TRUE),
    (2, 'Radiografía', 60000, TRUE),
    (3, 'Electrocardiograma', 45000, TRUE),
    (4, 'Curación', 15000, TRUE);

INSERT INTO medicos (id, nombre, apellido, especialidad_id, activo) VALUES
    (1, 'Laura', 'Gómez', 1, TRUE),
    (2, 'Pedro', 'Ruiz', 2, TRUE),
    (3, 'Sofía', 'Martínez', 3, TRUE);

INSERT INTO horarios (id, medico_id, dia_semana, hora_inicio, hora_fin) VALUES
    (1, 1, 0, '08:00', '12:00'),
    (2, 1, 2, '14:00', '18:00'),
    (3, 2, 1, '09:00', '13:00'),
    (4, 2, 3, '09:00', '13:00'),
    (5, 3, 0, '10:00', '16:00'),
    (6, 3, 4, '08:00', '12:00');

INSERT INTO pacientes (id, identificacion, nombre, apellido, telefono, correo, categoria, aseguradora_id, activo) VALUES
    (1, '1001', 'Juan', 'Pérez', '3100000001', 'juan@example.com', 'afiliado', 1, TRUE),
    (2, '1002', 'María', 'López', '3100000002', 'maria@example.com', 'particular', NULL, TRUE),
    (3, '1003', 'Carlos', 'Ramírez', '3100000003', 'carlos@example.com', 'convenio', 1, TRUE);

INSERT INTO tarifas (id, tipo_consulta, categoria_paciente, costo, descripcion) VALUES
    (1, 'General', 'afiliado', 20000, 'Consulta general afiliado'),
    (2, 'General', 'particular', 50000, 'Consulta general particular'),
    (3, 'General', 'convenio', 30000, 'Consulta general convenio'),
    (4, 'Especialista', 'particular', 90000, 'Consulta especialista particular');

INSERT INTO citas (id, paciente_id, medico_id, fecha, hora, tipo_consulta, estado, motivo, es_turno) VALUES
    (1, 1, 1, CURRENT_DATE,            '08:00', 'General',     'agendada',  'Control',                 FALSE),
    (2, 2, 2, CURRENT_DATE,            '09:00', 'General',     'atendida',  'Valoración',              FALSE),
    (3, 3, 3, CURRENT_DATE,            '10:00', 'Especialista', 'cancelada', 'Dolor de pecho',          FALSE),
    (4, 1, 3, DATE '2026-04-10',       '10:00', 'Especialista', 'agendada',  'Control cardiología',     FALSE),
    (5, 2, 1, DATE '2026-03-15',       '09:00', 'General',     'facturada', 'Chequeo',                 FALSE);

INSERT INTO facturas (id, cita_id, paciente_id, fecha, subtotal, descuento_porcentaje, descuento_valor, total, estado) VALUES
    (1, 5, 2, DATE '2026-03-15', 75000, 0, 0, 75000, 'pagada');

INSERT INTO cargos (id, cita_id, servicio_id, cantidad, precio_unitario) VALUES
    (1, 5, 1, 1, 25000),
    (2, 2, 4, 1, 15000);

INSERT INTO deudas (id, paciente_id, factura_id, monto, estado, fecha) VALUES
    (1, 3, NULL, 30000, 'pendiente', DATE '2026-03-20');

-- Como los id se insertaron explícitamente, la secuencia SERIAL queda atrás.
-- Sin este paso, el siguiente INSERT sin id colisionaría con id=1.
SELECT setval(pg_get_serial_sequence('especialidades', 'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM especialidades), 1));
SELECT setval(pg_get_serial_sequence('aseguradoras',   'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM aseguradoras), 1));
SELECT setval(pg_get_serial_sequence('convenios',      'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM convenios), 1));
SELECT setval(pg_get_serial_sequence('descuentos',     'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM descuentos), 1));
SELECT setval(pg_get_serial_sequence('servicios',      'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM servicios), 1));
SELECT setval(pg_get_serial_sequence('medicos',        'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM medicos), 1));
SELECT setval(pg_get_serial_sequence('horarios',       'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM horarios), 1));
SELECT setval(pg_get_serial_sequence('pacientes',      'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM pacientes), 1));
SELECT setval(pg_get_serial_sequence('tarifas',        'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM tarifas), 1));
SELECT setval(pg_get_serial_sequence('citas',          'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM citas), 1));
SELECT setval(pg_get_serial_sequence('facturas',       'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM facturas), 1));
SELECT setval(pg_get_serial_sequence('cargos',         'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM cargos), 1));
SELECT setval(pg_get_serial_sequence('deudas',         'id'), GREATEST((SELECT COALESCE(MAX(id), 0) FROM deudas), 1));
