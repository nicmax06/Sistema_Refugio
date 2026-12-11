"""Entrega de raciones y consumo de alimentos (descuento del inventario).
Una entrega guarda: la racion (total = alojados marcados + externos), las personas alojadas que recibieron
(detalle_beneficiarios_raciones) y los lotes consumidos (detalle_raciones), todo en una sola transaccion."""
from collections import OrderedDict
from datetime import date
from decimal import Decimal

from Funciones.donaciones import constancia_historica
from Funciones.permisos import es_admin, exigir_sesion
from Funciones.utilidades import ErrorNegocio, bd, obtener_id_comedor, siguiente_codigo
from Funciones.validaciones import MAXIMO_DECIMAL, limpiar_texto, validar_cantidad

COMIDAS = ("Desayuno", "Almuerzo", "Té", "Cena", "Otra")
# texto de la pantalla -> valor guardado en la columna tipo_comida de la base
MAPA_COMIDAS = {"Desayuno": "DESAYUNO", "Almuerzo": "ALMUERZO", "Té": "TE", "Cena": "CENA", "Otra": "OTRA"}


def _condicion_presencia(fecha):
    """Quien cuenta como 'alojado' en esa fecha: hoy, quien tiene la cama asignada ahora;
    en dias anteriores, quien tenia una ocupacion que abarcaba ese dia."""
    if fecha == date.today():
        return "o.fecha_salida IS NULL", ()
    return ("DATE(o.fecha_ingreso) <= %s AND (o.fecha_salida IS NULL OR DATE(o.fecha_salida) >= %s)",
            (fecha, fecha))


@bd
def entregadas_hoy(cur):
    """Suma de raciones confirmadas (guardadas) con fecha de hoy."""
    cur.execute(
        "SELECT COALESCE(SUM(cantidad), 0) AS total "
        "FROM raciones "
        "WHERE fecha_entrega = CURDATE()"
    )
    return int(cur.fetchone()["total"])


@bd
def resumen_entregas_hoy(cur):
    """Devuelve las cantidades entregadas hoy agrupadas por tipo de comida."""
    cur.execute(
        "SELECT tipo_comida, "
        "COALESCE(SUM(cantidad), 0) AS total "
        "FROM raciones "
        "WHERE fecha_entrega = CURDATE() "
        "GROUP BY tipo_comida"
    )
    totales = {fila["tipo_comida"]: int(fila["total"]) for fila in cur.fetchall()}
    return {nombre: totales.get(tipo, 0) for nombre, tipo in MAPA_COMIDAS.items()}


@bd
def promedio_historico(cur, dias=7):
    """Promedio diario de raciones por tipo de comida en los ultimos 'dias' dias (incluye hoy)."""
    cur.execute(
        "SELECT tipo_comida, "
        "COALESCE(SUM(cantidad), 0) AS total "
        "FROM raciones "
        "WHERE fecha_entrega BETWEEN DATE_SUB(CURDATE(), INTERVAL %s DAY) AND CURDATE() "
        "GROUP BY tipo_comida",
        (dias - 1,),
    )
    sumas = {fila["tipo_comida"]: int(fila["total"]) for fila in cur.fetchall()}
    tipos_comida = ("DESAYUNO", "ALMUERZO", "TE", "CENA", "OTRA")
    promedios = {tipo: round(sumas.get(tipo, 0) / dias) for tipo in tipos_comida}
    promedios["TOTAL"] = sum(promedios.values())
    return promedios


