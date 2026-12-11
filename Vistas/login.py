"""Pantalla de Login. Solo dibuja la ventana; la logica esta en Funciones/usuarios.py"""
from pathlib import Path
import tkinter as tk
import customtkinter as ctk
import mysql.connector

from Funciones import usuarios

COLORES_LOGIN = {
    "fondo": "#FAF8F5",
    "panel_izq": "#1E4D3B",
    "linea_izq": "#86EFAC",
    "tarjeta": "#FFFFFF",
    "borde": "#E2E8F0",
    "titulo": "#2D4739",
    "subtitulo": "#6E6A63",
    "acento": "#16A34A",
    "acento_hover": "#15803D",
    "acento_suave": "#EBF3F0",
    "boton_hover": "#D4E7D4",
    "texto": "#1E293B",
    "texto_izq": "#FFFFFF",
    "subtitulo_izq": "#D1FAE5",
    "error": "#DC2626",
}


class Login(tk.Frame):
    def __init__(self, padre, controlador):
        c = COLORES_LOGIN
        super().__init__(padre, bg=c["fondo"])
        self.controlador = controlador
        self.segundos_restantes = 0
        self.mostrar_pass = False

        self.columnconfigure(0, weight=1, uniform="mitad")
        self.columnconfigure(1, weight=1, uniform="mitad")
        self.rowconfigure(0, weight=1)

        # Panel izquierdo: identidad del albergue
        izq = tk.Frame(self, bg=c["panel_izq"])
        izq.grid(row=0, column=0, sticky="nsew")

        centro_izq = tk.Frame(izq, bg=c["panel_izq"])
        centro_izq.place(relx=0.5, rely=0.48, anchor="center")

        ruta_logo = Path(__file__).resolve().parent.parent / "Recursos" / "logo_remar.png"
        if ruta_logo.exists():
            self.logo_remar = tk.PhotoImage(file=str(ruta_logo)).subsample(4, 4)
            marco_logo = ctk.CTkFrame(centro_izq, fg_color=c["tarjeta"], corner_radius=18)
            marco_logo.pack(pady=(0, 22))
            tk.Label(marco_logo, image=self.logo_remar, bg=c["tarjeta"], borderwidth=0).pack(padx=16, pady=16)

        tk.Label(
            centro_izq,
            text="Albergue y Comedor\nREMAR",
            bg=c["panel_izq"],
            fg=c["texto_izq"],
            font=("Segoe UI", 25, "bold"),
            justify="center",
        ).pack()

        tk.Frame(centro_izq, bg=c["linea_izq"], width=60, height=3).pack(pady=14)

        tk.Label(
            centro_izq,
            text="Brindando acogida, alimento y esperanza\na quienes más lo necesitan.",
            bg=c["panel_izq"],
            fg=c["subtitulo_izq"],
            font=("Segoe UI", 11),
            justify="center",
        ).pack()

        # Panel derecho: formulario de acceso
        der = tk.Frame(self, bg=c["fondo"])
        der.grid(row=0, column=1, sticky="nsew")

        caja = ctk.CTkFrame(
            der,
            fg_color=c["tarjeta"],
            corner_radius=16,
            border_width=1,
            border_color=c["borde"],
        )
        caja.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            caja,
            text="¡Bienvenido!",
            bg=c["tarjeta"],
            fg=c["titulo"],
            font=("Segoe UI", 22, "bold"),
        ).pack(pady=(30, 4), padx=38)

        tk.Label(
            caja,
            text="Ingrese sus credenciales para continuar",
            bg=c["tarjeta"],
            fg=c["subtitulo"],
            font=("Segoe UI", 10),
        ).pack(pady=(0, 24), padx=38)

        ctk.CTkLabel(
            caja,
            text="Usuario",
            anchor="w",
            text_color=c["titulo"],
            font=("Segoe UI", 12, "bold"),
        ).pack(fill="x", padx=38)

        self.entry_usuario = ctk.CTkEntry(
            caja,
            width=300,
            height=40,
            corner_radius=10,
            placeholder_text="Nombre de usuario",
            fg_color=c["fondo"],
            text_color=c["texto"],
            border_width=1,
            border_color=c["borde"],
            font=("Segoe UI", 12),
        )
        self.entry_usuario.pack(pady=(4, 16), padx=38)

        ctk.CTkLabel(
            caja,
            text="Contraseña",
            anchor="w",
            text_color=c["titulo"],
            font=("Segoe UI", 12, "bold"),
        ).pack(fill="x", padx=38)

        fila_pass = ctk.CTkFrame(caja, fg_color="transparent")
        fila_pass.pack(pady=(4, 24), padx=38, fill="x")

        self.entry_password = ctk.CTkEntry(
            fila_pass,
            width=232,
            height=40,
            corner_radius=10,
            placeholder_text="••••••••",
            fg_color=c["fondo"],
            text_color=c["texto"],
            border_width=1,
            border_color=c["borde"],
            font=("Segoe UI", 12),
            show="•",
        )
        self.entry_password.pack(side="left")

        self.btn_ver = ctk.CTkButton(
            fila_pass,
            text="Ver",
            width=60,
            height=40,
            corner_radius=10,
            fg_color=c["acento_suave"],
            hover_color=c["boton_hover"],
            text_color=c["titulo"],
            font=("Segoe UI", 11, "bold"),
            cursor="hand2",
            command=self._alternar_password,
        )
        self.btn_ver.pack(side="right", padx=(8, 0))

        self.boton = ctk.CTkButton(
            caja,
            text="Ingresar",
            width=300,
            height=42,
            corner_radius=10,
            fg_color=c["acento"],
            hover_color=c["acento_hover"],
            text_color="#FFFFFF",
            font=("Segoe UI", 13, "bold"),
            cursor="hand2",
            command=self.ingresar,
        )
        self.boton.pack(padx=38)

        self.lbl_mensaje = tk.Label(
            caja,
            text="",
            bg=c["tarjeta"],
            fg=c["error"],
            font=("Segoe UI", 9, "bold"),
            wraplength=300,
            justify="center",
        )
        self.lbl_mensaje.pack(pady=(14, 24), padx=38)

        self.entry_usuario.bind("<Return>", self.ingresar)
        self.entry_password.bind("<Return>", self.ingresar)

    def _alternar_password(self):
        self.mostrar_pass = not self.mostrar_pass
        self.entry_password.configure(show="" if self.mostrar_pass else "•")
        self.btn_ver.configure(text="Ocultar" if self.mostrar_pass else "Ver")

    def al_mostrar(self):
        if self.segundos_restantes == 0:
            self.entry_usuario.delete(0, "end")
            self.entry_password.delete(0, "end")
            self.mostrar_pass = False
            self.entry_password.configure(show="•")
            self.btn_ver.configure(text="Ver")
            self.lbl_mensaje.configure(text="")
            self.entry_usuario.focus_set()

    def ingresar(self, evento=None):
        if self.segundos_restantes > 0:
            return
        usuario = self.entry_usuario.get().strip()
        password = self.entry_password.get()

        if not usuario:
            self._mensaje("Complete el campo: Usuario")
            return
        if not password:
            self._mensaje("Complete el campo: Contraseña")
            return

        try:
            r = usuarios.autenticar(usuario, password)
        except mysql.connector.Error:
            self._mensaje("No se pudo conectar a la base de datos.\n"
                          "Verifique que MySQL esté encendido y revise config_local.py")
            return

        if r["ok"]:
            self.entry_password.delete(0, "end")
            self._mensaje("")
            self.controlador.iniciar_sesion(r["usuario"])
        elif r["bloqueado"]:
            self._bloquear(r["segundos"])
        else:
            self._mensaje(r["mensaje"])
            self.entry_password.delete(0, "end")
            self.entry_password.focus_set()

    def _bloquear(self, segundos):
        self.segundos_restantes = segundos
        self._habilitar(False)
        self._tic()

    def _tic(self):
        if self.segundos_restantes <= 0:
            self.segundos_restantes = 0
            self._habilitar(True)
            self._mensaje("Ya puede intentar nuevamente.")
            return
        minutos, seg = divmod(self.segundos_restantes, 60)
        self._mensaje(f"Acceso bloqueado por intentos fallidos.\n"
                      f"Intente de nuevo en {minutos}:{seg:02d}")
        self.segundos_restantes -= 1
        self.after(1000, self._tic)

    def _habilitar(self, activo):
        estado = "normal" if activo else "disabled"
        for w in (self.entry_usuario, self.entry_password, self.boton, self.btn_ver):
            w.configure(state=estado)
        if activo:
            self.entry_password.delete(0, "end")
            self.entry_usuario.focus_set()

    def _mensaje(self, texto):
        self.lbl_mensaje.configure(text=("⚠ " + texto) if texto else "")