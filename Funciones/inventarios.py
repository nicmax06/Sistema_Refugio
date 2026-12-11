"""Inventario por lotes: existencias, alertas de vencimiento y reparto FEFO
(FEFO = primero vence, primero sale)."""
from decimal import Decimal

from Funciones.utilidades import ErrorNegocio, bd

DIAS_ALERTA = 30     # desde cuantos dias antes se avisa "por vencer"
DIAS_URGENTE = 7

ESTADO_AGOTADO = "AGOTADO"
ESTADO_VENCIDO = "VENCIDO"
ESTADO_URGENTE = "VENCE EN 7 DÍAS O MENOS"
ESTADO_POR_VENCER = "POR VENCER"
ESTADO_VIGENTE = "VIGENTE"
ESTADOS_RIESGO = (ESTADO_VENCIDO, ESTADO_URGENTE, ESTADO_POR_VENCER)

FILTROS = {
    "Todos": None,
    "Por vencer": (ESTADO_URGENTE, ESTADO_POR_VENCER),
    "Vencidos": (ESTADO_VENCIDO,),
    "Agotados": (ESTADO_AGOTADO,),
    "Vigentes": (ESTADO_VIGENTE,),
}


def estado_lote(cantidad, dias):
    """dias = dias que faltan para vencer (negativo si ya vencio, None si no vence)."""
    if cantidad <= 0:
        return ESTADO_AGOTADO
    if dias is None:
        return ESTADO_VIGENTE
    if dias < 0:
        return ESTADO_VENCIDO
    if dias <= DIAS_URGENTE:
        return ESTADO_URGENTE
    if dias <= DIAS_ALERTA:
        return ESTADO_POR_VENCER
    return ESTADO_VIGENTE


def repartir_fefo(lotes, cantidad):
    """lotes: lista de dicts YA ordenada (los que vencen antes, primero).
    Devuelve [(lote, cantidad_a_usar), ...]. Lanza ErrorNegocio si no alcanza."""
    cantidad_pendiente = Decimal(cantidad)
    cantidad_disponible = sum((Decimal(lote["cantidad"]) for lote in lotes), Decimal("0"))
    if cantidad_disponible < cantidad_pendiente:
        raise ErrorNegocio(
            f"Stock insuficiente: hay {cantidad_disponible:.2f} disponibles y "
            f"se necesitan {cantidad_pendiente:.2f}."
        )
    resultado = []
    for lote in lotes:
        if cantidad_pendiente <= 0:
            break
        cantidad_a_usar = min(Decimal(lote["cantidad"]), cantidad_pendiente)
        if cantidad_a_usar > 0:
            resultado.append((lote, cantidad_a_usar))
            cantidad_pendiente -= cantidad_a_usar
    return resultado


# ---------------- consultas ----------------
@bd
def listar_lotes(cur, busqueda="", estado="Todos", categoria="Todas"):
    texto = f"%{(busqueda or '').strip()}%"
    cur.execute(
        "SELECT i.id_inventario, "
        "i.codigo, "
        "a.nombre AS alimento, "
        "a.categoria, "
        "i.lote, "
        "i.cantidad, "
        "a.unidad, "
        "i.fecha_vencimiento, "
        "DATEDIFF(i.fecha_vencimiento, CURDATE()) AS dias "
        "FROM inventarios i "
        "JOIN alimentos a ON a.id_alimento = i.id_alimento "
        "WHERE (a.nombre LIKE %s OR i.lote LIKE %s) "
        "AND (%s = 'Todas' OR a.categoria = %s) "
        "ORDER BY (i.fecha_vencimiento IS NULL), i.fecha_vencimiento, a.nombre",
        (texto, texto, categoria, categoria),
    )
    filas = cur.fetchall()
    for fila in filas:
        fila["estado"] = estado_lote(fila["cantidad"], fila["dias"])
    estados_permitidos = FILTROS.get(estado)
    if estados_permitidos:
        filas = [lote for lote in filas if lote["estado"] in estados_permitidos]
    return filas


@bd
def contar_por_vencer(cur, dias=DIAS_ALERTA):
    """Lotes con stock que vencen dentro de 'dias' (o que ya vencieron)."""
    cur.execute(
        "SELECT COUNT(*) AS total "
        "FROM inventarios "
        "WHERE cantidad > 0 "
        "AND fecha_vencimiento IS NOT NULL "
        "AND fecha_vencimiento <= DATE_ADD(CURDATE(), INTERVAL %s DAY)",
        (dias,),
    )
    return int(cur.fetchone()["total"])


@bd
def resumen_por_vencer(cur, dias=DIAS_ALERTA):
    """Devuelve el total de alertas y sus lotes ordenados por vencimiento."""
    condicion_alerta = (
        "i.cantidad > 0 AND i.fecha_vencimiento IS NOT NULL "
        "AND i.fecha_vencimiento <= DATE_ADD(CURDATE(), INTERVAL %s DAY)"
    )
    cur.execute(
        "SELECT COUNT(*) AS total "
        "FROM inventarios i "
        f"WHERE {condicion_alerta}",
        (dias,),
    )
    total = int(cur.fetchone()["total"])
    cur.execute(
        "SELECT a.nombre AS alimento, "
        "i.lote, "
        "i.cantidad, "
        "a.unidad, "
        "i.fecha_vencimiento, "
        "DATEDIFF(i.fecha_vencimiento, CURDATE()) AS dias "
        "FROM inventarios i "
        "JOIN alimentos a ON a.id_alimento = i.id_alimento "
        f"WHERE {condicion_alerta} "
        "ORDER BY i.fecha_vencimiento, a.nombre, i.lote",
        (dias,),
    )
    return {"total": total, "lotes": cur.fetchall()}


