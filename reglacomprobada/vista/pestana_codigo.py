import tkinter as tk
from tkinter import filedialog, ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import (
    Cifra, Tarjeta, fuente, fuente_mono, pista, titulo_seccion)

LENGUAJES = ("Python", "Java")
ICONOS = {"mal": "✘", "aviso": "!", "info": "i"}
FONDOS = {"mal": colores.ROJO_FONDO, "aviso": colores.AMARILLO_FONDO, "info": colores.AZUL_FONDO}
TEXTO_MODIFICADO = "Código modificado: pulsa Revisar."


class EditorCodigo(ttk.Frame):
    """Cuadro de código con números de línea y líneas coloreadas según los hallazgos."""

    def __init__(self, contenedor, al_hacer_clic):
        super().__init__(contenedor)
        self._al_hacer_clic = al_hacer_clic
        self._numeros = tk.Text(self, width=4, padx=4, takefocus=0, state="disabled",
                                font=fuente_mono(10), bg=colores.REJILLA,
                                fg=colores.TEXTO_SECUNDARIO, relief="flat", cursor="arrow")
        self._texto = tk.Text(self, wrap="none", undo=True, font=fuente_mono(10),
                              bg=colores.BLANCO, fg=colores.TEXTO, relief="flat", padx=6,
                              insertbackground=colores.TEXTO, highlightthickness=1,
                              highlightbackground=colores.BORDE)
        barra_y = ttk.Scrollbar(self, orient="vertical", command=self._desplazar)
        barra_x = ttk.Scrollbar(self, orient="horizontal", command=self._texto.xview)
        self._texto.configure(yscrollcommand=lambda *a: (barra_y.set(*a), self._numeros.yview_moveto(a[0])),
                              xscrollcommand=barra_x.set)
        self._numeros.grid(row=0, column=0, sticky="ns")
        self._texto.grid(row=0, column=1, sticky="nsew")
        barra_y.grid(row=0, column=2, sticky="ns")
        barra_x.grid(row=1, column=1, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        for gravedad, fondo in FONDOS.items():
            self._texto.tag_configure(gravedad, background=fondo)
        self._texto.tag_configure("relacionada", background=colores.REJILLA)
        self._texto.tag_configure("elegida", borderwidth=1, relief="solid",
                                  font=fuente_mono(10, "bold"))
        self._texto.tag_raise("elegida")
        self._texto.bind("<ButtonRelease-1>", self._clic)
        self._texto.bind("<<Modified>>", self._modificado)
        self.al_modificar = None
        self._ignorar_modificacion = False

    def _desplazar(self, *argumentos):
        self._texto.yview(*argumentos)
        self._numeros.yview(*argumentos)

    def establecer(self, codigo):
        self._ignorar_modificacion = True
        self._texto.delete("1.0", "end")
        self._texto.insert("1.0", codigo)
        self._texto.edit_modified(False)
        self._actualizar_numeros()

    def obtener(self):
        return self._texto.get("1.0", "end-1c")

    def marcar(self, lineas):
        """lineas: {número: gravedad}."""
        self.limpiar_marcas()
        for linea, gravedad in lineas.items():
            self._texto.tag_add(gravedad, str(linea) + ".0", str(linea) + ".0 lineend +1c")

    def limpiar_marcas(self):
        for etiqueta in list(FONDOS) + ["relacionada", "elegida"]:
            self._texto.tag_remove(etiqueta, "1.0", "end")

    def resaltar(self, linea, relacionadas):
        self._texto.tag_remove("elegida", "1.0", "end")
        self._texto.tag_remove("relacionada", "1.0", "end")
        for otra in relacionadas:
            self._texto.tag_add("relacionada", str(otra) + ".0", str(otra) + ".0 lineend +1c")
        self._texto.tag_add("elegida", str(linea) + ".0", str(linea) + ".0 lineend +1c")
        primera = min(relacionadas + [linea])
        self._texto.update_idletasks()
        self._texto.yview(str(max(primera - 2, 1)) + ".0")
        self._numeros.yview(str(max(primera - 2, 1)) + ".0")
        self._texto.see(str(linea) + ".0")

    def _actualizar_numeros(self):
        total = int(self._texto.index("end-1c").split(".")[0])
        self._numeros.configure(state="normal")
        self._numeros.delete("1.0", "end")
        self._numeros.insert("1.0", "\n".join(str(n).rjust(3) for n in range(1, total + 1)))
        self._numeros.configure(state="disabled")
        self._numeros.yview_moveto(self._texto.yview()[0])

    def _modificado(self, evento=None):
        if not self._texto.edit_modified():
            return
        self._texto.edit_modified(False)
        self._actualizar_numeros()
        if self._ignorar_modificacion:
            self._ignorar_modificacion = False
            return
        self.limpiar_marcas()
        if self.al_modificar is not None:
            self.al_modificar()

    def _clic(self, evento):
        linea = int(self._texto.index("@%d,%d" % (evento.x, evento.y)).split(".")[0])
        self._al_hacer_clic(linea)


class PestanaCodigo(ttk.Frame):
    """Revisa las condiciones (if, elif, while) de un archivo de Python o Java."""

    def __init__(self, contenedor):
        super().__init__(contenedor)
        self._al_abrir = None
        self._al_revisar = None
        self._al_ejemplo = None
        self._lenguaje = tk.StringVar(value=LENGUAJES[0])
        self._nombre = tk.StringVar(value="")
        self._hallazgos = []
        self._construir()

    def conectar(self, abrir, revisar, ejemplo):
        self._al_abrir = abrir
        self._al_revisar = revisar
        self._al_ejemplo = ejemplo

    # ------------------------------------------------------------------ construcción
    def _construir(self):
        pista(self, "Abre un archivo .py o .java (o pega código) y pulsa Revisar. "
                    "Las líneas con problemas se colorean.")
        barra = ttk.Frame(self)
        barra.pack(fill="x", padx=14)
        ttk.Button(barra, text="Abrir archivo…", command=self._elegir_archivo).pack(side="left")
        ttk.Button(barra, text="Ejemplo Python",
                   command=lambda: self._notificar_ejemplo("python")).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Ejemplo Java",
                   command=lambda: self._notificar_ejemplo("java")).pack(side="left", padx=(8, 0))
        tk.Label(barra, textvariable=self._nombre, bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                 font=fuente(9)).pack(side="left", padx=12)
        ttk.Button(barra, text="Revisar", style="Accion.TButton",
                   command=self._notificar_revisar).pack(side="right")
        combo = ttk.Combobox(barra, textvariable=self._lenguaje, values=LENGUAJES, width=8,
                             state="readonly")
        combo.pack(side="right", padx=8)
        tk.Label(barra, text="Lenguaje", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                 font=fuente(9, "bold")).pack(side="right")

        resumen = ttk.Frame(self)
        resumen.pack(fill="x", padx=14, pady=(10, 0))
        self._tarjeta = Tarjeta(resumen, ancho_texto=380)
        self._tarjeta.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self._cifra_graves = Cifra(resumen, "nunca / inalcanzable")
        self._cifra_graves.pack(side="left", fill="y", padx=(0, 8))
        self._cifra_avisos = Cifra(resumen, "sobran o siempre")
        self._cifra_avisos.pack(side="left", fill="y", padx=(0, 8))
        self._cifra_info = Cifra(resumen, "simplificables")
        self._cifra_info.pack(side="left", fill="y")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=10)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.columnconfigure(1, weight=0, minsize=420)
        cuerpo.rowconfigure(1, weight=1)
        titulo_seccion(cuerpo, "Código").grid(row=0, column=0, sticky="w")
        self._editor = EditorCodigo(cuerpo, self._clic_en_linea)
        self._editor.grid(row=1, column=0, sticky="nsew", padx=(0, 14), pady=(4, 0))
        self._editor.al_modificar = lambda: self._tarjeta.mostrar("neutro", TEXTO_MODIFICADO)

        lado = ttk.Frame(cuerpo)
        lado.grid(row=0, column=1, rowspan=2, sticky="nsew")
        titulo_seccion(lado, "Hallazgos").pack(fill="x")
        self._lista = ttk.Treeview(lado, columns=("linea", "que"), show="headings", height=8,
                                   selectmode="browse")
        self._lista.heading("linea", text="Línea")
        self._lista.heading("que", text="Qué pasa")
        self._lista.column("linea", width=60, anchor="center", stretch=False)
        self._lista.column("que", width=340, anchor="w")
        for gravedad, fondo in FONDOS.items():
            self._lista.tag_configure(gravedad, background=fondo)
        self._lista.pack(fill="x", pady=(4, 10))
        self._lista.bind("<<TreeviewSelect>>", self._al_seleccionar)

        self._detalle = Tarjeta(lado, ancho_texto=340)
        self._detalle.pack(fill="x")
        self._etiqueta_condicion = titulo_seccion(lado, "Condición")
        self._condicion = tk.Label(lado, text="", bg=colores.FONDO, fg=colores.TEXTO,
                                   font=fuente_mono(10), anchor="w", justify="left", wraplength=410)
        self._etiqueta_sugerencia = titulo_seccion(lado, "Sugerencia")
        self._sugerencia = tk.Label(lado, text="", bg=colores.FONDO, fg=colores.VERDE,
                                    font=fuente_mono(10, "bold"), anchor="w", justify="left",
                                    wraplength=410)
        self._atomos = tk.Label(lado, text="", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                                font=fuente(9), anchor="w", justify="left", wraplength=410)
        for elemento, espacio in ((self._etiqueta_sugerencia, (10, 0)), (self._sugerencia, (2, 0)),
                                  (self._atomos, (10, 0))):
            elemento.pack(fill="x", pady=espacio)

    # ------------------------------------------------------------------ API para el controlador
    def establecer_codigo(self, codigo, nombre, lenguaje):
        self._editor.establecer(codigo)
        self._nombre.set(nombre)
        self._lenguaje.set("Java" if lenguaje == "java" else "Python")

    def obtener_codigo(self):
        return self._editor.obtener()

    def obtener_lenguaje(self):
        return self._lenguaje.get().lower()

    def mostrar_resumen(self, estado, titulo, detalle, graves, avisos, info):
        self._tarjeta.mostrar(estado, titulo, detalle)
        self._cifra_graves.mostrar(str(graves), color=colores.ROJO if graves else None)
        self._cifra_avisos.mostrar(str(avisos), color=colores.AMBAR if avisos else None)
        self._cifra_info.mostrar(str(info), color=colores.AZUL if info else None)

    def mostrar_hallazgos(self, hallazgos):
        """hallazgos: lista de diccionarios con linea, gravedad, titulo, detalle, condicion,
        sugerencia, relacionadas y atomos."""
        self._hallazgos = hallazgos
        for elemento in self._lista.get_children():
            self._lista.delete(elemento)
        for indice, hallazgo in enumerate(hallazgos):
            self._lista.insert("", "end", iid=str(indice), tags=(hallazgo["gravedad"],),
                               values=(hallazgo["linea"],
                                       ICONOS[hallazgo["gravedad"]] + "  " + hallazgo["titulo"]))
        self._editor.marcar({h["linea"]: h["gravedad"] for h in reversed(hallazgos)})
        if hallazgos:
            self._lista.selection_set("0")
        else:
            self._mostrar_detalle(None)

    # ------------------------------------------------------------------ eventos
    def _al_seleccionar(self, evento=None):
        seleccion = self._lista.selection()
        if seleccion:
            self._mostrar_detalle(self._hallazgos[int(seleccion[0])])

    def _mostrar_detalle(self, hallazgo):
        if hallazgo is None:
            self._detalle.mostrar("neutro", "")
            for etiqueta in (self._condicion, self._sugerencia, self._atomos):
                etiqueta.configure(text="")
            return
        estado = {"mal": "mal", "aviso": "aviso", "info": "info"}[hallazgo["gravedad"]]
        self._detalle.mostrar(estado, hallazgo["titulo"],
                              "Línea " + str(hallazgo["linea"]) + ". " + hallazgo["detalle"])
        self._condicion.configure(text=hallazgo["condicion"])
        self._sugerencia.configure(text=hallazgo["sugerencia"] or "")
        self._atomos.configure(text="Variables lógicas: " + " · ".join(hallazgo["atomos"]))
        self.after_idle(self._editor.resaltar, hallazgo["linea"], hallazgo["relacionadas"])

    def _clic_en_linea(self, linea):
        for indice, hallazgo in enumerate(self._hallazgos):
            if hallazgo["linea"] == linea:
                self._lista.selection_set(str(indice))
                self._lista.see(str(indice))
                return

    def _elegir_archivo(self):
        ruta = filedialog.askopenfilename(
            parent=self, title="Elegir un archivo de código",
            filetypes=[("Python o Java", "*.py *.java"), ("Todos los archivos", "*.*")])
        if ruta and self._al_abrir is not None:
            self._al_abrir(ruta)

    def _notificar_revisar(self):
        if self._al_revisar is not None:
            self._al_revisar()

    def _notificar_ejemplo(self, lenguaje):
        if self._al_ejemplo is not None:
            self._al_ejemplo(lenguaje)
