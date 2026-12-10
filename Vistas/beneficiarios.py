from datetime import datetime

import tkinter as tk
from tkinter import messagebox, ttk

from Funciones.beneficiarios import ESTADOS_FILTRO
from Funciones.permisos import es_admin
from Funciones.validaciones import (validar_documento, validar_fecha_nacimiento, validar_nombre,
                                    validar_telefono, validar_texto_libre)
from Vistas.componentes import (
    configurar_rueda_vertical,
    crear_boton,
    crear_campo_fecha,
)

# Importa las funciones necesarias para que la vista trabaje con MySQL
from Funciones.beneficiarios import (
    actualizar_beneficiario,
    guardar_registro,
    obtener_beneficiario,
    obtener_beneficiarios,
    reactivar_beneficiario,
    retirar_beneficiario,
)


# Pantalla de beneficiarios dentro de la aplicacion principal
class Beneficiarios(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg="white")
        self.controlador = controlador

        # Guarda el id cuando se esta editando un beneficiario
        self.beneficiario_editando = {"id": None}

        # Contenedor general de las dos mitades de la pantalla
        contenido = tk.Frame(self, bg="white", padx=30, pady=25)
        contenido.pack(fill="both", expand=True)

        # Mitad izquierda: formulario para crear o editar
        self.formulario = tk.Frame(contenido, bg="white", padx=10, pady=10)
        self.formulario.pack(side="left", fill="both", expand=True)

        # Mitad derecha: busqueda y tabla de beneficiarios
        self.lista = tk.Frame(contenido, bg="white", padx=10, pady=10)
        self.lista.pack(side="left", fill="both", expand=True)

        self.crear_formulario()
        self.crear_lista()

        # Permite que las dos columnas y observaciones se expandan
        self.formulario.columnconfigure(0, weight=1)
        self.formulario.columnconfigure(1, weight=1)
        self.formulario.rowconfigure(12, weight=1)

        # Carga todos los beneficiarios al abrir la pantalla
        self.cargar_lista()

    def crear_formulario(self):
        # Titulo y campos del formulario
        tk.Label(
            self.formulario,
            text="Nuevo beneficiario",
            bg="white",
            font=("Arial", 20, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 25))
        tk.Label(
            self.formulario,
            text="* Campo obligatorio",
            bg="white",
            fg="#555555"
        ).grid(row=0, column=1, sticky="e", pady=(0, 25))

        tk.Label(self.formulario, text="Código", bg="white").grid(
            row=1, column=0, sticky="w", padx=(0, 15)
        )
        tk.Label(self.formulario, text="Nombres*", bg="white").grid(
            row=1, column=1, sticky="w"
        )

        self.codigo = tk.Entry(self.formulario)
        self.codigo.config(state="readonly")
        self.codigo.grid(
            row=2, column=0, sticky="ew", padx=(0, 15), pady=(5, 15)
        )

        self.nombres = tk.Entry(self.formulario)
        self.nombres.grid(row=2, column=1, sticky="ew", pady=(5, 15))

        tk.Label(self.formulario, text="Apellido paterno*", bg="white").grid(
            row=3, column=0, sticky="w", padx=(0, 15)
        )
        tk.Label(self.formulario, text="Apellido materno", bg="white").grid(
            row=3, column=1, sticky="w"
        )

        self.apellido_paterno = tk.Entry(self.formulario)
        self.apellido_paterno.grid(
            row=4, column=0, sticky="ew", padx=(0, 15), pady=(5, 15)
        )

        self.apellido_materno = tk.Entry(self.formulario)
        self.apellido_materno.grid(
            row=4, column=1, sticky="ew", pady=(5, 15)
        )

        tk.Label(self.formulario, text="Tipo de documento*", bg="white").grid(
            row=5, column=0, sticky="w", padx=(0, 15)
        )
        tk.Label(
            self.formulario,
            text="Número de documento*",
            bg="white"
        ).grid(row=5, column=1, sticky="w")

        self.tipo_documento = ttk.Combobox(
            self.formulario,
            values=("Carnet de identidad", "Pasaporte", "Otro"),
            state="readonly"
        )
        self.tipo_documento.set("Carnet de identidad")
        self.tipo_documento.grid(
            row=6, column=0, sticky="ew", padx=(0, 15), pady=(5, 15)
        )

        self.numero_documento = tk.Entry(self.formulario)
        self.numero_documento.grid(
            row=6, column=1, sticky="ew", pady=(5, 15)
        )

        tk.Label(
            self.formulario,
            text="Fecha de nacimiento (dd/mm/aaaa)",
            bg="white"
        ).grid(row=7, column=0, sticky="w", padx=(0, 15))
        tk.Label(self.formulario, text="Teléfono", bg="white").grid(
            row=7, column=1, sticky="w"
        )

        campo_fecha, self.fecha_nacimiento, _ = crear_campo_fecha(self.formulario)
        campo_fecha.grid(row=8, column=0, sticky="w", padx=(0, 15), pady=(5, 15))

        self.telefono = tk.Entry(self.formulario)
        self.telefono.grid(row=8, column=1, sticky="ew", pady=(5, 15))

        # Solo se registran personas ALOJADAS: los externos (servicios anonimos del comedor)
        # ya no se registran aqui, se cuentan en la pantalla de Raciones.
        # El campo se mantiene OCULTO (no se dibuja) para no cambiar el resto del codigo.
        self.tipo_beneficiario = ttk.Combobox(
            self.formulario,
            values=("ALOJADO",),
            state="readonly"
        )
        self.tipo_beneficiario.set("ALOJADO")
        # La direccion queda fuera del formulario actual porque no es obligatoria
        self.direccion = tk.Entry(self.formulario)

        tk.Label(self.formulario, text="Observaciones", bg="white").grid(
            row=11, column=0, columnspan=2, sticky="w"
        )
        self.observaciones = tk.Text(self.formulario, height=4)
        self.observaciones.grid(
            row=12, column=0, columnspan=2, sticky="nsew", pady=(5, 20)
        )

        # Boton para guardar o actualizar segun el modo actual
        self.boton_guardar = crear_boton(
            self.formulario,
            tipo="principal",
            text="Guardar",
            command=self.guardar_desde_formulario,
            padx=20,
            pady=8
        )
        self.boton_guardar.grid(row=13, column=0, sticky="w")

        # Boton que limpia el formulario cuando el usuario lo solicita
        crear_boton(
            self.formulario,
            text="Limpiar",
            command=self.limpiar_formulario,
            padx=20,
            pady=8
        ).grid(row=13, column=0, sticky="w", padx=(145, 0))

    def crear_lista(self):
        # Boton para volver al panel principal
        crear_boton(
            self.lista,
            text="← Menú principal",
            command=self.volver_principal
        ).pack(anchor="e", pady=(0, 10))

        tk.Label(
            self.lista,
            text="Beneficiarios",
            bg="white",
            font=("Arial", 20, "bold")
        ).pack(anchor="w", pady=(0, 25))

        tk.Label(
            self.lista,
            text="Buscar por nombre o documento",
            bg="white",
            font=("Arial", 12, "bold")
        ).pack(anchor="w")

        self.busqueda = tk.Entry(self.lista)
        self.busqueda.pack(fill="x", pady=(5, 8))
        self.busqueda.bind("<KeyRelease>", self.cargar_lista)

        # Filtro por estado: Activos / Inactivos (retirados) / Todos
        fila_filtro = tk.Frame(self.lista, bg="white")
        fila_filtro.pack(anchor="w", pady=(0, 10))
        tk.Label(fila_filtro, text="Mostrar:", bg="white").pack(side="left")
        self.filtro_estado = ttk.Combobox(
            fila_filtro, values=tuple(ESTADOS_FILTRO), state="readonly", width=12
        )
        self.filtro_estado.set("Activos")
        self.filtro_estado.pack(side="left", padx=8)
        self.filtro_estado.bind("<<ComboboxSelected>>", self.cargar_lista)

        # Tabla que muestra solo codigo, nombre, documento y estado
        marco_tabla = tk.Frame(self.lista, bg="white")
        marco_tabla.pack(fill="both", expand=True)
        self.tabla = ttk.Treeview(
            marco_tabla,
            columns=("codigo", "nombre", "documento", "estado"),
            show="headings",
            selectmode="browse"
        )
        self.tabla.heading("codigo", text="Código")
        self.tabla.heading("nombre", text="Nombre completo")
        self.tabla.heading("documento", text="Documento")
        self.tabla.heading("estado", text="Estado")
        self.tabla.column("codigo", width=110)
        self.tabla.column("nombre", width=220)
        self.tabla.column("documento", width=130)
        self.tabla.column("estado", width=100)
        barra_beneficiarios = ttk.Scrollbar(
            marco_tabla, orient="vertical", command=self.tabla.yview
        )
        self.tabla.configure(yscrollcommand=barra_beneficiarios.set)
        configurar_rueda_vertical(self.tabla)
        self.tabla.pack(side="left", fill="both", expand=True)
        barra_beneficiarios.pack(side="right", fill="y")

        # Botones que actuan sobre la fila seleccionada
        botones_lista = tk.Frame(self.lista, bg="white")
        botones_lista.pack(anchor="w", pady=(15, 0))

        crear_boton(
            botones_lista,
            text="Editar",
            command=self.editar_seleccionado,
            padx=20,
            pady=8
        ).grid(row=0, column=0)

        # Retirar = baja logica (no se borra nada); solo el administrador
        self.boton_retirar = crear_boton(
            botones_lista,
            tipo="peligro",
            text="Retirar",
            command=self.eliminar_seleccionado,
            padx=20,
            pady=8
        )
        self.boton_retirar.grid(row=0, column=1, padx=(15, 0))

        self.boton_reactivar = crear_boton(
            botones_lista,
            tipo="principal",
            text="Reactivar",
            command=self.reactivar_seleccionado,
            padx=20,
            pady=8
        )
        self.boton_reactivar.grid(row=0, column=2, padx=(15, 0))

    # Retirar y reactivar son solo del administrador (la funcion tambien lo comprueba)
    def aplicar_permisos(self):
        estado = "normal" if es_admin(getattr(self.controlador, "usuario", None)) else "disabled"
        self.boton_retirar.config(state=estado)
        self.boton_reactivar.config(state=estado)

    # Se llama cada vez que App muestra esta pantalla
    def al_mostrar(self):
        self.aplicar_permisos()
        self.cargar_lista()

    # Regresa al panel principal cuando existe un controlador
    def volver_principal(self):
        if hasattr(self.controlador, "mostrar"):
            self.controlador.mostrar("Principal")
        else:
            self.master.destroy()

    # Obtiene el contenido actual de todas las cajas del formulario
    def obtener_datos_formulario(self):
        return (
            self.nombres.get().strip(),
            self.apellido_paterno.get().strip(),
            self.apellido_materno.get().strip(),
            self.tipo_documento.get().strip(),
            self.numero_documento.get().strip(),
            self.fecha_nacimiento.get().strip(),
            self.tipo_beneficiario.get().strip(),
            self.telefono.get().strip(),
            self.direccion.get().strip(),
            self.observaciones.get("1.0", tk.END).strip()
        )

    # Valida los campos principales necesarios para prestar el servicio
    def formulario_valido(self, datos):
        return (
            bool(datos[0])
            and bool(datos[1])
            and bool(datos[4])
            and bool(datos[6])
        )

    # Limpia el formulario y lo prepara para un nuevo registro
    def limpiar_formulario(self):
        for campo in (
            self.nombres,
            self.apellido_paterno,
            self.apellido_materno,
            self.numero_documento,
            self.telefono,
            self.direccion
        ):
            campo.delete(0, tk.END)

        self.codigo.config(state="normal")
        self.codigo.delete(0, tk.END)
        self.codigo.insert(0, "Se genera al guardar")
        self.codigo.config(state="readonly")
        self.tipo_documento.set("Carnet de identidad")
        self.tipo_beneficiario.set("ALOJADO")
        self.fecha_nacimiento.delete(0, tk.END)
        self.observaciones.delete("1.0", tk.END)
        self.beneficiario_editando["id"] = None
        self.boton_guardar.config(text="Guardar")

    # Consulta la base y actualiza las filas visibles de la tabla
    def cargar_lista(self, event=None):
        correcto, resultado = obtener_beneficiarios(
            self.busqueda.get().strip(), ESTADOS_FILTRO.get(self.filtro_estado.get())
        )

        if not correcto:
            messagebox.showerror("Error", resultado)
            return

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for beneficiario in resultado:
            (
                id_beneficiario,
                codigo_fila,
                nombre_completo,
                documento,
                estado
            ) = beneficiario
            self.tabla.insert(
                "",
                tk.END,
                iid=str(id_beneficiario),
                values=(codigo_fila, nombre_completo, documento, estado)
            )

    # Carga en el formulario los datos de la fila seleccionada
    def editar_seleccionado(self):
        seleccion = self.tabla.selection()

        if not seleccion:
            messagebox.showwarning(
                "Selección necesaria",
                "Selecciona un beneficiario de la tabla."
            )
            return

        correcto, resultado = obtener_beneficiario(int(seleccion[0]))

        if not correcto:
            messagebox.showerror("Error", resultado)
            return

        (
            id_beneficiario,
            valor_codigo,
            valor_nombres,
            valor_apellido_paterno,
            valor_apellido_materno,
            valor_tipo_documento,
            valor_numero_documento,
            valor_fecha_nacimiento,
            valor_tipo_beneficiario,
            valor_telefono,
            valor_direccion,
            valor_observaciones
        ) = resultado

        self.limpiar_formulario()
        self.beneficiario_editando["id"] = id_beneficiario
        self.codigo.config(state="normal")
        self.codigo.insert(0, valor_codigo)
        self.codigo.config(state="readonly")
        self.nombres.insert(0, valor_nombres)
        self.apellido_paterno.insert(0, valor_apellido_paterno)
        self.apellido_materno.insert(0, valor_apellido_materno or "")
        self.tipo_documento.set(valor_tipo_documento)
        self.numero_documento.insert(0, valor_numero_documento)
        self.tipo_beneficiario.set(valor_tipo_beneficiario)
        self.fecha_nacimiento.delete(0, tk.END)
        self.fecha_nacimiento.insert(
            0,
            valor_fecha_nacimiento.strftime("%d/%m/%Y")
            if valor_fecha_nacimiento
            else ""
        )
        self.telefono.insert(0, valor_telefono or "")
        self.direccion.insert(0, valor_direccion or "")
        self.observaciones.insert("1.0", valor_observaciones or "")
        self.boton_guardar.config(text="Actualizar")

    # Cambia el registro seleccionado a estado RETIRADO
    def eliminar_seleccionado(self):
        seleccion = self.tabla.selection()

        if not seleccion:
            messagebox.showwarning(
                "Selección necesaria",
                "Selecciona un beneficiario de la tabla."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar retiro",
            "¿Quieres marcar este beneficiario como retirado?"
        )

        if not confirmar:
            return

        correcto, error = retirar_beneficiario(int(seleccion[0]), self.controlador.usuario)

        if correcto:
            messagebox.showinfo("Éxito", "Beneficiario marcado como retirado.")
            self.cargar_lista()
        else:
            messagebox.showerror("Error", error)

    # Reactiva un registro retirado sin crear una persona nueva
    def reactivar_seleccionado(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selección necesaria",
                "Selecciona un beneficiario de la tabla."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar reactivación",
            "¿Quieres volver a activar este beneficiario?"
        )
        if not confirmar:
            return

        correcto, error = reactivar_beneficiario(int(seleccion[0]), self.controlador.usuario)
        if correcto:
            messagebox.showinfo("Éxito", "Beneficiario reactivado.")
            self.cargar_lista()
        else:
            messagebox.showerror("Error", error)

    # Guarda un registro nuevo o actualiza el registro en edicion
    def guardar_desde_formulario(self):
        datos = self.obtener_datos_formulario()

        if not self.formulario_valido(datos):
            messagebox.showwarning(
                "Campos vacíos",
                "Completa nombres, apellido paterno y número de documento."
            )
            return

        documento_ok, documento = validar_documento(datos[3], datos[4])
        if not documento_ok:
            messagebox.showwarning("Documento inválido", documento)
            return
        datos = datos[:4] + (documento,) + datos[5:]

        # Validaciones de texto (la funcion de negocio las repite): nombres, telefono, direccion, observaciones
        for indice, campo, obligatorio, maximo in (
            (0, "Los nombres", True, 80),
            (1, "El apellido paterno", True, 60),
            (2, "El apellido materno", False, 60),
        ):
            texto_ok, texto = validar_nombre(datos[indice], campo, obligatorio, maximo)
            if not texto_ok:
                messagebox.showwarning("Dato inválido", texto)
                return
            datos = datos[:indice] + (texto,) + datos[indice + 1:]
        telefono_ok, telefono = validar_telefono(datos[7])
        if not telefono_ok:
            messagebox.showwarning("Teléfono inválido", telefono)
            return
        datos = datos[:7] + (telefono,) + datos[8:]
        for indice, campo in ((8, "La dirección"), (9, "Las observaciones")):
            texto_ok, texto = validar_texto_libre(datos[indice], campo, 200)
            if not texto_ok:
                messagebox.showwarning("Dato inválido", texto)
                return
            datos = datos[:indice] + (texto,) + datos[indice + 1:]

        if datos[7] and (not datos[7].isdigit() or len(datos[7]) < 7):
            messagebox.showwarning(
                "Teléfono inválido",
                "Ingresa un teléfono con al menos 7 números."
            )
            return

        fecha_ok, fecha = validar_fecha_nacimiento(datos[5])
        if not fecha_ok:
            messagebox.showwarning("Fecha inválida", fecha)
            return

        datos = datos[:5] + (fecha,) + datos[6:]

        era_edicion = self.beneficiario_editando["id"] is not None

        if self.beneficiario_editando["id"] is None:
            guardado, error = guardar_registro(*datos)
        else:
            guardado, error = actualizar_beneficiario(
                self.beneficiario_editando["id"],
                *datos
            )

        if guardado:
            if era_edicion:       # al crear no se muestra aviso: se limpia y la tabla se actualiza
                messagebox.showinfo("Éxito", "Datos actualizados correctamente.")
            self.limpiar_formulario()
            self.cargar_lista()
        else:
            messagebox.showerror(
                "Error",
                f"No se pudieron guardar los datos: {error}"
            )
