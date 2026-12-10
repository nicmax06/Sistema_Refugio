"""Menu principal. Solo dibuja; los numeros vienen de obtener_datos()."""
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
import customtkinter as ctk

from Funciones import inventarios, raciones
from Funciones.ocupaciones import cupos
from Funciones.permisos import MODULOS_SOLO_ADMIN, es_admin, nombre_rol

# "Reportes" y "Usuarios" solo se muestran al administrador (ver MODULOS_SOLO_ADMIN)
MODULOS = ["Beneficiarios", "Habitaciones y camas", "Ocupación", "Inventario",
           "Ingresos de alimentos", "Raciones", "Reportes", "Usuarios"]

COLORES = {
    "fondo": "#FAF8F5",
    "tarjeta": "#FFFFFF",
    "borde": "#E2E8F0",
    "titulo": "#3B5249",
    "subtitulo": "#6E6A63",
    "acento": "#16A34A",
    "acento_suave": "#EBF3F0",
    "total": "#1E293B",
    "ambar": "#D97706",
    "alerta": "#EA580C",
    "boton_hover": "#D4E7D4",
    "salir_hover": "#FEE2E2",
    "salir_texto": "#DC2626",
    "borde_salir": "#FCA5A5",
    "tarjeta_alerta": "#FFF7ED",
    "tarjeta_raciones": "#F0FDF4",
    "tarjeta_camas": "#F8FAFC",
    "tarjeta_comidas": "#F1F5F9",
}


