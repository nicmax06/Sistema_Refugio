"""Ingresos de alimentos: donaciones y compras (los dos suman al inventario).
Cada producto ingresado forma un LOTE NUEVO con numero automatico: L + fecha + secuencia
(ejemplo: L20261127-01). En una COMPRA el donante es el propio albergue y se puede anotar el
costo de cada lote; el costo total se calcula sumando los lotes."""
from datetime import date, datetime
from decimal import Decimal

from Funciones.donantes import obtener_id_donante_albergue
from Funciones.permisos import es_admin, exigir_sesion
from Funciones.utilidades import ErrorNegocio, bd, insertar_con_codigo, obtener_id_comedor
from Funciones.validaciones import (MAXIMO_DECIMAL, VENCIMIENTO_MAX_ANIOS, limpiar_texto, sumar_anios,
                                    validar_cantidad_segun_unidad)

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
    cur.execute(
        "SELECT lote "
        "FROM inventarios "
        "WHERE id_comedor = %s "
        "AND id_alimento = %s "
        "AND lote LIKE %s",
        (id_comedor, id_alimento, prefijo + "-%"),
    )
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
def constancia_historica(usuario, motivo):
    """Texto que queda guardado como constancia de una operacion con fecha distinta a la actual."""
    return f"[HISTÓRICO {datetime.now():%d/%m/%Y %H:%M} por {usuario['nombre']}] {motivo}"


@bd
def registrar_ingreso(cur, tipo_ingreso, id_donante, fecha, observaciones, items, usuario=None, motivo_historico=""):
    """items = [{"id_alimento", "cantidad" (Decimal), "vencimiento" (date o None), "costo" (Decimal o None)}].
    Reglas:
      - La fecha es la de HOY. Solo el administrador puede registrar ingresos con otra fecha (historicos),
        y debe escribir un motivo, que queda como constancia en las observaciones.
      - Las COMPRAS solo las registra el administrador, el donante es el propio albergue y cada lote lleva costo.
      - Cada producto forma un lote nuevo (L + fecha + secuencia) y suma al inventario.
      - Todo se guarda en una transaccion: si algo falla, no queda nada a medias.
    Devuelve {"codigo": ..., "lotes": [(alimento, lote), ...]}."""
    exigir_sesion(usuario)
    if tipo_ingreso not in TIPOS_INGRESO:
        raise ErrorNegocio("El tipo de ingreso debe ser donación o compra.")
    es_compra = tipo_ingreso == "COMPRA"
    if es_compra and not es_admin(usuario):
        raise ErrorNegocio("Solo el administrador puede registrar compras.")
    if fecha is None or fecha > date.today():
        raise ErrorNegocio("La fecha del ingreso no puede ser futura.")

    observaciones = limpiar_texto(observaciones)
    if fecha != date.today():
        if not es_admin(usuario):
            raise ErrorNegocio("Solo el administrador puede registrar ingresos con una fecha anterior.")
        motivo = limpiar_texto(motivo_historico)
        if len(motivo) < 5:
            raise ErrorNegocio("Escriba el motivo del ingreso histórico (mínimo 5 caracteres).")
        observaciones = (observaciones + " " if observaciones else "") + constancia_historica(usuario, motivo)
    if len(observaciones) > 200:
        raise ErrorNegocio("Las observaciones (con el motivo) no pueden superar 200 caracteres.")
    if not items:
        raise ErrorNegocio("Agregue al menos un producto a la lista.")

    if es_compra:
        id_donante = obtener_id_donante_albergue(cur)          # compra propia del albergue
    else:
        if not id_donante:
            raise ErrorNegocio("Seleccione el donante.")
        cur.execute(
            "SELECT 1 "
            "FROM donantes "
            "WHERE id_donante = %s",
            (id_donante,),
        )
        if cur.fetchone() is None:
            raise ErrorNegocio("El donante seleccionado ya no existe.")

    # validar todos los productos antes de guardar nada
    limite_vencimiento = sumar_anios(date.today(), VENCIMIENTO_MAX_ANIOS)
    productos = []
    for item in items:
        cur.execute(
            "SELECT nombre, categoria, unidad "
            "FROM alimentos "
            "WHERE id_alimento = %s",
            (item["id_alimento"],),
        )
        alimento = cur.fetchone()
        if alimento is None:
            raise ErrorNegocio("Uno de los alimentos ya no existe en el catálogo.")
        if not alimento["categoria"] or not alimento["unidad"]:
            raise ErrorNegocio(f"El alimento {alimento['nombre']} no tiene categoría o unidad.")
        correcto, cantidad = validar_cantidad_segun_unidad(
            item["cantidad"], alimento["unidad"], f"La cantidad de {alimento['nombre']}")
        if not correcto:
            raise ErrorNegocio(cantidad)
        vence = item["vencimiento"]
        if vence is None:
            raise ErrorNegocio(f"Falta el vencimiento de {alimento['nombre']}.")
        if vence < date.today():
            raise ErrorNegocio("No se puede ingresar un producto que ya está vencido.")
        if vence > limite_vencimiento:
            raise ErrorNegocio(f"El vencimiento de {alimento['nombre']} es demasiado lejano.")
        costo = None
        if es_compra:
            if item.get("costo") is None:
                raise ErrorNegocio(f"Falta el costo del lote de {alimento['nombre']} (obligatorio en compras).")
            costo = Decimal(item["costo"]).quantize(Decimal("0.01"))
            if costo < 0 or costo > MAXIMO_DECIMAL:
                raise ErrorNegocio("El costo de un lote no es válido (no puede ser negativo).")
        productos.append((item["id_alimento"], alimento["nombre"], cantidad, vence, costo))

    costo_total = sum((p[4] for p in productos), Decimal("0")) if es_compra else None   # suma automatica de lotes
    if costo_total is not None and costo_total > MAXIMO_DECIMAL:
        raise ErrorNegocio("El costo total supera el máximo permitido.")

    id_comedor = obtener_id_comedor(cur)
    id_donacion, codigo = insertar_con_codigo(
        cur, "donaciones", "id_donacion", "ING",
        ("id_donante", "id_comedor", "fecha_donacion", "observaciones", "tipo_ingreso", "costo_total"),
        (id_donante, id_comedor, fecha, observaciones or None, tipo_ingreso, costo_total))

    lotes_asignados = []
    for id_alimento, nombre, cantidad, vence, costo in productos:
        # se bloquea el alimento para que dos ingresos simultaneos no reciban el mismo numero de lote
        cur.execute(
            "SELECT id_alimento "
            "FROM alimentos "
            "WHERE id_alimento = %s "
            "FOR UPDATE",
            (id_alimento,),
        )
        if cur.fetchone() is None:
            raise ErrorNegocio("Uno de los alimentos ya no existe en el catálogo.")
        lote = _siguiente_lote(cur, id_comedor, id_alimento, fecha)
        insertar_con_codigo(cur, "inventarios", "id_inventario", "INV",
                            ("id_comedor", "id_alimento", "lote", "cantidad", "fecha_vencimiento"),
                            (id_comedor, id_alimento, lote, cantidad, vence))
        insertar_con_codigo(cur, "detalle_donaciones", "id_detalle", "DET",
                            ("id_donacion", "id_alimento", "lote", "cantidad", "fecha_vencimiento", "costo_lote"),
                            (id_donacion, id_alimento, lote, cantidad, vence, costo))
        lotes_asignados.append((nombre, lote))
    return {"codigo": codigo, "lotes": lotes_asignados}


