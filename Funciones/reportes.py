"""Los 5 reportes del sistema (solo administrador). Cada funcion reporte_*() consulta la base y devuelve
(True, datos) con esta forma:
    {"columnas": [...], "filas": [[...], ...],
     "indicadores": [("Nombre", "valor"), ...],
     "grafica": {"tipo": "barras" | "lineas", "titulo": ..., "x": [...], "y": "...",
                 "series": {"Nombre": [valores]}}}
Los calculos estadisticos estan en las funciones armar_*(), que no usan la base de datos.
Si no hay datos, los indicadores salen en cero, la tabla vacia y la grafica sin puntos (sin errores)."""
import csv
from collections import Counter, OrderedDict, defaultdict
from datetime import date, datetime, timedelta

from Funciones.estadistica import porcentaje, promedio
from Funciones.inventarios import ESTADOS_RIESGO, estado_lote
from Funciones.permisos import exigir_admin
from Funciones.utilidades import bd
from Funciones.validaciones import RANGOS_EDAD, calcular_edad, rango_edad

PERIODOS = ("Hoy", "Últimos 7 días", "Últimos 30 días", "Todo el historial", "Personalizado")
TIPOS_REPORTE = ("Ocupación", "Inventario y vencimientos", "Ingresos de alimentos",
                 "Raciones entregadas", "Edades")
HISTORIAL_DESDE = date(2000, 1, 1)    # 'Todo el historial' empieza aqui y luego se ajusta al primer registro
NOMBRES_COMIDA = OrderedDict([("DESAYUNO", "Desayuno"), ("ALMUERZO", "Almuerzo"), ("TE", "Té"),
                              ("CENA", "Cena"), ("OTRA", "Otra")])


def rango_periodo(nombre, hoy=None):
    """Devuelve (desde, hasta) del periodo elegido; None si es 'Personalizado'."""
    hoy = hoy or date.today()
    if nombre == "Hoy":
        return hoy, hoy
    if nombre == "Últimos 7 días":
        return hoy - timedelta(days=6), hoy
    if nombre == "Últimos 30 días":
        return hoy - timedelta(days=29), hoy
    if nombre == "Todo el historial":
        return HISTORIAL_DESDE, hoy
    return None


def dias_del_rango(desde, hasta):
    return [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]


def _ajustar_historial(desde, hasta, fechas):
    """En 'Todo el historial' el periodo empieza en el primer registro; si no, el promedio diario saldria ~0."""
    if desde == HISTORIAL_DESDE:
        return min(fechas) if fechas else hasta
    return desde


def _dia(fecha):
    return fecha.strftime("%d/%m/%Y") if fecha else ""


def _grafica(tipo, titulo, x, y, series):
    return {"tipo": tipo, "titulo": titulo, "x": x, "y": y, "series": series}