@bd
def alojados_disponibles(cur, fecha, tipo_comida, busqueda=""):
    """Personas alojadas en esa fecha que TODAVIA NO recibieron esa comida ese dia."""
    tipo_comida_bd = MAPA_COMIDAS.get(tipo_comida)
    if tipo_comida_bd is None:
        raise ErrorNegocio("Seleccione el tipo de comida.")
    texto = f"%{limpiar_texto(busqueda)}%"
    presencia, parametros_presencia = _condicion_presencia(fecha)
    cur.execute(
        "SELECT DISTINCT b.id_beneficiario, "
        "b.codigo, "
        "CONCAT_WS(' ', b.nombres, b.apellido_paterno, b.apellido_materno) AS nombre "
        "FROM ocupaciones o "
        "JOIN beneficiarios b ON b.id_beneficiario = o.id_beneficiario "
        f"WHERE {presencia} "
        "AND (b.nombres LIKE %s OR b.apellido_paterno LIKE %s OR b.codigo LIKE %s) "
        "AND NOT EXISTS ("
        "SELECT 1 "
        "FROM detalle_beneficiarios_raciones d "
        "JOIN raciones r ON r.id_racion = d.id_racion "
        "WHERE d.id_beneficiario = b.id_beneficiario "
        "AND r.fecha_entrega = %s "
        "AND r.tipo_comida = %s"
        ") "
        "ORDER BY nombre",
        parametros_presencia + (texto, texto, texto, fecha, tipo_comida_bd),
    )
    return cur.fetchall()


