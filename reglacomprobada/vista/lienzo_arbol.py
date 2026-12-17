import tkinter as tk
from tkinter import ttk

from reglacomprobada.vista import colores

RADIO = 17
SEPARACION_X = 46
SEPARACION_Y = 58
MARGEN = 30


class LienzoArbol(ttk.Frame):
    """Lienzo con barras de desplazamiento que dibuja un árbol cualquiera.

    Recibe la raíz y tres funciones: hijos(nodo) -> [(hijo, etiqueta_arista)],
    etiqueta(nodo) -> texto y relleno(nodo) -> color. Las hojas se reparten de izquierda
    a derecha y cada padre queda centrado sobre sus hijos.
    """

    def __init__(self, contenedor, ancho=480, alto=300):
        super().__init__(contenedor)
        self._lienzo = tk.Canvas(self, width=ancho, height=alto, bg=colores.BLANCO,
                                 highlightthickness=1, highlightbackground=colores.BORDE)
        barra_x = ttk.Scrollbar(self, orient="horizontal", command=self._lienzo.xview)
        barra_y = ttk.Scrollbar(self, orient="vertical", command=self._lienzo.yview)
        self._lienzo.configure(xscrollcommand=barra_x.set, yscrollcommand=barra_y.set)
        self._lienzo.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self._ancho = ancho

    @property
    def lienzo(self):
        return self._lienzo

    def limpiar(self, mensaje=""):
        self._lienzo.delete("all")
        if mensaje:
            self._lienzo.create_text(self._ancho // 2, 40, text=mensaje, width=self._ancho - 40,
                                     font=("Segoe UI", 11), fill=colores.TEXTO)
        self._lienzo.configure(scrollregion=(0, 0, self._ancho, 100))

    def dibujar(self, raiz, hijos, etiqueta, relleno):
        self._lienzo.delete("all")
        posiciones = {}
        contador = [0]

        def ubicar(nodo, profundidad):
            descendientes = hijos(nodo)
            if not descendientes:
                x = contador[0]
                contador[0] += 1
            else:
                xs = [ubicar(hijo, profundidad + 1) for hijo, _ in descendientes]
                x = (xs[0] + xs[-1]) / 2
            posiciones[id(nodo)] = (x, profundidad)
            return x

        ubicar(raiz, 0)
        ancho_contenido = MARGEN * 2 + max(contador[0] - 1, 0) * SEPARACION_X
        desplazamiento = max((self._ancho - ancho_contenido) / 2, 0)

        def coordenadas(nodo):
            x, profundidad = posiciones[id(nodo)]
            return (desplazamiento + MARGEN + x * SEPARACION_X,
                    MARGEN + profundidad * SEPARACION_Y)

        def trazar(nodo):
            x1, y1 = coordenadas(nodo)
            for hijo, texto in hijos(nodo):
                x2, y2 = coordenadas(hijo)
                self._lienzo.create_line(x1, y1 + RADIO, x2, y2 - RADIO, fill=colores.BORDE, width=2)
                if texto:
                    self._lienzo.create_text((x1 + x2) / 2 + (8 if x2 >= x1 else -8),
                                             (y1 + y2) / 2, text=texto,
                                             font=("Segoe UI", 9, "bold"), fill=colores.TEXTO)
                trazar(hijo)
            self._lienzo.create_oval(x1 - RADIO, y1 - RADIO, x1 + RADIO, y1 + RADIO,
                                     fill=relleno(nodo), outline=colores.FOCO_BASE, width=1)
            self._lienzo.create_text(x1, y1, text=etiqueta(nodo),
                                     font=("Segoe UI", 10, "bold"), fill=colores.TEXTO)

        trazar(raiz)
        caja = self._lienzo.bbox("all")
        if caja:
            self._lienzo.configure(scrollregion=(0, 0, max(caja[2] + MARGEN, self._ancho),
                                                 caja[3] + MARGEN))


class LienzoGrafo(tk.Canvas):
    """Dibuja el grafo dirigido de herencia de roles por niveles (los que heredan, arriba)."""

    def __init__(self, contenedor, ancho=380, alto=230):
        super().__init__(contenedor, width=ancho, height=alto, bg=colores.BLANCO,
                         highlightthickness=1, highlightbackground=colores.BORDE)
        self._ancho = ancho
        self._alto = alto
        self._grafo = None
        self.bind("<Configure>", self._al_redimensionar)

    def _al_redimensionar(self, evento):
        self._ancho = evento.width
        self._alto = evento.height
        if self._grafo is not None:
            self.dibujar(self._grafo)

    def limpiar(self, mensaje=""):
        self._grafo = None
        self.delete("all")
        if mensaje:
            self.create_text(self._ancho // 2, self._alto // 2, text=mensaje, width=self._ancho - 30,
                             font=("Segoe UI", 10), fill=colores.TEXTO)

    def dibujar(self, grafo):
        self._grafo = grafo
        self.delete("all")
        niveles = grafo.niveles()
        maximo = max(niveles.values()) if niveles else 0
        por_nivel = {}
        for rol in grafo.vertices:
            por_nivel.setdefault(niveles[rol], []).append(rol)
        posiciones = {}
        arriba = 42
        alto_util = max(self._alto - arriba - 22, 40)
        for nivel, roles in por_nivel.items():
            y = arriba + (maximo - nivel) * (alto_util / max(maximo, 1))
            for indice, rol in enumerate(roles):
                x = self._ancho * (indice + 1) / (len(roles) + 1)
                posiciones[rol] = (x, y)
        for origen, destino in grafo.aristas():
            x1, y1 = posiciones[origen]
            x2, y2 = posiciones[destino]
            self.create_line(x1, y1 + 14, x2, y2 - 14, arrow="last", width=2, fill=colores.FOCO_BASE)
        for rol, (x, y) in posiciones.items():
            ancho = max(len(rol) * 4 + 14, 34)
            self.create_rectangle(x - ancho, y - 13, x + ancho, y + 13, fill=colores.PRIMARIO_CLARO,
                                  outline=colores.PRIMARIO)
            self.create_text(x, y, text=rol, font=("Segoe UI", 10, "bold"), fill=colores.TEXTO)
        self.create_text(8, 12, anchor="w", font=("Segoe UI", 9),
                         fill=colores.TEXTO, text="A → B: A hereda los permisos de B")