# =====================================================================
# 1) OCUPACION (actual e historica por separado)
# =====================================================================
def armar_reporte_ocupacion(filas, vista, desde, hasta, ahora=None):
    """Tasa de ocupacion = ocupadas / habilitadas x 100 (AHORA).
    Estadia promedio = suma de dias de las estadias CERRADAS / numero de estadias cerradas (historica)."""
    ahora = ahora or datetime.now()
    desde = _ajustar_historial(
        desde, hasta, [fila["fecha_ingreso"].date() for fila in filas]
    )
    filas_tabla = []
    estancias_cerradas = []
    estancias_en_curso = 0
    for fila in filas:
        ingreso, salida = fila["fecha_ingreso"], fila["fecha_salida"]
        if salida:
            dias_estadia = (salida - ingreso).days
            estancias_cerradas.append(
                (salida - ingreso).total_seconds() / 86400
            )
            tipo_ocupacion = "Histórica"
        else:
            dias_estadia = (ahora - ingreso).days
            estancias_en_curso += 1
            tipo_ocupacion = "Actual"
        filas_tabla.append([
            fila["codigo"],
            fila["persona"],
            fila["cama"],
            ingreso.strftime("%d/%m/%Y %H:%M"),
            salida.strftime("%d/%m/%Y %H:%M") if salida else "En curso",
            str(dias_estadia),
            tipo_ocupacion,
        ])
    ingresos_en_periodo = [
        fila for fila in filas
        if desde <= fila["fecha_ingreso"].date() <= hasta
    ]
    ingresos_por_dia = Counter(
        fila["fecha_ingreso"].date() for fila in ingresos_en_periodo
    )
    fechas = sorted(ingresos_por_dia)
    ocupadas, habilitadas = int(vista["camas_ocupadas"]), int(vista["camas_habilitadas"])
    return {
        "columnas": ["Código", "Persona", "Cama", "Ingreso", "Salida", "Días de estadía", "Ocupación"],
        "filas": filas_tabla,
        "indicadores": [
            ("Ocupación ACTUAL (hoy)",
             f"{porcentaje(ocupadas, habilitadas):.1f} %  ({ocupadas} de {habilitadas} camas habilitadas)"),
            ("Estancias en curso (actuales)", str(estancias_en_curso)),
            ("Estancias cerradas (históricas)", str(len(estancias_cerradas))),
            ("Estadía promedio (históricas)", f"{promedio(estancias_cerradas):.0f} días"),
            ("Ingresos en el periodo", str(len(ingresos_en_periodo))),
        ],
        "grafica": _grafica("barras", "Ingresos por día", [fecha.strftime("%d/%m") for fecha in fechas],
                            "Personas ingresadas", {"Ingresos": [ingresos_por_dia[fecha] for fecha in fechas]}) if fechas
        else _grafica("barras", "Ingresos por día", [], "Personas ingresadas", {}),
    }


@bd
def reporte_ocupacion(cur, desde, hasta, usuario=None):
    exigir_admin(usuario, "ver los reportes")
    cur.execute(
        "SELECT o.codigo, "
        "CONCAT_WS(' ', b.nombres, b.apellido_paterno, b.apellido_materno) AS persona, "
        "c.codigo AS cama, o.fecha_ingreso, o.fecha_salida "
        "FROM ocupaciones o "
        "JOIN beneficiarios b ON b.id_beneficiario = o.id_beneficiario "
        "JOIN camas c ON c.id_cama = o.id_cama "
        "WHERE DATE(o.fecha_ingreso) <= %s "
        "AND (o.fecha_salida IS NULL OR DATE(o.fecha_salida) >= %s) "
        "ORDER BY o.fecha_ingreso",
        (hasta, desde),
    )
    filas = cur.fetchall()
    cur.execute("SELECT camas_ocupadas, camas_habilitadas FROM vista_ocupacion_albergue LIMIT 1")
    vista = cur.fetchone() or {"camas_ocupadas": 0, "camas_habilitadas": 0}
    return armar_reporte_ocupacion(filas, vista, desde, hasta)


# =====================================================================
# 2) INVENTARIO Y VENCIMIENTOS
# =====================================================================
def armar_reporte_inventario(filas):
    """% de lotes por vencer = lotes por vencer o vencidos / lotes con stock x 100.
    Las cantidades NO se suman entre alimentos distintos (tienen unidades diferentes)."""
    filas_tabla = []
    lotes_en_riesgo = 0
    stock_por_alimento = OrderedDict()
    for fila in filas:
        estado = estado_lote(fila["cantidad"], fila["dias"])
        if estado in ESTADOS_RIESGO:
            lotes_en_riesgo += 1
        filas_tabla.append([
            fila["alimento"],
            fila["lote"],
            f"{fila['cantidad']:.2f}",
            fila["unidad"],
            _dia(fila["fecha_vencimiento"]) or "Sin vencimiento",
            "" if fila["dias"] is None else fila["dias"],
            estado,
        ])
        nombre_alimento = f"{fila['alimento']} ({fila['unidad']})"
        stock_por_alimento[nombre_alimento] = (
            stock_por_alimento.get(nombre_alimento, 0) + float(fila["cantidad"])
        )
    total_lotes = len(filas)
    return {
        "columnas": ["Alimento", "Lote", "Cantidad", "Unidad", "Vencimiento", "Días restantes", "Estado"],
        "filas": filas_tabla,
        "indicadores": [
            ("Lotes con stock", str(total_lotes)),
            ("Lotes por vencer o vencidos", str(lotes_en_riesgo)),
            ("% de lotes por vencer o vencidos", f"{porcentaje(lotes_en_riesgo, total_lotes):.1f} %"),
        ],
        "grafica": _grafica(
            "barras",
            "Stock actual por alimento",
            list(stock_por_alimento.keys()),
            "Cantidad (según la unidad de cada alimento)",
            {"Stock": list(stock_por_alimento.values())},
        ),
    }


