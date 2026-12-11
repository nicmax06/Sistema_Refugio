import tkinter as tk
from tkinter import messagebox, ttk

from Funciones.habitaciones import obtener_habitaciones
from Funciones.camas import resumen_habitacion
from Funciones.ocupaciones import (
    asignar,
    obtener_beneficiarios_alojados,
    obtener_camas_disponibles,
    obtener_ocupaciones_activas,
    registrar_salida,
)
from Vistas.componentes import configurar_rueda_vertical, crear_boton


class Ocupaciones(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg="white")
        self.controlador = controlador

        marco = tk.Frame(self, bg="white", padx=30, pady=25)
        marco.pack(fill="both", expand=True)

        crear_boton(
            marco,
            text="← Menú principal",
            command=lambda: controlador.mostrar("Principal")
        ).pack(anchor="e")
        tk.Label(
            marco,
            text="Ocupaciones",
            bg="white",
            font=("Arial", 20, "bold")
        ).pack(anchor="w", pady=(0, 15))

        asignacion = tk.Frame(marco, bg="white")
        asignacion.pack(fill="x", pady=(0, 15))

        tk.Label(asignacion, text="Beneficiario alojado", bg="white").grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(asignacion, text="Habitación", bg="white").grid(
            row=0, column=1, sticky="w", padx=(15, 0)
        )
        tk.Label(asignacion, text="Cama disponible", bg="white").grid(
            row=0, column=2, sticky="w", padx=(15, 0)
        )

        self.beneficiarios = ttk.Combobox(asignacion, state="readonly", width=35)
        self.beneficiarios.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        self.habitaciones = ttk.Combobox(asignacion, state="readonly", width=18)
        self.habitaciones.grid(row=1, column=1, sticky="ew", padx=(15, 0), pady=(5, 0))
        self.habitaciones.bind("<<ComboboxSelected>>", self.habitacion_seleccionada)
        self.camas = ttk.Combobox(asignacion, state="readonly", width=35)
        self.camas.grid(row=1, column=2, sticky="ew", padx=(15, 0), pady=(5, 0))
        asignacion.columnconfigure(0, weight=1)
        asignacion.columnconfigure(1, weight=1)
        asignacion.columnconfigure(2, weight=1)

        self.resumen_habitacion = tk.Label(
            asignacion,
            text="Selecciona una habitación",
            bg="white",
            font=("Arial", 11, "bold"),
            fg="#1f4e78"
        )
        self.resumen_habitacion.grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(12, 0)
        )

        crear_boton(
            asignacion,
            tipo="principal",
            text="Asignar cama",
            command=self.asignar_cama,
            padx=20,
            pady=8
        ).grid(row=3, column=0, sticky="w", pady=(10, 0))

        tk.Label(
            marco,
            text="Ocupaciones activas",
            bg="white",
            font=("Arial", 12, "bold")
        ).pack(anchor="w")

        tk.Label(
            marco,
            text="Buscar por código, cama, habitación, beneficiario o fecha de ingreso",
            bg="white"
        ).pack(anchor="w", pady=(5, 0))
        self.buscar_ocupaciones = tk.Entry(marco)
        self.buscar_ocupaciones.pack(fill="x", pady=(2, 5))
        self.buscar_ocupaciones.bind("<KeyRelease>", self.filtrar_ocupaciones)

        marco_tabla = tk.Frame(marco, bg="white")
        marco_tabla.pack(fill="both", expand=True, pady=(5, 10))
        self.tabla = ttk.Treeview(
            marco_tabla,
            columns=("codigo", "cama", "habitacion", "beneficiario", "ingreso"),
            show="headings",
            selectmode="browse"
        )
        for nombre, texto in (
            ("codigo", "Código"),
            ("cama", "Cama"),
            ("habitacion", "Habitación"),
            ("beneficiario", "Beneficiario"),
            ("ingreso", "Ingreso"),
        ):
            self.tabla.heading(nombre, text=texto)
        self.tabla.column("codigo", width=90)
        self.tabla.column("cama", width=90)
        self.tabla.column("habitacion", width=100)
        self.tabla.column("beneficiario", width=220)
        self.tabla.column("ingreso", width=180)
        barra_ocupaciones = ttk.Scrollbar(
            marco_tabla, orient="vertical", command=self.tabla.yview
        )
        self.tabla.configure(yscrollcommand=barra_ocupaciones.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        barra_ocupaciones.pack(side="right", fill="y")
        configurar_rueda_vertical(self.tabla)

        crear_boton(
            marco,
            tipo="alerta",
            text="Registrar salida",
            command=self.registrar_salida,
            padx=20,
            pady=8
        ).pack(anchor="w")

        self.id_beneficiario_por_etiqueta = {}
        self.id_cama_por_etiqueta = {}
        self.id_habitacion_por_etiqueta = {}
        self.ocupaciones_activas = []
        self.cargar()

    def al_mostrar(self):
        self.cargar()

    def cargar(self):
        correcto, beneficiarios = obtener_beneficiarios_alojados()
        if not correcto:
            messagebox.showerror("Error", beneficiarios)
            return
        self.id_beneficiario_por_etiqueta = {}
        etiquetas = []
        for id_beneficiario, codigo, nombre in beneficiarios:
            etiqueta = f"{codigo} - {nombre}"
            etiquetas.append(etiqueta)
            self.id_beneficiario_por_etiqueta[etiqueta] = id_beneficiario
        self.beneficiarios["values"] = etiquetas
        if etiquetas:
            self.beneficiarios.set(etiquetas[0])
        else:
            self.beneficiarios.set("")

        correcto, habitaciones = obtener_habitaciones()
        if not correcto:
            messagebox.showerror("Error", habitaciones)
            return
        self.id_habitacion_por_etiqueta = {}
        etiquetas_habitaciones = []
        for id_habitacion, codigo, numero, _descripcion, total_camas in habitaciones:
            etiqueta = f"{numero} - {codigo} ({total_camas} camas)"
            etiquetas_habitaciones.append(etiqueta)
            self.id_habitacion_por_etiqueta[etiqueta] = id_habitacion
        self.habitaciones["values"] = etiquetas_habitaciones
        if etiquetas_habitaciones:
            self.habitaciones.set(etiquetas_habitaciones[0])
            self.cargar_camas_habitacion()
        else:
            self.habitaciones.set("")
            self.camas.set("")
            self.camas["values"] = ()

        correcto, ocupaciones = obtener_ocupaciones_activas()
        if not correcto:
            messagebox.showerror("Error", ocupaciones)
            return
        self.ocupaciones_activas = ocupaciones
        self.filtrar_ocupaciones()

    def filtrar_ocupaciones(self, event=None):
        busqueda = self.buscar_ocupaciones.get().strip().casefold()
        for id_fila in self.tabla.get_children():
            self.tabla.delete(id_fila)

        for id_ocupacion, codigo, cama, habitacion, beneficiario, ingreso in self.ocupaciones_activas:
            contenido = f"{codigo} {cama} {habitacion} {beneficiario} {ingreso}".casefold()
            if busqueda not in contenido:
                continue
            self.tabla.insert(
                "", tk.END, iid=str(id_ocupacion),
                values=(codigo, cama, habitacion, beneficiario, ingreso)
            )

    def cargar_camas_habitacion(self):
        etiqueta = self.habitaciones.get()
        if not etiqueta:
            self.camas.set("")
            self.camas["values"] = ()
            self.resumen_habitacion.config(text="Selecciona una habitación")
            return

        id_habitacion = self.id_habitacion_por_etiqueta[etiqueta]
        correcto, camas_disponibles = obtener_camas_disponibles(id_habitacion)
        if not correcto:
            messagebox.showerror("Error", camas_disponibles)
            return
        self.id_cama_por_etiqueta = {}
        etiquetas = []
        for id_cama, codigo, _numero_habitacion in camas_disponibles:
            etiqueta_cama = codigo
            etiquetas.append(etiqueta_cama)
            self.id_cama_por_etiqueta[etiqueta_cama] = id_cama
        self.camas["values"] = etiquetas
        if etiquetas:
            self.camas.set(etiquetas[0])
        else:
            self.camas.set("")

        correcto, resumen_actual = resumen_habitacion(id_habitacion)
        if correcto:
            self.resumen_habitacion.config(
                text=(
                    f"Total: {resumen_actual['total']} | "
                    f"Disponibles: {resumen_actual['disponibles']} | "
                    f"Ocupadas: {resumen_actual['ocupadas']} | "
                    f"Mantenimiento: {resumen_actual['mantenimiento']} | "
                    f"Inactivas: {resumen_actual['inactivas']}"
                )
            )

    def habitacion_seleccionada(self, event=None):
        self.cargar_camas_habitacion()

    def asignar_cama(self):
        etiqueta_persona = self.beneficiarios.get()
        etiqueta_cama = self.camas.get()
        if not etiqueta_persona or not etiqueta_cama:
            messagebox.showwarning(
                "Datos necesarios",
                "Selecciona un beneficiario alojado y una cama disponible."
            )
            return
        correcto, resultado = asignar(
            self.id_beneficiario_por_etiqueta[etiqueta_persona],
            self.id_cama_por_etiqueta[etiqueta_cama],
        )
        if correcto:
            self.cargar()
        else:
            messagebox.showerror("Error", resultado)

    def registrar_salida(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Selección necesaria", "Selecciona una ocupación activa.")
            return
        confirmar = messagebox.askyesno(
            "Confirmar salida",
            "¿Registrar la salida y liberar la cama?"
        )
        if not confirmar:
            return
        correcto, resultado = registrar_salida(int(seleccion[0]))
        if correcto:
            messagebox.showinfo("Éxito", "Salida registrada y cama liberada.")
            self.cargar()
        else:
            messagebox.showerror("Error", resultado)
