-- ============================================================================
-- Centro Médico "Salud Vital" - Esquema relacional (PostgreSQL 15+)
-- Universidad del Valle, Sede Tuluá - Bases de Datos
-- ============================================================================
-- Carga limpia (el script esta en una transaccion):
--   psql -h localhost -U postgres -d salud_vital -f salud_vital.sql
-- Datos de prueba:
--   psql -h localhost -U postgres -d salud_vital -f salud_vital_datos.sql
--
-- 21 relaciones organizadas por capas:
--   Catalogos ............. aseguradora, empresa, tipo_consulta, especialidad,
--                           servicio
--   Personas .............. paciente, medico  (con relaciones reflexivas:
--                           paciente.id_codeudor y medico.id_supervisor)
--   Multivaluados ......... paciente_telefono, medico_telefono, empresa_telefono
--   Subtipos de paciente .. afiliado (AFILIADO), paciente_convenio (CONVENIO)
--   Convenios ............. convenio, convenio_beneficio, descuento_convenio
--   Clinica ............... horario (entidad debil de medico), consulta, cargo
--   Facturacion ........... factura, deuda
--
-- Decisiones de diseno defendibles:
--   * Claves primarias naturales (VARCHAR) para catalogos y personas; los
--     codigos son datos de negocio, no secuencias anonimas.
--   * Claves compuestas donde la identidad es relativa al dueno:
--     horario(id_medico, consecutivo), cargo(codigo_consulta, consecutivo),
--     descuento_convenio(codigo_convenio, codigo_tipo) y los multivaluados.
--   * 1FN: los telefonos y beneficios, que admiten varios valores, salen a
--     tablas propias en lugar de repetirse en una columna.
--   * 3FN: el costo vive en tipo_consulta y en servicio; la consulta guarda el
--     costo_aplicado y el descuento_aplicado de ESE dia (snapshot de la
--     transaccion), y la factura no repite importes: se derivan.
--   * Integridad: CHECK para dominios (categoria, estado, porcentajes 0..100,
--     duracion/costo/valor > 0, dias 1..7, vigencia, reflexivas no autorreferidas),
--     UNIQUE para alternative keys (registro_medico, nombre de catalogos,
--     (fecha, numero_turno), factura.codigo_consulta) y ON DELETE implicito
--     RESTRICT para proteger el historico.
-- ============================================================================

