from mysql.connector import Error

from conexion import conectar


def obtener_beneficiarios_alojados():
    conexion = conectar()
    cursor = None
    if conexion is None:
        return False, "No se pudo conectar con MySQL."
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT b.id_beneficiario,
                   b.codigo,
                   CONCAT_WS(' ', b.nombres, b.apellido_paterno, b.apellido_materno)
            FROM beneficiarios b
            LEFT JOIN ocupaciones o
              ON o.id_beneficiario = b.id_beneficiario
             AND o.fecha_salida IS NULL
            WHERE b.tipo_beneficiario = 'ALOJADO'
              AND b.estado = 'ACTIVO'
              AND o.id_ocupacion IS NULL
            ORDER BY b.nombres
        """)
        return True, cursor.fetchall()
    except Error as error:
        return False, str(error)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def obtener_camas_disponibles(id_habitacion=None):
    conexion = conectar()
    cursor = None
    if conexion is None:
        return False, "No se pudo conectar con MySQL."
    try:
        cursor = conexion.cursor()
        parametros = ()
        consulta = """
            SELECT c.id_cama, c.codigo, h.numero
            FROM camas c
            JOIN habitaciones h ON h.id_habitacion = c.id_habitacion
            LEFT JOIN ocupaciones o
              ON o.id_cama = c.id_cama
             AND o.fecha_salida IS NULL
            WHERE c.estado = 'HABILITADA'
              AND o.id_ocupacion IS NULL
        """
        if id_habitacion is not None:
            consulta += " AND c.id_habitacion = %s"
            parametros = (id_habitacion,)
        consulta += """
            ORDER BY h.numero, c.codigo
        """
        cursor.execute(consulta, parametros)
        return True, cursor.fetchall()
    except Error as error:
        return False, str(error)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def asignar(id_beneficiario, id_cama):
    conexion = conectar()
    cursor = None
    if conexion is None:
        return False, "No se pudo conectar con MySQL."
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """
            SELECT tipo_beneficiario, estado
            FROM beneficiarios
            WHERE id_beneficiario = %s
            """,
            (id_beneficiario,),
        )
        beneficiario = cursor.fetchone()
        if beneficiario is None:
            return False, "Beneficiario no encontrado."
        tipo_beneficiario, estado_beneficiario = beneficiario
        if tipo_beneficiario != "ALOJADO":
            return False, "Solo los beneficiarios alojados pueden ocupar camas."
        if estado_beneficiario != "ACTIVO":
            return False, "El beneficiario está retirado."

        cursor.execute(
            """
            SELECT estado
            FROM camas
            WHERE id_cama = %s
            """,
            (id_cama,),
        )
        resultado_cama = cursor.fetchone()
        if resultado_cama is None:
            return False, "Cama no encontrada."
        if resultado_cama[0] != "HABILITADA":
            return False, "La cama no está disponible."

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM ocupaciones
            WHERE id_cama = %s AND fecha_salida IS NULL
            """,
            (id_cama,),
        )
        if cursor.fetchone()[0] > 0:
            return False, "La cama ya está ocupada."

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM ocupaciones
            WHERE id_beneficiario = %s AND fecha_salida IS NULL
            """,
            (id_beneficiario,),
        )
        if cursor.fetchone()[0] > 0:
            return False, "El beneficiario ya tiene una ocupación activa."

        cursor.execute(
            "SELECT COALESCE(MAX(id_ocupacion), 0) + 1 FROM ocupaciones"
        )
        siguiente_numero_ocupacion = int(cursor.fetchone()[0])
        codigo_ocupacion = f"O-{siguiente_numero_ocupacion:05d}"
        cursor.execute(
            """
            INSERT INTO ocupaciones (codigo, id_cama, id_beneficiario)
            VALUES (%s, %s, %s)
            """,
            (codigo_ocupacion, id_cama, id_beneficiario),
        )
        conexion.commit()
        return True, None
    except Error as error:
        conexion.rollback()
        return False, str(error)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def obtener_ocupaciones_activas():
    conexion = conectar()
    cursor = None
    if conexion is None:
        return False, "No se pudo conectar con MySQL."
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT o.id_ocupacion, o.codigo, c.codigo, h.numero,
                   CONCAT_WS(' ', b.nombres, b.apellido_paterno, b.apellido_materno),
                   o.fecha_ingreso
            FROM ocupaciones o
            JOIN camas c ON c.id_cama = o.id_cama
            JOIN habitaciones h ON h.id_habitacion = c.id_habitacion
            JOIN beneficiarios b ON b.id_beneficiario = o.id_beneficiario
            WHERE o.fecha_salida IS NULL
            ORDER BY o.id_ocupacion DESC
        """)
        return True, cursor.fetchall()
    except Error as error:
        return False, str(error)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def cupos():
    conexion = conectar()
    cursor = None
    if conexion is None:
        return {
            "capacidad_maxima": 0,
            "total_camas": 0,
            "camas_ocupadas": 0,
            "camas_disponibles": 0,
        }
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT capacidad_maxima,
                   total_camas,
                   camas_ocupadas,
                   camas_disponibles
            FROM vista_ocupacion_albergue
            LIMIT 1
        """)
        resumen = cursor.fetchone()
        if resumen is None:
            return {
                "capacidad_maxima": 0,
                "total_camas": 0,
                "camas_ocupadas": 0,
                "camas_disponibles": 0,
            }
        return {
            "capacidad_maxima": resumen[0],
            "total_camas": resumen[1],
            "camas_ocupadas": resumen[2],
            "camas_disponibles": resumen[3],
        }
    except Error:
        return {
            "capacidad_maxima": 0,
            "total_camas": 0,
            "camas_ocupadas": 0,
            "camas_disponibles": 0,
        }
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def registrar_salida(id_ocupacion):
    conexion = conectar()
    cursor = None
    if conexion is None:
        return False, "No se pudo conectar con MySQL."
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            UPDATE ocupaciones
            SET fecha_salida = CURRENT_TIMESTAMP
            WHERE id_ocupacion = %s AND fecha_salida IS NULL
        """, (id_ocupacion,))
        conexion.commit()
        return True, None
    except Error as error:
        conexion.rollback()
        return False, str(error)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()