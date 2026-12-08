"""Validaciones y calculos simples reutilizables (no usan la base de datos)."""
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# ---------------- documento de identidad ----------------
# Regla acordada: el documento se guarda como texto.
#   Carnet de identidad: de 5 a 10 numeros al inicio y, OPCIONALMENTE, 2 letras al final
#   (extension departamental). Ejemplos: 1234567  o  1234567LP
def validar_documento(tipo, numero):
    """Devuelve (True, documento_normalizado) o (False, mensaje).
    Se guarda en MAYUSCULAS y sin espacios ni guiones."""
    numero = (numero or "").strip().upper().replace(" ", "").replace("-", "")
    if not numero:
        return False, "Ingrese el número de documento."
    tipo = (tipo or "").strip().lower()
    if "carnet" in tipo:
        if not re.fullmatch(r"[0-9]{5,10}([A-Z]{2})?", numero):
            return False, ("El carnet debe tener de 5 a 10 números y, si corresponde, 2 letras al "
                           "final (extensión). Ejemplos: 1234567 o 1234567LP")
    elif "pasaporte" in tipo:
        if not re.fullmatch(r"[A-Z0-9]{5,15}", numero):
            return False, "El pasaporte debe tener de 5 a 15 letras o números, sin símbolos."
    elif tipo == "otro":
        if not re.fullmatch(r"[A-Z0-9]{3,20}", numero):
            return False, "El documento debe tener de 3 a 20 letras o números, sin símbolos."
    else:
        return False, "Seleccione un tipo de documento válido."
    return True, numero


# ---------------- numeros ----------------
MAXIMO_DECIMAL = Decimal("99999999.99")      # limite de las columnas DECIMAL(10, 2)
_PATRON_DECIMAL = re.compile(r"(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)")


def validar_cantidad(texto, nombre="La cantidad", permitir_cero=False):
    """Acepta decimales con punto o coma. Devuelve (True, Decimal) o (False, mensaje)."""
    texto = str(texto).strip()
    if not _PATRON_DECIMAL.fullmatch(texto):
        return False, f"{nombre} debe ser un número (use punto o coma decimal)."
    try:
        valor = Decimal(texto.replace(",", "."))
    except (InvalidOperation, ValueError):
        return False, f"{nombre} debe ser un número."
    if not valor.is_finite():
        return False, f"{nombre} debe ser un número."
    if valor < 0 or (valor == 0 and not permitir_cero):
        return False, f"{nombre} debe ser mayor que 0."
    if valor > MAXIMO_DECIMAL:
        return False, f"{nombre} supera el máximo permitido ({MAXIMO_DECIMAL})."
    try:
        redondeado = valor.quantize(Decimal("0.01"))
    except InvalidOperation:
        return False, f"{nombre} admite como máximo dos decimales."
    if valor != redondeado:
        return False, f"{nombre} admite como máximo dos decimales."
    valor = redondeado
    if valor == 0 and not permitir_cero:
        return False, f"{nombre} debe ser como mínimo 0.01."
    return True, valor


def validar_entero(texto, nombre="El valor", minimo=0, maximo=1_000_000):
    texto = str(texto).strip()
    if texto == "":
        texto = "0"
    if not (texto.isascii() and texto.isdigit()):
        return False, f"{nombre} debe ser un número entero (sin letras ni signos)."
    try:
        valor = int(texto)
    except ValueError:
        return False, f"{nombre} no puede superar {maximo}."
    if valor < minimo:
        return False, f"{nombre} debe ser como mínimo {minimo}."
    if valor > maximo:
        return False, f"{nombre} no puede superar {maximo}."
    return True, valor


# ---------------- fechas ----------------
def texto_a_fecha(texto):
    """'25/11/2026' -> date. Lanza ValueError si no es una fecha real."""
    return datetime.strptime(texto.strip(), "%d/%m/%Y").date()


def fecha_a_texto(fecha):
    return fecha.strftime("%d/%m/%Y") if fecha else ""


def validar_fecha(texto, nombre="La fecha", obligatoria=True, permitir_futura=True):
    """Devuelve (True, date | None) o (False, mensaje)."""
    texto = (texto or "").strip()
    if not texto or texto.lower() == "dd/mm/aaaa":
        return (False, f"Complete el campo: {nombre}") if obligatoria else (True, None)
    try:
        fecha = texto_a_fecha(texto)
    except ValueError:
        return False, f"{nombre} no es una fecha válida. Use el formato dd/mm/aaaa."
    if not permitir_futura and fecha > date.today():
        return False, f"{nombre} no puede ser una fecha futura."
    return True, fecha


EDAD_MAXIMA = 120      # una fecha de nacimiento mas antigua que esto no es razonable


def validar_fecha_nacimiento(texto):
    """Fecha de nacimiento OPCIONAL. Devuelve (True, date | None) o (False, mensaje).
    Rechaza fechas inexistentes, futuras o de mas de EDAD_MAXIMA anios (ej. el anio 1000)."""
    texto = (texto or "").strip()
    if not texto:
        return True, None
    if len(texto) != 10:
        return False, "La fecha debe tener el formato dd/mm/aaaa (ejemplo: 05/03/1990)."
    correcto, fecha = validar_fecha(texto, "La fecha de nacimiento", permitir_futura=False)
    if not correcto:
        return False, fecha
    if calcular_edad(fecha) > EDAD_MAXIMA:
        return False, f"La fecha de nacimiento no es razonable (más de {EDAD_MAXIMA} años)."
    return True, fecha