def raciones_estimadas(cantidad, raciones_por_unidad):
    """Estimacion INDIVIDUAL de un alimento: cuantas raciones rinde esa cantidad. Es solo una referencia;
    no se suman los alimentos entre si (no son equivalentes ni tienen la misma unidad)."""
    return int(Decimal(cantidad) * Decimal(raciones_por_unidad))


@bd
def stock_por_alimento(cur):
    """Stock utilizable (sin lotes vencidos) de cada alimento del catalogo, con su categoria."""
    cur.execute(
        "SELECT a.id_alimento, "
        "a.nombre, "
        "a.categoria, "
        "a.unidad, "
        "a.raciones_por_unidad, "
        "COALESCE(SUM(CASE "
        "WHEN i.fecha_vencimiento IS NULL OR i.fecha_vencimiento >= CURDATE() "
        "THEN i.cantidad ELSE 0 END), 0) AS stock "
        "FROM alimentos a "
        "LEFT JOIN inventarios i ON i.id_alimento = a.id_alimento "
        "GROUP BY a.id_alimento, a.nombre, a.categoria, a.unidad, a.raciones_por_unidad "
        "ORDER BY a.nombre"
    )
    return cur.fetchall()


def _lotes_fefo(cur, id_alimento):
    cur.execute(
        "SELECT id_inventario, codigo, lote, cantidad, fecha_vencimiento "
        "FROM inventarios "
        "WHERE id_alimento = %s "
        "AND cantidad > 0 "
        "AND (fecha_vencimiento IS NULL OR fecha_vencimiento >= CURDATE()) "
        "ORDER BY (fecha_vencimiento IS NULL), fecha_vencimiento, id_inventario",
        (id_alimento,),
    )
    return cur.fetchall()


lotes_alimento = bd(_lotes_fefo)


@bd
def sugerir_lotes(cur, id_alimento, cantidad, reservado=None):
    """Propone de que lotes sacar 'cantidad' (FEFO).
    reservado = {id_inventario: cantidad} ya agregada a la lista en pantalla."""
    reservado = reservado or {}
    lotes = _lotes_fefo(cur, id_alimento)
    for lote in lotes:
        lote["cantidad"] = Decimal(lote["cantidad"]) - Decimal(reservado.get(lote["id_inventario"], 0))
    lotes_disponibles = [lote for lote in lotes if lote["cantidad"] > 0]
    return repartir_fefo(lotes_disponibles, cantidad)


@bd
def listar_movimientos(cur, busqueda="", tipo="Todos"):
    """Historial de entradas (donaciones y compras) y consumos (raciones) por lote. tipo: Todos, Entradas, Consumos."""
    texto = f"%{(busqueda or '').strip()}%"
    entradas = (
        "SELECT d.fecha_donacion AS fecha, "
        "CASE d.tipo_ingreso "
        "WHEN 'COMPRA' THEN 'Entrada (compra)' "
        "ELSE 'Entrada (donación)' "
        "END AS movimiento, "
        "a.nombre AS alimento, "
        "dd.lote AS lote, "
        "dd.cantidad AS cantidad, "
        "a.unidad AS unidad, "
        "d.codigo AS origen "
        "FROM detalle_donaciones dd "
        "JOIN donaciones d ON d.id_donacion = dd.id_donacion "
        "JOIN alimentos a ON a.id_alimento = dd.id_alimento "
        "WHERE (a.nombre LIKE %s OR dd.lote LIKE %s OR d.codigo LIKE %s)"
    )
    consumos = (
        "SELECT r.fecha_entrega AS fecha, "
        "'Consumo (raciones)' AS movimiento, "
        "a.nombre AS alimento, "
        "i.lote AS lote, "
        "dr.cantidad_consumida AS cantidad, "
        "a.unidad AS unidad, "
        "r.codigo AS origen "
        "FROM detalle_raciones dr "
        "JOIN raciones r ON r.id_racion = dr.id_racion "
        "JOIN inventarios i ON i.id_inventario = dr.id_inventario "
        "JOIN alimentos a ON a.id_alimento = i.id_alimento "
        "WHERE (a.nombre LIKE %s OR i.lote LIKE %s OR r.codigo LIKE %s)"
    )
    if tipo == "Entradas":
        consulta, parametros = entradas + " ORDER BY fecha DESC, origen DESC LIMIT 500", (texto,) * 3
    elif tipo == "Consumos":
        consulta, parametros = consumos + " ORDER BY fecha DESC, origen DESC LIMIT 500", (texto,) * 3
    else:
        consulta = f"({entradas}) UNION ALL ({consumos}) ORDER BY fecha DESC, origen DESC LIMIT 500"
        parametros = (texto,) * 6
    cur.execute(consulta, parametros)
    return cur.fetchall()
