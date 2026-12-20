"""Repositorio de medicos y horarios (SQL explicito, esquema salud_vital.sql).

Tablas que interviene:
  - medico               (PK = identificacion; id_supervisor = reflexiva)
  - medico_telefono      (multivaluado)
  - medico_especialidad  (M:N medico <-> especialidad)
  - horario              (entidad debil de medico; PK compuesta id_medico+consecutivo)

Decisiones de diseno:
  - `identificacion` es PK y no se modifica en los UPDATE.
  - Un medico puede tener varias especialidades (M:N); para la UI se expone
    `especialidad_id` (la primera por codigo) y ademas la lista completa.
  - `eliminar_medico` es TRANSACCIONAL: si el medico tiene consultas, la BD
    rechaza el borrado (FK RESTRICT) y no se pierde ningun dato. Antes, al
    ejecutarse cada DELETE en su propia transaccion, se borraban telefonos,
    especialidades y horarios y el ultimo paso fallaba.
  - `horario.id` es compuesto "id_medico:consecutivo" porque la PK es compuesta.
"""

import psycopg2

from app.repositories._helpers import (
    consultar_todos,
    consultar_uno,
    ejecutar,
    transaccion,
    consultar_uno_en,
    ejecutar_en,
)

# El medico se proyecta junto a su especialidad principal y su telefono
# principal, manteniendo ademas las listas completas (M:N y multivaluados).
_BASE_MEDICO = """
    SELECT
        m.identificacion AS id,
        m.identificacion,
        m.nombres,
        m.apellidos,
        m.nombres AS nombre,
        m.apellidos AS apellido,
        m.registro_medico,
        m.id_supervisor,
        (sup.nombres || ' ' || sup.apellidos) AS supervisor_nombre,
        (SELECT me.codigo_especialidad
             FROM medico_especialidad me
            WHERE me.id_medico = m.identificacion
            ORDER BY me.codigo_especialidad
            LIMIT 1) AS especialidad_id,
        (SELECT e.nombre
             FROM medico_especialidad me
             JOIN especialidad e ON e.codigo = me.codigo_especialidad
            WHERE me.id_medico = m.identificacion
            ORDER BY me.codigo_especialidad
            LIMIT 1) AS especialidad_nombre,
        ARRAY(SELECT e.nombre
                FROM medico_especialidad me
                JOIN especialidad e ON e.codigo = me.codigo_especialidad
               WHERE me.id_medico = m.identificacion
               ORDER BY e.nombre) AS especialidades,
        ARRAY(SELECT me.codigo_especialidad
                FROM medico_especialidad me
               WHERE me.id_medico = m.identificacion
               ORDER BY me.codigo_especialidad) AS especialidades_codigos,
        (SELECT mt.telefono
             FROM medico_telefono mt
            WHERE mt.id_medico = m.identificacion
            ORDER BY mt.telefono
            LIMIT 1) AS telefono,
        ARRAY(SELECT mt.telefono
                FROM medico_telefono mt
               WHERE mt.id_medico = m.identificacion
               ORDER BY mt.telefono) AS telefonos
    FROM medico m
    LEFT JOIN medico sup ON sup.identificacion = m.id_supervisor
"""

_BASE_HORARIO = """
    SELECT
        (h.id_medico || ':' || h.consecutivo::text) AS id,
        h.id_medico AS medico_id,
        (m.nombres || ' ' || m.apellidos) AS medico_nombre,
        h.dia - 1 AS dia_semana,
        h.dia,
        h.hora_inicio,
        h.hora_fin,
        h.consecutivo
    FROM horario h
    JOIN medico m ON m.identificacion = h.id_medico
"""


def _partes_horario_id(horario_id):
    """Parsea la clave compuesta "id_medico:consecutivo"."""
    if horario_id is None:
        return None, None
    texto = str(horario_id)
    if ":" not in texto:
        return None, None
    medico, consecutivo = texto.split(":", 1)
    try:
        return medico, int(consecutivo)
    except ValueError:
        return None, None


