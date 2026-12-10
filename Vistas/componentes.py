"""Piezas de interfaz que se repiten en varias pantallas."""
import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox, ttk

from Funciones.validaciones import formatear_fecha


COLORES_BOTONES = {
    "principal": ("#3B8068", "white", "#315D4B"),
    "peligro": ("#B84A4A", "white", "#9F3939"),
    "alerta": ("#9A6500", "white", "#805400"),
    "secundario": ("#EBF3F0", "#3B5249", "#D8E8E2"),
}


def crear_boton(padre, tipo="secundario", **opciones):
    """Crea un botón con un color suave acorde a la función de la acción."""
    fondo, texto, hover = COLORES_BOTONES[tipo]
    opciones.setdefault("bg", fondo)
    opciones.setdefault("fg", texto)
    opciones.setdefault("activebackground", hover)
    opciones.setdefault("activeforeground", texto)
    opciones.setdefault("disabledforeground", "#94A3A8")
    opciones.setdefault("relief", "flat")
    opciones.setdefault("bd", 0)
    opciones.setdefault("cursor", "hand2")
    boton = tk.Button(padre, **opciones)
    boton.bind(
        "<Enter>",
        lambda _evento: boton.configure(bg=hover) if boton["state"] == "normal" else None
    )
    boton.bind(
        "<Leave>",
        lambda _evento: boton.configure(bg=fondo) if boton["state"] == "normal" else None
    )
    return boton


def barra_superior(padre, controlador, titulo):
    """Fila con el titulo a la izquierda y el boton '← Menú principal' a la derecha."""
    barra = tk.Frame(padre, bg="white")
    tk.Label(barra, text=titulo, bg="white", font=("Arial", 20, "bold")).pack(side="left")
    crear_boton(
        barra,
        text="← Menú principal",
        command=lambda: controlador.mostrar("Principal")
    ).pack(side="right")
    return barra


def crear_tabla(padre, columnas, altura=10, seleccion="browse", horizontal=False):
    """columnas = [(clave, titulo, ancho), ...]. Devuelve (marco, tabla): hay que hacer
    marco.pack(...) y usar 'tabla' para llenarla. 'horizontal=True' agrega desplazamiento horizontal."""
    marco = tk.Frame(padre, bg="white")
    tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings",
                         selectmode=seleccion, height=altura)
    for clave, titulo, ancho in columnas:
        tabla.heading(clave, text=titulo)
        tabla.column(clave, width=ancho, anchor="w")
    barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=barra.set)
    configurar_rueda_vertical(tabla)
    tabla.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")
    if horizontal:
        barra_horizontal = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
        tabla.configure(xscrollcommand=barra_horizontal.set)
        barra_horizontal.pack(side="bottom", fill="x")
    return marco, tabla


def crear_campo_fecha(padre, ancho=14):
    """Crea un campo de fecha editable con formato manual y calendario emergente."""
    marco = tk.Frame(padre, bg="white")
    entrada = formato_fecha(tk.Entry(marco, width=ancho))
    entrada.pack(side="left")

    def abrir_calendario():
        if entrada.cget("state") != "normal":
            return
        try:
            from tkcalendar import Calendar
        except ImportError:
            messagebox.showerror(
                "Calendario no disponible",
                "Instale la dependencia con: pip install tkcalendar",
                parent=entrada.winfo_toplevel()
            )
            return

        try:
            seleccionada = datetime.strptime(entrada.get(), "%d/%m/%Y").date()
        except ValueError:
            seleccionada = date.today()

        ventana = tk.Toplevel(entrada)
        ventana.title("Seleccionar fecha")
        ventana.transient(entrada.winfo_toplevel())
        calendario = Calendar(
            ventana,
            selectmode="day",
            date_pattern="dd/mm/yyyy",
            year=seleccionada.year,
            month=seleccionada.month,
            day=seleccionada.day
        )
        calendario.pack(padx=8, pady=8)
        ventana.update_idletasks()
        ventana.geometry(
            f"+{entrada.winfo_rootx()}+{entrada.winfo_rooty() + entrada.winfo_height()}"
        )

        def seleccionar_fecha(_evento):
            entrada.delete(0, tk.END)
            entrada.insert(0, calendario.get_date())
            entrada.event_generate("<<DateSelected>>")
            ventana.destroy()

        calendario.bind("<<CalendarSelected>>", seleccionar_fecha)
        ventana.grab_set()

    boton = tk.Button(
        marco,
        text="📅",
        command=abrir_calendario,
        bg="#EBF3F0",
        fg="#3B5249",
        activebackground="#D8E8E2",
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=5
    )
    boton.pack(side="left", padx=(4, 0))
    return marco, entrada, boton


def configurar_rueda_vertical(tabla):
    """Permite desplazar una tabla con la rueda del ratón."""
    def desplazar(evento):
        unidades = max(1, abs(evento.delta) // 120)
        direccion = -1 if evento.delta > 0 else 1
        tabla.yview_scroll(direccion * unidades, "units")
        return "break"

    tabla.bind("<MouseWheel>", desplazar)


def vaciar_tabla(tabla):
    for fila in tabla.get_children():
        tabla.delete(fila)


def fecha_texto(fecha, vacio=""):
    return fecha.strftime("%d/%m/%Y") if fecha else vacio


def formato_fecha(entrada):
    """Hace que un Entry de fecha se formatee solo mientras se escribe: dd/mm/aaaa.
    Solo acepta digitos (maximo 8), pone las '/' despues del dia y del mes y permite borrar
    sin trabarse. Llamarlo justo despues de crear el Entry (antes de insertarle texto)."""
    variable = tk.StringVar(master=entrada)
    estado = {"previo": "", "ocupado": False}

    def al_cambiar(*_):
        if estado["ocupado"]:
            return
        texto = variable.get()
        nuevo = formatear_fecha(texto, estado["previo"])
        estado["previo"] = nuevo
        if nuevo != texto:
            estado["ocupado"] = True
            variable.set(nuevo)
            entrada.icursor(tk.END)
            estado["ocupado"] = False

    variable.trace_add("write", al_cambiar)
    entrada.config(textvariable=variable)
    entrada._variable_fecha = variable      # se guarda para que Python no la elimine
    return entrada
