import tkinter as tk
from tkinter import ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import (
    Cifra, Medidor, Plegable, Tarjeta, escribir, fuente, fuente_mono, pista, texto_solo_lectura,
    titulo_seccion)

VELOCIDADES = (
    ("1.000 intentos/s (en línea)", 1e3),
    ("1 millón/s (una PC)", 1e6),
    ("10.000 millones/s (GPUs)", 1e10),
)


class BarraProporcion(tk.Canvas):
    """Barra horizontal: qué parte de todas las contraseñas cumple la política."""

    def __init__(self, contenedor, ancho=560):
        super().__init__(contenedor, width=ancho, height=22, bg=colores.FONDO, highlightthickness=0)
        self._ancho = ancho

    def mostrar(self, proporcion):
        self.delete("all")
        self.create_rectangle(0, 4, self._ancho, 18, fill=colores.REJILLA, outline="")
        self.create_rectangle(0, 4, max(self._ancho * proporcion, 2), 18, fill=colores.VERDE_CLARO,
                              outline="")


class PestanaContrasenas(ttk.Frame):
    """Valida contraseñas y cuenta cuántas cumplen la política (combinatoria)."""

    def __init__(self, contenedor, clases):
        super().__init__(contenedor)
        self._al_cambiar = None
        self._contrasena = tk.StringVar()
        self._mostrar = tk.BooleanVar(value=False)
        self._longitud = tk.IntVar(value=8)
        self._clases = [(clase, tk.BooleanVar(value=clase.clave != "simbolo")) for clase in clases]
        self._velocidad = tk.StringVar(value=VELOCIDADES[2][0])
        self._construir()

    def conectar(self, cambiar):
        self._al_cambiar = cambiar

    # ------------------------------------------------------------------ construcción
    def _construir(self):
        pista(self, "Escribe una contraseña para probarla. A la derecha: cuántas "
                    "contraseñas cumplen la política.")
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        cuerpo.columnconfigure(0, weight=0, minsize=350)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        izquierda = ttk.Frame(cuerpo)
        izquierda.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        titulo_seccion(izquierda, "Probar (no se guarda)").pack(fill="x")
        fila_clave = ttk.Frame(izquierda)
        fila_clave.pack(fill="x", pady=(4, 6))
        self._entrada = ttk.Entry(fila_clave, textvariable=self._contrasena, show="•",
                                  font=fuente_mono(14))
        self._entrada.pack(side="left", fill="x", expand=True)
        self._entrada.bind("<KeyRelease>", lambda evento: self._notificar())
        ttk.Checkbutton(fila_clave, text="ver", variable=self._mostrar,
                        command=self._alternar_visible).pack(side="left", padx=(8, 0))
        self._medidor = Medidor(izquierda, ancho=340)
        self._medidor.pack(anchor="w")
        self._requisitos = tk.Frame(izquierda, bg=colores.FONDO)
        self._requisitos.pack(fill="x", pady=(6, 8))
        self._tarjeta = Tarjeta(izquierda, ancho_texto=280)
        self._tarjeta.pack(fill="x")

        titulo_seccion(izquierda, "Política").pack(fill="x", pady=(18, 4))
        fila = ttk.Frame(izquierda)
        fila.pack(fill="x")
        tk.Label(fila, text="Largo mínimo", bg=colores.FONDO, fg=colores.TEXTO).pack(side="left")
        ttk.Spinbox(fila, from_=4, to=20, width=4, textvariable=self._longitud,
                    command=self._notificar).pack(side="left", padx=6)
        marcas = ttk.Frame(izquierda)
        marcas.pack(fill="x", pady=4)
        for indice, (clase, variable) in enumerate(self._clases):
            ttk.Checkbutton(marcas, text=clase.nombre.split(" ", 1)[1].capitalize(),
                            variable=variable, command=self._notificar).grid(
                row=0, column=indice, sticky="w", padx=(0, 10))
        fila_vel = ttk.Frame(izquierda)
        fila_vel.pack(fill="x", pady=(4, 0))
        tk.Label(fila_vel, text="Atacante", bg=colores.FONDO, fg=colores.TEXTO).pack(side="left")
        combo = ttk.Combobox(fila_vel, textvariable=self._velocidad, state="readonly", width=28,
                             values=[nombre for nombre, _ in VELOCIDADES])
        combo.pack(side="left", padx=6)
        combo.bind("<<ComboboxSelected>>", lambda evento: self._notificar())

        derecha = ttk.Frame(cuerpo)
        derecha.grid(row=0, column=1, sticky="nsew")
        self._titulo_conteo = titulo_seccion(derecha, "")
        self._titulo_conteo.pack(fill="x")
        cifras = ttk.Frame(derecha)
        cifras.pack(fill="x", pady=(4, 6))
        self._cifra_total = Cifra(cifras, "posibles (94ⁿ)")
        self._cifra_validas = Cifra(cifras, "cumplen la política")
        self._cifra_tiempo = Cifra(cifras, "fuerza bruta")
        for cifra in (self._cifra_total, self._cifra_validas, self._cifra_tiempo):
            cifra.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._barra = BarraProporcion(derecha, ancho=520)
        self._barra.pack(anchor="w")
        self._texto_barra = tk.Label(derecha, text="", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                                     font=fuente(9), anchor="w")
        self._texto_barra.pack(fill="x")

        titulo_seccion(derecha, "Según el largo").pack(fill="x", pady=(12, 4))
        columnas = ("n", "cumplen", "porc", "tiempo")
        self._tabla = ttk.Treeview(derecha, columns=columnas, show="headings", height=4)
        for columna, texto, ancho in zip(columnas,
                                         ("Largo", "Cumplen", "%", "Fuerza bruta"),
                                         (60, 130, 80, 160)):
            self._tabla.heading(columna, text=texto)
            self._tabla.column(columna, width=ancho, anchor="center", stretch=True)
        self._tabla.tag_configure("actual", background=colores.PRIMARIO_CLARO)
        self._tabla.pack(fill="x")

        plegable = Plegable(derecha, "Ver el cálculo paso a paso (inclusión-exclusión)")
        plegable.pack(fill="both", expand=True, pady=(12, 0))
        self._explicacion = texto_solo_lectura(plegable.cuerpo, alto=11, mono=True)
        self._explicacion.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ lectura
    def obtener_longitud(self):
        try:
            return max(1, min(int(self._longitud.get()), 64))
        except (tk.TclError, ValueError):
            return 8

    def obtener_clases(self):
        return [clase for clase, variable in self._clases if variable.get()]

    def obtener_velocidad(self):
        for nombre, valor in VELOCIDADES:
            if nombre == self._velocidad.get():
                return nombre, valor
        return VELOCIDADES[-1]

    def obtener_contrasena(self):
        return self._contrasena.get()

    # ------------------------------------------------------------------ escritura
    def mostrar_requisitos(self, requisitos):
        for elemento in self._requisitos.winfo_children():
            elemento.destroy()
        for indice, (texto, ok) in enumerate(requisitos):
            tk.Label(self._requisitos, text=("✔ " if ok else "✘ ") + texto,
                     font=fuente(9, "bold" if ok else "normal"),
                     fg=colores.VERDE if ok else colores.TEXTO_SECUNDARIO,
                     bg=colores.VERDE_FONDO if ok else colores.CELDA_NADA, padx=6, pady=2).grid(
                row=indice // 3, column=indice % 3, sticky="w", padx=(0, 4), pady=2)

    def mostrar_prueba(self, estado, titulo, detalle, nivel):
        self._tarjeta.mostrar(estado, titulo, detalle)
        self._medidor.mostrar(nivel)

    def mostrar_conteo(self, longitud, total, validas, porcentaje, proporcion, tiempo):
        self._titulo_conteo.configure(text="Contraseñas de " + str(longitud) + " caracteres")
        self._cifra_total.mostrar(total)
        self._cifra_validas.mostrar(validas, color=colores.VERDE)
        self._cifra_tiempo.mostrar(tiempo)
        self._barra.mostrar(proporcion)
        self._texto_barra.configure(text=porcentaje + " de todas las posibles cumple la política")

    def mostrar_explicacion(self, lineas):
        escribir(self._explicacion, lineas)

    def mostrar_tabla(self, filas):
        for elemento in self._tabla.get_children():
            self._tabla.delete(elemento)
        for valores, es_actual in filas:
            self._tabla.insert("", "end", values=valores, tags=("actual",) if es_actual else ())

    def _alternar_visible(self):
        self._entrada.configure(show="" if self._mostrar.get() else "•")

    def _notificar(self):
        if self._al_cambiar is not None:
            self._al_cambiar()
