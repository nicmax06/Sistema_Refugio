"""Donantes. En una COMPRA el donante es el propio albergue (no hay proveedores)."""
from Funciones.utilidades import ErrorNegocio, bd, siguiente_codigo

TIPOS = ("PERSONA", "ORGANIZACION")
CODIGO_ALBERGUE = "DON-ALBERGUE"
NOMBRE_ALBERGUE = "Albergue (compra propia)"


def obtener_id_donante_albergue(cur):
    """Donante especial que representa al propio albergue. Se crea la primera vez que hace falta."""
    cur.execute("SELECT id_donante FROM donantes WHERE codigo = %s", (CODIGO_ALBERGUE,))
    fila = cur.fetchone()
    if fila:
        return fila["id_donante"]
    cur.execute("INSERT INTO donantes (codigo, nombre, tipo) VALUES (%s, %s, 'ORGANIZACION')",
                (CODIGO_ALBERGUE, NOMBRE_ALBERGUE))
    return cur.lastrowid


@bd
def listar_donantes(cur, tipos=None):
    """tipos = lista de tipos a mostrar; None = todos. El donante 'albergue' nunca se lista."""
    if tipos:
        marcas = ", ".join(["%s"] * len(tipos))
        cur.execute(f"SELECT id_donante, codigo, nombre, tipo, telefono FROM donantes "
                    f"WHERE tipo IN ({marcas}) AND codigo <> %s ORDER BY nombre",
                    tuple(tipos) + (CODIGO_ALBERGUE,))
    else:
        cur.execute("SELECT id_donante, codigo, nombre, tipo, telefono FROM donantes "
                    "WHERE codigo <> %s ORDER BY nombre", (CODIGO_ALBERGUE,))
    return cur.fetchall()


@bd
def crear_donante(cur, nombre, tipo, telefono=""):
    nombre = (nombre or "").strip()
    if len(nombre) < 2:
        raise ErrorNegocio("El nombre debe tener al menos 2 caracteres.")
    if tipo not in TIPOS:
        raise ErrorNegocio("Seleccione un tipo válido.")
    telefono = (telefono or "").strip()
    if telefono and not telefono.replace(" ", "").replace("+", "").isdigit():
        raise ErrorNegocio("El teléfono solo puede tener números.")
    codigo = siguiente_codigo(cur, "donantes", "id_donante", "DON")
    cur.execute("INSERT INTO donantes (codigo, nombre, tipo, telefono) VALUES (%s, %s, %s, %s)",
                (codigo, nombre, tipo, telefono or None))
    return cur.lastrowid
