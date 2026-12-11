"""Beneficiarios: consultas y reglas. Todas devuelven (correcto, resultado_o_mensaje_de_error).
Reglas: sin INSERT IGNORE (el documento duplicado se valida de forma explicita), codigo automatico unico,
baja logica (estado RETIRADO) sin borrar nunca, y no se retira a quien tiene una cama asignada."""
import uuid
from datetime import date

from Funciones.permisos import exigir_admin
from Funciones.utilidades import ErrorNegocio, bd
from Funciones.validaciones import (EDAD_MAXIMA, calcular_edad, limpiar_texto, validar_documento,
                                    validar_nombre, validar_telefono, validar_texto_libre)

ESTADOS_FILTRO = {"Activos": "ACTIVO", "Inactivos": "RETIRADO", "Todos": None}
TIPOS_DOCUMENTO = {"carnet de identidad": "Carnet de identidad", "pasaporte": "Pasaporte", "otro": "Otro"}


def _validar(nombres, apellido_paterno, apellido_materno, tipo_documento, numero_documento,
             fecha_nacimiento, tipo_beneficiario, telefono, direccion, observaciones):
    """Valida y normaliza los datos. Devuelve la tupla lista para guardar o lanza ErrorNegocio."""
    ok, nombres = validar_nombre(nombres, "Los nombres", True, 80)
    if not ok:
        raise ErrorNegocio(nombres)
    ok, paterno = validar_nombre(apellido_paterno, "El apellido paterno", True, 60)
    if not ok:
        raise ErrorNegocio(paterno)
    ok, materno = validar_nombre(apellido_materno, "El apellido materno", False, 60)
    if not ok:
        raise ErrorNegocio(materno)

    tipo = TIPOS_DOCUMENTO.get(limpiar_texto(tipo_documento).lower())
    if tipo is None:
        raise ErrorNegocio("Seleccione un tipo de documento válido.")
    ok, documento = validar_documento(tipo, numero_documento)
    if not ok:
        raise ErrorNegocio(documento)

    if fecha_nacimiento is not None:
        if not isinstance(fecha_nacimiento, date):
            raise ErrorNegocio("La fecha de nacimiento no es válida.")
        if fecha_nacimiento > date.today():
            raise ErrorNegocio("La fecha de nacimiento no puede ser futura.")
        if calcular_edad(fecha_nacimiento) > EDAD_MAXIMA:
            raise ErrorNegocio(f"La fecha de nacimiento no es razonable (más de {EDAD_MAXIMA} años).")

    if tipo_beneficiario != "ALOJADO":
        raise ErrorNegocio("Solo se registran beneficiarios alojados.")
    ok, telefono = validar_telefono(telefono)
    if not ok:
        raise ErrorNegocio(telefono)
    ok, direccion = validar_texto_libre(direccion, "La dirección", 200)
    if not ok:
        raise ErrorNegocio(direccion)
    ok, observaciones = validar_texto_libre(observaciones, "Las observaciones", 200)
    if not ok:
        raise ErrorNegocio(observaciones)
    return (nombres, paterno, materno or None, tipo, documento, fecha_nacimiento, tipo_beneficiario,
            telefono or None, direccion or None, observaciones or None)


def _documento_libre(cur, documento, excluir_id=None):
    """Comprueba de forma explicita que el documento no este ya registrado."""
    if excluir_id is None:
        cur.execute(
            "SELECT codigo, nombres, apellido_paterno "
            "FROM beneficiarios "
            "WHERE numero_documento = %s",
            (documento,),
        )
    else:
        cur.execute(
            "SELECT codigo, nombres, apellido_paterno "
            "FROM beneficiarios "
            "WHERE numero_documento = %s "
            "AND id_beneficiario <> %s",
            (documento, excluir_id),
        )
    fila = cur.fetchone()
    if fila:
        raise ErrorNegocio(f"El documento {documento} ya está registrado "
                           f"({fila['codigo']}: {fila['nombres']} {fila['apellido_paterno']}).")


@bd
def guardar_registro(cur, nombres, apellido_paterno, apellido_materno, tipo_documento, numero_documento,
                     fecha_nacimiento, tipo_beneficiario, telefono, direccion, observaciones):
    datos = _validar(nombres, apellido_paterno, apellido_materno, tipo_documento, numero_documento,
                     fecha_nacimiento, tipo_beneficiario, telefono, direccion, observaciones)
    _documento_libre(cur, datos[4])
    # El codigo se genera a partir del id (que es unico), asi dos registros simultaneos nunca repiten codigo.
    cur.execute(
        "INSERT INTO beneficiarios ("
        "codigo, nombres, apellido_paterno, apellido_materno, tipo_documento, "
        "numero_documento, fecha_nacimiento, tipo_beneficiario, telefono, direccion, observaciones"
        ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (f"TMP-{uuid.uuid4().hex[:12]}",) + datos,
    )
    id_beneficiario = cur.lastrowid
    codigo = f"BEN-{id_beneficiario:04d}"
    cur.execute("UPDATE beneficiarios SET codigo = %s WHERE id_beneficiario = %s", (codigo, id_beneficiario))
    return codigo


