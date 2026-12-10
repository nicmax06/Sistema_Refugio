"""Pantalla Raciones: Seccion A (entrega de raciones) + Seccion B (alimentos usados en la preparacion).
Un solo boton confirma las dos cosas dentro de una transaccion: guarda la entrega (alojados marcados + externos),
y descuenta del inventario los lotes elegidos. Si algo falla no se descuenta nada.
  - La fecha es la de HOY. El administrador puede hacer una «corrección histórica» (con motivo).
  - Los alojados se marcan con casillas; no aparecen quienes ya recibieron esa comida ese dia."""
import tkinter as tk
from datetime import date
from decimal import Decimal
from tkinter import messagebox, ttk

from Funciones import alimentos, inventarios, raciones
from Funciones.permisos import es_admin
from Funciones.validaciones import (clave_texto, fecha_a_texto, limpiar_texto, validar_cantidad,
                                    validar_entero, validar_fecha)
from Vistas.componentes import (barra_superior, crear_boton, crear_campo_fecha, crear_tabla,
                               fecha_texto, vaciar_tabla)

MARCADO, SIN_MARCAR = "☑", "☐"


class Raciones(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre, bg="white")
        self.controlador = controlador
        self.lineas = []             # alimentos usados (cada uno con su lote sugerido o elegido)
        self.todos_alimentos = []    # alimentos con su stock y categoria
        self.mapa_alimentos = {}     # texto del combo -> alimento (de la categoria elegida)
        self.marcados = set()        # ids de los alojados marcados con la casilla
        self.var_historico = tk.BooleanVar(value=False)

        marco = tk.Frame(self, bg="white", padx=30, pady=20)
        marco.pack(fill="both", expand=True)
        barra_superior(marco, controlador, "Raciones").pack(fill="x", pady=(0, 10))

        # ---------- planificacion (promedio historico) ----------
        plan = tk.LabelFrame(marco, text="PLANIFICACIÓN DE RACIONES · promedio histórico (7 días)",
                             bg="white", padx=10, pady=8, font=("Arial", 10, "bold"))
        plan.pack(fill="x", pady=(0, 10))
        self.lbl_plan = {}
        for columna, (clave, texto) in enumerate((("DESAYUNO", "Desayuno"), ("ALMUERZO", "Almuerzo"),
                                                  ("TE", "Té"), ("CENA", "Cena"),
                                                  ("TOTAL", "Total diario (promedio)"))):
            plan.columnconfigure(columna, weight=1)
            tarjeta = tk.Frame(
                plan,
                bg="white",
                highlightbackground="#DDE7E3",
                highlightthickness=1
            )
            tarjeta.grid(row=0, column=columna, sticky="ew", padx=6)
            tk.Label(tarjeta, text=texto, bg="white").pack(side="left", padx=10, pady=6)
            self.lbl_plan[clave] = tk.Label(tarjeta, text="0", bg="white", font=("Arial", 12, "bold"))
            self.lbl_plan[clave].pack(side="right", padx=10)

        cuerpo = tk.Frame(marco, bg="white")
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=1, uniform="seccion")
        cuerpo.columnconfigure(1, weight=1, uniform="seccion")
        cuerpo.rowconfigure(0, weight=1)

        self.seccion_a = tk.LabelFrame(cuerpo, text="SECCIÓN A: Entrega de raciones", bg="white",
                                       padx=12, pady=8, font=("Arial", 10, "bold"))
        self.seccion_a.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.seccion_b = tk.LabelFrame(cuerpo, text="SECCIÓN B: Alimentos usados en preparación", bg="white",
                                       padx=12, pady=8, font=("Arial", 10, "bold"))
        self.seccion_b.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.crear_seccion_a()
        self.crear_seccion_b()

        pie = tk.Frame(marco, bg="white")
        pie.pack(fill="x", pady=(10, 0))
        crear_boton(
            pie,
            tipo="principal",
            text="Confirmar registro de raciones y consumo",
            command=self.confirmar_registro,
            padx=24,
            pady=8
        ).pack(side="right")

    # ================= SECCION A =================
    def crear_seccion_a(self):
        a = self.seccion_a
        a.columnconfigure(0, weight=1)
        a.columnconfigure(1, weight=1)

        tk.Label(a, text="Fecha de atención (automática)", bg="white").grid(row=0, column=0, sticky="w")
        campo_fecha, self.fecha, self.cal_fecha = crear_campo_fecha(a)
        self.fecha.insert(0, fecha_a_texto(date.today()))
        self.fecha.config(state="readonly")
        self.cal_fecha.config(state="disabled")
        campo_fecha.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(2, 8))
        self.fecha.bind("<KeyRelease>", self.fecha_escrita)
        self.fecha.bind("<<DateSelected>>", self.fecha_escrita)
        tk.Label(a, text="Tipo de comida", bg="white").grid(row=0, column=1, sticky="w")
        self.tipo_comida = ttk.Combobox(a, values=raciones.COMIDAS, state="readonly")
        self.tipo_comida.grid(row=1, column=1, sticky="ew", pady=(2, 8))
        self.tipo_comida.bind("<<ComboboxSelected>>", self.cambio_fecha_o_comida)

        # correccion historica: solo se muestra al administrador
        self.marco_historico = tk.Frame(a, bg="white")
        self.marco_historico.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        tk.Checkbutton(self.marco_historico, text="Corrección histórica (otra fecha)", bg="white",
                       variable=self.var_historico, command=self.cambio_historico).pack(side="left")
        tk.Label(self.marco_historico, text="Motivo*", bg="white").pack(side="left", padx=(10, 4))
        self.motivo = tk.Entry(self.marco_historico, state="disabled")
        self.motivo.pack(side="left", fill="x", expand=True)

        tk.Label(a, text="Conteo de raciones", bg="white", font=("Arial", 10, "bold")).grid(row=3, column=0, columnspan=2, sticky="w")
        tk.Label(a, text="Alojados marcados (casillas)", bg="white").grid(row=4, column=0, sticky="w")
        tk.Label(a, text="Externos (sin cama, entero ≥ 0)", bg="white").grid(row=4, column=1, sticky="w")
        self.lbl_alojados = tk.Label(a, text="0", bg="white", anchor="w", font=("Arial", 12, "bold"))
        self.lbl_alojados.grid(row=5, column=0, sticky="ew", padx=(0, 10), pady=(2, 8))
        self.var_externos = tk.StringVar(value="0")
        self.var_total = tk.StringVar(value="0")
        tk.Entry(a, textvariable=self.var_externos).grid(row=5, column=1, sticky="ew", pady=(2, 8))
        self.var_externos.trace_add("write", self.actualizar_total)

        tk.Label(a, text="Total entregado (alojados + externos)", bg="white").grid(row=6, column=0, columnspan=2, sticky="w")
        tk.Entry(a, textvariable=self.var_total, state="readonly").grid(row=7, column=0, columnspan=2, sticky="ew", pady=(2, 8))

        tk.Label(a, text="Alojados disponibles para esta fecha y comida (clic en la fila para marcar)",
                 bg="white").grid(row=8, column=0, columnspan=2, sticky="w")
        fila_busqueda = tk.Frame(a, bg="white")
        fila_busqueda.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(2, 4))
        self.buscar_alojado = tk.Entry(fila_busqueda)
        self.buscar_alojado.pack(side="left", fill="x", expand=True)
        self.buscar_alojado.bind("<KeyRelease>", lambda e: self.cargar_disponibles())
        crear_boton(fila_busqueda, text="Marcar todos", command=self.marcar_todos).pack(
            side="left", padx=(8, 4)
        )
        crear_boton(fila_busqueda, text="Desmarcar todos", command=self.desmarcar_todos).pack(side="left")

        marco_tabla, self.tabla_alojados = crear_tabla(
            a, [("marca", "✔", 40), ("codigo", "Código", 90), ("nombre", "Beneficiario", 260)],
            altura=5, seleccion="none")
        marco_tabla.grid(row=10, column=0, columnspan=2, sticky="nsew")
        a.rowconfigure(10, weight=1)
        self.tabla_alojados.bind("<Button-1>", self.alternar_marca)

        tk.Label(a, text="Observaciones (máx. 200)", bg="white").grid(row=11, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.observaciones = tk.Entry(a)
        self.observaciones.grid(row=12, column=0, columnspan=2, sticky="ew", pady=(2, 0))

    # ---------- fecha y permisos ----------
    def fecha_atencion(self):
        """(True, fecha): hoy, o la que escribio el administrador en una correccion historica."""
        if self.var_historico.get():
            return validar_fecha(self.fecha.get(), "La fecha de atención", permitir_futura=False)
        return True, date.today()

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
        self.cambio_fecha_o_comida()

    def fecha_escrita(self, evento=None):
        if self.var_historico.get() and len(self.fecha.get()) == 10:
            self.cambio_fecha_o_comida()

    def aplicar_permisos(self):
        if es_admin(self.controlador.usuario):
            self.marco_historico.grid()
        else:
            self.marco_historico.grid_remove()
            if self.var_historico.get():
                self.var_historico.set(False)
                self.cambio_historico()

    # ---------- alojados con casillas ----------
    def cambio_fecha_o_comida(self, evento=None):
        self.marcados.clear()                      # otra fecha o comida = otra lista de personas
        self.cargar_disponibles()

    def cargar_disponibles(self):
        correcto, fecha = self.fecha_atencion()
        tipo = self.tipo_comida.get()
        if not correcto or not tipo:
            vaciar_tabla(self.tabla_alojados)
            self.actualizar_total()
            return
        correcto, filas = raciones.alojados_disponibles(fecha, tipo, self.buscar_alojado.get())
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        vaciar_tabla(self.tabla_alojados)
        for f in filas:
            marca = MARCADO if f["id_beneficiario"] in self.marcados else SIN_MARCAR
            self.tabla_alojados.insert("", tk.END, iid=str(f["id_beneficiario"]),
                                       values=(marca, f["codigo"], f["nombre"]))
        self.actualizar_total()

    def alternar_marca(self, evento):
        fila = self.tabla_alojados.identify_row(evento.y)
        if not fila:
            return
        id_beneficiario = int(fila)
        if id_beneficiario in self.marcados:
            self.marcados.remove(id_beneficiario)
        else:
            self.marcados.add(id_beneficiario)
        self.tabla_alojados.set(fila, "marca", MARCADO if id_beneficiario in self.marcados else SIN_MARCAR)
        self.actualizar_total()

    def marcar_todos(self):
        for fila in self.tabla_alojados.get_children():
            self.marcados.add(int(fila))
            self.tabla_alojados.set(fila, "marca", MARCADO)
        self.actualizar_total()

    def desmarcar_todos(self):
        for fila in self.tabla_alojados.get_children():
            self.marcados.discard(int(fila))
            self.tabla_alojados.set(fila, "marca", SIN_MARCAR)
        self.actualizar_total()

    def actualizar_total(self, *args):
        self.lbl_alojados.config(text=str(len(self.marcados)))
        correcto, externos = validar_entero(self.var_externos.get(), "Los externos", 0)
        self.var_total.set(str(len(self.marcados) + externos) if correcto else "—")

    # ================= SECCION B =================
    def crear_seccion_b(self):
        b = self.seccion_b
        b.columnconfigure(0, weight=1)
        tk.Label(b, text="Alimentos usados (categoría → alimento)", bg="white", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")

        fila = tk.Frame(b, bg="white")
        fila.grid(row=1, column=0, sticky="ew", pady=(6, 8))
        for columna, texto in enumerate(("Categoría", "Alimento", "Cantidad usada", "Unidad")):
            tk.Label(fila, text=texto, bg="white").grid(row=0, column=columna, sticky="w")
        self.categoria = ttk.Combobox(fila, state="readonly", width=16)
        self.categoria.grid(row=1, column=0, padx=(0, 8))
        self.categoria.bind("<<ComboboxSelected>>", self.cambio_categoria)
        self.alimento = ttk.Combobox(fila, state="readonly", width=30)
        self.alimento.grid(row=1, column=1, padx=(0, 8))
        self.alimento.bind("<<ComboboxSelected>>", self.cambio_alimento)
        self.cantidad = tk.Entry(fila, width=9)
        self.cantidad.grid(row=1, column=2, padx=(0, 8))
        self.lbl_unidad = tk.Label(fila, text="", bg="white", width=8, anchor="w")
        self.lbl_unidad.grid(row=1, column=3, padx=(0, 8))
        crear_boton(
            fila, tipo="principal", text="Agregar a la lista", command=self.agregar_a_lista
        ).grid(row=1, column=4)

        tk.Label(b, text="Lista de alimentos y lotes SUGERIDOS (FEFO: primero vence, primero sale)",
                 bg="white").grid(row=2, column=0, sticky="w")
        marco_tabla, self.tabla_lineas = crear_tabla(b, [
            ("alimento", "Alimento", 120), ("cantidad", "Cantidad", 70), ("unidad", "Unidad", 60),
            ("lote", "Lote", 170), ("estado", "Estado", 85), ("estimado", "Rinde ≈ (raciones)", 105)], altura=8)
        marco_tabla.grid(row=3, column=0, sticky="nsew", pady=(4, 6))
        b.rowconfigure(3, weight=1)

        botones = tk.Frame(b, bg="white")
        botones.grid(row=4, column=0, sticky="w")
        crear_boton(botones, tipo="principal", text="Confirmar lote",
                    command=self.confirmar_lote, padx=10).pack(side="left")
        crear_boton(botones, text="Cambiar lote", command=self.cambiar_lote,
                    padx=10).pack(side="left", padx=8)
        crear_boton(botones, tipo="peligro", text="Eliminar",
                    command=self.quitar_linea, padx=10).pack(side="left")
        self.lbl_total_lineas = tk.Label(b, text="Total de alimentos en lista: 0", bg="white", font=("Arial", 9, "bold"))
        self.lbl_total_lineas.grid(row=5, column=0, sticky="w", pady=(6, 0))

    def cargar_alimentos(self):
        correcto, filas = inventarios.stock_por_alimento()
        if not correcto:
            messagebox.showerror("Error", filas)
            return
        self.todos_alimentos = filas
        correcto, categorias = alimentos.listar_categorias()
        self.categoria["values"] = tuple(categorias) if correcto else tuple(alimentos.CATEGORIAS)
        self.cambio_categoria(conservar=True)

    def cambio_categoria(self, evento=None, conservar=False):
        """Al elegir una categoria se muestran sus alimentos, se selecciona el primero y se muestra su unidad."""
        clave = clave_texto(self.categoria.get())
        self.mapa_alimentos = {
            f"{f['nombre']} - stock {f['stock']:.2f} {f['unidad']}": f
            for f in self.todos_alimentos if clave and clave_texto(f["categoria"]) == clave}
        etiquetas = tuple(self.mapa_alimentos)
        self.alimento["values"] = etiquetas
        if conservar and self.alimento.get() in self.mapa_alimentos:
            pass
        elif etiquetas:
            self.alimento.set(etiquetas[0])
        else:
            self.alimento.set("")
        self.cambio_alimento()

    def cambio_alimento(self, evento=None):
        datos = self.mapa_alimentos.get(self.alimento.get())
        self.lbl_unidad.config(text=datos["unidad"] if datos else "")

    def reservado(self):
        """Cantidad ya usada de cada lote por las lineas de la lista."""
        total = {}
        for linea in self.lineas:
            total[linea["id_inventario"]] = total.get(linea["id_inventario"], Decimal("0")) + linea["cantidad"]
        return total

    def agregar_a_lista(self):
        if not self.categoria.get():
            messagebox.showwarning("Campo vacío", "Seleccione primero la categoría.")
            return
        datos = self.mapa_alimentos.get(self.alimento.get())
        if datos is None:
            messagebox.showwarning("Campo vacío", "Seleccione un alimento de esa categoría.")
            return
        correcto, cantidad = validar_cantidad(self.cantidad.get(), "La cantidad usada")
        if not correcto:
            messagebox.showwarning("Dato inválido", cantidad)
            return
        correcto, propuesta = inventarios.sugerir_lotes(datos["id_alimento"], cantidad, self.reservado())
        if not correcto:
            messagebox.showwarning("Stock insuficiente", propuesta)
            return
        for lote, usar in propuesta:
            self.lineas.append({
                "id_inventario": lote["id_inventario"], "id_alimento": datos["id_alimento"],
                "alimento": datos["nombre"], "unidad": datos["unidad"], "cantidad": usar,
                "por_unidad": datos["raciones_por_unidad"], "lote": lote["lote"],
                "vence": lote["fecha_vencimiento"], "confirmado": False})
        self.cantidad.delete(0, tk.END)
        self.dibujar_lineas()

    def dibujar_lineas(self):
        vaciar_tabla(self.tabla_lineas)
        for i, l in enumerate(self.lineas):
            lote = f"{l['lote']} · vence {fecha_texto(l['vence'], 'sin vencimiento')}"
            estimado = inventarios.raciones_estimadas(l["cantidad"], l["por_unidad"])
            self.tabla_lineas.insert("", tk.END, iid=str(i), values=(
                l["alimento"], f"{l['cantidad']:.2f}", l["unidad"], lote,
                "Confirmado" if l["confirmado"] else "Sugerido", estimado))
        self.lbl_total_lineas.config(text=f"Total de alimentos en lista: {len(self.lineas)}")

    def linea_seleccionada(self):
        seleccion = self.tabla_lineas.selection()
        if not seleccion:
            messagebox.showwarning("Selección necesaria", "Seleccione una fila de la lista.")
            return None
        return int(seleccion[0])

    def confirmar_lote(self):
        indice = self.linea_seleccionada()
        if indice is not None:
            self.lineas[indice]["confirmado"] = True
            self.dibujar_lineas()

    def quitar_linea(self):
        indice = self.linea_seleccionada()
        if indice is not None:
            del self.lineas[indice]
            self.dibujar_lineas()

    def cambiar_lote(self):
        indice = self.linea_seleccionada()
        if indice is None:
            return
        linea = self.lineas[indice]
        correcto, lotes = inventarios.lotes_alimento(linea["id_alimento"])
        if not correcto:
            messagebox.showerror("Error", lotes)
            return
        otras = {}                      # lo que ya usan las OTRAS lineas de cada lote
        for i, l in enumerate(self.lineas):
            if i != indice:
                otras[l["id_inventario"]] = otras.get(l["id_inventario"], Decimal("0")) + l["cantidad"]
        opciones = {}
        for lote in lotes:
            libre = Decimal(lote["cantidad"]) - otras.get(lote["id_inventario"], Decimal("0"))
            if libre >= linea["cantidad"]:
                texto = (f"{lote['lote']} · vence {fecha_texto(lote['fecha_vencimiento'], 'sin vencimiento')}"
                         f" · disponible {libre:.2f}")
                opciones[texto] = lote
        if not opciones:
            messagebox.showwarning("Sin lotes", "Ningún lote vigente tiene stock suficiente para esta cantidad.")
            return

        ventana = tk.Toplevel(self)
        ventana.title("Cambiar lote")
        ventana.configure(bg="white", padx=20, pady=15)
        ventana.grab_set()
        tk.Label(ventana, text=f"{linea['alimento']} - {linea['cantidad']:.2f} {linea['unidad']}",
                 bg="white", font=("Arial", 10, "bold")).pack(anchor="w")
        tk.Label(ventana, text="Lote realmente utilizado (solo lotes vigentes)", bg="white").pack(anchor="w", pady=(8, 2))
        combo = ttk.Combobox(ventana, values=tuple(opciones), state="readonly", width=60)
        combo.pack()

        def aceptar():
            lote = opciones.get(combo.get())
            if lote is None:
                messagebox.showwarning("Campo vacío", "Seleccione un lote.", parent=ventana)
                return
            linea.update({"id_inventario": lote["id_inventario"], "lote": lote["lote"],
                          "vence": lote["fecha_vencimiento"], "confirmado": True})
            ventana.destroy()
            self.dibujar_lineas()

        botones = tk.Frame(ventana, bg="white")
        botones.pack(anchor="e", pady=(12, 0))
        crear_boton(botones, tipo="principal", text="Aceptar", command=aceptar,
                    padx=14).pack(side="left", padx=(0, 8))
        crear_boton(botones, text="Cancelar", command=ventana.destroy, padx=14).pack(side="left")

    # ================= confirmar todo =================
    def confirmar_registro(self):
        correcto, fecha = self.fecha_atencion()
        if not correcto:
            messagebox.showwarning("Dato inválido", fecha)
            return
        tipo = self.tipo_comida.get()
        if not tipo:
            messagebox.showwarning("Campo vacío", "Seleccione el tipo de comida.")
            return
        correcto, externos = validar_entero(self.var_externos.get(), "Los externos", 0)
        if not correcto:
            messagebox.showwarning("Dato inválido", externos)
            return
        alojados = len(self.marcados)
        total = alojados + externos
        if total == 0:
            messagebox.showwarning("Sin raciones", "Marque al menos un alojado o indique personas externas.")
            return
        if not self.lineas:
            messagebox.showwarning("Lista vacía", "Agregue los alimentos usados en la preparación.")
            return
        motivo = ""
        if self.var_historico.get():
            motivo = limpiar_texto(self.motivo.get())
            if len(motivo) < 5:
                messagebox.showwarning("Campo vacío", "Escriba el motivo de la corrección (mínimo 5 caracteres).")
                return
        observaciones = limpiar_texto(self.observaciones.get())
        if len(observaciones) > 200:
            messagebox.showwarning("Dato inválido", "Las observaciones no pueden superar 200 caracteres.")
            return

        sin_confirmar = [l for l in self.lineas if not l["confirmado"]]
        resumen = [f"Fecha: {fecha_texto(fecha)}", f"Comida: {tipo}", f"Alojados marcados: {alojados}",
                   f"Externos: {externos}", f"TOTAL de raciones: {total}", "", "Alimentos que se descontarán:"]
        for l in self.lineas:
            resumen.append(f" - {l['alimento']}: {l['cantidad']:.2f} {l['unidad']} · lote {l['lote']}"
                           f"{'' if l['confirmado'] else ' (sugerido)'}")
        if sin_confirmar:
            resumen.append(f"\nHay {len(sin_confirmar)} lote(s) solo sugeridos: se usarán esos lotes.")
        resumen.append("\n¿Confirmar el registro?")
        if not messagebox.askyesno("Resumen de la entrega", "\n".join(resumen)):
            return

        consumo = [(l["id_inventario"], l["cantidad"]) for l in self.lineas]
        correcto, resultado = raciones.registrar_raciones(
            fecha, tipo, sorted(self.marcados), externos, observaciones, consumo,
            usuario=self.controlador.usuario, motivo_historico=motivo, total_esperado=total)
        if correcto:
            # sin aviso de exito: se limpia la pantalla y los datos se actualizan
            self.limpiar()
            self.al_mostrar()
        else:
            messagebox.showerror("No se pudo registrar", resultado)

    def limpiar(self):
        self.lineas = []
        self.marcados.clear()
        self.dibujar_lineas()
        self.var_externos.set("0")
        self.observaciones.delete(0, tk.END)
        self.cantidad.delete(0, tk.END)
        self.var_historico.set(False)
        self.cambio_historico()

    # ================= datos de cabecera =================
    def cargar_planificacion(self):
        correcto, p = raciones.promedio_historico(7)
        if correcto:
            for clave, etiqueta in self.lbl_plan.items():
                etiqueta.config(text=str(p.get(clave, 0)))

    def al_mostrar(self):
        self.aplicar_permisos()
        if not self.var_historico.get():
            self.poner_fecha_hoy()
        if not self.tipo_comida.get():
            self.tipo_comida.set(raciones.COMIDAS[1])
        self.cargar_planificacion()
        self.cargar_alimentos()
        self.cargar_disponibles()
