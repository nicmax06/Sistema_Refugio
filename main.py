"""Ejecutar (desde la carpeta raiz) con:  python main.py

=====================  COMO SE CONECTA TODO  =====================

main.py crea UNA sola ventana (clase App) y guarda dentro todas las pantallas.
Cada pantalla es una clase que hereda de tk.Frame (ver Vistas/login.py y
Vistas/principal.py). App cambia de pantalla con  mostrar("NombreDeLaPantalla").

    Login  --(entra bien)-->  Principal (menu)  --(clic en un boton)-->  modulo

--- COMO AGREGAR UNA PANTALLA NUEVA---
 1. Crear Vistas/mi_pantalla.py con una clase que reciba (padre, controlador):

        import tkinter as tk
        class Beneficiarios(tk.Frame):
            def __init__(self, padre, controlador):
                super().__init__(padre, bg="white")
                self.controlador = controlador
                tk.Button(self, text="← Menú principal",
                          command=lambda: controlador.mostrar("Principal")).pack()
            def al_mostrar(self):      # opcional: se ejecuta cada vez que se abre
                pass                   # aqui recargar la tabla desde la base

 2. Registrarla AQUI, en el diccionario MODULOS (una linea mas + su import).
    El texto entre comillas debe ser IGUAL al del boton del menu
    (ver la lista MODULOS en Vistas/principal.py: con tildes y mayusculas).
    Mientras un modulo no este registrado, su boton muestra "En construccion".

 3. Las consultas SQL NO van en la vista: van en Funciones/<tabla>.py, y la vista
    las llama (from Funciones import beneficiarios). Esas usan conexion.py.

 Desde cualquier pantalla:
    controlador.mostrar("Principal")   -> volver al menu
    controlador.usuario                -> {"id":..., "nombre":..., "rol":...} de quien inicio sesion

--- MODULOS SOLO PARA ADMINISTRADOR ---
 Los nombres que esten en SOLO_ADMIN (mas abajo) solo se abren si el usuario que
 inicio sesion tiene el rol ADMINISTRADOR.
==================================================================
"""
import tkinter as tk
import unicodedata
from tkinter import messagebox

from Vistas.login import Login
from Vistas.principal import Principal
from Vistas.beneficiarios import Beneficiarios
from Vistas.habitaciones import HabitacionesCamas
from Vistas.ocupaciones import Ocupaciones
from Vistas.inventario import Inventario
from Vistas.donaciones import Donaciones          # pantalla "Ingreso de alimentos" (donacion o compra)
from Vistas.raciones import Raciones
from Vistas.reportes import Reportes
from Vistas.usuarios import Usuarios
from Funciones.permisos import MODULOS_SOLO_ADMIN

# Pantallas de los modulos (nombre del boton -> clase). UN SOLO registro.
MODULOS = {
    "Beneficiarios": Beneficiarios,
    "Habitaciones y camas": HabitacionesCamas,
    "Ocupación": Ocupaciones,
    "Inventario": Inventario,
    "Ingresos de alimentos": Donaciones,
    "Raciones": Raciones,
    "Reportes": Reportes,
    "Usuarios": Usuarios,
}

# Modulos que solo puede abrir el administrador.
SOLO_ADMIN = MODULOS_SOLO_ADMIN      # ("Reportes", "Usuarios")

# Nombres antiguos o alternativos de un modulo -> nombre con que esta registrado arriba.
# (claves en minusculas y sin tildes)
ALIAS_MODULOS = {"donaciones": "Ingresos de alimentos", "ingreso de alimentos": "Ingresos de alimentos"}


def _clave(texto):
    """Minusculas, sin tildes y sin espacios repetidos: para comparar nombres de modulos."""
    base = unicodedata.normalize("NFD", " ".join((texto or "").split()).lower())
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def buscar_modulo(nombre):
    """Devuelve el nombre con que el modulo esta registrado en MODULOS, aunque el boton del menu use otras
    mayusculas, tildes o el nombre antiguo (por ejemplo 'Donaciones'). Devuelve None si no existe."""
    clave = _clave(ALIAS_MODULOS.get(_clave(nombre), nombre))
    for registrado in MODULOS:
        if _clave(registrado) == clave:
            return registrado
    return None


class App(tk.Tk):
    ANCHO, ALTO = 1200, 800

    def __init__(self):
        super().__init__()
        self.title("Sistema de Gestión")
        self.resizable(True, True)
        x = (self.winfo_screenwidth() - self.ANCHO) // 2
        y = (self.winfo_screenheight() - self.ALTO) // 2
        self.geometry(f"{self.ANCHO}x{self.ALTO}+{x}+{y}")

        self.usuario = None  # diccionario del usuario que inicio sesion

        self.contenedor = tk.Frame(self, bg="white")
        self.contenedor.pack(fill="both", expand=True)
        self.contenedor.grid_rowconfigure(0, weight=1)
        self.contenedor.grid_columnconfigure(0, weight=1)

        self.pantallas = {}
        self._crear("Login", Login)
        self._crear("Principal", Principal)
        self.mostrar("Login")

    def _crear(self, nombre, clase):
        frame = clase(self.contenedor, self)
        frame.grid(row=0, column=0, sticky="nsew")
        self.pantallas[nombre] = frame

    def mostrar(self, nombre):
        """Trae al frente la pantalla pedida (y le avisa para que recargue sus datos)."""
        frame = self.pantallas[nombre]
        if hasattr(frame, "al_mostrar"):
            frame.al_mostrar()
        frame.tkraise()

    def iniciar_sesion(self, usuario):
        self.usuario = usuario
        self.mostrar("Principal")

    def cerrar_sesion(self):
        self.usuario = None
        self.mostrar("Login")

    def abrir_modulo(self, nombre):
        """Lo llaman los botones del menu. Crea la pantalla la primera vez que se abre."""
        registrado = buscar_modulo(nombre)
        if registrado is None:
            messagebox.showinfo("En construcción", f"El módulo «{nombre}» todavía no está listo.")
            return
        rol = (self.usuario or {}).get("rol")
        if registrado in SOLO_ADMIN and rol != "ADMINISTRADOR":
            messagebox.showwarning("Acceso restringido", "Solo el administrador puede entrar a este módulo.")
            return
        if registrado not in self.pantallas:
            self._crear(registrado, MODULOS[registrado])
        self.mostrar(registrado)


if __name__ == "__main__":
    App().mainloop()