@bd
def reporte_inventario(cur, usuario=None):
    exigir_admin(usuario, "ver los reportes")
    cur.execute(
        "SELECT a.nombre AS alimento, i.lote, i.cantidad, a.unidad, "
        "i.fecha_vencimiento, "
        "DATEDIFF(i.fecha_vencimiento, CURDATE()) AS dias "
        "FROM inventarios i "
        "JOIN alimentos a ON a.id_alimento = i.id_alimento "
        "WHERE i.cantidad > 0 "
        "ORDER BY (i.fecha_vencimiento IS NULL), i.fecha_vencimiento, a.nombre"
    )
    return armar_reporte_inventario(cur.fetchall())


# =====================================================================
# 3) INGRESOS DE ALIMENTOS (donaciones y compras)
# =====================================================================
def armar_reporte_ingresos(filas):
    """Promedio por ingreso = cantidad total ingresada / numero de ingresos.
    % de donaciones = donaciones / total de ingresos x 100."""
    total_ingresos = len(filas)
    total_donaciones = sum(1 for fila in filas if fila["tipo"] == "DONACION")
    cantidades_ingresadas = [float(fila["cantidad"]) for fila in filas]
    gasto_compras = sum(
        float(fila["costo"]) for fila in filas if fila["costo"] is not None
    )
    filas_tabla = [
        [
            fila["codigo"],
            _dia(fila["fecha"]),
            "Donación" if fila["tipo"] == "DONACION" else "Compra",
            fila["origen"],
            fila["productos"],
            f"{float(fila['cantidad']):.2f}",
            "" if fila["costo"] is None else f"{float(fila['costo']):.2f}",
        ]
        for fila in filas
    ]
    fechas_ingreso = sorted({fila["fecha"] for fila in filas})
    cantidades_por_tipo = {"Donación": [], "Compra": []}
    for fecha in fechas_ingreso:
        cantidades_por_tipo["Donación"].append(
            sum(
                float(fila["cantidad"])
                for fila in filas
                if fila["fecha"] == fecha and fila["tipo"] == "DONACION"
            )
        )
        cantidades_por_tipo["Compra"].append(
            sum(
                float(fila["cantidad"])
                for fila in filas
                if fila["fecha"] == fecha and fila["tipo"] == "COMPRA"
            )
        )
    return {
        "columnas": ["Código", "Fecha", "Tipo", "Donante", "Productos", "Cantidad total", "Costo (Bs.)"],
        "filas": filas_tabla,
        "indicadores": [
            (
                "Ingresos en el periodo",
                f"{total_ingresos}  "
                f"({total_donaciones} donaciones y "
                f"{total_ingresos - total_donaciones} compras)",
            ),
            ("Promedio de cantidad por ingreso", f"{promedio(cantidades_ingresadas):.1f}"),
            ("% de donaciones", f"{porcentaje(total_donaciones, total_ingresos):.1f} %"),
            (
                "% de compras",
                f"{porcentaje(total_ingresos - total_donaciones, total_ingresos):.1f} %",
            ),
            ("Gasto total en compras", f"Bs. {gasto_compras:.2f}"),
        ],
        "grafica": _grafica(
            "barras",
            "Cantidad ingresada por fecha",
            [fecha.strftime("%d/%m") for fecha in fechas_ingreso],
            "Cantidad ingresada",
            cantidades_por_tipo if fechas_ingreso else {},
        ),
    }


@bd
def reporte_ingresos(cur, desde, hasta, usuario=None):
    exigir_admin(usuario, "ver los reportes")
    cur.execute(
        "SELECT d.codigo, d.fecha_donacion AS fecha, d.tipo_ingreso AS tipo, "
        "dn.nombre AS origen, COUNT(dd.id_detalle) AS productos, "
        "COALESCE(SUM(dd.cantidad), 0) AS cantidad, d.costo_total AS costo "
        "FROM donaciones d "
        "JOIN donantes dn ON dn.id_donante = d.id_donante "
        "JOIN detalle_donaciones dd ON dd.id_donacion = d.id_donacion "
        "WHERE d.fecha_donacion BETWEEN %s AND %s "
        "GROUP BY d.id_donacion, d.codigo, d.fecha_donacion, d.tipo_ingreso, "
        "dn.nombre, d.costo_total "
        "ORDER BY d.fecha_donacion, d.id_donacion",
        (desde, hasta),
    )
    return armar_reporte_ingresos(cur.fetchall())