def _lista_especialidades(data):
    """Codigos de especialidad a guardar (acepta una o varias)."""
    codigos = data.get("especialidades")
    if codigos is None:
        codigos = [data.get("especialidad_id")]
    resultado = []
    for c in codigos or []:
        c = str(c or "").strip()
        if c and c not in resultado:
            resultado.append(c)
    return resultado


def listar_medicos():
    """Retorna todos los medicos con su(s) especialidad(es)."""
    return consultar_todos(_BASE_MEDICO + " ORDER BY m.apellidos, m.nombres")


def obtener_medico(medico_id):
    """Obtiene un medico por su identificacion (PK)."""
    return consultar_uno(_BASE_MEDICO + " WHERE m.identificacion = %s", (str(medico_id),))


def crear_medico(data):
    """Crea un medico con sus especialidades y telefonos en una transaccion.

    Returns:
        dict | None: None si falta la identificacion o viola una restriccion
        (registro_medico duplicado, supervisor inexistente, etc.).
    """
    identificacion = str(data.get("identificacion") or "").strip()
    if not identificacion:
        # La PK es un dato de negocio (documento del medico): no se inventa.
        return None
    nombres = str(data.get("nombres") or data.get("nombre") or "").strip()
    apellidos = str(data.get("apellidos") or data.get("apellido") or "").strip()
    registro = str(data.get("registro_medico") or ("RM-" + identificacion)).strip()
    id_supervisor = str(data.get("id_supervisor") or "").strip() or None
    especialidades = _lista_especialidades(data)
    telefonos = [str(t).strip()[:15] for t in (data.get("telefonos") or ([data["telefono"]] if data.get("telefono") else [])) if str(t or "").strip()]

    try:
        with transaccion() as conn:
            consultar_uno_en(
                conn,
                """
                INSERT INTO medico
                    (identificacion, nombres, apellidos, registro_medico, id_supervisor)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING identificacion
                """,
                (identificacion, nombres, apellidos, registro, id_supervisor),
            )
            for codigo in especialidades:
                ejecutar_en(
                    conn,
                    """
                    INSERT INTO medico_especialidad (id_medico, codigo_especialidad)
                    VALUES (%s, %s)
                    ON CONFLICT (id_medico, codigo_especialidad) DO NOTHING
                    """,
                    (identificacion, codigo),
                )
            for telefono in telefonos:
                ejecutar_en(
                    conn,
                    """
                    INSERT INTO medico_telefono (id_medico, telefono)
                    VALUES (%s, %s)
                    ON CONFLICT (id_medico, telefono) DO NOTHING
                    """,
                    (identificacion, telefono),
                )
    except psycopg2.IntegrityError:
        return None
    return obtener_medico(identificacion)


