"""Repositorio de medicos y horarios (SQL explicito, esquema salud_vital.sql).

Mapeo al esquema nuevo:
- medico(identificacion PK, nombres, apellidos, registro_medico, id_supervisor)
- medico_especialidad(id_medico, codigo_especialidad)
- especialidad(codigo, nombre)
- horario(id_medico, consecutivo, dia 1-7, hora_inicio, hora_fin) PK compuesta

Compatibilidad UI:
- id = identificacion
- nombre/apellido = nombres/apellidos
- especialidad_id/nombre = codigo/nombre de especialidad (primera asociada)
- horario.id = "id_medico:consecutivo" para rutas existentes
- dia_semana se expone como 0=lunes..6=domingo (convierte desde dia 1-7)
"""

from app.repositories._helpers import consultar_todos, consultar_uno, ejecutar


def _partes_horario_id(horario_id):
    """Parsea id compuesto 'medico:consecutivo'."""
    if horario_id is None:
        return None, None
    texto = str(horario_id)
    if ":" not in texto:
        return None, None
    med, cons = texto.split(":", 1)
    try:
        return med, int(cons)
    except ValueError:
        return None, None


def listar_medicos():
    """Retorna medicos con su especialidad (si tiene)."""
    # DISTINCT ON evita duplicados si un medico tuviera varias especialidades.
    return consultar_todos(
        """
        SELECT DISTINCT ON (m.identificacion)
            m.identificacion AS id,
            m.identificacion AS identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            m.nombres AS nombres,
            m.apellidos AS apellidos,
            m.registro_medico,
            m.id_supervisor,
            me.codigo_especialidad AS especialidad_id,
            e.nombre AS especialidad_nombre,
            TRUE AS activo
        FROM medico m
        LEFT JOIN medico_especialidad me ON me.id_medico = m.identificacion
        LEFT JOIN especialidad e ON e.codigo = me.codigo_especialidad
        ORDER BY m.identificacion, me.codigo_especialidad
        """
    )


def obtener_medico(medico_id):
    """Obtiene un medico por identificacion."""
    return consultar_uno(
        """
        SELECT
            m.identificacion AS id,
            m.identificacion AS identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            m.nombres AS nombres,
            m.apellidos AS apellidos,
            m.registro_medico,
            m.id_supervisor,
            me.codigo_especialidad AS especialidad_id,
            e.nombre AS especialidad_nombre,
            TRUE AS activo
        FROM medico m
        LEFT JOIN medico_especialidad me ON me.id_medico = m.identificacion
        LEFT JOIN especialidad e ON e.codigo = me.codigo_especialidad
        WHERE m.identificacion = %s
        ORDER BY me.codigo_especialidad
        LIMIT 1
        """,
        (str(medico_id),),
    )


def crear_medico(data):
    """Crea un medico. Espera nombre/apellido o nombres/apellidos."""
    identificacion = str(data.get("identificacion") or data.get("id") or "").strip()
    nombres = str(data.get("nombres") or data.get("nombre") or "").strip()
    apellidos = str(data.get("apellidos") or data.get("apellido") or "").strip()
    registro = str(data.get("registro_medico") or ("RM-" + identificacion)).strip()
    id_supervisor = data.get("id_supervisor") or None
    if id_supervisor == "":
        id_supervisor = None
    if not identificacion:
        import uuid
        identificacion = "MED-" + uuid.uuid4().hex[:8].upper()

    # Inserta medico (parametros enlazados).
    consultar_uno(
        """
        INSERT INTO medico (identificacion, nombres, apellidos, registro_medico, id_supervisor)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING identificacion
        """,
        (identificacion, nombres, apellidos, registro, id_supervisor),
    )
    esp = data.get("especialidad_id")
    if esp:
        # Relacion medico-especialidad (tabla puente del esquema nuevo).
        ejecutar(
            """
            INSERT INTO medico_especialidad (id_medico, codigo_especialidad)
            VALUES (%s, %s)
            ON CONFLICT (id_medico, codigo_especialidad) DO NOTHING
            """,
            (identificacion, str(esp)),
        )
    return obtener_medico(identificacion)


