import tkinter as tk
from tkinter import messagebox, ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import (
    Cifra, Tarjeta, fuente, fuente_mono, pista, titulo_seccion)
from reglacomprobada.vista.panel_foco import PanelFoco
from reglacomprobada.vista.panel_karnaugh import PanelKarnaugh
from reglacomprobada.vista.pestana_arboles import PestanaArboles
from reglacomprobada.vista.pestana_codigo import PestanaCodigo
from reglacomprobada.vista.pestana_complejidad import PestanaComplejidad
from reglacomprobada.vista.pestana_contrasenas import PestanaContrasenas
from reglacomprobada.vista.pestana_permisos import PestanaPermisos

INTERRUPTORES_POR_FILA = 4
PESTANAS_CON_CASO = ("Detective", "Simplificar", "Laboratorio", "Karnaugh", "Árboles")


class VentanaPrincipal(tk.Tk):

    def __init__(self, clases_caracter=()):
        super().__init__()
        self._clases_caracter = clases_caracter
        self.title("Regla Comprobada")
        self.geometry("1180x820")
        self.minsize(1060, 740)
        self.configure(bg=colores.FONDO)
        self.option_add("*Font", fuente(10))
        self._al_elegir_escenario = None
        self._al_investigar = None
        self._al_limpiar = None
        self._al_simplificar = None
        self._al_cambiar_interruptor = None
        self._al_cambiar_pestana = None
        self._variables_interruptor = []
        self._explicaciones_pasos = {}
        self._texto_original = tk.StringVar()
        self._texto_nueva = tk.StringVar()
        self._texto_simplificar = tk.StringVar()
        self._configurar_estilos()
        self._construir_encabezado()
        self._construir_pestanas()

    # ------------------------------------------------------------------ conexión
    def conectar_acciones(self, elegir_escenario, investigar, limpiar, simplificar,
                          cambiar_interruptor, cambiar_pestana):
        self._al_elegir_escenario = elegir_escenario
        self._al_investigar = investigar
        self._al_limpiar = limpiar
        self._al_simplificar = simplificar
        self._al_cambiar_interruptor = cambiar_interruptor
        self._al_cambiar_pestana = cambiar_pestana

    @property
    def pestana_codigo(self):
        return self._pestana_codigo

    @property
    def pestana_permisos(self):
        return self._pestana_permisos

    @property
    def pestana_contrasenas(self):
        return self._pestana_contrasenas

    @property
    def pestana_arboles(self):
        return self._pestana_arboles

    @property
    def pestana_complejidad(self):
        return self._pestana_complejidad

    # ------------------------------------------------------------------ casos
    def poblar_escenarios(self, nombres):
        self._combo_escenarios["values"] = list(nombres)

    def seleccionar_escenario(self, indice):
        self._combo_escenarios.current(indice)

    def obtener_escenario_elegido(self):
        return self._combo_escenarios.get()

    def establecer_historia(self, historia, variables=()):
        self._historia.configure(text=historia)
        for elemento in self._marco_variables.winfo_children():
            elemento.destroy()
        for significado in variables:
            nombre, _, descripcion = significado.partition(" = ")
            chip = tk.Frame(self._marco_variables, bg=colores.BLANCO, highlightthickness=1,
                            highlightbackground=colores.BORDE)
            chip.pack(side="left", padx=(0, 6))
            tk.Label(chip, text=nombre, font=fuente_mono(10, "bold"), bg=colores.PRIMARIO_CLARO,
                     fg=colores.PRIMARIO, padx=5).pack(side="left")
            tk.Label(chip, text=descripcion, font=fuente(9), bg=colores.BLANCO, fg=colores.TEXTO,
                     padx=5).pack(side="left")

    # ------------------------------------------------------------------ reglas
    def obtener_regla_original(self):
        return self._texto_original.get()

    def obtener_regla_nueva(self):
        return self._texto_nueva.get()

    def obtener_regla_simplificar(self):
        return self._texto_simplificar.get()

    def establecer_reglas(self, original, nueva):
        self._texto_original.set(original)
        self._texto_nueva.set(nueva)
        self._texto_simplificar.set(original)

    def limpiar_reglas(self):
        self._texto_original.set("")
        self._texto_nueva.set("")
        self._texto_simplificar.set("")

    # ------------------------------------------------------------------ 1. Detective
    def mostrar_tabla(self, variables, filas):
        columnas = list(variables) + ["Original", "Nueva", ""]
        self._tabla.configure(columns=columnas)
        for columna in columnas:
            self._tabla.heading(columna, text=columna)
            self._tabla.column(columna, width=40 if columna == "" else 70, anchor="center",
                               stretch=columna != "")
        self.limpiar_tabla()
        for valores, es_diferente in filas:
            etiqueta = "diferente" if es_diferente else "igual"
            self._tabla.insert("", "end", values=valores, tags=(etiqueta,))

    def limpiar_tabla(self):
        for elemento in self._tabla.get_children():
            self._tabla.delete(elemento)

    def mostrar_veredicto(self, es_bueno, titulo, detalle="", relacion="", consecuencia=""):
        self._tarjeta_veredicto.mostrar("bien" if es_bueno else "mal", titulo, detalle)
        if relacion:
            self._tarjeta_relacion.mostrar("bien" if es_bueno else "aviso", relacion[0], relacion[1])
            self._tarjeta_relacion.pack(fill="x", pady=(8, 0))
        else:
            self._tarjeta_relacion.pack_forget()
        self._consecuencia.configure(text=consecuencia)

    def limpiar_veredicto(self):
        self._tarjeta_veredicto.mostrar("neutro", "")
        self._tarjeta_relacion.pack_forget()
        self._consecuencia.configure(text="")

    # ------------------------------------------------------------------ 2. Simplificar
    def mostrar_pasos(self, original, pasos, final, final_ok):
        """pasos: lista de (nombre_ley, explicación, resultado, comprobado)."""
        self._regla_partida.configure(text=original)
        for elemento in self._tabla_pasos.get_children():
            self._tabla_pasos.delete(elemento)
        self._explicaciones_pasos = {}
        for numero, (ley, explicacion, resultado, ok) in enumerate(pasos, start=1):
            iid = self._tabla_pasos.insert("", "end", values=(numero, ley, resultado,
                                                                "✔" if ok else "✘"))
            self._explicaciones_pasos[iid] = ley + ": " + explicacion
        if not pasos and original:
            self._tabla_pasos.insert("", "end", values=("", "Ya está en su forma más corta", "", ""))
        self._explicacion_paso.configure(
            text="Selecciona un paso para ver qué dice la ley." if pasos else "")
        self._regla_final.configure(text=final, fg=colores.VERDE if final_ok else colores.ROJO)

    def mostrar_resumen(self, antes, despues, ahorro):
        self._cifra_antes.mostrar(antes)
        self._cifra_despues.mostrar(despues)
        self._cifra_ahorro.mostrar(ahorro, color=colores.VERDE if ahorro.startswith("−") else None)

    # ------------------------------------------------------------------ 3. Laboratorio
    def preparar_laboratorio(self, etiquetas):
        for elemento in self._marco_interruptores.winfo_children():
            elemento.destroy()
        self._variables_interruptor = []
        for indice, etiqueta in enumerate(etiquetas):
            variable = tk.BooleanVar(value=False)
            boton = ttk.Checkbutton(self._marco_interruptores, text=etiqueta, variable=variable,
                                    command=self._notificar_interruptor)
            boton.grid(row=indice // INTERRUPTORES_POR_FILA,
                       column=indice % INTERRUPTORES_POR_FILA, sticky="w", padx=14, pady=4)
            self._variables_interruptor.append(variable)

    def obtener_estado_interruptores(self):
        return [variable.get() for variable in self._variables_interruptor]

    def mostrar_focos(self, original_encendido, nueva_encendida, mensaje, coinciden):
        self._foco_original.establecer_estado(original_encendido)
        self._foco_nueva.establecer_estado(nueva_encendida)
        self._tarjeta_laboratorio.mostrar("bien" if coinciden else "mal", mensaje)

    def mostrar_mensaje_laboratorio(self, mensaje):
        for elemento in self._marco_interruptores.winfo_children():
            elemento.destroy()
        self._variables_interruptor = []
        self._foco_original.establecer_estado(False)
        self._foco_nueva.establecer_estado(False)
        self._tarjeta_laboratorio.mostrar("neutro", mensaje)

    # ------------------------------------------------------------------ 4. Karnaugh
    def mostrar_mapas(self, mapa_original, mapa_nuevo, indices_diferentes, leyenda):
        self._mapa_original.mostrar(mapa_original, indices_diferentes)
        self._mapa_nuevo.mostrar(mapa_nuevo, indices_diferentes)
        self._tarjeta_mapas.mostrar("bien" if not indices_diferentes else "mal", leyenda)

    def mostrar_mensaje_mapas(self, mensaje):
        self._mapa_original.limpiar()
        self._mapa_nuevo.limpiar()
        self._tarjeta_mapas.mostrar("neutro", mensaje)

    def mostrar_error(self, mensaje):
        messagebox.showwarning("Revisa la regla", mensaje, parent=self)

    # ------------------------------------------------------------------ construcción
    def _configurar_estilos(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure(".", font=fuente(10), background=colores.FONDO)
        estilo.configure("TNotebook", background=colores.FONDO, borderwidth=0)
        estilo.configure("TNotebook.Tab", padding=(12, 6), font=fuente(10, "bold"),
                         background=colores.REJILLA, foreground=colores.TEXTO_SECUNDARIO)
        estilo.map("TNotebook.Tab", background=[("selected", colores.BLANCO)],
                   foreground=[("selected", colores.PRIMARIO)])
        estilo.configure("TFrame", background=colores.FONDO)
        estilo.configure("TLabelframe", background=colores.FONDO)
        estilo.configure("TLabelframe.Label", background=colores.FONDO, foreground=colores.TEXTO,
                         font=fuente(10, "bold"))
        estilo.configure("TCheckbutton", background=colores.FONDO, foreground=colores.TEXTO,
                         font=fuente(10))
        estilo.configure("Accion.TButton", font=fuente(10, "bold"), padding=(14, 5),
                         background=colores.PRIMARIO, foreground=colores.BLANCO)
        estilo.map("Accion.TButton", background=[("active", colores.VERDE)])
        estilo.configure("TButton", padding=(10, 4))
        estilo.configure("Treeview", rowheight=24, font=fuente(10), borderwidth=0)
        estilo.configure("Treeview.Heading", font=fuente(9, "bold"), background=colores.REJILLA,
                         foreground=colores.TEXTO_SECUNDARIO, relief="flat")
        estilo.configure("TEntry", padding=4)

    def _construir_encabezado(self):
        barra = tk.Frame(self, bg=colores.PRIMARIO)
        barra.pack(fill="x")
        tk.Label(barra, text="Regla Comprobada", bg=colores.PRIMARIO, fg=colores.BLANCO,
                 font=fuente(15, "bold")).pack(side="left", padx=(16, 8), pady=8)
        tk.Label(barra, text="validador de reglas de acceso", bg=colores.PRIMARIO,
                 fg=colores.PRIMARIO_CLARO, font=fuente(10)).pack(side="left", pady=(12, 8))
        selector = tk.Frame(self, bg=colores.FONDO)
        selector.pack(fill="x", padx=16, pady=(10, 0))
        self._selector = selector
        tk.Label(selector, text="Caso", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                 font=fuente(9, "bold")).grid(row=0, column=0, sticky="w")
        self._combo_escenarios = ttk.Combobox(selector, state="readonly", width=46, font=fuente(10))
        self._combo_escenarios.grid(row=0, column=1, sticky="w", padx=8)
        self._combo_escenarios.bind("<<ComboboxSelected>>", self._notificar_eleccion)
        self._historia = tk.Label(selector, text="", bg=colores.FONDO, fg=colores.TEXTO,
                                  font=fuente(10), justify="left", anchor="w", wraplength=1100)
        self._historia.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 2))
        self._marco_variables = tk.Frame(selector, bg=colores.FONDO)
        self._marco_variables.grid(row=2, column=0, columnspan=3, sticky="w", pady=(2, 0))
        selector.columnconfigure(2, weight=1)

    def _construir_pestanas(self):
        self._pestanas = ttk.Notebook(self)
        self._pestanas.pack(fill="both", expand=True, padx=12, pady=10)
        self._pestanas.bind("<<NotebookTabChanged>>", self._notificar_pestana)
        self._construir_detective()
        self._construir_simplificador()
        self._construir_laboratorio()
        self._construir_mapas()
        self._pestana_codigo = PestanaCodigo(self._pestanas)
        self._pestanas.add(self._pestana_codigo, text="Revisar código")
        self._pestana_permisos = PestanaPermisos(self._pestanas)
        self._pestanas.add(self._pestana_permisos, text="Permisos")
        self._pestana_contrasenas = PestanaContrasenas(self._pestanas, self._clases_caracter)
        self._pestanas.add(self._pestana_contrasenas, text="Contraseñas")
        self._pestana_arboles = PestanaArboles(self._pestanas)
        self._pestanas.add(self._pestana_arboles, text="Árboles")
        self._pestana_complejidad = PestanaComplejidad(self._pestanas)
        self._pestanas.add(self._pestana_complejidad, text="Complejidad")

    def _campo_regla(self, contenedor, fila, etiqueta, variable):
        tk.Label(contenedor, text=etiqueta, bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                 font=fuente(9, "bold")).grid(row=fila, column=0, sticky="w", pady=3)
        entrada = ttk.Entry(contenedor, textvariable=variable, font=fuente_mono(11))
        entrada.grid(row=fila, column=1, sticky="ew", padx=10, pady=3)
        entrada.bind("<Return>", self._notificar_investigar)
        return entrada

    def _construir_detective(self):
        pestana = ttk.Frame(self._pestanas)
        self._pestanas.add(pestana, text="Detective")
        pista(pestana, "¿Dicen lo mismo las dos reglas? Conectivos: not  and  or  ->  <->")
        formulario = ttk.Frame(pestana)
        formulario.pack(fill="x", padx=14)
        self._campo_regla(formulario, 0, "ORIGINAL", self._texto_original)
        self._campo_regla(formulario, 1, "NUEVA", self._texto_nueva)
        botones = ttk.Frame(formulario)
        botones.grid(row=0, column=2, rowspan=2, padx=(4, 0))
        ttk.Button(botones, text="Comparar", style="Accion.TButton",
                   command=self._notificar_investigar).pack(fill="x")
        ttk.Button(botones, text="Limpiar", command=self._notificar_limpiar).pack(fill="x", pady=(4, 0))
        formulario.columnconfigure(1, weight=1)

        cuerpo = ttk.Frame(pestana)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=10)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.columnconfigure(1, weight=0, minsize=400)
        cuerpo.rowconfigure(0, weight=1)
        marco_tabla = ttk.Frame(cuerpo)
        marco_tabla.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        titulo_seccion(marco_tabla, "Todas las combinaciones · rojo = no coinciden").pack(
            fill="x", pady=(0, 4))
        self._tabla = ttk.Treeview(marco_tabla, show="headings", height=8)
        barra = ttk.Scrollbar(marco_tabla, orient="vertical", command=self._tabla.yview)
        self._tabla.configure(yscrollcommand=barra.set)
        self._tabla.tag_configure("diferente", background=colores.FILA_DIFERENTE)
        self._tabla.tag_configure("igual", background=colores.FILA_IGUAL)
        self._tabla.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")

        lado = ttk.Frame(cuerpo)
        lado.grid(row=0, column=1, sticky="nsew")
        titulo_seccion(lado, "Veredicto").pack(fill="x", pady=(0, 4))
        self._tarjeta_veredicto = Tarjeta(lado, ancho_texto=320)
        self._tarjeta_veredicto.pack(fill="x")
        self._tarjeta_relacion = Tarjeta(lado, ancho_texto=320)
        self._consecuencia = tk.Label(lado, text="", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                                      font=fuente(9), wraplength=390, justify="left", anchor="w")
        self._consecuencia.pack(fill="x", side="bottom", pady=(8, 0))

    def _construir_simplificador(self):
        pestana = ttk.Frame(self._pestanas)
        self._pestanas.add(pestana, text="Simplificar")
        pista(pestana, "Acorta una regla aplicando una ley lógica por paso.")
        formulario = ttk.Frame(pestana)
        formulario.pack(fill="x", padx=14)
        entrada = ttk.Entry(formulario, textvariable=self._texto_simplificar, font=fuente_mono(11))
        entrada.pack(side="left", fill="x", expand=True)
        entrada.bind("<Return>", self._notificar_simplificar)
        ttk.Button(formulario, text="Simplificar", style="Accion.TButton",
                   command=self._notificar_simplificar).pack(side="left", padx=(10, 0))

        cifras = ttk.Frame(pestana)
        cifras.pack(fill="x", padx=14, pady=(12, 0))
        self._cifra_antes = Cifra(cifras, "operadores antes")
        self._cifra_despues = Cifra(cifras, "operadores después")
        self._cifra_ahorro = Cifra(cifras, "ahorro")
        for cifra in (self._cifra_antes, self._cifra_despues, self._cifra_ahorro):
            cifra.pack(side="left", fill="x", expand=True, padx=(0, 8))

        marco = ttk.Frame(pestana)
        marco.pack(fill="both", expand=True, padx=14, pady=10)
        titulo_seccion(marco, "Partida").pack(fill="x")
        self._regla_partida = tk.Label(marco, text="", bg=colores.FONDO, fg=colores.TEXTO,
                                       font=fuente_mono(11), anchor="w", justify="left", wraplength=1100)
        self._regla_partida.pack(fill="x", pady=(0, 6))
        columnas = ("n", "ley", "queda", "ok")
        self._tabla_pasos = ttk.Treeview(marco, columns=columnas, show="headings", height=7)
        for columna, texto, ancho, ancla, estira in zip(
                columnas, ("#", "Ley aplicada", "Cómo queda la regla", "Igual"),
                (36, 190, 700, 60), ("center", "w", "w", "center"), (False, False, True, False)):
            self._tabla_pasos.heading(columna, text=texto)
            self._tabla_pasos.column(columna, width=ancho, anchor=ancla, stretch=estira)
        self._tabla_pasos.pack(fill="both", expand=True)
        self._tabla_pasos.bind("<<TreeviewSelect>>", self._mostrar_explicacion_paso)
        self._explicacion_paso = tk.Label(marco, text="", bg=colores.FONDO,
                                          fg=colores.TEXTO_SECUNDARIO, font=fuente(9), anchor="w")
        self._explicacion_paso.pack(fill="x", pady=(4, 6))
        titulo_seccion(marco, "Resultado").pack(fill="x")
        self._regla_final = tk.Label(marco, text="", bg=colores.FONDO, fg=colores.VERDE,
                                     font=fuente_mono(13, "bold"), anchor="w")
        self._regla_final.pack(fill="x")

    def _mostrar_explicacion_paso(self, evento=None):
        seleccion = self._tabla_pasos.selection()
        if seleccion and seleccion[0] in self._explicaciones_pasos:
            self._explicacion_paso.configure(text=self._explicaciones_pasos[seleccion[0]])

    def _construir_laboratorio(self):
        pestana = ttk.Frame(self._pestanas)
        self._pestanas.add(pestana, text="Laboratorio")
        pista(pestana, "Cada casilla es una variable (marcada = V). Cada foco es una regla.")
        self._marco_interruptores = ttk.Frame(pestana)
        self._marco_interruptores.pack(fill="x", padx=14, pady=6)
        marco_focos = ttk.Frame(pestana)
        marco_focos.pack(pady=10)
        self._foco_original = PanelFoco(marco_focos, "Regla original")
        self._foco_original.pack(side="left", padx=24)
        self._foco_nueva = PanelFoco(marco_focos, "Regla nueva")
        self._foco_nueva.pack(side="left", padx=24)
        self._tarjeta_laboratorio = Tarjeta(pestana, ancho_texto=700)
        self._tarjeta_laboratorio.pack(padx=14, pady=6)

    def _construir_mapas(self):
        pestana = ttk.Frame(self._pestanas)
        self._pestanas.add(pestana, text="Karnaugh")
        pista(pestana, "La tabla de verdad en cuadrícula. Si las reglas son iguales, los mapas también.")
        marco = ttk.Frame(pestana)
        marco.pack(pady=8)
        self._mapa_original = PanelKarnaugh(marco, "Regla original")
        self._mapa_original.pack(side="left", padx=14)
        self._mapa_nuevo = PanelKarnaugh(marco, "Regla nueva")
        self._mapa_nuevo.pack(side="left", padx=14)
        self._tarjeta_mapas = Tarjeta(pestana, ancho_texto=700)
        self._tarjeta_mapas.pack(padx=14, pady=6)

    # ------------------------------------------------------------------ eventos
    def _notificar_eleccion(self, evento=None):
        if self._al_elegir_escenario is not None:
            self._al_elegir_escenario()

    def _notificar_investigar(self, evento=None):
        if self._al_investigar is not None:
            self._al_investigar()

    def _notificar_limpiar(self):
        if self._al_limpiar is not None:
            self._al_limpiar()

    def _notificar_simplificar(self, evento=None):
        if self._al_simplificar is not None:
            self._al_simplificar()

    def _notificar_interruptor(self):
        if self._al_cambiar_interruptor is not None:
            self._al_cambiar_interruptor()

    def _notificar_pestana(self, evento=None):
        indice = self._pestanas.index(self._pestanas.select())
        # El selector de casos solo sirve a las pestañas que usan las reglas del caso.
        if self._pestanas.tab(indice, "text") in PESTANAS_CON_CASO:
            if not self._selector.winfo_ismapped():
                self._selector.pack(fill="x", padx=16, pady=(10, 0), before=self._pestanas)
        else:
            self._selector.pack_forget()
        if self._al_cambiar_pestana is not None:
            self._al_cambiar_pestana(indice)
