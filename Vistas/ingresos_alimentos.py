"""Pantalla Ingresos de alimentos (donaciones y compras). Todo ingreso suma al inventario como lotes nuevos
(numero de lote automatico). Reglas:
  - La fecha es la de HOY y no se puede cambiar. El administrador puede marcar «Ingreso histórico»
    (con motivo, que queda como constancia).
  - Las COMPRAS solo las registra el administrador: el donante es el propio albergue y cada lote lleva costo.
  - Las DONACIONES las registra cualquier usuario: se elige o se crea el donante y no se pide costo."""
import tkinter as tk
from datetime import date
from decimal import Decimal
from tkinter import messagebox, ttk

from Funciones import alimentos, donaciones, donantes
from Funciones.permisos import es_admin
from Funciones.validaciones import (clave_texto, fecha_a_texto, limpiar_texto, validar_cantidad,
                                    validar_cantidad_segun_unidad, validar_fecha, validar_fecha_vencimiento)
from Vistas.componentes import (barra_superior, crear_boton, crear_campo_fecha, crear_tabla,
                               fecha_texto, vaciar_tabla)

TIPOS = ("Donación", "Compra")


class IngresosAlimentos(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg="white")
        self.controlador = controlador
        # Este borrador vive en la pantalla; Funciones.donaciones valida y guarda el ingreso.
        self.productos_ingreso = []             # productos agregados antes de registrar
        self.indice_producto_editado = None     # None cuando no se esta editando
        self.catalogo_alimentos = []            # catalogo completo de alimentos
        self.alimento_por_etiqueta = {}         # etiqueta del combo -> datos del alimento
        self.id_donante_por_opcion = {}         # opcion del combo -> id del donante
        self.var_historico = tk.BooleanVar(value=False)

        marco = tk.Frame(self, bg="white", padx=30, pady=25)
        marco.pack(fill="both", expand=True)
        barra_superior(marco, controlador, "Ingresos de alimentos").pack(fill="x", pady=(0, 15))

        pestanas = ttk.Notebook(marco)
        pestanas.pack(fill="both", expand=True)
        self.tab_nuevo = tk.Frame(pestanas, bg="white", padx=15, pady=15)
        self.tab_historial = tk.Frame(pestanas, bg="white", padx=15, pady=15)
        pestanas.add(self.tab_nuevo, text="Nuevo ingreso")
        pestanas.add(self.tab_historial, text="Historial")
        self.crear_nuevo()
        self.crear_historial()

    def es_compra(self):
        return self.tipo.get() == "Compra"

    # ================= pestana 1: nuevo ingreso =================
    def crear_nuevo(self):
        t = self.tab_nuevo
        cabecera = tk.Frame(t, bg="white")
        cabecera.pack(fill="x")

        # Datos generales del ingreso.
        tk.Label(cabecera, text="Tipo de ingreso*", bg="white").grid(row=0, column=0, sticky="w")
        self.tipo = ttk.Combobox(cabecera, values=TIPOS, state="readonly", width=14)
        self.tipo.set("Donación")
        self.tipo.grid(row=1, column=0, sticky="w", padx=(0, 20), pady=(2, 10))
        self.tipo.bind("<<ComboboxSelected>>", self.cambio_tipo)

        tk.Label(cabecera, text="Donante*", bg="white").grid(row=0, column=1, sticky="w")
        fila_origen = tk.Frame(cabecera, bg="white")
        fila_origen.grid(row=1, column=1, sticky="w", padx=(0, 20), pady=(2, 10))
        self.origen = ttk.Combobox(fila_origen, state="readonly", width=30)
        self.origen.pack(side="left")
        self.boton_nuevo = crear_boton(fila_origen, text="Nuevo...", command=self.nuevo_donante)
        self.boton_nuevo.pack(side="left", padx=6)

        tk.Label(cabecera, text="Fecha (automática)", bg="white").grid(row=0, column=2, sticky="w")
        campo_fecha, self.fecha, self.cal_fecha = crear_campo_fecha(cabecera)
        self.fecha.insert(0, fecha_a_texto(date.today()))
        self.fecha.config(state="readonly")
        self.cal_fecha.config(state="disabled")
        campo_fecha.grid(row=1, column=2, sticky="w", padx=(0, 20), pady=(2, 10))

        tk.Label(cabecera, text="Costo total (Bs.) - automático", bg="white").grid(row=0, column=3, sticky="w")
        self.var_costo_total = tk.StringVar(value="")
        tk.Entry(cabecera, textvariable=self.var_costo_total, state="readonly", width=18
                 ).grid(row=1, column=3, sticky="w", padx=(0, 20), pady=(2, 10))

        tk.Label(cabecera, text="Observaciones (máx. 200)", bg="white").grid(row=0, column=4, sticky="w")
        self.observaciones = tk.Entry(cabecera, width=28)
        self.observaciones.grid(row=1, column=4, sticky="w", pady=(2, 10))

        # El motivo solo se usa cuando el administrador registra una fecha anterior.
        self.marco_historico = tk.Frame(cabecera, bg="white")
        self.marco_historico.grid(row=2, column=0, columnspan=5, sticky="w", pady=(0, 6))
        tk.Checkbutton(self.marco_historico, text="Ingreso histórico (otra fecha)", bg="white",
                       variable=self.var_historico, command=self.cambio_historico).pack(side="left")
        tk.Label(self.marco_historico, text="Motivo*", bg="white").pack(side="left", padx=(15, 4))
        self.motivo = tk.Entry(self.marco_historico, width=50, state="disabled")
        self.motivo.pack(side="left")

        # Estos campos arman un producto antes de agregarlo al borrador.
        tk.Label(t, text="Productos del ingreso", bg="white", font=("Arial", 12, "bold")).pack(anchor="w", pady=(8, 4))
        producto = tk.Frame(t, bg="white")
        producto.pack(fill="x")
        textos = ("Categoría*", "Alimento*", "Cantidad*", "Vencimiento* (dd/mm/aaaa)", "Costo del lote (Bs.)")
        for columna, texto in enumerate(textos):
            tk.Label(producto, text=texto, bg="white").grid(row=0, column=columna, sticky="w")

        self.categoria = ttk.Combobox(producto, state="readonly", width=20)
        self.categoria.grid(row=1, column=0, sticky="w", padx=(0, 15), pady=(2, 8))
        self.categoria.bind("<<ComboboxSelected>>", self.cambio_categoria)

        self.alimento = ttk.Combobox(producto, state="readonly", width=28)
        self.alimento.grid(row=1, column=1, sticky="w", padx=(0, 15), pady=(2, 8))
        self.alimento.bind("<<ComboboxSelected>>", self.cambio_alimento)

        fila_cantidad = tk.Frame(producto, bg="white")
        fila_cantidad.grid(row=1, column=2, sticky="w", padx=(0, 15), pady=(2, 8))
        self.cantidad = tk.Entry(fila_cantidad, width=10)
        self.cantidad.pack(side="left")
        self.lbl_unidad = tk.Label(fila_cantidad, text="", bg="white", width=8, anchor="w")
        self.lbl_unidad.pack(side="left")

        campo_vencimiento, self.vencimiento, _ = crear_campo_fecha(producto)
        campo_vencimiento.grid(row=1, column=3, sticky="w", padx=(0, 15), pady=(2, 8))

        self.costo_lote = tk.Entry(producto, width=14, state="disabled")
        self.costo_lote.grid(row=1, column=4, sticky="w", padx=(0, 15), pady=(2, 8))

        acciones_producto = tk.Frame(producto, bg="white")
        acciones_producto.grid(row=1, column=5, sticky="w", pady=(2, 8))
        self.boton_agregar = crear_boton(
            acciones_producto, tipo="principal", text="Agregar a la lista", command=self.agregar_item
        )
        self.boton_agregar.pack(side="left")
        self.boton_cancelar = crear_boton(
            acciones_producto, text="Cancelar edición", command=self.salir_edicion
        )

        tk.Label(t, text="El número de lote se asigna automáticamente (L + fecha + número). "
                         "El vencimiento y el costo del lote (en compras) son obligatorios.",
                 bg="white", font=("Arial", 9, "italic")).pack(anchor="w", pady=(2, 0))
        fila_catalogo = tk.Frame(t, bg="white")
        fila_catalogo.pack(anchor="w")
        self.lbl_catalogo = tk.Label(fila_catalogo, text="", bg="white", font=("Arial", 9, "italic"))
        self.lbl_catalogo.pack(side="left")
        self.boton_catalogo = crear_boton(
            fila_catalogo,
            text="Agregar alimento al catálogo…",
            command=lambda: self.controlador.abrir_modulo("Inventario")
        )
        self.lbl_ultimo = tk.Label(t, text="", bg="white", font=("Arial", 9, "bold"))
        self.lbl_ultimo.pack(anchor="w", pady=(2, 0))

        # La tabla muestra los productos agregados y permite editarlos antes de registrar.
        marco_tabla, self.tabla_items = crear_tabla(t, [
            ("lote", "Lote (automático)", 150), ("categoria", "Categoría", 130), ("alimento", "Alimento", 190),
            ("cantidad", "Cantidad", 90), ("unidad", "Unidad", 70), ("vence", "Vencimiento", 110),
            ("costo", "Costo (Bs.)", 100)], altura=7)
        marco_tabla.pack(fill="both", expand=True, pady=(5, 8))

        acciones = tk.Frame(t, bg="white")
        acciones.pack(fill="x")
        crear_boton(acciones, text="Editar", command=self.editar_item, padx=14, pady=6).pack(side="left")
        crear_boton(acciones, tipo="peligro", text="Eliminar", command=self.eliminar_item,
                    padx=14, pady=6).pack(side="left", padx=10)
        crear_boton(acciones, text="Limpiar todo", command=self.limpiar_todo,
                    padx=14, pady=6).pack(side="left")
        crear_boton(acciones, tipo="principal", text="Registrar ingreso", command=self.registrar,
                    padx=24, pady=8).pack(side="right")

    # ---------- permisos ----------
    def aplicar_permisos(self):
        admin = es_admin(self.controlador.usuario)
        self.tipo["values"] = TIPOS if admin else ("Donación",)     # compras: solo administrador
        if not admin and self.tipo.get() == "Compra":
            self.tipo.set("Donación")
            self.cambio_tipo()
        if admin:
            self.marco_historico.grid()
        else:
            self.marco_historico.grid_remove()
            if self.var_historico.get():
                self.var_historico.set(False)
                self.cambio_historico()
        # historial: el trabajador solo ve las donaciones; el administrador ve todo
        self.filtro_tipo["values"] = (("Todos",) + TIPOS) if admin else ("Donación",)
        if not admin or self.filtro_tipo.get() not in self.filtro_tipo["values"]:
            self.filtro_tipo.set("Todos" if admin else "Donación")
        # catalogo: el administrador puede abrir Inventario; el trabajador debe pedirlo
        if admin:
            self.lbl_catalogo.config(text="¿Falta un alimento?")
            self.boton_catalogo.pack(side="left", padx=(6, 0))
        else:
            self.boton_catalogo.pack_forget()
            self.lbl_catalogo.config(
                text="Si falta un alimento, pida al administrador que lo agregue en Inventario → Catálogo.")

    # ---------- fecha ----------
    def poner_fecha_hoy(self):
        self.fecha.config(state="normal")
        self.fecha.delete(0, tk.END)
        self.fecha.insert(0, fecha_a_texto(date.today()))
        if not self.var_historico.get():
            self.fecha.config(state="readonly")
        self.cal_fecha.config(state="normal" if self.var_historico.get() else "disabled")

    def cambio_historico(self):
        if self.var_historico.get():
            self.fecha.config(state="normal")
            self.cal_fecha.config(state="normal")
            self.motivo.config(state="normal")
        else:
            self.motivo.delete(0, tk.END)
            self.motivo.config(state="disabled")
            self.poner_fecha_hoy()
        self.refrescar_lista()

    def fecha_ingreso(self):
        """(True, fecha): hoy, o la que escribio el administrador en un ingreso historico."""
        if self.var_historico.get():
            return validar_fecha(self.fecha.get(), "La fecha del ingreso", permitir_futura=False)
        return True, date.today()

    # ---------- tipo de ingreso ----------
    def cambio_tipo(self, evento=None):
        self.origen.config(state="readonly")
        if self.es_compra():
            # compra propia: el donante es el albergue
            self.origen.set(donantes.NOMBRE_ALBERGUE)
            self.origen.config(state="disabled")
            self.boton_nuevo.config(state="disabled")
            self.costo_lote.config(state="normal")
        else:
            self.boton_nuevo.config(state="normal")
            self.costo_lote.delete(0, tk.END)
            self.costo_lote.config(state="disabled")
            for producto in self.productos_ingreso:
                producto["costo"] = None
            self.cargar_origenes()
        self.refrescar_lista()

    def cargar_origenes(self, seleccionar=None):
        if self.es_compra():
            return
        correcto, filas = donantes.listar_donantes(list(donantes.TIPOS))
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        self.id_donante_por_opcion = {
            f"{donante['nombre']} ({donante['codigo']})": donante["id_donante"]
            for donante in filas
        }
        self.origen["values"] = tuple(self.id_donante_por_opcion)
        self.origen.set("")
        if seleccionar is not None:
            for opcion, id_donante in self.id_donante_por_opcion.items():
                if id_donante == seleccionar:
                    self.origen.set(opcion)

    # ---------- ventanita para crear un donante ----------
    def nuevo_donante(self):
        ventana = tk.Toplevel(self)
        ventana.title("Nuevo donante")
        ventana.configure(bg="white", padx=20, pady=15)
        ventana.grab_set()

        tk.Label(ventana, text="Nombre*", bg="white").grid(row=0, column=0, sticky="w")
        nombre = tk.Entry(ventana, width=34)
        nombre.grid(row=1, column=0, sticky="ew", pady=(2, 8))
        tk.Label(ventana, text="Tipo", bg="white").grid(row=2, column=0, sticky="w")
        tipo = ttk.Combobox(ventana, values=donantes.TIPOS, state="readonly")
        tipo.set("PERSONA")
        tipo.grid(row=3, column=0, sticky="ew", pady=(2, 8))
        tk.Label(ventana, text="Teléfono (solo números)", bg="white").grid(row=4, column=0, sticky="w")
        telefono = tk.Entry(ventana)
        telefono.grid(row=5, column=0, sticky="ew", pady=(2, 12))

        def guardar():
            correcto, resultado = donantes.crear_donante(nombre.get(), tipo.get(), telefono.get(),
                                                       usuario=self.controlador.usuario)
            if correcto:
                self.cargar_origenes(seleccionar=resultado)
                ventana.destroy()
            else:
                messagebox.showerror("Error", resultado, parent=ventana)

        botones = tk.Frame(ventana, bg="white")
        botones.grid(row=6, column=0, sticky="e")
        crear_boton(botones, tipo="principal", text="Guardar", command=guardar,
                    padx=14).pack(side="left", padx=(0, 8))
        crear_boton(botones, text="Cancelar", command=ventana.destroy, padx=14).pack(side="left")

    # ---------- categoria -> alimento (desplegables dependientes) ----------
    def cargar_alimentos(self):
        correcto, filas = alimentos.listar_alimentos()
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        self.catalogo_alimentos = filas
        correcto, categorias = alimentos.listar_categorias()
        self.categoria["values"] = tuple(categorias) if correcto else tuple(alimentos.CATEGORIAS)
        self.cambio_categoria(conservar=True)

    def cambio_categoria(self, evento=None, conservar=False):
        """Al elegir una categoria se muestran sus alimentos, se selecciona el primero (se puede cambiar)
        y se muestra su unidad."""
        categoria_normalizada = clave_texto(self.categoria.get())
        self.alimento_por_etiqueta = {
            f"{alimento['nombre']} ({alimento['unidad']})": alimento
            for alimento in self.catalogo_alimentos
            if categoria_normalizada and clave_texto(alimento["categoria"]) == categoria_normalizada
        }
        opciones_alimento = tuple(self.alimento_por_etiqueta)
        self.alimento["values"] = opciones_alimento
        if not conservar or self.alimento.get() not in self.alimento_por_etiqueta:
            self.alimento.set(opciones_alimento[0] if opciones_alimento else "")
        self.cambio_alimento()

    def cambio_alimento(self, evento=None):
        alimento = self.alimento_por_etiqueta.get(self.alimento.get())
        self.lbl_unidad.config(text=alimento["unidad"] if alimento else "")

    # ---------- lista de productos ----------
    def agregar_item(self):
        if not self.categoria.get():
            messagebox.showwarning("Campo vacío", "Seleccione primero la categoría.")
            return
        alimento = self.alimento_por_etiqueta.get(self.alimento.get())
        if alimento is None:
            messagebox.showwarning("Campo vacío", "Seleccione un alimento de esa categoría.")
            return
        if not alimento["unidad"]:
            messagebox.showwarning("Dato inválido", "El alimento no tiene unidad. Corrija el catálogo.")
            return
        correcto, cantidad = validar_cantidad_segun_unidad(
            self.cantidad.get(), alimento["unidad"], "La cantidad"
        )
        if not correcto:
            messagebox.showwarning("Dato inválido", cantidad)
            return
        correcto, vence = validar_fecha_vencimiento(self.vencimiento.get())
        if not correcto:
            messagebox.showwarning("Dato inválido", vence)
            return
        costo = None
        if self.es_compra():
            if not self.costo_lote.get().strip():
                messagebox.showwarning("Campo vacío", "En las compras el costo del lote es obligatorio.")
                return
            correcto, costo = validar_cantidad(self.costo_lote.get(), "El costo del lote", permitir_cero=True)
            if not correcto:
                messagebox.showwarning("Dato inválido", costo)
                return

        producto = {"id_alimento": alimento["id_alimento"], "alimento": alimento["nombre"],
                    "categoria": alimento["categoria"], "unidad": alimento["unidad"], "cantidad": cantidad,
                    "vencimiento": vence, "costo": costo, "lote": "Automático"}
        if self.indice_producto_editado is None:
            self.productos_ingreso.append(producto)
        else:
            self.productos_ingreso[self.indice_producto_editado] = producto
        self.salir_edicion()
        self.refrescar_lista()

    def indice_seleccionado(self):
        seleccion = self.tabla_items.selection()
        if not seleccion:
            messagebox.showwarning("Selección necesaria", "Seleccione una fila de la lista.")
            return None
        return int(seleccion[0])

    def editar_item(self):
        indice = self.indice_seleccionado()
        if indice is None:
            return
        producto = self.productos_ingreso[indice]
        self.indice_producto_editado = indice
        self.categoria.set(producto["categoria"])
        self.cambio_categoria()
        for etiqueta, alimento in self.alimento_por_etiqueta.items():
            if alimento["id_alimento"] == producto["id_alimento"]:
                self.alimento.set(etiqueta)
        self.cambio_alimento()
        self.cantidad.delete(0, tk.END)
        self.cantidad.insert(0, f"{producto['cantidad']:.2f}")
        self.vencimiento.delete(0, tk.END)
        self.vencimiento.insert(0, fecha_texto(producto["vencimiento"]))
        if self.es_compra():
            self.costo_lote.delete(0, tk.END)
            if producto["costo"] is not None:
                self.costo_lote.insert(0, f"{producto['costo']:.2f}")
        self.boton_agregar.config(text="Guardar cambios")
        self.boton_cancelar.pack(side="left", padx=(8, 0))

    def eliminar_item(self):
        indice = self.indice_seleccionado()
        if indice is None:
            return
        self.salir_edicion()
        del self.productos_ingreso[indice]
        self.refrescar_lista()

    def salir_edicion(self):
        """Limpia el formulario de producto y vuelve al modo 'agregar'."""
        self.indice_producto_editado = None
        self.categoria.set("")
        self.cambio_categoria()
        self.cantidad.delete(0, tk.END)
        self.vencimiento.delete(0, tk.END)
        if self.es_compra():
            self.costo_lote.delete(0, tk.END)
        self.boton_agregar.config(text="Agregar a la lista")
        self.boton_cancelar.pack_forget()

    # ---------- tabla, lotes automaticos y costo total ----------
    def refrescar_lista(self):
        self.calcular_lotes_vista_previa()
        vaciar_tabla(self.tabla_items)
        for indice, producto in enumerate(self.productos_ingreso):
            self.tabla_items.insert("", tk.END, iid=str(indice), values=(
                producto["lote"], producto["categoria"], producto["alimento"],
                f"{producto['cantidad']:.2f}", producto["unidad"],
                fecha_texto(producto["vencimiento"], "Sin vencimiento"),
                "" if producto["costo"] is None else f"{producto['costo']:.2f}"))
        if self.es_compra():
            costos = [producto["costo"] for producto in self.productos_ingreso
                      if producto["costo"] is not None]
            self.var_costo_total.set(f"{sum(costos, Decimal('0')):.2f}")
        else:
            self.var_costo_total.set("")

    def calcular_lotes_vista_previa(self):
        """Muestra el lote que recibira cada producto. El numero definitivo lo asigna el sistema al registrar."""
        correcto, fecha = self.fecha_ingreso()
        if not correcto:
            fecha = date.today()
        primer_lote_por_alimento = {}
        productos_por_alimento = {}
        for producto in self.productos_ingreso:
            id_alimento = producto["id_alimento"]
            if id_alimento not in primer_lote_por_alimento:
                correcto, primer_lote = donaciones.proximo_lote(id_alimento, fecha)
                primer_lote_por_alimento[id_alimento] = primer_lote if correcto else None
            desplazamiento = productos_por_alimento.get(id_alimento, 0)
            productos_por_alimento[id_alimento] = desplazamiento + 1
            primer_lote = primer_lote_por_alimento[id_alimento]
            producto["lote"] = (
                donaciones.lote_con_desplazamiento(primer_lote, desplazamiento)
                if primer_lote else "Automático"
            )

    def limpiar_todo(self):
        self.productos_ingreso = []
        self.observaciones.delete(0, tk.END)
        self.var_historico.set(False)
        self.cambio_historico()
        self.tipo.set("Donación")
        self.cambio_tipo()
        self.salir_edicion()

    def registrar(self):
        id_donante = None
        if not self.es_compra():
            id_donante = self.id_donante_por_opcion.get(self.origen.get())
            if id_donante is None:
                messagebox.showwarning("Campo vacío", "Seleccione el donante.")
                return
        correcto, fecha = self.fecha_ingreso()
        if not correcto:
            messagebox.showwarning("Dato inválido", fecha)
            return
        motivo = ""
        if self.var_historico.get():
            motivo = limpiar_texto(self.motivo.get())
            if len(motivo) < 5:
                messagebox.showwarning("Campo vacío", "Escriba el motivo del ingreso histórico (mínimo 5 caracteres).")
                return
        if len(limpiar_texto(self.observaciones.get())) > 200:
            messagebox.showwarning("Dato inválido", "Las observaciones no pueden superar 200 caracteres.")
            return
        if not self.productos_ingreso:
            messagebox.showwarning("Lista vacía", "Agregue al menos un producto a la lista.")
            return

        # Se envían los datos necesarios para guardar; los textos de la tabla son solo de presentación.
        productos = [
            {"id_alimento": producto["id_alimento"], "cantidad": producto["cantidad"],
             "vencimiento": producto["vencimiento"], "costo": producto["costo"]}
            for producto in self.productos_ingreso
        ]
        correcto, resultado = donaciones.registrar_ingreso(
            "COMPRA" if self.es_compra() else "DONACION", id_donante, fecha,
            self.observaciones.get(), productos, usuario=self.controlador.usuario, motivo_historico=motivo)
        if correcto:
            # sin ventana de exito: se limpia la pantalla, el historial se actualiza y queda un aviso pasivo
            lotes = ", ".join(f"{nombre}: {lote}" for nombre, lote in resultado["lotes"])
            self.limpiar_todo()
            self.lbl_ultimo.config(text=f"Último ingreso registrado: {resultado['codigo']} · lotes → {lotes}")
            self.cargar_historial()
        else:
            messagebox.showerror("Error", resultado)

    # ================= pestana 2: historial =================
    def crear_historial(self):
        t = self.tab_historial
        filtros = tk.Frame(t, bg="white")
        filtros.pack(fill="x", pady=(0, 8))
        tk.Label(filtros, text="Buscar por código o nombre", bg="white").pack(side="left")
        self.busqueda = tk.Entry(filtros, width=22)
        self.busqueda.pack(side="left", padx=(8, 16))
        self.busqueda.bind("<KeyRelease>", lambda e: self.cargar_historial())
        tk.Label(filtros, text="Tipo", bg="white").pack(side="left")
        self.filtro_tipo = ttk.Combobox(filtros, values=("Todos",) + TIPOS, state="readonly", width=11)
        self.filtro_tipo.set("Todos")
        self.filtro_tipo.pack(side="left", padx=(6, 16))
        self.filtro_tipo.bind("<<ComboboxSelected>>", lambda e: self.cargar_historial())
        tk.Label(filtros, text="Desde", bg="white").pack(side="left")
        campo_desde, self.hist_desde, _ = crear_campo_fecha(filtros, ancho=11)
        campo_desde.pack(side="left", padx=(6, 10))
        self.hist_desde.bind("<KeyRelease>", self.fecha_historial_escrita)
        self.hist_desde.bind("<<DateSelected>>", self.fecha_historial_escrita)
        tk.Label(filtros, text="Hasta", bg="white").pack(side="left")
        campo_hasta, self.hist_hasta, _ = crear_campo_fecha(filtros, ancho=11)
        campo_hasta.pack(side="left", padx=(6, 10))
        self.hist_hasta.bind("<KeyRelease>", self.fecha_historial_escrita)
        self.hist_hasta.bind("<<DateSelected>>", self.fecha_historial_escrita)
        crear_boton(filtros, text="Limpiar filtros",
                    command=self.limpiar_filtros_historial).pack(side="left", padx=6)

        marco_tabla, self.tabla_historial = crear_tabla(t, [
            ("codigo", "Código", 90), ("fecha", "Fecha", 90), ("tipo", "Tipo", 80),
            ("origen", "Donante", 200), ("productos", "Productos", 80), ("costo", "Costo total (Bs.)", 110),
            ("observaciones", "Observaciones / constancia", 330)], altura=9)
        marco_tabla.pack(fill="both", expand=True)
        self.tabla_historial.bind("<<TreeviewSelect>>", self.mostrar_detalle)

        tk.Label(t, text="Detalle del ingreso seleccionado", bg="white", font=("Arial", 11, "bold")).pack(anchor="w", pady=(10, 4))
        marco_detalle, self.tabla_detalle = crear_tabla(t, [
            ("alimento", "Alimento", 200), ("lote", "Lote", 140), ("cantidad", "Cantidad", 90),
            ("unidad", "Unidad", 70), ("vence", "Vencimiento", 120), ("costo", "Costo del lote (Bs.)", 140)], altura=5)
        marco_detalle.pack(fill="both", expand=True)

    def fecha_historial_escrita(self, evento):
        """Filtra por fecha solo cuando el campo esta vacio o completo (dd/mm/aaaa)."""
        texto = evento.widget.get()
        if texto == "" or len(texto) == 10:
            self.cargar_historial()

    def limpiar_filtros_historial(self):
        self.busqueda.delete(0, tk.END)
        self.hist_desde.delete(0, tk.END)
        self.hist_hasta.delete(0, tk.END)
        self.filtro_tipo.set("Todos" if es_admin(self.controlador.usuario) else "Donación")
        self.cargar_historial()

    def cargar_historial(self):
        correcto, desde = validar_fecha(self.hist_desde.get(), "La fecha «Desde»", obligatoria=False)
        if not correcto:
            messagebox.showwarning("Dato inválido", desde)
            return
        correcto, hasta = validar_fecha(self.hist_hasta.get(), "La fecha «Hasta»", obligatoria=False)
        if not correcto:
            messagebox.showwarning("Dato inválido", hasta)
            return
        if desde and hasta and desde > hasta:
            messagebox.showwarning("Dato inválido", "La fecha «Desde» no puede ser mayor que «Hasta».")
            return
        tipo = {"Donación": "DONACION", "Compra": "COMPRA"}.get(self.filtro_tipo.get())
        correcto, filas = donaciones.listar_ingresos(tipo, self.busqueda.get(), desde, hasta,
                                                     usuario=self.controlador.usuario)
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        vaciar_tabla(self.tabla_historial)
        vaciar_tabla(self.tabla_detalle)
        for ingreso in filas:
            self.tabla_historial.insert("", tk.END, iid=str(ingreso["id_donacion"]), values=(
                ingreso["codigo"], fecha_texto(ingreso["fecha"]),
                "Donación" if ingreso["tipo"] == "DONACION" else "Compra",
                ingreso["origen"], ingreso["productos"],
                "" if ingreso["costo"] is None else f"{ingreso['costo']:.2f}",
                ingreso["observaciones"] or ""))

    def mostrar_detalle(self, evento=None):
        seleccion = self.tabla_historial.selection()
        if not seleccion:
            return
        correcto, filas = donaciones.detalle_ingreso(int(seleccion[0]), usuario=self.controlador.usuario)
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        vaciar_tabla(self.tabla_detalle)
        for indice, detalle in enumerate(filas):
            self.tabla_detalle.insert("", tk.END, iid=str(indice), values=(
                detalle["alimento"], detalle["lote"], f"{detalle['cantidad']:.2f}", detalle["unidad"],
                fecha_texto(detalle["fecha_vencimiento"], "Sin vencimiento"),
                "" if detalle["costo"] is None else f"{detalle['costo']:.2f}"))

    def al_mostrar(self):
        self.aplicar_permisos()
        if not self.var_historico.get():
            self.poner_fecha_hoy()
        self.cargar_alimentos()
        self.cargar_origenes()
        self.cargar_historial()
