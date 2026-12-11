"""Donantes. En una COMPRA el donante es el propio albergue (no hay proveedores)."""
import re

from Funciones.permisos import exigir_sesion
from Funciones.utilidades import ErrorNegocio, bd, insertar_con_codigo
from Funciones.validaciones import clave_texto, limpiar_texto, validar_telefono

TIPOS = ("PERSONA", "ORGANIZACION")
CODIGO_ALBERGUE = "DON-ALBERGUE"
NOMBRE_ALBERGUE = "Albergue (compra propia)"
# nombres de personas u organizaciones: letras, numeros, espacios y . , & ' -
_PATRON_NOMBRE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 .,&'’\-]*")


def obtener_id_donante_albergue(cur):
    """Donante especial que representa al propio albergue. Se crea la primera vez que hace falta."""
    cur.execute(
        "SELECT id_donante FROM donantes WHERE codigo = %s",
        (CODIGO_ALBERGUE,),
    )
    donante_albergue = cur.fetchone()
    if donante_albergue:
        return donante_albergue["id_donante"]
    cur.execute(
        "INSERT INTO donantes (codigo, nombre, tipo) VALUES (%s, %s, 'ORGANIZACION')",
        (CODIGO_ALBERGUE, NOMBRE_ALBERGUE),
    )
    return cur.lastrowid


@bd
def listar_donantes(cur, tipos=None):
    """tipos = lista de tipos a mostrar; None = todos. El donante 'albergue' nunca se lista."""
    if tipos:
        marcadores_sql = ", ".join(["%s"] * len(tipos))
        cur.execute(
            "SELECT id_donante, codigo, nombre, tipo, telefono "
            "FROM donantes "
            f"WHERE tipo IN ({marcadores_sql}) AND codigo <> %s "
            "ORDER BY nombre",
            tuple(tipos) + (CODIGO_ALBERGUE,),
        )
    else:
        cur.execute(
            "SELECT id_donante, codigo, nombre, tipo, telefono "
            "FROM donantes "
            "WHERE codigo <> %s "
            "ORDER BY nombre",
            (CODIGO_ALBERGUE,),
        )
    return cur.fetchall()


@bd
def crear_donante(cur, nombre, tipo, telefono="", usuario=None):
    exigir_sesion(usuario)
    nombre = limpiar_texto(nombre)
    if len(nombre) < 2:
        raise ErrorNegocio("El nombre del donante debe tener al menos 2 caracteres.")
    if len(nombre) > 120:
        raise ErrorNegocio("El nombre del donante no puede superar 120 caracteres.")
    if not _PATRON_NOMBRE.fullmatch(nombre):
        raise ErrorNegocio("El nombre solo puede tener letras, números, espacios y los símbolos . , & ' -")
    if clave_texto(nombre) == clave_texto(NOMBRE_ALBERGUE):
        raise ErrorNegocio("Ese nombre está reservado para las compras del albergue.")
    if tipo not in TIPOS:
        raise ErrorNegocio("Seleccione un tipo válido (persona u organización).")
    telefono_valido, telefono = validar_telefono(telefono)
    if not telefono_valido:
        raise ErrorNegocio(telefono)
    # La comparación de nombres en la base ignora mayúsculas y tildes.
    cur.execute(
        "SELECT codigo FROM donantes WHERE nombre = %s",
        (nombre,),
    )
    donante_existente = cur.fetchone()
    if donante_existente:
        raise ErrorNegocio(
            "Ya existe un donante con ese nombre "
            f"({donante_existente['codigo']})."
        )
    nuevo_id, _ = insertar_con_codigo(
        cur,
        "donantes",
        "id_donante",
        "DON",
        ("nombre", "tipo", "telefono"),
        (nombre, tipo, telefono or None),
    )
    return nuevo_id