# =====================================================================
# 4) RACIONES ENTREGADAS (por tipo de comida, alojados vs externos, por fecha)
# =====================================================================
def armar_reporte_raciones(filas, desde, hasta):
    """Promedio diario = SUM(cantidad) del periodo / dias del periodo.
    Se separan los tipos de comida y las personas alojadas de las externas."""
    desde = _ajustar_historial(desde, hasta, [fila["fecha"] for fila in filas])
    dias_periodo = dias_del_rango(desde, hasta) or [hasta]
    cantidad_dias = len(dias_periodo)
    total_raciones = sum(int(fila["total"]) for fila in filas)
    raciones_alojados = sum(int(fila["alojados"]) for fila in filas)
    raciones_externos = sum(int(fila["externos"]) for fila in filas)
    raciones_por_comida = OrderedDict((codigo, 0) for codigo in NOMBRES_COMIDA)
    raciones_por_dia = Counter()
    raciones_por_dia_y_comida = defaultdict(int)
    for fila in filas:
        codigo_comida = fila["comida"]
        fecha_entrega = fila["fecha"]
        cantidad = int(fila["total"])
        raciones_por_comida[codigo_comida] = (
            raciones_por_comida.get(codigo_comida, 0) + cantidad
        )
        raciones_por_dia[fecha_entrega] += cantidad
        raciones_por_dia_y_comida[(fecha_entrega, codigo_comida)] += cantidad
    dia_mayor_entrega = (
        max(raciones_por_dia.items(), key=lambda par: par[1])
        if raciones_por_dia
        else None
    )

    indicadores = [
        ("Total de raciones entregadas", str(total_raciones)),
        (
            "Promedio diario",
            f"{total_raciones / cantidad_dias:.1f} raciones por día  "
            f"({cantidad_dias} días)",
        ),
        ("Alojados", f"{raciones_alojados}  ({porcentaje(raciones_alojados, total_raciones):.1f} %)"),
        ("Externos", f"{raciones_externos}  ({porcentaje(raciones_externos, total_raciones):.1f} %)"),
    ]
    for codigo_comida, nombre_comida in NOMBRES_COMIDA.items():
        if codigo_comida != "OTRA" or raciones_por_comida[codigo_comida] > 0:
            cantidad_comida = raciones_por_comida[codigo_comida]
            indicadores.append((
                nombre_comida,
                f"{cantidad_comida} raciones · promedio diario "
                f"{cantidad_comida / cantidad_dias:.1f}",
            ))
    texto_dia_mayor_entrega = (
        f"{_dia(dia_mayor_entrega[0])} ({dia_mayor_entrega[1]} raciones)"
        if dia_mayor_entrega
        else "Sin datos"
    )
    indicadores.append(("Día de mayor entrega", texto_dia_mayor_entrega))

    if filas:
        dias_grafica = (
            dias_periodo
            if len(dias_periodo) <= 62
            else sorted(raciones_por_dia)
        )
        series_grafica = OrderedDict()
        for codigo_comida, nombre_comida in NOMBRES_COMIDA.items():
            if raciones_por_comida[codigo_comida] > 0:
                series_grafica[nombre_comida] = [
                    raciones_por_dia_y_comida.get((fecha, codigo_comida), 0)
                    for fecha in dias_grafica
                ]
        series_grafica["Total"] = [
            raciones_por_dia.get(fecha, 0) for fecha in dias_grafica
        ]
        grafica = _grafica(
            "lineas",
            "Raciones entregadas por día",
            [fecha.strftime("%d/%m") for fecha in dias_grafica],
            "Raciones",
            series_grafica,
        )
    else:
        grafica = _grafica("lineas", "Raciones entregadas por día", [], "Raciones", {})
    return {
        "columnas": ["Código", "Fecha", "Comida", "Alojados", "Externos", "Total"],
        "filas": [
            [
                fila["codigo"],
                _dia(fila["fecha"]),
                NOMBRES_COMIDA.get(fila["comida"], fila["comida"]),
                fila["alojados"],
                fila["externos"],
                fila["total"],
            ]
            for fila in filas
        ],
        "indicadores": indicadores,
        "grafica": grafica,
    }