@bd
def registrar_raciones(cur, fecha, tipo_comida, ids_alojados, externos, observaciones, consumo,
                       usuario=None, motivo_historico="", total_esperado=None):
    """ids_alojados = ids de los beneficiarios alojados que recibieron la comida.
    externos = personas externas (entero >= 0). total = alojados + externos.
    consumo = [(id_inventario, cantidad Decimal), ...] (lotes elegidos).
    Reglas: fecha de hoy (solo el administrador corrige dias anteriores, con motivo); nadie recibe dos veces la misma
    comida el mismo dia; el inventario solo se descuenta si TODO se guarda (si algo falla, rollback)."""
    exigir_sesion(usuario)
    tipo_comida_bd = MAPA_COMIDAS.get(tipo_comida)
    if tipo_comida_bd is None:
        raise ErrorNegocio("Seleccione el tipo de comida.")
    if fecha is None or fecha > date.today():
        raise ErrorNegocio("La fecha de atención no puede ser futura.")

    observaciones = limpiar_texto(observaciones)
    if fecha != date.today():
        if not es_admin(usuario):
            raise ErrorNegocio("Solo el administrador puede corregir raciones de días anteriores.")
        motivo = limpiar_texto(motivo_historico)
        if len(motivo) < 5:
            raise ErrorNegocio("Escriba el motivo de la corrección histórica (mínimo 5 caracteres).")
        observaciones = (observaciones + " " if observaciones else "") + constancia_historica(usuario, motivo)
    if len(observaciones) > 200:
        raise ErrorNegocio("Las observaciones (con el motivo) no pueden superar 200 caracteres.")

    if isinstance(externos, bool) or not isinstance(externos, int) or externos < 0:
        raise ErrorNegocio("Los externos deben ser un número entero igual o mayor a cero.")
    ids_alojados = [int(id_beneficiario) for id_beneficiario in ids_alojados]
    if len(set(ids_alojados)) != len(ids_alojados):
        raise ErrorNegocio("Hay beneficiarios marcados más de una vez.")
    total = len(ids_alojados) + externos
    if total <= 0:
        raise ErrorNegocio("Marque al menos un alojado o indique personas externas.")
    if total_esperado is not None and total != total_esperado:
        raise ErrorNegocio("El total no coincide con las personas marcadas más los externos.")
    if not consumo:
        raise ErrorNegocio("Agregue los alimentos usados en la preparación.")

    if ids_alojados:
        marcas = ", ".join(["%s"] * len(ids_alojados))
        presencia, parametros_presencia = _condicion_presencia(fecha)
        cur.execute(
            "SELECT DISTINCT o.id_beneficiario "
            "FROM ocupaciones o "
            f"WHERE o.id_beneficiario IN ({marcas}) "
            f"AND {presencia}",
            tuple(ids_alojados) + parametros_presencia,
        )
        beneficiarios_presentes = {
            fila["id_beneficiario"] for fila in cur.fetchall()
        }
        if any(id_beneficiario not in beneficiarios_presentes for id_beneficiario in ids_alojados):
            raise ErrorNegocio("Hay personas marcadas que no tienen una cama asignada en esa fecha.")
        cur.execute(
            "SELECT DISTINCT b.codigo "
            "FROM detalle_beneficiarios_raciones d "
            "JOIN raciones r ON r.id_racion = d.id_racion "
            "JOIN beneficiarios b ON b.id_beneficiario = d.id_beneficiario "
            "WHERE r.fecha_entrega = %s "
            "AND r.tipo_comida = %s "
            f"AND d.id_beneficiario IN ({marcas})",
            (fecha, tipo_comida_bd) + tuple(ids_alojados),
        )
        repetidos = [fila["codigo"] for fila in cur.fetchall()]
        if repetidos:
            raise ErrorNegocio("Ya recibieron esta comida en esa fecha: " + ", ".join(repetidos))

    # Si un lote aparece varias veces en la lista, se suman sus cantidades (siempre del MISMO lote y alimento).
    consumo_por_lote = OrderedDict()
    for id_inventario, cantidad in consumo:
        correcto, cantidad = validar_cantidad(cantidad, "Las cantidades de alimentos")
        if not correcto:
            raise ErrorNegocio(cantidad)
        total_lote = consumo_por_lote.get(id_inventario, Decimal("0")) + cantidad
        if total_lote > MAXIMO_DECIMAL:
            raise ErrorNegocio("La cantidad total de un lote supera el máximo permitido.")
        consumo_por_lote[id_inventario] = total_lote
    for id_inventario, cantidad in consumo_por_lote.items():
        cur.execute(
            "SELECT lote, cantidad, fecha_vencimiento "
            "FROM inventarios "
            "WHERE id_inventario = %s "
            "FOR UPDATE",
            (id_inventario,),
        )
        lote = cur.fetchone()
        if lote is None:
            raise ErrorNegocio("Uno de los lotes ya no existe.")
        if lote["fecha_vencimiento"] is not None and lote["fecha_vencimiento"] < date.today():
            raise ErrorNegocio(f"El lote {lote['lote']} está vencido y no se puede usar.")
        if Decimal(lote["cantidad"]) < cantidad:
            raise ErrorNegocio(f"Stock insuficiente en el lote {lote['lote']}: hay "
                               f"{Decimal(lote['cantidad']):.2f} y se usarían {cantidad:.2f}.")

    id_comedor = obtener_id_comedor(cur)
    codigo = siguiente_codigo(cur, "raciones", "id_racion", "RAC")
    cur.execute(
        "INSERT INTO raciones ("
        "codigo, id_comedor, fecha_entrega, tipo_comida, cantidad, "
        "cantidad_alojados, cantidad_externos, observaciones"
        ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (codigo, id_comedor, fecha, tipo_comida_bd, total, len(ids_alojados), externos, observaciones or None),
    )
    id_racion = cur.lastrowid

    if ids_alojados:
        cur.executemany(
            "INSERT INTO detalle_beneficiarios_raciones (id_racion, id_beneficiario) "
            "VALUES (%s, %s)",
            [(id_racion, id_beneficiario) for id_beneficiario in ids_alojados],
        )
    for id_inventario, cantidad in consumo_por_lote.items():
        cur.execute(
            "INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida) "
            "VALUES (%s, %s, %s)",
            (id_racion, id_inventario, cantidad),
        )
        cur.execute(
            "UPDATE inventarios "
            "SET cantidad = cantidad - %s "
            "WHERE id_inventario = %s AND cantidad >= %s",
            (cantidad, id_inventario, cantidad),
        )
        if cur.rowcount != 1:
            raise ErrorNegocio("El stock cambió mientras se guardaba la entrega. Intente nuevamente.")
    return codigo