def actualizar_medico(medico_id, data):
    """Actualiza un medico; sincroniza especialidades y telefonos si vinieron.

    Returns:
        dict | None: None si no existe o si viola una restriccion.
    """
    identificacion = str(medico_id).strip()
    actual = obtener_medico(identificacion)
    if not actual:
        return None

    registro = str(data.get("registro_medico") or actual.get("registro_medico") or "").strip()
    id_supervisor = (
        str(data.get("id_supervisor") or "").strip() or None
        if "id_supervisor" in data else actual.get("id_supervisor")
    )
    if id_supervisor == identificacion:
        # ck_medico_supervisor: nadie puede supervisarse a si mismo.
        return None

    try:
        with transaccion() as conn:
            ejecutar_en(
                conn,
                """
                UPDATE medico
                   SET nombres = %s,
                       apellidos = %s,
                       registro_medico = %s,
                       id_supervisor = %s
                 WHERE identificacion = %s
                """,
                (
                    str(data.get("nombres") or data.get("nombre") or actual.get("nombres") or "").strip(),
                    str(data.get("apellidos") or data.get("apellido") or actual.get("apellidos") or "").strip(),
                    registro,
                    id_supervisor,
                    identificacion,
                ),
            )
            if "especialidades" in data or "especialidad_id" in data:
                nuevas = _lista_especialidades(data)
                if nuevas:
                    ejecutar_en(
                        conn,
                        "DELETE FROM medico_especialidad WHERE id_medico = %s",
                        (identificacion,),
                    )
                    for codigo in nuevas:
                        ejecutar_en(
                            conn,
                            """
                            INSERT INTO medico_especialidad (id_medico, codigo_especialidad)
                            VALUES (%s, %s)
                            ON CONFLICT (id_medico, codigo_especialidad) DO NOTHING
                            """,
                            (identificacion, codigo),
                        )
            if "telefonos" in data or "telefono" in data:
                ejecutar_en(
                    conn, "DELETE FROM medico_telefono WHERE id_medico = %s", (identificacion,)
                )
                telefonos = data.get("telefonos") or (
                    [data["telefono"]] if data.get("telefono") else []
                )
                for telefono in telefonos:
                    telefono = str(telefono or "").strip()[:15]
                    if not telefono:
                        continue
                    ejecutar_en(
                        conn,
                        """
                        INSERT INTO medico_telefono (id_medico, telefono)
                        VALUES (%s, %s)
                        ON CONFLICT (id_medico, telefono) DO NOTHING
                        """,
                        (identificacion, telefono),
                    )
    except psycopg2.IntegrityError:
        return None
    return obtener_medico(identificacion)


def eliminar_medico(medico_id):
    """Elimina medico y sus dependencias dentro de UNA transaccion.

    Si el medico tiene consultas la FK RESTRICT aborta todo y no se pierde
    informacion (antes se borraban telefonos/especialidades/horarios y el
    ultimo DELETE fallaba dejando el medico sin datos).

    Returns:
        bool: True si se elimino; False si no existia o tiene historial.
    """
    identificacion = str(medico_id).strip()
    try:
        with transaccion() as conn:
            # Solo se puede borrar si no hay consultas que lo referencien.
            ocupado = consultar_uno_en(
                conn,
                """
                SELECT 1 AS existe
                  FROM consulta
                 WHERE id_medico = %s
                 LIMIT 1
                """,
                (identificacion,),
            )
            if ocupado:
                return False
            ejecutar_en(conn, "DELETE FROM horario WHERE id_medico = %s", (identificacion,))
            ejecutar_en(conn, "DELETE FROM medico_telefono WHERE id_medico = %s", (identificacion,))
            ejecutar_en(conn, "DELETE FROM medico_especialidad WHERE id_medico = %s", (identificacion,))
            # Otros medicos que lo supervisaban quedan sin supervisor.
            ejecutar_en(
                conn,
                "UPDATE medico SET id_supervisor = NULL WHERE id_supervisor = %s",
                (identificacion,),
            )
            return ejecutar_en(
                conn, "DELETE FROM medico WHERE identificacion = %s", (identificacion,)
            ) > 0
    except psycopg2.IntegrityError:
        return False


def listar_medicos_por_especialidad(especialidad_id):
    """Lista medicos que atienden una especialidad (consulta M:N)."""
    return consultar_todos(
        """
        SELECT
            m.identificacion AS id,
            m.identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            m.registro_medico,
            me.codigo_especialidad AS especialidad_id,
            e.nombre AS especialidad_nombre
        FROM medico m
        JOIN medico_especialidad me ON me.id_medico = m.identificacion
        JOIN especialidad e ON e.codigo = me.codigo_especialidad
        WHERE me.codigo_especialidad = %s
        ORDER BY m.apellidos, m.nombres
        """,
        (str(especialidad_id),),
    )