@bd
def actualizar_beneficiario(cur, id_beneficiario, nombres, apellido_paterno, apellido_materno, tipo_documento,
                            numero_documento, fecha_nacimiento, tipo_beneficiario, telefono, direccion,
                            observaciones):
    datos = _validar(nombres, apellido_paterno, apellido_materno, tipo_documento, numero_documento,
                     fecha_nacimiento, tipo_beneficiario, telefono, direccion, observaciones)
    cur.execute(
        "SELECT 1 "
        "FROM beneficiarios "
        "WHERE id_beneficiario = %s",
        (id_beneficiario,),
    )
    if cur.fetchone() is None:
        raise ErrorNegocio("No se encontró el beneficiario seleccionado.")
    _documento_libre(cur, datos[4], excluir_id=id_beneficiario)
    cur.execute(
        "UPDATE beneficiarios "
        "SET nombres = %s, "
        "apellido_paterno = %s, "
        "apellido_materno = %s, "
        "tipo_documento = %s, "
        "numero_documento = %s, "
        "fecha_nacimiento = %s, "
        "tipo_beneficiario = %s, "
        "telefono = %s, "
        "direccion = %s, "
        "observaciones = %s "
        "WHERE id_beneficiario = %s",
        datos + (id_beneficiario,),
    )
    return None


@bd
def obtener_beneficiarios(cur, busqueda="", estado="ACTIVO"):
    """estado: 'ACTIVO', 'RETIRADO' o None (todos). Devuelve tuplas (id, codigo, nombre completo, documento, estado)."""
    texto = f"%{limpiar_texto(busqueda)}%"
    condicion = "AND estado = %s" if estado else ""
    parametros = (texto,) * 5 + ((estado,) if estado else ())
    cur.execute(
        "SELECT id_beneficiario, "
        "codigo, "
        "CONCAT_WS(' ', nombres, apellido_paterno, apellido_materno) AS nombre, "
        "numero_documento, "
        "estado "
        "FROM beneficiarios "
        "WHERE (nombres LIKE %s "
        "OR apellido_paterno LIKE %s "
        "OR apellido_materno LIKE %s "
        "OR numero_documento LIKE %s "
        f"OR codigo LIKE %s) {condicion} "
        "ORDER BY id_beneficiario DESC",
        parametros,
    )
    return [
        (
            beneficiario["id_beneficiario"],
            beneficiario["codigo"],
            beneficiario["nombre"],
            beneficiario["numero_documento"],
            beneficiario["estado"],
        )
        for beneficiario in cur.fetchall()
    ]


@bd
def obtener_beneficiario(cur, id_beneficiario):
    cur.execute(
        "SELECT id_beneficiario, "
        "codigo, "
        "nombres, "
        "apellido_paterno, "
        "apellido_materno, "
        "tipo_documento, "
        "numero_documento, "
        "fecha_nacimiento, "
        "tipo_beneficiario, "
        "telefono, "
        "direccion, "
        "observaciones "
        "FROM beneficiarios "
        "WHERE id_beneficiario = %s",
        (id_beneficiario,),
    )
    beneficiario = cur.fetchone()
    if beneficiario is None:
        raise ErrorNegocio("No se encontró el beneficiario seleccionado.")
    return (
        beneficiario["id_beneficiario"],
        beneficiario["codigo"],
        beneficiario["nombres"],
        beneficiario["apellido_paterno"],
        beneficiario["apellido_materno"],
        beneficiario["tipo_documento"],
        beneficiario["numero_documento"],
        beneficiario["fecha_nacimiento"],
        beneficiario["tipo_beneficiario"],
        beneficiario["telefono"],
        beneficiario["direccion"],
        beneficiario["observaciones"],
    )


@bd
def retirar_beneficiario(cur, id_beneficiario, usuario=None):
    """Baja logica: no se borra nada y se conserva todo el historial."""
    exigir_admin(usuario, "retirar beneficiarios")
    cur.execute(
        "SELECT estado "
        "FROM beneficiarios "
        "WHERE id_beneficiario = %s "
        "FOR UPDATE",
        (id_beneficiario,),
    )
    fila = cur.fetchone()
    if fila is None:
        raise ErrorNegocio("No se encontró el beneficiario seleccionado.")
    if fila["estado"] == "RETIRADO":
        raise ErrorNegocio("El beneficiario ya está retirado.")
    cur.execute(
        "SELECT 1 "
        "FROM ocupaciones "
        "WHERE id_beneficiario = %s "
        "AND fecha_salida IS NULL",
        (id_beneficiario,),
    )
    if cur.fetchone():
        raise ErrorNegocio("No se puede retirar: tiene una cama asignada. Registre primero su salida.")
    cur.execute(
        "UPDATE beneficiarios "
        "SET estado = 'RETIRADO' "
        "WHERE id_beneficiario = %s",
        (id_beneficiario,),
    )
    return None


@bd
def reactivar_beneficiario(cur, id_beneficiario, usuario=None):
    exigir_admin(usuario, "reactivar beneficiarios")
    cur.execute(
        "SELECT estado "
        "FROM beneficiarios "
        "WHERE id_beneficiario = %s "
        "FOR UPDATE",
        (id_beneficiario,),
    )
    fila = cur.fetchone()
    if fila is None:
        raise ErrorNegocio("No se encontró el beneficiario seleccionado.")
    if fila["estado"] == "ACTIVO":
        raise ErrorNegocio("El beneficiario ya está activo.")
    cur.execute(
        "UPDATE beneficiarios "
        "SET estado = 'ACTIVO' "
        "WHERE id_beneficiario = %s",
        (id_beneficiario,),
    )
    return None