def formatear_fecha(texto, previo=""):
    """Da formato dd/mm/aaaa a lo que el usuario escribio: solo digitos, maximo 8,
    y una '/' despues del dia y del mes. 'previo' es el texto anterior; sirve para que
    al borrar una '/' tambien se borre el digito que la precede (si no, quedaria trabado)."""
    digitos = "".join(c for c in texto if c.isdigit())
    if len(texto) < len(previo):
        previos = "".join(c for c in previo if c.isdigit())
        if digitos and digitos == previos:      # solo se borro una "/"
            digitos = digitos[:-1]
    digitos = digitos[:8]
    resultado = digitos[:2]
    if len(digitos) >= 2:
        resultado += "/"
    resultado += digitos[2:4]
    if len(digitos) >= 4:
        resultado += "/"
    resultado += digitos[4:8]
    return resultado


VENCIMIENTO_MAX_ANIOS = 15    # un vencimiento mas lejano que esto no es razonable


def sumar_anios(fecha, anios):
    try:
        return fecha.replace(year=fecha.year + anios)
    except ValueError:                      # 29 de febrero
        return fecha.replace(year=fecha.year + anios, day=28)


def validar_fecha_vencimiento(texto):
    """Vencimiento obligatorio: fecha real, no anterior a hoy y no mayor a 15 anios."""
    texto = (texto or "").strip()
    if not texto:
        return False, "Complete el campo: El vencimiento."
    if len(texto) != 10:
        return False, "El vencimiento debe tener el formato dd/mm/aaaa (ejemplo: 25/12/2027)."
    correcto, fecha = validar_fecha(texto, "El vencimiento")
    if not correcto:
        return False, fecha
    hoy = date.today()
    if fecha < hoy:
        return False, "El vencimiento no puede ser anterior a hoy."
    if fecha > sumar_anios(hoy, VENCIMIENTO_MAX_ANIOS):
        return False, f"El vencimiento es demasiado lejano (máximo {VENCIMIENTO_MAX_ANIOS} años)."
    return True, fecha


def validar_cantidad_segun_unidad(texto, unidad, nombre="La cantidad"):
    """Cantidad mayor que 0. Los alimentos en 'unidades' se cuentan de a uno (enteros); kg y litros admiten decimales."""
    correcto, valor = validar_cantidad(texto, nombre)
    if correcto and unidad == "unidades" and valor != valor.to_integral_value():
        return False, f"{nombre} de un alimento en unidades debe ser un número entero."
    return correcto, valor


# ---------------- edad ----------------
RANGOS_EDAD = (
    ("Niñez (0-11)", 0, 11),
    ("Adolescencia (12-17)", 12, 17),
    ("Adultez (18-59)", 18, 59),
    ("Adulto mayor (60+)", 60, 200),
)


def calcular_edad(fecha_nacimiento, hoy=None):
    hoy = hoy or date.today()
    ya_cumplio = (hoy.month, hoy.day) >= (fecha_nacimiento.month, fecha_nacimiento.day)
    return hoy.year - fecha_nacimiento.year - (0 if ya_cumplio else 1)


def rango_edad(edad):
    for nombre, minimo, maximo in RANGOS_EDAD:
        if minimo <= edad <= maximo:
            return nombre
    return "Sin rango"


# ---------------- textos ----------------
LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
_PALABRA = rf"[{LETRAS}]+(?:[-'’][{LETRAS}]+)*"
_PATRON_NOMBRE = re.compile(rf"{_PALABRA}(?: {_PALABRA})*")


def limpiar_texto(texto):
    """Quita los espacios del inicio y del final y junta los espacios repetidos."""
    return " ".join((texto or "").split())


def clave_texto(texto):
    """Texto en minusculas y sin tildes, para comparar sin importar mayusculas ni acentos."""
    base = unicodedata.normalize("NFD", limpiar_texto(texto).lower())
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def validar_nombre(texto, campo="El nombre", obligatorio=True, maximo=80, minimo=2):
    """Nombres y apellidos: solo letras, espacios, guion o apostrofe. Devuelve (True, texto) o (False, mensaje)."""
    texto = limpiar_texto(texto)
    if not texto:
        return (False, f"Complete el campo: {campo}") if obligatorio else (True, "")
    if len(texto) < minimo:
        return False, f"{campo} debe tener al menos {minimo} letras."
    if len(texto) > maximo:
        return False, f"{campo} no puede superar {maximo} caracteres."
    if not _PATRON_NOMBRE.fullmatch(texto):
        return False, f"{campo} solo puede tener letras, espacios, guion o apóstrofe."
    return True, texto


def validar_telefono(texto, obligatorio=False):
    """Solo digitos, de 7 a 15."""
    texto = (texto or "").strip()
    if not texto:
        return (False, "Complete el campo: Teléfono") if obligatorio else (True, "")
    if not (texto.isascii() and texto.isdigit()):
        return False, "El teléfono solo puede tener números."
    if not 7 <= len(texto) <= 15:
        return False, "El teléfono debe tener entre 7 y 15 números."
    return True, texto


def validar_texto_libre(texto, campo, maximo, obligatorio=False):
    """Textos libres (direccion, observaciones): sin espacios sobrantes en los extremos y con limite de largo."""
    texto = (texto or "").strip()
    if not texto:
        return (False, f"Complete el campo: {campo}") if obligatorio else (True, "")
    if any(ord(c) < 32 and c not in "\n\r\t" for c in texto):
        return False, f"{campo} tiene caracteres no válidos."
    if len(texto) > maximo:
        return False, f"{campo} no puede superar {maximo} caracteres (tiene {len(texto)})."
    return True, texto