def listar_disponibles(especialidad_id, fecha, hora):
    """Medicos que atienden la especialidad y tienen espacio libre.

    Requisitos (los tres resueltos por la BD):
      1. Pertenece a la especialidad (medico_especialidad).
      2. Tiene un horario que cubre ese dia y hora. `dia` es 1=lunes..7=domingo,
         igual que EXTRACT(ISODOW FROM fecha), asi que no hay que convertir.
      3. Ninguna consulta activa suya cubre esa hora segun la duracion del
         tipo de consulta (CANCELADA no cuenta).
    """
    return consultar_todos(
        """
        SELECT
            m.identificacion AS id,
            m.identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            m.registro_medico,
            e.codigo AS especialidad_id,
            e.nombre AS especialidad_nombre
        FROM medico m
        JOIN medico_especialidad me ON me.id_medico = m.identificacion
        JOIN especialidad e ON e.codigo = me.codigo_especialidad
        WHERE e.codigo = %s
          AND EXISTS (
                SELECT 1
                  FROM horario h
                 WHERE h.id_medico = m.identificacion
                   AND h.dia = EXTRACT(ISODOW FROM %s::date)::int
                   AND h.hora_inicio <= %s::time
                   AND %s::time < h.hora_fin
          )
          AND NOT EXISTS (
                SELECT 1
                  FROM consulta c
                  JOIN tipo_consulta tc ON tc.codigo = c.codigo_tipo
                 WHERE c.id_medico = m.identificacion
                   AND c.fecha = %s::date
                   AND c.estado <> 'CANCELADA'
                   AND c.hora <= %s::time
                   AND %s::time < c.hora + make_interval(mins => tc.duracion_minutos)
          )
        ORDER BY m.apellidos, m.nombres
        """,
        (str(especialidad_id), fecha, hora, hora, fecha, hora, hora),
    )


def medico_atiende(medico_id, fecha, hora, tipo_consulta):
    fila = consultar_uno(
        """
        SELECT 1 AS existe
          FROM horario h
          JOIN tipo_consulta tc
            ON tc.codigo = %s OR LOWER(tc.nombre) = LOWER(%s)
         WHERE h.id_medico = %s
           AND h.dia = EXTRACT(ISODOW FROM %s::date)::int
           AND h.hora_inicio <= %s::time
           AND %s::time + make_interval(mins => tc.duracion_minutos) <= h.hora_fin
           AND %s::time < %s::time + make_interval(mins => tc.duracion_minutos)
         LIMIT 1
        """,
        (
            str(tipo_consulta), str(tipo_consulta), str(medico_id),
            fecha, hora, hora, hora, hora,
        ),
    )
    return bool(fila)


def existe_cruce_horario(medico_id, dia, hora_inicio, hora_fin, excluir_horario_id=None):
    excluir_medico, excluir_consecutivo = _partes_horario_id(excluir_horario_id)
    fila = consultar_uno(
        """
        SELECT 1 AS existe
          FROM horario h
         WHERE h.id_medico = %s
           AND h.dia = %s
           AND h.hora_inicio < %s::time
           AND %s::time < h.hora_fin
           AND NOT (h.id_medico = %s AND h.consecutivo = %s)
         LIMIT 1
        """,
        (
            str(medico_id), int(dia), hora_fin, hora_inicio,
            excluir_medico or "", excluir_consecutivo or 0,
        ),
    )
    return bool(fila)


def listar_horarios(medico_id=None):
    """Lista horarios, opcionalmente filtrados por medico."""
    if medico_id is None or str(medico_id).strip() == "":
        return consultar_todos(_BASE_HORARIO + " ORDER BY m.apellidos, m.nombres, h.dia, h.hora_inicio")
    return consultar_todos(
        _BASE_HORARIO + " WHERE h.id_medico = %s ORDER BY h.dia, h.hora_inicio",
        (str(medico_id),),
    )