@bd
def reporte_raciones(cur, desde, hasta, usuario=None):
    exigir_admin(usuario, "ver los reportes")
    cur.execute(
        "SELECT codigo, fecha_entrega AS fecha, tipo_comida AS comida, "
        "cantidad_alojados AS alojados, cantidad_externos AS externos, "
        "cantidad AS total "
        "FROM raciones "
        "WHERE fecha_entrega BETWEEN %s AND %s "
        "ORDER BY fecha_entrega, id_racion",
        (desde, hasta),
    )
    return armar_reporte_raciones(cur.fetchall(), desde, hasta)


# =====================================================================
# 5) EDADES (beneficiarios activos, edad real a la fecha del reporte)
# =====================================================================
def armar_reporte_edades(filas, hoy=None):
    """% por rango = personas del rango / personas con fecha de nacimiento x 100.
    Edad promedio = suma de edades / numero de personas."""
    personas_con_fecha = [
        fila for fila in filas if fila["fecha_nacimiento"]
    ]
    personas_sin_fecha = len(filas) - len(personas_con_fecha)
    filas_tabla = []
    edades = []
    personas_por_rango = OrderedDict((rango[0], 0) for rango in RANGOS_EDAD)
    for fila in personas_con_fecha:
        edad = calcular_edad(fila["fecha_nacimiento"], hoy)
        rango = rango_edad(edad)
        edades.append(edad)
        personas_por_rango[rango] = personas_por_rango.get(rango, 0) + 1
        filas_tabla.append([
            fila["codigo"],
            fila["nombre"],
            _dia(fila["fecha_nacimiento"]),
            edad,
            rango,
        ])
    total_personas_con_fecha = len(personas_con_fecha)
    indicadores = [
        ("Personas incluidas", str(total_personas_con_fecha)),
        ("Edad promedio", f"{promedio(edades):.1f} años"),
    ]
    indicadores += [
        (
            f"% {rango}",
            f"{porcentaje(cantidad, total_personas_con_fecha):.1f} %  "
            f"({cantidad})",
        )
        for rango, cantidad in personas_por_rango.items()
    ]
    indicadores.append((
        "Sin fecha de nacimiento (no incluidas)",
        str(personas_sin_fecha),
    ))
    return {
        "columnas": ["Código", "Persona", "Fecha de nacimiento", "Edad", "Rango"],
        "filas": filas_tabla,
        "indicadores": indicadores,
        "grafica": _grafica(
            "barras",
            "Personas por rango de edad",
            list(personas_por_rango.keys()),
            "Personas",
            {"Personas": list(personas_por_rango.values())},
        ) if total_personas_con_fecha
        else _grafica("barras", "Personas por rango de edad", [], "Personas", {}),
    }


@bd
def reporte_edades(cur, desde, hasta, usuario=None):
    exigir_admin(usuario, "ver los reportes")
    cur.execute(
        "SELECT codigo, "
        "CONCAT_WS(' ', nombres, apellido_paterno, apellido_materno) AS nombre, "
        "fecha_nacimiento "
        "FROM beneficiarios "
        "WHERE estado = 'ACTIVO' "
        "AND fecha_registro BETWEEN %s AND %s "
        "ORDER BY apellido_paterno, nombres",
        (desde, hasta),
    )
    return armar_reporte_edades(cur.fetchall())


# =====================================================================
# EXPORTAR
# =====================================================================
def exportar_csv(columnas, filas, ruta):
    """Guarda la tabla del reporte en un CSV (separado por ';' para que Excel lo abra bien)."""
    try:
        with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
            escritor = csv.writer(archivo, delimiter=";")
            escritor.writerow(columnas)
            escritor.writerows(filas)
        return True, ruta
    except OSError as error:
        return False, f"No se pudo guardar el archivo: {error}"
