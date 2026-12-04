"""Ingresos de alimentos: donaciones y compras (los dos suman al inventario).
Cada producto ingresado forma un LOTE NUEVO con numero automatico: L + fecha + secuencia
(ejemplo: L20261127-01). En una COMPRA el donante es el propio albergue y se puede anotar el
costo de cada lote; el costo total se calcula sumando los lotes."""
from datetime import date
from decimal import Decimal

from Funciones.donantes import obtener_id_donante_albergue
from Funciones.utilidades import ErrorNegocio, bd, obtener_id_comedor, siguiente_codigo

TIPOS_INGRESO = ("DONACION", "COMPRA")


# ---------------- numero de lote automatico ----------------
def prefijo_lote(fecha):
    return f"L{fecha:%Y%m%d}"


def lote_con_desplazamiento(lote, n):
    """'L20261127-01' + 2 -> 'L20261127-03' (sirve para mostrar el lote antes de guardar)."""
    prefijo, _, numero = lote.rpartition("-")
    return f"{prefijo}-{int(numero) + n:02d}"


def _siguiente_lote(cur, id_comedor, id_alimento, fecha):
    prefijo = prefijo_lote(fecha)
    cur.execute("SELECT lote FROM inventarios WHERE id_comedor = %s AND id_alimento = %s AND lote LIKE %s",
                (id_comedor, id_alimento, prefijo + "-%"))
    usados = []
    for fila in cur.fetchall():
        sufijo = fila["lote"].rpartition("-")[2]
        if sufijo.isdigit():
            usados.append(int(sufijo))
    return f"{prefijo}-{max(usados, default=0) + 1:02d}"


@bd
def proximo_lote(cur, id_alimento, fecha):
    """Numero de lote que recibiria hoy un nuevo ingreso de ese alimento."""
    return _siguiente_lote(cur, obtener_id_comedor(cur), id_alimento, fecha)


# ---------------- registrar ----------------
@bd
def registrar_ingreso(cur, tipo_ingreso, id_donante, fecha, observaciones, items):
    """items = [{"id_alimento", "cantidad" (Decimal), "vencimiento" (date o None), "costo" (Decimal o None)}].
    Todo se guarda en una transaccion: si algo falla, no queda nada a medias."""
    if tipo_ingreso not in TIPOS_INGRESO:
        raise ErrorNegocio("El tipo de ingreso debe ser donación o compra.")
    if fecha is None or fecha > date.today():
        raise ErrorNegocio("La fecha del ingreso no puede ser futura.")
    if not items:
        raise ErrorNegocio("Agregue al menos un producto a la lista.")

    es_compra = tipo_ingreso == "COMPRA"
    if es_compra:
        id_donante = obtener_id_donante_albergue(cur)          # compra propia del albergue
    elif not id_donante:
        raise ErrorNegocio("Seleccione el donante.")

    costos = []
    for item in items:
        costo = item.get("costo") if es_compra else None
        if costo is not None and Decimal(costo) < 0:
            raise ErrorNegocio("El costo de un lote no puede ser negativo.")
        if costo is not None:
            costos.append(Decimal(costo))
    costo_total = sum(costos, Decimal("0")) if costos else None   # suma automatica de los lotes

    id_comedor = obtener_id_comedor(cur)
    codigo = siguiente_codigo(cur, "donaciones", "id_donacion", "ING")
    cur.execute(
        "INSERT INTO donaciones (codigo, id_donante, id_comedor, fecha_donacion, observaciones, "
        "tipo_ingreso, costo_total) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (codigo, id_donante, id_comedor, fecha, (observaciones or "").strip() or None,
         tipo_ingreso, costo_total))
    id_donacion = cur.lastrowid

    for item in items:
        cantidad = Decimal(item["cantidad"])
        vence = item["vencimiento"]
        costo = item.get("costo") if es_compra else None
        if cantidad <= 0:
            raise ErrorNegocio("Todas las cantidades deben ser mayores que 0.")
        if vence is not None and vence < date.today():
            raise ErrorNegocio("No se puede ingresar un producto que ya está vencido.")

        lote = _siguiente_lote(cur, id_comedor, item["id_alimento"], fecha)
        cur.execute(
            "INSERT INTO inventarios (codigo, id_comedor, id_alimento, lote, cantidad, "
            "fecha_vencimiento) VALUES (%s, %s, %s, %s, %s, %s)",
            (siguiente_codigo(cur, "inventarios", "id_inventario", "INV"),
             id_comedor, item["id_alimento"], lote, cantidad, vence))
        cur.execute(
            "INSERT INTO detalle_donaciones (codigo, id_donacion, id_alimento, lote, cantidad, "
            "fecha_vencimiento, costo_lote) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (siguiente_codigo(cur, "detalle_donaciones", "id_detalle", "DET"),
             id_donacion, item["id_alimento"], lote, cantidad, vence, costo))
    return codigo


# ---------------- consultas ----------------
@bd
def listar_ingresos(cur, tipo=None, busqueda=""):
    texto = f"%{(busqueda or '').strip()}%"
    condicion = "AND d.tipo_ingreso = %s" if tipo else ""
    parametros = [texto, texto] + ([tipo] if tipo else [])
    cur.execute(
        "SELECT d.id_donacion, d.codigo, d.fecha_donacion AS fecha, d.tipo_ingreso AS tipo, "
        "dn.nombre AS origen, COUNT(dd.id_detalle) AS productos, d.costo_total AS costo "
        "FROM donaciones d JOIN donantes dn ON dn.id_donante = d.id_donante "
        "LEFT JOIN detalle_donaciones dd ON dd.id_donacion = d.id_donacion "
        f"WHERE (d.codigo LIKE %s OR dn.nombre LIKE %s) {condicion} "
        "GROUP BY d.id_donacion, d.codigo, d.fecha_donacion, d.tipo_ingreso, dn.nombre, d.costo_total "
        "ORDER BY d.fecha_donacion DESC, d.id_donacion DESC", tuple(parametros))
    return cur.fetchall()


@bd
def detalle_ingreso(cur, id_donacion):
    cur.execute(
        "SELECT a.nombre AS alimento, a.categoria, dd.lote, dd.cantidad, a.unidad, "
        "dd.fecha_vencimiento, dd.costo_lote AS costo "
        "FROM detalle_donaciones dd JOIN alimentos a ON a.id_alimento = dd.id_alimento "
        "WHERE dd.id_donacion = %s ORDER BY dd.id_detalle", (id_donacion,))
    return cur.fetchall()