BEGIN;
CREATE TABLE aseguradora (
    codigo  VARCHAR(10)  PRIMARY KEY,
    nombre  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE empresa (
    nit     VARCHAR(20)  PRIMARY KEY,
    nombre  VARCHAR(100) NOT NULL
);

CREATE TABLE tipo_consulta (
    codigo            VARCHAR(10)   PRIMARY KEY,
    nombre            VARCHAR(60)   NOT NULL UNIQUE,
    costo             NUMERIC(10,2) NOT NULL CHECK (costo > 0),
    duracion_minutos  SMALLINT      NOT NULL CHECK (duracion_minutos > 0)
);

CREATE TABLE especialidad (
    codigo  VARCHAR(10) PRIMARY KEY,
    nombre  VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE servicio (
    codigo  VARCHAR(10)   PRIMARY KEY,
    nombre  VARCHAR(100)  NOT NULL UNIQUE,
    costo   NUMERIC(10,2) NOT NULL CHECK (costo > 0)
);

CREATE TABLE paciente (
    identificacion    VARCHAR(20)  PRIMARY KEY,
    nombres           VARCHAR(80)  NOT NULL,
    apellidos         VARCHAR(80)  NOT NULL,
    fecha_nacimiento  DATE         NOT NULL,
    calle             VARCHAR(100) NOT NULL,
    barrio            VARCHAR(60)  NOT NULL,
    ciudad            VARCHAR(60)  NOT NULL,
    categoria         VARCHAR(10)  NOT NULL
        CHECK (categoria IN ('AFILIADO', 'PARTICULAR', 'CONVENIO')),
    id_codeudor       VARCHAR(20)  NULL
        REFERENCES paciente (identificacion),
    CONSTRAINT ck_paciente_codeudor CHECK (id_codeudor <> identificacion)
);

CREATE TABLE medico (
    identificacion   VARCHAR(20) PRIMARY KEY,
    nombres          VARCHAR(80) NOT NULL,
    apellidos        VARCHAR(80) NOT NULL,
    registro_medico  VARCHAR(30) NOT NULL UNIQUE,
    id_supervisor    VARCHAR(20) NULL
        REFERENCES medico (identificacion),
    CONSTRAINT ck_medico_supervisor CHECK (id_supervisor <> identificacion)
);

CREATE TABLE empresa_telefono (
    nit       VARCHAR(20) NOT NULL REFERENCES empresa (nit),
    telefono  VARCHAR(15) NOT NULL,
    PRIMARY KEY (nit, telefono)
);

CREATE TABLE convenio (
    codigo        VARCHAR(10) PRIMARY KEY,
    nit_empresa   VARCHAR(20) NOT NULL REFERENCES empresa (nit),
    fecha_inicio  DATE        NOT NULL,
    fecha_fin     DATE        NOT NULL,
    CONSTRAINT ck_convenio_fechas CHECK (fecha_fin >= fecha_inicio)
);

CREATE TABLE paciente_telefono (
    id_paciente  VARCHAR(20) NOT NULL REFERENCES paciente (identificacion),
    telefono     VARCHAR(15) NOT NULL,
    PRIMARY KEY (id_paciente, telefono)
);

CREATE TABLE afiliado (
    id_paciente         VARCHAR(20) PRIMARY KEY
        REFERENCES paciente (identificacion),
    codigo_aseguradora  VARCHAR(10) NOT NULL REFERENCES aseguradora (codigo),
    numero_afiliacion   VARCHAR(30) NOT NULL,
    UNIQUE (codigo_aseguradora, numero_afiliacion)
);

CREATE TABLE medico_telefono (
    id_medico  VARCHAR(20) NOT NULL REFERENCES medico (identificacion),
    telefono   VARCHAR(15) NOT NULL,
    PRIMARY KEY (id_medico, telefono)
);

CREATE TABLE medico_especialidad (
    id_medico            VARCHAR(20) NOT NULL REFERENCES medico (identificacion),
    codigo_especialidad  VARCHAR(10) NOT NULL REFERENCES especialidad (codigo),
    PRIMARY KEY (id_medico, codigo_especialidad)
);

CREATE TABLE horario (
    id_medico    VARCHAR(20) NOT NULL REFERENCES medico (identificacion),
    consecutivo  SMALLINT    NOT NULL,
    dia          SMALLINT    NOT NULL CHECK (dia BETWEEN 1 AND 7),
    hora_inicio  TIME        NOT NULL,
    hora_fin     TIME        NOT NULL,
    PRIMARY KEY (id_medico, consecutivo),
    UNIQUE (id_medico, dia, hora_inicio),
    UNIQUE (id_medico, dia, hora_fin),
    CONSTRAINT ck_horario_horas CHECK (hora_fin > hora_inicio)
);

CREATE TABLE convenio_beneficio (
    codigo_convenio  VARCHAR(10)  NOT NULL REFERENCES convenio (codigo),
    beneficio        VARCHAR(150) NOT NULL,
    PRIMARY KEY (codigo_convenio, beneficio)
);

CREATE TABLE descuento_convenio (
    codigo_convenio  VARCHAR(10)  NOT NULL REFERENCES convenio (codigo),
    codigo_tipo      VARCHAR(10)  NOT NULL REFERENCES tipo_consulta (codigo),
    porcentaje       NUMERIC(5,2) NOT NULL CHECK (porcentaje BETWEEN 0 AND 100),
    PRIMARY KEY (codigo_convenio, codigo_tipo)
);

CREATE TABLE paciente_convenio (
    id_paciente      VARCHAR(20) PRIMARY KEY
        REFERENCES paciente (identificacion),
    codigo_convenio  VARCHAR(10) NOT NULL REFERENCES convenio (codigo),
    codigo_carnet    VARCHAR(30) NOT NULL,
    UNIQUE (codigo_convenio, codigo_carnet)
);

CREATE TABLE consulta (
    codigo_consulta      INTEGER       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fecha                DATE          NOT NULL,
    hora                 TIME          NOT NULL,
    estado               VARCHAR(12)   NOT NULL
        CHECK (estado IN ('PROGRAMADA', 'EN_CURSO', 'FINALIZADA', 'CANCELADA')),
    numero_turno         SMALLINT      NULL,
    hora_llegada         TIME          NULL,
    descuento_aplicado   NUMERIC(5,2)  NOT NULL
        CHECK (descuento_aplicado BETWEEN 0 AND 100),
    costo_aplicado       NUMERIC(10,2) NOT NULL CHECK (costo_aplicado > 0),
    id_paciente          VARCHAR(20)   NOT NULL REFERENCES paciente (identificacion),
    id_medico            VARCHAR(20)   NOT NULL REFERENCES medico (identificacion),
    codigo_tipo          VARCHAR(10)   NOT NULL REFERENCES tipo_consulta (codigo),
    UNIQUE (fecha, numero_turno)
);

CREATE TABLE cargo (
    codigo_consulta  INTEGER       NOT NULL REFERENCES consulta (codigo_consulta),
    consecutivo      SMALLINT      NOT NULL,
    codigo_servicio  VARCHAR(10)   NOT NULL REFERENCES servicio (codigo),
    fecha_hora       TIMESTAMP     NOT NULL,
    cantidad         SMALLINT      NOT NULL CHECK (cantidad > 0),
    precio_unitario  NUMERIC(10,2) NOT NULL CHECK (precio_unitario > 0),
    PRIMARY KEY (codigo_consulta, consecutivo)
);

CREATE TABLE factura (
    numero           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo_consulta  INTEGER NOT NULL UNIQUE
        REFERENCES consulta (codigo_consulta),
    fecha            DATE    NOT NULL
);

CREATE TABLE deuda (
    numero_factura  INTEGER       PRIMARY KEY REFERENCES factura (numero),
    fecha_registro  DATE          NOT NULL,
    valor           NUMERIC(10,2) NOT NULL CHECK (valor > 0),
    estado          VARCHAR(10)   NOT NULL
        CHECK (estado IN ('PENDIENTE', 'PAGADA'))
);
COMMIT;