def actualizar_medico(medico_id, data):
    """Actualiza medico (SQL estatico)."""
    actual = obtener_medico(medico_id)
    if not actual:
        return None
    nombres = str(data.get("nombres") or data.get("nombre") or actual.get("nombres") or "").strip()
    apellidos = str(data.get("apellidos") or data.get("apellido") or actual.get("apellidos") or "").strip()
    registro = str(data.get("registro_medico") or actual.get("registro_medico") or ("RM-" + str(medico_id))).strip()
    id_supervisor = data.get("id_supervisor") if "id_supervisor" in data else actual.get("id_supervisor")
    if id_supervisor == "":
        id_supervisor = None
    ejecutar(
        """
        UPDATE medico
           SET nombres = %s,
               apellidos = %s,
               registro_medico = %s,
               id_supervisor = %s
         WHERE identificacion = %s
        """,
        (nombres, apellidos, registro, id_supervisor, str(medico_id)),
    )
    esp = data.get("especialidad_id")
    if esp:
        # Mantiene una especialidad principal simple para la UI actual.
        ejecutar("DELETE FROM medico_especialidad WHERE id_medico = %s", (str(medico_id),))
        ejecutar(
            """
            INSERT INTO medico_especialidad (id_medico, codigo_especialidad)
            VALUES (%s, %s)
            ON CONFLICT (id_medico, codigo_especialidad) DO NOTHING
            """,
            (str(medico_id), str(esp)),
        )
    return obtener_medico(medico_id)


def eliminar_medico(medico_id):
    """Elimina medico. Si tiene FK asociadas, retorna False."""
    try:
        ejecutar("DELETE FROM medico_especialidad WHERE id_medico = %s", (str(medico_id),))
        ejecutar("DELETE FROM medico_telefono WHERE id_medico = %s", (str(medico_id),))
        ejecutar("DELETE FROM horario WHERE id_medico = %s", (str(medico_id),))
        return ejecutar("DELETE FROM medico WHERE identificacion = %s", (str(medico_id),)) > 0
    except Exception:
        return False


def listar_medicos_por_especialidad(especialidad_id):
    """Lista medicos por codigo de especialidad."""
    return consultar_todos(
        """
        SELECT DISTINCT
            m.identificacion AS id,
            m.identificacion AS identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            m.registro_medico,
            me.codigo_especialidad AS especialidad_id,
            e.nombre AS especialidad_nombre,
            TRUE AS activo
        FROM medico m
        JOIN medico_especialidad me ON me.id_medico = m.identificacion
        JOIN especialidad e ON e.codigo = me.codigo_especialidad
        WHERE me.codigo_especialidad = %s
        ORDER BY m.apellidos, m.nombres
        """,
        (str(especialidad_id),),
    )


def listar_disponibles(especialidad_id, fecha, hora):
    """Lista medicos disponibles por especialidad/fecha/hora.

    dia en esquema nuevo: 1=lunes..7=domingo.
    Python weekday() 0=lunes..6=domingo => EXTRACT(ISODOW) ya da 1=lunes..7=domingo.
    """
    return consultar_todos(
        """
        SELECT DISTINCT
            m.identificacion AS id,
            m.identificacion AS identificacion,
            m.nombres AS nombre,
            m.apellidos AS apellido,
            me.codigo_especialidad AS especialidad_id,
            e.nombre AS especialidad_nombre,
            TRUE AS activo
        FROM medico m
        JOIN medico_especialidad me ON me.id_medico = m.identificacion
        JOIN especialidad e ON e.codigo = me.codigo_especialidad
        WHERE me.codigo_especialidad = %s
          AND EXISTS (
                SELECT 1
                  FROM horario h
                 WHERE h.id_medico = m.identificacion
                   AND h.dia = (EXTRACT(ISODOW FROM %s::date)::int)
                   AND h.hora_inicio <= %s::time
                   AND %s::time < h.hora_fin
          )
          AND NOT EXISTS (
                SELECT 1
                  FROM consulta c
                 WHERE c.id_medico = m.identificacion
                   AND c.fecha = %s::date
                   AND c.hora = %s::time
                   AND c.estado <> 'CANCELADA'
          )
        ORDER BY m.apellidos, m.nombres
        """,
        (str(especialidad_id), fecha, hora, hora, fecha, hora),
    )