def obtener_horario(horario_id):
    """Obtiene un horario por clave compuesta "id_medico:consecutivo"."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return None
    return consultar_uno(
        _BASE_HORARIO + " WHERE h.id_medico = %s AND h.consecutivo = %s",
        (medico_id, consecutivo),
    )


def crear_horario(data):
    """Crea el horario de un medico.

    `consecutivo` es la segunda columna de la PK y la BD no lo genera: se toma
    el MAX+1 del medico, dentro de la misma transaccion del INSERT.
    `dia_semana` llega 0=lunes..6=domingo (UI) y se guarda como 1..7.
    """
    medico_id = str(data.get("medico_id") or "").strip()
    if not medico_id:
        return None
    dia = int(data.get("dia_semana", 0)) + 1
    hora_inicio = data.get("hora_inicio")
    hora_fin = data.get("hora_fin")

    try:
        with transaccion() as conn:
            fila = consultar_uno_en(
                conn,
                """
                SELECT COALESCE(MAX(consecutivo), 0) + 1 AS consecutivo
                  FROM horario
                 WHERE id_medico = %s
                """,
                (medico_id,),
            )
            consecutivo = int(fila["consecutivo"])
            consultar_uno_en(
                conn,
                """
                INSERT INTO horario (id_medico, consecutivo, dia, hora_inicio, hora_fin)
                VALUES (%s, %s, %s, %s::time, %s::time)
                RETURNING consecutivo
                """,
                (medico_id, consecutivo, dia, hora_inicio, hora_fin),
            )
    except (psycopg2.IntegrityError, TypeError, ValueError):
        # UNIQUE (id_medico, dia, hora_inicio/hora_fin) o ck_horario_horas.
        return None
    return obtener_horario(f"{medico_id}:{consecutivo}")


def actualizar_horario(horario_id, data):
    """Actualiza un horario por su clave compuesta."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return None
    actual = obtener_horario(horario_id)
    if not actual:
        return None

    nuevo_medico = str(data.get("medico_id") or medico_id).strip()
    dia = int(
        (data["dia_semana"] + 1)
        if data.get("dia_semana") not in (None, "")
        else actual.get("dia") or 1
    )
    hora_inicio = data.get("hora_inicio") or actual.get("hora_inicio")
    hora_fin = data.get("hora_fin") or actual.get("hora_fin")

    try:
        with transaccion() as conn:
            if nuevo_medico != medico_id:
                # Cambiar de medico implica cambiar la PK: se recrea la fila
                # con el consecutivo siguiente del nuevo medico.
                ejecutar_en(
                    conn,
                    "DELETE FROM horario WHERE id_medico = %s AND consecutivo = %s",
                    (medico_id, consecutivo),
                )
                fila = consultar_uno_en(
                    conn,
                    "SELECT COALESCE(MAX(consecutivo), 0) + 1 AS consecutivo FROM horario WHERE id_medico = %s",
                    (nuevo_medico,),
                )
                nuevo_cons = int(fila["consecutivo"])
                consultar_uno_en(
                    conn,
                    """
                    INSERT INTO horario (id_medico, consecutivo, dia, hora_inicio, hora_fin)
                    VALUES (%s, %s, %s, %s::time, %s::time)
                    RETURNING consecutivo
                    """,
                    (nuevo_medico, nuevo_cons, dia, hora_inicio, hora_fin),
                )
                return obtener_horario(f"{nuevo_medico}:{nuevo_cons}")
            ejecutar_en(
                conn,
                """
                UPDATE horario
                   SET dia = %s,
                       hora_inicio = %s::time,
                       hora_fin = %s::time
                 WHERE id_medico = %s AND consecutivo = %s
                """,
                (dia, hora_inicio, hora_fin, medico_id, consecutivo),
            )
    except (psycopg2.IntegrityError, TypeError, ValueError):
        return None
    return obtener_horario(horario_id)


def eliminar_horario(horario_id):
    """Elimina un horario por su clave compuesta."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return False
    return ejecutar(
        "DELETE FROM horario WHERE id_medico = %s AND consecutivo = %s",
        (medico_id, consecutivo),
    ) > 0