class Principal(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg=COLORES["fondo"])
        self.controlador = controlador

        barra = tk.Frame(self, bg=COLORES["fondo"])
        barra.pack(fill="x", padx=20, pady=10)
        for c in range(3):
            barra.columnconfigure(c, weight=1, uniform="barra")

        tk.Label(barra, text="Menú principal", bg=COLORES["fondo"], fg=COLORES["titulo"],
                 font=("Arial", 13, "bold")).grid(row=0, column=1)

        derecha = tk.Frame(barra, bg=COLORES["fondo"])
        derecha.grid(row=0, column=2, sticky="e")
        self.lbl_usuario = tk.Label(derecha, text="", bg=COLORES["fondo"], fg=COLORES["subtitulo"])
        self.lbl_usuario.pack(side="left", padx=(0, 10))

        btn_salir = tk.Button(
            derecha,
            text="Cerrar sesión",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORES["borde_salir"],
            highlightcolor=COLORES["borde_salir"],
            bg=COLORES["fondo"],
            fg=COLORES["salir_texto"],
            activebackground=COLORES["salir_hover"],
            cursor="hand2",
            padx=10,
            pady=4,
            command=self.controlador.cerrar_sesion,
        )
        btn_salir.pack(side="left")
        btn_salir.bind("<Enter>", lambda e: btn_salir.config(bg=COLORES["salir_hover"]))
        btn_salir.bind("<Leave>", lambda e: btn_salir.config(bg=COLORES["fondo"]))

        tk.Frame(self, bg=COLORES["borde"], height=1).pack(fill="x")
        
        opciones = ctk.CTkFrame(self, fg_color=COLORES["acento_suave"], width=200, corner_radius=0)
        opciones.pack(side="left", fill="both")
        opciones.propagate(False)

        ruta_logo = Path(__file__).resolve().parent.parent / "Recursos" / "logo_remar.png"
        self.logo_remar = tk.PhotoImage(file=str(ruta_logo)).subsample(6, 6)
        marco_logo = ctk.CTkFrame(
            opciones,
            fg_color=COLORES["tarjeta"],
            border_width=1,
            border_color=COLORES["borde"],
            corner_radius=12,
        )
        marco_logo.pack(pady=(12, 8))
        tk.Label(marco_logo, image=self.logo_remar, bg=COLORES["tarjeta"],
                 borderwidth=0).pack(padx=10, pady=10)
        tk.Label(opciones, text="Módulos", bg=COLORES["acento_suave"], fg=COLORES["titulo"],
                 font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 8))
        tk.Frame(opciones, bg=COLORES["borde"], height=1).pack(fill="x", padx=10, pady=(0, 8))
        grilla = tk.Frame(opciones, bg=COLORES["acento_suave"])
        grilla.pack(fill="x")
        grilla.columnconfigure(0, weight=1)
        self.botones_modulo = {}
        for i, nombre in enumerate(MODULOS):
            btn = tk.Button(
                grilla,
                text=f"{nombre} →",
                anchor="w",
                padx=12,
                relief="flat",
                bd=0,
                bg=COLORES["acento_suave"],
                fg=COLORES["titulo"],
                activebackground=COLORES["boton_hover"],
                activeforeground=COLORES["titulo"],
                font=("Segoe UI", 10),
                cursor="hand2",
                command=lambda n=nombre: self.controlador.abrir_modulo(n),
            )
            btn.grid(row=i, column=0, sticky="ew", padx=8, pady=3, ipady=9)
            self.botones_modulo[nombre] = btn
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=COLORES["boton_hover"]))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg=COLORES["acento_suave"]))

        cuerpo = tk.Frame(self, bg=COLORES["fondo"])
        cuerpo.pack(fill="both", expand=True, padx=25, pady=20)

        tk.Label(cuerpo, text="Albergue y Comedor REMAR", bg=COLORES["fondo"], fg=COLORES["titulo"],
                 font=("Segoe UI", 23, "bold"), anchor="w").pack(fill="x")
        tk.Label(cuerpo, text="Sistema de Gestión de Albergues Transitorios y Comedores Comunitarios",
                 bg=COLORES["fondo"], fg=COLORES["subtitulo"], font=("Segoe UI", 10),
                 anchor="w").pack(fill="x", pady=(0, 10))

        camas = ctk.CTkFrame(
            cuerpo,
            fg_color=COLORES["tarjeta"],
            border_width=1,
            border_color=COLORES["borde"],
            corner_radius=12,
        )
        camas.pack(fill="x", padx=10, pady=10)

        cabecera = tk.Frame(camas, bg=COLORES["tarjeta"])
        cabecera.pack(fill="x", padx=12, pady=(8, 0))
        tk.Label(cabecera, text="Camas", bg=COLORES["tarjeta"], fg=COLORES["titulo"],
                 font=("Arial", 11, "bold")).pack(side="left")
        self.d_capacidad = tk.Label(cabecera, text="Capacidad máxima: 0",
                                    bg=COLORES["acento_suave"], fg=COLORES["acento"],
                                    font=("Arial", 9, "bold"), padx=8, pady=2)
        self.d_capacidad.pack(side="right")

        fila = tk.Frame(camas, bg=COLORES["tarjeta"])
        fila.pack(fill="x", padx=12, pady=(4, 12))
        for c in (0, 2, 4):
            fila.columnconfigure(c, weight=1, uniform="dato")
        self.v_total = self._dato(fila, 0, "Total de camas", COLORES["total"])
        tk.Frame(fila, bg=COLORES["borde"], width=1).grid(row=0, column=1, sticky="ns")
        self.v_ocup = self._dato(fila, 2, "Ocupadas", COLORES["ambar"])
        tk.Frame(fila, bg=COLORES["borde"], width=1).grid(row=0, column=3, sticky="ns")
        self.v_disp = self._dato(fila, 4, "Disponibles", COLORES["acento"])

        tarjetas = tk.Frame(cuerpo, bg=COLORES["fondo"])
        tarjetas.pack(fill="both", expand=True)
        for columna in range(2):
            tarjetas.columnconfigure(columna, weight=1, uniform="col")
        for renglon in range(2):
            tarjetas.rowconfigure(renglon, weight=1, uniform="fila")

        self.v_venc, self.d_venc, self.lista_vencimientos = (
            self._tarjeta_vencimientos(tarjetas, "Alimentos por vencer (30 días)", 0, 0)
        )
        self.v_rac, self.d_rac = self._tarjeta(
            tarjetas, "Raciones entregadas hoy", 0, 1, COLORES["acento"],
            fondo=COLORES["tarjeta_raciones"]
        )
        self.v_fuera_servicio, self.d_fuera_servicio = self._tarjeta(
            tarjetas, "Camas fuera de servicio", 1, 0, COLORES["alerta"],
            fondo=COLORES["tarjeta_camas"]
        )
        self._tarjeta_comidas(tarjetas, "Raciones por tipo hoy", 1, 1)


    def _dato(self, padre, columna, titulo, color_valor):
        marco = tk.Frame(padre, bg=COLORES["tarjeta"])
        marco.grid(row=0, column=columna, sticky="nsew", padx=10)
        valor = tk.Label(marco, text="0", bg=COLORES["tarjeta"], fg=color_valor,
                         font=("Segoe UI", 30, "bold"))
        valor.pack()
        tk.Label(marco, text=titulo, bg=COLORES["tarjeta"], fg=COLORES["subtitulo"],
                 font=("Segoe UI", 10)).pack()
        return valor

    def _tarjeta(self, padre, titulo, renglon, columna, color_valor, fondo=None):
        fondo = fondo or COLORES["tarjeta"]
        marco = ctk.CTkFrame(
            padre,
            fg_color=fondo,
            border_width=1,
            border_color=COLORES["borde"],
            corner_radius=12,
        )
        marco.grid(row=renglon, column=columna, sticky="nsew", padx=10, pady=10)
        tk.Label(marco, text=titulo, bg=fondo, fg=COLORES["titulo"], anchor="w",
                 font=("Segoe UI", 11, "bold")).pack(fill="x", padx=14, pady=(12, 0))
        valor = tk.Label(marco, text="0", bg=fondo, fg=color_valor,
                         font=("Segoe UI", 24, "bold"), anchor="w")
        valor.pack(fill="x", padx=14)
        detalle = tk.Label(
            marco, text="", bg=fondo, fg=COLORES["subtitulo"], anchor="w",
            justify="left", font=("Segoe UI", 11)
        )
        detalle.pack(fill="x", padx=14, pady=(0, 12))
        return valor, detalle

    def _tarjeta_vencimientos(self, padre, titulo, renglon, columna):
        fondo = COLORES["tarjeta_alerta"]
        marco = ctk.CTkFrame(
            padre,
            fg_color=fondo,
            border_width=1,
            border_color=COLORES["borde"],
            corner_radius=12,
        )
        marco.grid(row=renglon, column=columna, sticky="nsew", padx=10, pady=10)
        tk.Label(marco, text=titulo, bg=fondo, fg=COLORES["titulo"], anchor="w",
                 font=("Segoe UI", 11, "bold")).pack(fill="x", padx=14, pady=(12, 0))
        valor = tk.Label(marco, text="0", bg=fondo, fg=COLORES["alerta"],
                         font=("Segoe UI", 24, "bold"), anchor="w")
        valor.pack(fill="x", padx=14)
        detalle = tk.Label(marco, text="", bg=fondo, fg=COLORES["subtitulo"],
                           anchor="w", font=("Segoe UI", 10))
        detalle.pack(fill="x", padx=14)
        lista = tk.Frame(marco, bg=fondo)
        lista.pack(fill="both", expand=True, padx=(14, 8), pady=(4, 10))
        canvas = tk.Canvas(lista, bg=fondo, highlightthickness=0, height=135)
        self.canvas_vencimientos = canvas
        ttk.Style(self).configure("Panel.Vertical.TScrollbar", width=18)
        scrollbar = ttk.Scrollbar(
            lista,
            orient="vertical",
            command=canvas.yview,
            style="Panel.Vertical.TScrollbar"
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        contenido = tk.Frame(canvas, bg=fondo)
        ventana_contenido = canvas.create_window((0, 0), window=contenido, anchor="nw")
        contenido.bind(
            "<Configure>",
            lambda evento: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.bind(
            "<Configure>",
            lambda evento: canvas.itemconfigure(ventana_contenido, width=evento.width)
        )
        canvas.bind("<MouseWheel>", self.desplazar_vencimientos)
        return valor, detalle, contenido

    def desplazar_vencimientos(self, evento):
        unidades = max(1, abs(evento.delta) // 120)
        direccion = -1 if evento.delta > 0 else 1
        self.canvas_vencimientos.yview_scroll(direccion * unidades, "units")
        return "break"

    def vincular_rueda_vencimientos(self, widget):
        widget.bind("<MouseWheel>", self.desplazar_vencimientos)
        for hijo in widget.winfo_children():
            self.vincular_rueda_vencimientos(hijo)

    def _tarjeta_comidas(self, padre, titulo, renglon, columna):
        fondo = COLORES["tarjeta_comidas"]
        marco = ctk.CTkFrame(
            padre,
            fg_color=fondo,
            border_width=1,
            border_color=COLORES["borde"],
            corner_radius=12,
        )
        marco.grid(row=renglon, column=columna, sticky="nsew", padx=10, pady=10)
        tk.Label(marco, text=titulo, bg=fondo, fg=COLORES["titulo"], anchor="w",
                 font=("Segoe UI", 11, "bold")).pack(fill="x", padx=14, pady=(12, 4))

        lista = tk.Frame(marco, bg=fondo)
        lista.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.cantidades_comida = {}
        comidas = tuple(raciones.MAPA_COMIDAS)
        for indice, nombre in enumerate(comidas):
            fila = tk.Frame(lista, bg=fondo)
            fila.pack(fill="x", pady=2)
            tk.Label(fila, text=nombre, bg=fondo, fg=COLORES["subtitulo"],
                     font=("Segoe UI", 10), anchor="w").pack(side="left")
            cantidad = tk.Label(fila, text="0", bg=fondo, fg=COLORES["titulo"],
                                font=("Segoe UI", 10, "bold"), anchor="e")
            cantidad.pack(side="right")
            self.cantidades_comida[nombre] = cantidad
            if indice < len(comidas) - 1:
                tk.Frame(lista, bg=COLORES["borde"], height=1).pack(fill="x", pady=2)

    def obtener_datos(self):
        cupos_camas = cupos()
        correcto_venc, por_vencer = inventarios.resumen_por_vencer(30)
        correcto_hoy, raciones_por_comida = raciones.resumen_entregas_hoy()
        return {
            "capacidad_maxima": cupos_camas["capacidad_maxima"],
            "total_camas": cupos_camas["total_camas"],
            "camas_ocupadas": cupos_camas["camas_ocupadas"],
            "camas_disponibles": cupos_camas["camas_disponibles"],
            "camas_fuera_servicio": max(
                0, cupos_camas["total_camas"] - cupos_camas["camas_ocupadas"]
                - cupos_camas["camas_disponibles"]
            ),
            "por_vencer": por_vencer["total"] if correcto_venc else None,
            "lotes_por_vencer": por_vencer["lotes"] if correcto_venc else None,
            "error_vencimiento": None if correcto_venc else por_vencer,
            "raciones_por_comida": raciones_por_comida if correcto_hoy else None,
            "error_raciones": None if correcto_hoy else raciones_por_comida,
            "raciones_hoy": sum(raciones_por_comida.values()) if correcto_hoy else None,
        }

    def actualizar_vencimientos(self, lotes, total):
        for hijo in self.lista_vencimientos.winfo_children():
            hijo.destroy()

        if not total:
            self.d_venc.config(text="Sin lotes por vencer o vencidos.")
            return

        self.d_venc.config(text="Lotes ordenados por vencimiento")
        for indice, lote in enumerate(lotes):
            fila = tk.Frame(self.lista_vencimientos, bg=COLORES["tarjeta_alerta"])
            fila.pack(fill="x", pady=(2, 0))
            tk.Label(
                fila, text=lote["alimento"], bg=COLORES["tarjeta_alerta"],
                fg=COLORES["titulo"], anchor="w", font=("Segoe UI", 10, "bold")
            ).pack(fill="x")
            fecha = lote["fecha_vencimiento"].strftime("%d/%m/%Y")
            dias = lote["dias"]
            if dias < 0:
                estado = f"Vencido el {fecha}"
                color_estado = COLORES["salir_texto"]
            elif dias == 0:
                estado = f"Vence hoy · {fecha}"
                color_estado = COLORES["alerta"]
            elif dias <= inventarios.DIAS_URGENTE:
                estado = f"Vence en {dias} días · {fecha}"
                color_estado = COLORES["alerta"]
            else:
                estado = f"Vence en {dias} días · {fecha}"
                color_estado = COLORES["subtitulo"]
            detalle = f"{lote['lote']} · {lote['cantidad']:g} {lote['unidad']} · {estado}"
            tk.Label(
                fila, text=detalle, bg=COLORES["tarjeta_alerta"],
                fg=color_estado, anchor="w", font=("Segoe UI", 9)
            ).pack(fill="x")
            if indice < len(lotes) - 1:
                tk.Frame(
                    self.lista_vencimientos, bg=COLORES["borde"], height=1
                ).pack(fill="x", pady=(4, 2))
        self.vincular_rueda_vencimientos(self.lista_vencimientos)
        self.canvas_vencimientos.yview_moveto(0)

    def al_mostrar(self):
        usuario = self.controlador.usuario
        self.lbl_usuario.config(
            text=f"Usuario: {usuario['nombre']} · {nombre_rol(usuario['rol'])}" if usuario else "")
        # Reportes y Usuarios: solo el administrador los ve (main.py y las funciones tambien lo controlan)
        for nombre in MODULOS_SOLO_ADMIN:
            boton = self.botones_modulo.get(nombre)
            if boton is not None:
                if es_admin(usuario):
                    boton.grid()
                else:
                    boton.grid_remove()
        self.actualizar_datos()

    def actualizar_datos(self):
        d = self.obtener_datos()
        self.d_capacidad.config(text=f"Capacidad máxima: {d['capacidad_maxima']}")
        self.v_total.config(text=str(d["total_camas"]))
        self.v_ocup.config(text=str(d["camas_ocupadas"]))
        self.v_disp.config(text=str(d["camas_disponibles"]))
        self.v_fuera_servicio.config(text=str(d["camas_fuera_servicio"]))
        self.d_fuera_servicio.config(text="Inactivas o en mantenimiento")
        errores = []
        if d["por_vencer"] is None:
            self.v_venc.config(text="—")
            self.d_venc.config(text="No se pudo cargar el detalle.")
            for hijo in self.lista_vencimientos.winfo_children():
                hijo.destroy()
            errores.append(f"Vencimientos: {d['error_vencimiento']}")
        else:
            self.v_venc.config(text=str(d["por_vencer"]))
            self.actualizar_vencimientos(d["lotes_por_vencer"], d["por_vencer"])
        if d["raciones_hoy"] is None:
            self.v_rac.config(text="—")
            self.d_rac.config(text="No se pudo cargar el total.")
            for cantidad in self.cantidades_comida.values():
                cantidad.config(text="—")
            errores.append(f"Raciones: {d['error_raciones']}")
        else:
            self.v_rac.config(text=str(d["raciones_hoy"]))
            self.d_rac.config(text="Comedor del Albergue")
            for nombre, cantidad in self.cantidades_comida.items():
                cantidad.config(text=str(d["raciones_por_comida"].get(nombre, 0)))
        if errores:
            messagebox.showerror("Error al actualizar el panel", "\n".join(errores))