def listar_horarios(medico_id=None):
    """Lista horarios, opcionalmente por medico."""
    if medico_id:
        return consultar_todos(
            """
            SELECT
                (h.id_medico || ':' || h.consecutivo::text) AS id,
                h.id_medico AS medico_id,
                (m.nombres || ' ' || m.apellidos) AS medico_nombre,
                (h.dia - 1) AS dia_semana,
                h.dia AS dia,
                h.hora_inicio,
                h.hora_fin,
                h.consecutivo
            FROM horario h
            JOIN medico m ON m.identificacion = h.id_medico
            WHERE h.id_medico = %s
            ORDER BY h.dia, h.hora_inicio
            """,
            (str(medico_id),),
        )
    return consultar_todos(
        """
        SELECT
            (h.id_medico || ':' || h.consecutivo::text) AS id,
            h.id_medico AS medico_id,
            (m.nombres || ' ' || m.apellidos) AS medico_nombre,
            (h.dia - 1) AS dia_semana,
            h.dia AS dia,
            h.hora_inicio,
            h.hora_fin,
            h.consecutivo
        FROM horario h
        JOIN medico m ON m.identificacion = h.id_medico
        ORDER BY m.apellidos, m.nombres, h.dia, h.hora_inicio
        """
    )


def obtener_horario(horario_id):
    """Obtiene horario por id compuesto medico:consecutivo."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return None
    return consultar_uno(
        """
        SELECT
            (h.id_medico || ':' || h.consecutivo::text) AS id,
            h.id_medico AS medico_id,
            (m.nombres || ' ' || m.apellidos) AS medico_nombre,
            (h.dia - 1) AS dia_semana,
            h.dia AS dia,
            h.hora_inicio,
            h.hora_fin,
            h.consecutivo
        FROM horario h
        JOIN medico m ON m.identificacion = h.id_medico
        WHERE h.id_medico = %s AND h.consecutivo = %s
        """,
        (medico_id, consecutivo),
    )


def crear_horario(data):
    """Crea horario. dia_semana viene 0-6 y se convierte a 1-7."""
    medico_id = str(data.get("medico_id"))
    dia_semana = int(data.get("dia_semana", 0))
    dia = dia_semana + 1
    hora_inicio = data.get("hora_inicio")
    hora_fin = data.get("hora_fin")
    fila = consultar_uno(
        """
        SELECT COALESCE(MAX(consecutivo), 0) + 1 AS next_consecutivo
        FROM horario
        WHERE id_medico = %s
        """,
        (medico_id,),
    )
    consecutivo = int(fila["next_consecutivo"]) if fila else 1
    consultar_uno(
        """
        INSERT INTO horario (id_medico, consecutivo, dia, hora_inicio, hora_fin)
        VALUES (%s, %s, %s, %s::time, %s::time)
        RETURNING id_medico, consecutivo
        """,
        (medico_id, consecutivo, dia, hora_inicio, hora_fin),
    )
    return obtener_horario(f"{medico_id}:{consecutivo}")


def actualizar_horario(horario_id, data):
    """Actualiza horario por clave compuesta."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return None
    actual = obtener_horario(horario_id)
    if not actual:
        return None
    nuevo_medico = str(data.get("medico_id") or actual.get("medico_id"))
    dia_semana = int(data.get("dia_semana") if data.get("dia_semana") is not None else actual.get("dia_semana"))
    dia = dia_semana + 1
    hora_inicio = data.get("hora_inicio") or actual.get("hora_inicio")
    hora_fin = data.get("hora_fin") or actual.get("hora_fin")

    if nuevo_medico != medico_id:
        ejecutar("DELETE FROM horario WHERE id_medico = %s AND consecutivo = %s", (medico_id, consecutivo))
        fila = consultar_uno(
            "SELECT COALESCE(MAX(consecutivo), 0) + 1 AS next_consecutivo FROM horario WHERE id_medico = %s",
            (nuevo_medico,),
        )
        nuevo_cons = int(fila["next_consecutivo"]) if fila else 1
        consultar_uno(
            """
            INSERT INTO horario (id_medico, consecutivo, dia, hora_inicio, hora_fin)
            VALUES (%s, %s, %s, %s::time, %s::time)
            RETURNING id_medico, consecutivo
            """,
            (nuevo_medico, nuevo_cons, dia, hora_inicio, hora_fin),
        )
        return obtener_horario(f"{nuevo_medico}:{nuevo_cons}")

    ejecutar(
        """
        UPDATE horario
           SET dia = %s,
               hora_inicio = %s::time,
               hora_fin = %s::time
         WHERE id_medico = %s AND consecutivo = %s
        """,
        (dia, hora_inicio, hora_fin, medico_id, consecutivo),
    )
    return obtener_horario(horario_id)


def eliminar_horario(horario_id):
    """Elimina horario por clave compuesta."""
    medico_id, consecutivo = _partes_horario_id(horario_id)
    if not medico_id:
        return False
    return ejecutar(
        "DELETE FROM horario WHERE id_medico = %s AND consecutivo = %s",
        (medico_id, consecutivo),
    ) > 0
