import tkinter as tk
from tkinter import ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import FilaChips, fuente, fuente_mono, pista, titulo_seccion
from reglacomprobada.vista.lienzo_arbol import LienzoArbol

OPERADORES = {"¬", "∧", "∨", "→", "↔"}


class PestanaArboles(ttk.Frame):
    """Unidad 3: árbol binario de la regla, recorridos y árbol de decisión."""

    def __init__(self, contenedor):
        super().__init__(contenedor)
        self._al_dibujar = None
        self._texto_regla = tk.StringVar()
        self._construir()

    def conectar(self, dibujar):
        self._al_dibujar = dibujar

    def _construir(self):
        pista(self, "Izquierda: cómo la lee el programa. "
                    "Derecha: las preguntas mínimas para decidir.")
        fila = ttk.Frame(self)
        fila.pack(fill="x", padx=14)
        entrada = ttk.Entry(fila, textvariable=self._texto_regla, font=fuente_mono(11))
        entrada.pack(side="left", fill="x", expand=True)
        entrada.bind("<Return>", lambda evento: self._notificar())
        ttk.Button(fila, text="Dibujar", style="Accion.TButton",
                   command=self._notificar).pack(side="left", padx=(10, 0))
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=10)
        cuerpo.columnconfigure(0, weight=1, uniform="mitad")
        cuerpo.columnconfigure(1, weight=1, uniform="mitad")
        cuerpo.rowconfigure(1, weight=1)

        titulo_seccion(cuerpo, "Árbol de expresión").grid(row=0, column=0, sticky="w")
        self._lienzo_expresion = LienzoArbol(cuerpo, ancho=500, alto=290)
        self._lienzo_expresion.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=(4, 6))
        recorridos = ttk.Frame(cuerpo)
        recorridos.grid(row=2, column=0, sticky="new", padx=(0, 10))
        self._preorden = FilaChips(recorridos, "Polaca")
        self._preorden.pack(fill="x")
        self._inorden = FilaChips(recorridos, "Inorden")
        self._inorden.pack(fill="x")
        self._postorden = FilaChips(recorridos, "Polaca inv.")
        self._postorden.pack(fill="x")
        self._dato_expresion = tk.Label(recorridos, text="", bg=colores.FONDO,
                                        fg=colores.TEXTO_SECUNDARIO, font=fuente(9), anchor="w")
        self._dato_expresion.pack(fill="x", pady=(4, 0))

        titulo_seccion(cuerpo, "Árbol de decisión").grid(row=0, column=1, sticky="w")
        self._lienzo_decision = LienzoArbol(cuerpo, ancho=500, alto=290)
        self._lienzo_decision.grid(row=1, column=1, sticky="nsew", padx=(10, 0), pady=(4, 6))
        decision = ttk.Frame(cuerpo)
        decision.grid(row=2, column=1, sticky="new", padx=(10, 0))
        self._orden = FilaChips(decision, "Preguntar")
        self._orden.pack(fill="x")
        self._preguntas = tk.Label(decision, text="", bg=colores.FONDO, fg=colores.VERDE,
                                   font=fuente(12, "bold"), anchor="w")
        self._preguntas.pack(fill="x", pady=(4, 0))
        self._dato_decision = tk.Label(decision, text="", bg=colores.FONDO,
                                       fg=colores.TEXTO_SECUNDARIO, font=fuente(9), anchor="w",
                                       justify="left", wraplength=480)
        self._dato_decision.pack(fill="x")

    def establecer_regla(self, texto):
        self._texto_regla.set(texto)

    def obtener_regla(self):
        return self._texto_regla.get()

    @property
    def lienzo_expresion(self):
        return self._lienzo_expresion

    @property
    def lienzo_decision(self):
        return self._lienzo_decision

    def mostrar_recorridos(self, preorden, inorden, postorden, dato):
        self._preorden.mostrar(preorden, OPERADORES)
        self._inorden.mostrar(inorden, OPERADORES)
        self._postorden.mostrar(postorden, OPERADORES)
        self._dato_expresion.configure(text=dato)

    def mostrar_resumen_decision(self, orden, preguntas, dato):
        self._orden.mostrar(orden)
        self._preguntas.configure(text=preguntas)
        self._dato_decision.configure(text=dato)

    def _notificar(self):
        if self._al_dibujar is not None:
            self._al_dibujar()