# ---------------- consultas ----------------
@bd
def listar_ingresos(cur, tipo=None, busqueda="", desde=None, hasta=None, usuario=None):
    """Historial de ingresos. El trabajador solo ve las donaciones; el administrador ve todo."""
    texto = f"%{limpiar_texto(busqueda)}%"
    if not es_admin(usuario):
        tipo = "DONACION"
    condiciones, parametros = ["(d.codigo LIKE %s OR dn.nombre LIKE %s)"], [texto, texto]
    if tipo:
        condiciones.append("d.tipo_ingreso = %s")
        parametros.append(tipo)
    if desde:
        condiciones.append("d.fecha_donacion >= %s")
        parametros.append(desde)
    if hasta:
        condiciones.append("d.fecha_donacion <= %s")
        parametros.append(hasta)
    cur.execute(
        "SELECT d.id_donacion, "
        "d.codigo, "
        "d.fecha_donacion AS fecha, "
        "d.tipo_ingreso AS tipo, "
        "dn.nombre AS origen, "
        "COUNT(dd.id_detalle) AS productos, "
        "d.costo_total AS costo, "
        "d.observaciones AS observaciones "
        "FROM donaciones d "
        "JOIN donantes dn ON dn.id_donante = d.id_donante "
        "LEFT JOIN detalle_donaciones dd ON dd.id_donacion = d.id_donacion "
        f"WHERE {' AND '.join(condiciones)} "
        "GROUP BY d.id_donacion, d.codigo, d.fecha_donacion, d.tipo_ingreso, "
        "dn.nombre, d.costo_total, d.observaciones "
        "ORDER BY d.fecha_donacion DESC, d.id_donacion DESC",
        tuple(parametros),
    )
    return cur.fetchall()


@bd
def detalle_ingreso(cur, id_donacion, usuario=None):
    cur.execute(
        "SELECT tipo_ingreso "
        "FROM donaciones "
        "WHERE id_donacion = %s",
        (id_donacion,),
    )
    fila = cur.fetchone()
    if fila is None:
        raise ErrorNegocio("No se encontró el ingreso seleccionado.")
    if fila["tipo_ingreso"] == "COMPRA" and not es_admin(usuario):
        raise ErrorNegocio("Solo el administrador puede ver las compras.")
    cur.execute(
        "SELECT a.nombre AS alimento, "
        "a.categoria, "
        "dd.lote, "
        "dd.cantidad, "
        "a.unidad, "
        "dd.fecha_vencimiento, "
        "dd.costo_lote AS costo "
        "FROM detalle_donaciones dd "
        "JOIN alimentos a ON a.id_alimento = dd.id_alimento "
        "WHERE dd.id_donacion = %s "
        "ORDER BY dd.id_detalle",
        (id_donacion,),
    )
    return cur.fetchall()
