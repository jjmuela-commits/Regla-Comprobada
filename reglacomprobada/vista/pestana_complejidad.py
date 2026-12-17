import tkinter as tk
from tkinter import ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import pista

ANCHO_GRAFICA = 360
ALTO_GRAFICA = 330
IZQ, DER, ARR, ABA = 52, 16, 52, 36


class GraficaCrecimiento(tk.Canvas):
    """Gráfica de log10 f(n) contra n, una línea por orden de crecimiento, con cursor."""

    def __init__(self, contenedor):
        super().__init__(contenedor, width=ANCHO_GRAFICA, height=ALTO_GRAFICA, bg=colores.BLANCO,
                         highlightthickness=1, highlightbackground=colores.BORDE)
        self._series = []
        self._n_max = 1
        self._y_max = 1
        self.bind("<Motion>", self._al_mover)
        self.bind("<Leave>", lambda evento: self.delete("cursor"))

    def dibujar(self, series, n_max, y_max):
        """series: lista de (nombre, color, [log10 f(1), ..., log10 f(n_max)])."""
        self._series = series
        self._n_max = n_max
        self._y_max = y_max
        self.delete("all")
        for valor in range(0, y_max + 1, 3):
            y = self._y(valor)
            self.create_line(IZQ, y, ANCHO_GRAFICA - DER, y, fill=colores.REJILLA)
            self.create_text(IZQ - 6, y, text="10^" + str(valor), anchor="e",
                             font=("Segoe UI", 8), fill=colores.TEXTO_SECUNDARIO)
        for n in range(5, n_max + 1, 5):
            self.create_text(self._x(n), ALTO_GRAFICA - ABA + 12, text=str(n),
                             font=("Segoe UI", 8), fill=colores.TEXTO_SECUNDARIO)
        self.create_line(IZQ, ALTO_GRAFICA - ABA, ANCHO_GRAFICA - DER, ALTO_GRAFICA - ABA,
                         fill=colores.BORDE)
        self.create_text(ANCHO_GRAFICA - DER, ALTO_GRAFICA - 8, anchor="e", text="tamaño n",
                         font=("Segoe UI", 9), fill=colores.TEXTO_SECUNDARIO)
        self.create_text(IZQ, 12, anchor="w", text="Operaciones f(n), escala logarítmica",
                         font=("Segoe UI", 9, "bold"), fill=colores.TEXTO)
        # Leyenda en filas sobre el área de la gráfica (texto en tinta normal, color en la marca).
        x = IZQ
        y_leyenda = 26
        for nombre, color, _ in series:
            ancho = 18 + len(nombre) * 6
            if x + ancho > ANCHO_GRAFICA - DER:
                x = IZQ
                y_leyenda += 12
            self.create_rectangle(x, y_leyenda - 4, x + 10, y_leyenda + 4, fill=color, outline="")
            self.create_text(x + 14, y_leyenda, text=nombre, anchor="w", font=("Segoe UI", 8),
                             fill=colores.TEXTO)
            x += ancho
        for nombre, color, valores in series:
            puntos = []
            for n, valor in enumerate(valores, start=1):
                if valor > y_max:
                    # La línea sale del área: se corta en el borde superior.
                    puntos.extend([self._x(n), self._y(y_max)])
                    break
                puntos.extend([self._x(n), self._y(valor)])
            if len(puntos) >= 4:
                self.create_line(*puntos, fill=color, width=2)

    def _x(self, n):
        return IZQ + (n - 1) * (ANCHO_GRAFICA - IZQ - DER) / max(self._n_max - 1, 1)

    def _y(self, valor):
        return ALTO_GRAFICA - ABA - valor * (ALTO_GRAFICA - ABA - ARR) / self._y_max

    def _al_mover(self, evento):
        self.delete("cursor")
        if not self._series:
            return
        ancho = ANCHO_GRAFICA - IZQ - DER
        n = round((evento.x - IZQ) / ancho * (self._n_max - 1)) + 1
        if n < 1 or n > self._n_max:
            return
        x = self._x(n)
        self.create_line(x, ARR, x, ALTO_GRAFICA - ABA, fill=colores.BORDE, dash=(3, 3), tags="cursor")
        lineas = ["n = " + str(n)]
        for nombre, _, valores in self._series:
            lineas.append(nombre + ": " + _formatear(valores[n - 1]))
        caja_x = x + 10 if x < ANCHO_GRAFICA / 2 else x - 160
        self.create_rectangle(caja_x, ARR + 4, caja_x + 150, ARR + 10 + 14 * len(lineas),
                              fill=colores.BLANCO, outline=colores.BORDE, tags="cursor")
        self.create_text(caja_x + 6, ARR + 8, anchor="nw", text="\n".join(lineas),
                         font=("Segoe UI", 8), fill=colores.TEXTO, tags="cursor")


def _formatear(log10_valor):
    if log10_valor < 6:
        return "{:,}".format(round(10 ** log10_valor)).replace(",", ".")
    return "10^{:.1f}".format(log10_valor).replace(".", ",")


class PestanaComplejidad(ttk.Frame):
    """Pestaña 8: notación O grande con ejemplos tomados del propio programa."""

    def __init__(self, contenedor):
        super().__init__(contenedor)
        self._al_medir = None
        self._construir()

    def conectar(self, medir):
        self._al_medir = medir

    def _construir(self):
        pista(self, "¿Cuánto tarda cada parte del programa si n crece? "
                    "≈ = estimado (medirlo tardaría demasiado).")
        fila = ttk.Frame(self)
        fila.pack(fill="x", padx=14)
        ttk.Button(fila, text="Medir tiempos", style="Accion.TButton",
                   command=self._notificar).pack(side="left")
        self._estado = tk.Label(fila, text="", bg=colores.FONDO, fg=colores.TEXTO,
                                font=("Segoe UI", 10))
        self._estado.pack(side="left", padx=10)
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=10)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.rowconfigure(0, weight=1)
        marco_tabla = ttk.Frame(cuerpo)
        marco_tabla.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        columnas = ("orden", "ejemplo", "n10", "n100", "n1000")
        self._tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings", height=9)
        for columna, texto, ancho, ancla in zip(
                columnas, ("Orden", "Dónde está en el programa", "n = 10", "n = 100", "n = 1000"),
                (85, 215, 90, 160, 165), ("center", "w", "center", "center", "center")):
            self._tabla.heading(columna, text=texto)
            self._tabla.column(columna, width=ancho, minwidth=ancho, anchor=ancla, stretch=columna == "ejemplo")
        self._tabla.tag_configure("inviable", background=colores.AMARILLO_FONDO)
        self._tabla.pack(fill="both", expand=True)
        self._nota = tk.Label(marco_tabla, text="", bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO, justify="left",
                              wraplength=640, font=("Segoe UI", 9))
        self._nota.pack(anchor="w", pady=6)
        self._grafica = GraficaCrecimiento(cuerpo)
        self._grafica.grid(row=0, column=1, sticky="n")

    @property
    def grafica(self):
        return self._grafica

    def mostrar_filas(self, filas):
        for elemento in self._tabla.get_children():
            self._tabla.delete(elemento)
        for valores, inviable in filas:
            self._tabla.insert("", "end", values=valores, tags=("inviable",) if inviable else ())

    def mostrar_nota(self, texto):
        self._nota.configure(text=texto)

    def mostrar_estado(self, texto):
        self._estado.configure(text=texto)
        self.update_idletasks()

    def _notificar(self):
        if self._al_medir is not None:
            self._al_medir()
