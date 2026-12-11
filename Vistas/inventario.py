"""Pantalla Inventario: existencias por lote (con alertas) y catalogo de alimentos."""
import tkinter as tk
from tkinter import messagebox, ttk

from Funciones import alimentos, inventarios
from Funciones.permisos import es_admin
from Funciones.validaciones import validar_cantidad
from Vistas.componentes import barra_superior, crear_boton, crear_tabla, fecha_texto, vaciar_tabla


class Inventario(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg="white")
        self.controlador = controlador
        self.id_alimento_editando = None

        marco = tk.Frame(self, bg="white", padx=30, pady=25)
        marco.pack(fill="both", expand=True)
        barra_superior(marco, controlador, "Inventario de alimentos").pack(fill="x", pady=(0, 15))

        pestanas = ttk.Notebook(marco)
        pestanas.pack(fill="both", expand=True)
        self.tab_stock = tk.Frame(pestanas, bg="white", padx=15, pady=15)
        self.tab_catalogo = tk.Frame(pestanas, bg="white", padx=15, pady=15)
        pestanas.add(self.tab_stock, text="Existencias")
        pestanas.add(self.tab_catalogo, text="Catálogo de alimentos")
        self.tab_movimientos = tk.Frame(pestanas, bg="white", padx=15, pady=15)
        pestanas.add(self.tab_movimientos, text="Historial de entradas y consumos")

        self.crear_existencias()
        self.crear_catalogo()
        self.crear_movimientos()

    # ================= pestana 1: existencias =================
    def crear_existencias(self):
        t = self.tab_stock
        resumen = tk.Frame(t, bg="white")
        resumen.pack(fill="x")
        self.lbl_alerta = tk.Label(resumen, text="", bg="white", font=("Arial", 11, "bold"))
        self.lbl_alerta.pack(side="right")

        filtros = tk.Frame(t, bg="white")
        filtros.pack(fill="x", pady=(12, 8))
        tk.Label(filtros, text="Buscar alimento o lote", bg="white").pack(side="left")
        self.busqueda = tk.Entry(filtros, width=30)
        self.busqueda.pack(side="left", padx=(8, 20))
        self.busqueda.bind("<KeyRelease>", lambda e: self.cargar_lotes())
        tk.Label(filtros, text="Estado", bg="white").pack(side="left")
        self.filtro_estado = ttk.Combobox(filtros, values=tuple(inventarios.FILTROS), state="readonly", width=14)
        self.filtro_estado.set("Todos")
        self.filtro_estado.pack(side="left", padx=8)
        self.filtro_estado.bind("<<ComboboxSelected>>", lambda e: self.cargar_lotes())
        tk.Label(filtros, text="Categoría", bg="white").pack(side="left", padx=(15, 0))
        self.filtro_categoria = ttk.Combobox(filtros, values=("Todas",), state="readonly", width=18)
        self.filtro_categoria.set("Todas")
        self.filtro_categoria.pack(side="left", padx=8)
        self.filtro_categoria.bind("<<ComboboxSelected>>", lambda e: self.cargar_lotes())

        marco_tabla, self.tabla_lotes = crear_tabla(t, [
            ("alimento", "Alimento", 170), ("categoria", "Categoría", 130), ("lote", "Lote", 130),
            ("cantidad", "Cantidad", 80), ("unidad", "Unidad", 70), ("vence", "Vencimiento", 110),
            ("dias", "Días restantes", 100), ("estado", "Estado", 190)], altura=14)
        marco_tabla.pack(fill="both", expand=True)
        self.tabla_lotes.tag_configure(
            "vencido", foreground="#9F3939", background="#FDECEC", font=("Arial", 10, "bold")
        )
        self.tabla_lotes.tag_configure(
            "urgente", foreground="#805400", background="#FFF4D6", font=("Arial", 10, "bold")
        )
        self.tabla_lotes.tag_configure(
            "por_vencer", foreground="#805400", background="#FFF9E8", font=("Arial", 10, "bold")
        )

    def cargar_lotes(self):
        correcto, filas = inventarios.listar_lotes(
            self.busqueda.get(),
            self.filtro_estado.get(),
            self.filtro_categoria.get(),
        )
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        vaciar_tabla(self.tabla_lotes)
        etiquetas_estado = {
            inventarios.ESTADO_VENCIDO: ("vencido",),
            inventarios.ESTADO_URGENTE: ("urgente",),
            inventarios.ESTADO_POR_VENCER: ("por_vencer",),
        }
        for lote in filas:
            self.tabla_lotes.insert(
                "",
                tk.END,
                iid=str(lote["id_inventario"]),
                tags=etiquetas_estado.get(lote["estado"], ()),
                values=(
                    lote["alimento"],
                    lote["categoria"],
                    lote["lote"],
                    f"{lote['cantidad']:.2f}",
                    lote["unidad"],
                    fecha_texto(lote["fecha_vencimiento"], "Sin vencimiento"),
                    "" if lote["dias"] is None else lote["dias"],
                    lote["estado"],
                ),
            )

        correcto, total_alertas = inventarios.contar_por_vencer(inventarios.DIAS_ALERTA)
        if correcto:
            texto_alerta = (
                f"⚠ {total_alertas} lote(s) por vencer o vencidos"
                if total_alertas else "Sin alertas de vencimiento"
            )
            self.lbl_alerta.config(text=texto_alerta)

    # ================= pestana 2: catalogo =================
    def crear_catalogo(self):
        t = self.tab_catalogo
        form = tk.Frame(t, bg="white")
        form.pack(side="left", fill="y", padx=(0, 30))

        self.lbl_form = tk.Label(form, text="Nuevo alimento", bg="white", font=("Arial", 14, "bold"))
        self.lbl_form.grid(row=0, column=0, sticky="w", pady=(0, 12))

        tk.Label(form, text="Código", bg="white").grid(row=1, column=0, sticky="w")
        self.var_codigo = tk.StringVar(value="Automático")
        tk.Entry(form, textvariable=self.var_codigo, state="readonly", width=32).grid(row=2, column=0, sticky="ew", pady=(2, 10))

        tk.Label(form, text="Nombre*", bg="white").grid(row=3, column=0, sticky="w")
        self.nombre = tk.Entry(form, width=32)
        self.nombre.grid(row=4, column=0, sticky="ew", pady=(2, 10))

        tk.Label(form, text="Categoría", bg="white").grid(row=5, column=0, sticky="w")
        self.categoria = ttk.Combobox(form, values=alimentos.CATEGORIAS, state="readonly")
        self.categoria.set("Otros")
        self.categoria.grid(row=6, column=0, sticky="ew", pady=(2, 10))

        tk.Label(form, text="Unidad*", bg="white").grid(row=7, column=0, sticky="w")
        self.unidad = ttk.Combobox(form, values=alimentos.UNIDADES, state="readonly")
        self.unidad.grid(row=8, column=0, sticky="ew", pady=(2, 10))

        tk.Label(form, text="Raciones por unidad* (ej.: 1 kg rinde 10)", bg="white").grid(row=9, column=0, sticky="w")
        self.raciones_por_unidad = tk.Entry(form)
        self.raciones_por_unidad.grid(row=10, column=0, sticky="ew", pady=(2, 16))

        botones = tk.Frame(form, bg="white")
        botones.grid(row=11, column=0, sticky="w")
        self.boton_guardar = crear_boton(
            botones, tipo="principal", text="Guardar", command=self.guardar_alimento, padx=20, pady=6
        )
        self.boton_guardar.pack(side="left")
        crear_boton(botones, text="Limpiar", command=self.limpiar_formulario,
                    padx=20, pady=6).pack(side="left", padx=10)
        self.lbl_permiso = tk.Label(form, text="", bg="white", font=("Arial", 9, "italic"))
        self.lbl_permiso.grid(row=12, column=0, sticky="w", pady=(8, 0))

        lista = tk.Frame(t, bg="white")
        lista.pack(side="left", fill="both", expand=True)
        filtros_catalogo = tk.Frame(lista, bg="white")
        filtros_catalogo.pack(fill="x", pady=(0, 10))
        tk.Label(filtros_catalogo, text="Buscar por nombre o código", bg="white").pack(anchor="w")
        self.buscar_alimento = tk.Entry(filtros_catalogo)
        self.buscar_alimento.pack(fill="x", pady=(2, 6))
        self.buscar_alimento.bind("<KeyRelease>", lambda e: self.cargar_catalogo())
        fila_categoria = tk.Frame(filtros_catalogo, bg="white")
        fila_categoria.pack(fill="x")
        tk.Label(fila_categoria, text="Categoría", bg="white").pack(side="left")
        self.filtro_categoria_catalogo = ttk.Combobox(
            fila_categoria,
            values=("Todas",),
            state="readonly",
            width=20
        )
        self.filtro_categoria_catalogo.set("Todas")
        self.filtro_categoria_catalogo.pack(side="left", padx=(8, 0))
        self.filtro_categoria_catalogo.bind(
            "<<ComboboxSelected>>",
            lambda e: self.cargar_catalogo()
        )
        marco_tabla, self.tabla_catalogo = crear_tabla(lista, [
            ("codigo", "Código", 90), ("nombre", "Nombre", 190), ("categoria", "Categoría", 150),
            ("unidad", "Unidad", 80), ("raciones", "Raciones/unidad", 120)], altura=12)
        marco_tabla.pack(fill="both", expand=True)
        self.boton_editar = crear_boton(
            lista, text="Editar", command=self.editar_seleccionado, padx=20, pady=6
        )
        self.boton_editar.pack(anchor="w", pady=(10, 0))

    def cargar_catalogo(self):
        categoria = self.filtro_categoria_catalogo.get()
        correcto, filas = alimentos.listar_alimentos(
            self.buscar_alimento.get(),
            None if categoria == "Todas" else categoria
        )
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        filas.sort(key=lambda fila: fila["codigo"])
        vaciar_tabla(self.tabla_catalogo)
        for alimento in filas:
            self.tabla_catalogo.insert(
                "",
                tk.END,
                iid=str(alimento["id_alimento"]),
                values=(
                    alimento["codigo"],
                    alimento["nombre"],
                    alimento["categoria"],
                    alimento["unidad"],
                    f"{alimento['raciones_por_unidad']:.2f}",
                ),
            )

    def limpiar_formulario(self):
        self.id_alimento_editando = None
        self.var_codigo.set("Automático")
        self.nombre.delete(0, tk.END)
        self.categoria.set("Otros")
        self.unidad.set("")
        self.raciones_por_unidad.delete(0, tk.END)
        self.lbl_form.config(text="Nuevo alimento")
        self.boton_guardar.config(text="Guardar")

    def editar_seleccionado(self):
        seleccion = self.tabla_catalogo.selection()
        if not seleccion:
            messagebox.showwarning("Selección necesaria", "Seleccione un alimento de la tabla.")
            return
        correcto, alimento = alimentos.obtener_alimento(int(seleccion[0]))
        if not correcto:
            messagebox.showerror("Error", alimento)
            return
        self.limpiar_formulario()
        self.id_alimento_editando = alimento["id_alimento"]
        self.var_codigo.set(alimento["codigo"])
        self.nombre.insert(0, alimento["nombre"])
        self.categoria.set(alimento["categoria"])
        self.unidad.set(alimento["unidad"])
        self.raciones_por_unidad.insert(0, f"{alimento['raciones_por_unidad']:.2f}")
        self.lbl_form.config(text=f"Editando {alimento['codigo']}")
        self.boton_guardar.config(text="Guardar cambios")

    def guardar_alimento(self):
        nombre = self.nombre.get().strip()
        if not nombre:
            messagebox.showwarning("Campo vacío", "Complete el campo: Nombre")
            return
        if not self.unidad.get():
            messagebox.showwarning("Campo vacío", "Seleccione la unidad.")
            return
        correcto, raciones = validar_cantidad(
            self.raciones_por_unidad.get(),
            "Las raciones por unidad",
        )
        if not correcto:
            messagebox.showwarning("Dato inválido", raciones)
            return

        era_edicion = self.id_alimento_editando is not None
        if self.id_alimento_editando is None:
            correcto, resultado = alimentos.crear_alimento(
                nombre, self.categoria.get(), self.unidad.get(), raciones, usuario=self.controlador.usuario)
        else:
            correcto, resultado = alimentos.actualizar_alimento(
                self.id_alimento_editando, nombre, self.categoria.get(), self.unidad.get(), raciones,
                usuario=self.controlador.usuario)
        if correcto:
            if era_edicion:       # al crear no se muestra aviso: la tabla se actualiza sola
                messagebox.showinfo("Éxito", "Alimento actualizado correctamente.")
            self.limpiar_formulario()
            self.cargar_catalogo()
            self.cargar_lotes()
        else:
            messagebox.showerror("Error", resultado)

    def cargar_categorias(self):
        """Llena el desplegable con TODAS las categorias (mas la opcion 'Todas')."""
        correcto, categorias = alimentos.listar_categorias()
        if correcto:
            valores = ("Todas",) + tuple(categorias)
            for filtro in (self.filtro_categoria, self.filtro_categoria_catalogo):
                filtro["values"] = valores
                if filtro.get() not in valores:
                    filtro.set("Todas")

    # ================= pestana 3: historial de entradas y consumos =================
    def crear_movimientos(self):
        t = self.tab_movimientos
        filtros = tk.Frame(t, bg="white")
        filtros.pack(fill="x", pady=(0, 8))
        tk.Label(filtros, text="Buscar alimento, lote o código", bg="white").pack(side="left")
        self.busqueda_mov = tk.Entry(filtros, width=28)
        self.busqueda_mov.pack(side="left", padx=(8, 20))
        self.busqueda_mov.bind("<KeyRelease>", lambda e: self.cargar_movimientos())
        tk.Label(filtros, text="Movimiento", bg="white").pack(side="left")
        self.filtro_mov = ttk.Combobox(filtros, values=("Todos", "Entradas", "Consumos"), state="readonly", width=12)
        self.filtro_mov.set("Todos")
        self.filtro_mov.pack(side="left", padx=8)
        self.filtro_mov.bind("<<ComboboxSelected>>", lambda e: self.cargar_movimientos())
        marco_tabla, self.tabla_mov = crear_tabla(t, [
            ("fecha", "Fecha", 100), ("movimiento", "Movimiento", 170), ("alimento", "Alimento", 170),
            ("lote", "Lote", 140), ("cantidad", "Cantidad", 90), ("unidad", "Unidad", 70),
            ("origen", "Código", 110)], altura=16)
        marco_tabla.pack(fill="both", expand=True)

    def cargar_movimientos(self):
        correcto, filas = inventarios.listar_movimientos(self.busqueda_mov.get(), self.filtro_mov.get())
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        vaciar_tabla(self.tabla_mov)
        for indice, movimiento in enumerate(filas):
            signo = "-" if movimiento["movimiento"].startswith("Consumo") else "+"
            self.tabla_mov.insert(
                "",
                tk.END,
                iid=str(indice),
                values=(
                    fecha_texto(movimiento["fecha"]),
                    movimiento["movimiento"],
                    movimiento["alimento"],
                    movimiento["lote"],
                    f"{signo}{movimiento['cantidad']:.2f}",
                    movimiento["unidad"],
                    movimiento["origen"],
                ),
            )

    # ---------- permisos: el catalogo solo lo modifica el administrador ----------
    def aplicar_permisos(self):
        admin = es_admin(self.controlador.usuario)
        estado = "normal" if admin else "disabled"
        self.boton_guardar.config(state=estado)
        self.boton_editar.config(state=estado)
        self.lbl_permiso.config(text="" if admin else "Solo el administrador puede modificar el catálogo.")

    def al_mostrar(self):
        self.aplicar_permisos()
        self.cargar_categorias()
        self.cargar_lotes()
        self.cargar_catalogo()
        self.cargar_movimientos()
