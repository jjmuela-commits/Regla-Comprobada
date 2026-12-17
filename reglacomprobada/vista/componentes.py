"""Piezas visuales reutilizables: tarjetas de veredicto, chips, medidor y secciones plegables.

La idea es que cada pestaña muestre primero un resultado que se entienda de un vistazo
(ícono + color + pocas palabras) y deje los detalles para quien los pida.
"""
import tkinter as tk
from tkinter import ttk

from reglacomprobada.vista import colores

FUENTE = "Segoe UI"
FUENTE_MONO = "Consolas"

ESTILOS_TARJETA = {
    "bien": ("✔", colores.VERDE, colores.VERDE_FONDO),
    "mal": ("✘", colores.ROJO, colores.ROJO_FONDO),
    "aviso": ("!", colores.AMBAR, colores.AMARILLO_FONDO),
    "info": ("i", colores.AZUL, colores.AZUL_FONDO),
    "neutro": ("•", colores.TEXTO_SECUNDARIO, colores.BLANCO),
}


def fuente(tamano=10, peso="normal"):
    return (FUENTE, tamano, peso)


def fuente_mono(tamano=10, peso="normal"):
    return (FUENTE_MONO, tamano, peso)


def pista(contenedor, texto):
    """Una sola línea de ayuda, en gris, arriba de cada pestaña."""
    etiqueta = tk.Label(contenedor, text=texto, bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                        font=fuente(10), anchor="w", justify="left")
    etiqueta.pack(fill="x", padx=14, pady=(10, 6))
    return etiqueta


def titulo_seccion(contenedor, texto):
    return tk.Label(contenedor, text=texto.upper(), bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                    font=fuente(8, "bold"), anchor="w")


class Tarjeta(tk.Frame):
    """Resultado de un vistazo: ícono grande, título corto y una línea de detalle."""

    def __init__(self, contenedor, ancho_texto=420):
        super().__init__(contenedor, bg=colores.BLANCO, highlightthickness=1,
                         highlightbackground=colores.BORDE)
        self._icono = tk.Label(self, text="", font=fuente(20, "bold"), width=2, bg=colores.BLANCO)
        self._icono.grid(row=0, column=0, rowspan=2, padx=(10, 6), pady=8, sticky="n")
        self._titulo = tk.Label(self, text="", font=fuente(13, "bold"), bg=colores.BLANCO,
                                fg=colores.TEXTO, anchor="w", justify="left", wraplength=ancho_texto)
        self._titulo.grid(row=0, column=1, sticky="w", padx=(0, 12), pady=(8, 0))
        self._detalle = tk.Label(self, text="", font=fuente(10), bg=colores.BLANCO,
                                 fg=colores.TEXTO_SECUNDARIO, anchor="w", justify="left",
                                 wraplength=ancho_texto)
        self._detalle.grid(row=1, column=1, sticky="w", padx=(0, 12), pady=(0, 8))
        self.columnconfigure(1, weight=1)
        self.mostrar("neutro", "")

    def mostrar(self, estado, titulo, detalle=""):
        icono, color, fondo = ESTILOS_TARJETA[estado]
        for elemento in (self, self._icono, self._titulo, self._detalle):
            elemento.configure(bg=fondo)
        self.configure(highlightbackground=color if estado != "neutro" else colores.BORDE)
        self._icono.configure(text=icono if titulo else "", fg=color)
        self._titulo.configure(text=titulo, fg=color if estado != "neutro" else colores.TEXTO)
        self._detalle.configure(text=detalle)
        if detalle:
            self._detalle.grid()
        else:
            self._detalle.grid_remove()


class Cifra(tk.Frame):
    """Número grande con una etiqueta pequeña debajo (para resúmenes)."""

    def __init__(self, contenedor, etiqueta):
        super().__init__(contenedor, bg=colores.BLANCO, highlightthickness=1,
                         highlightbackground=colores.BORDE)
        self._valor = tk.Label(self, text="—", font=fuente(14, "bold"), bg=colores.BLANCO,
                               fg=colores.TEXTO)
        self._valor.pack(anchor="w", padx=12, pady=(8, 0))
        self._etiqueta = tk.Label(self, text=etiqueta, font=fuente(9), bg=colores.BLANCO,
                                  fg=colores.TEXTO_SECUNDARIO, justify="left", anchor="w")
        self._etiqueta.pack(anchor="w", padx=12, pady=(0, 8))

    def mostrar(self, valor, etiqueta=None, color=None):
        self._valor.configure(text=valor, fg=color or colores.TEXTO)
        if etiqueta is not None:
            self._etiqueta.configure(text=etiqueta)


class FilaChips(tk.Frame):
    """Muestra una lista de fichas (por ejemplo, la notación polaca) como cajitas."""

    def __init__(self, contenedor, nombre, ancho_nombre=13):
        super().__init__(contenedor, bg=colores.FONDO)
        tk.Label(self, text=nombre, font=fuente(9, "bold"), bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                 width=ancho_nombre, anchor="w").pack(side="left")
        self._caja = tk.Frame(self, bg=colores.FONDO)
        self._caja.pack(side="left", fill="x", expand=True)

    MAXIMO_FICHAS = 16

    def mostrar(self, fichas, operadores=()):
        for elemento in self._caja.winfo_children():
            elemento.destroy()
        if len(fichas) > self.MAXIMO_FICHAS:
            # Reglas largas: las cajitas no caben, se muestra el texto en una línea que se ajusta.
            tk.Label(self._caja, text=" ".join(fichas), font=fuente_mono(10), bg=colores.FONDO,
                     fg=colores.TEXTO, anchor="w", justify="left", wraplength=400).pack(
                fill="x", pady=2)
            return
        for ficha in fichas:
            es_operador = ficha in operadores
            tk.Label(self._caja, text=ficha, font=fuente_mono(10, "bold"),
                     bg=colores.PRIMARIO_CLARO if es_operador else colores.BLANCO,
                     fg=colores.TEXTO, padx=5, pady=1, highlightthickness=1,
                     highlightbackground=colores.BORDE).pack(side="left", padx=1, pady=2)


class Medidor(tk.Canvas):
    """Barra de fuerza de 4 segmentos (débil, media, fuerte, muy fuerte)."""

    NIVELES = (("Débil", colores.ROJO), ("Media", colores.AMBAR),
               ("Fuerte", colores.VERDE_CLARO), ("Muy fuerte", colores.VERDE))

    def __init__(self, contenedor, ancho=330):
        super().__init__(contenedor, width=ancho, height=34, bg=colores.FONDO, highlightthickness=0)
        self._ancho = ancho
        self.mostrar(-1)

    def mostrar(self, nivel):
        self.delete("all")
        hueco = 4
        segmento = (self._ancho - hueco * 3) / 4
        for indice in range(4):
            x = indice * (segmento + hueco)
            color = self.NIVELES[nivel][1] if indice <= nivel else colores.REJILLA
            self.create_rectangle(x, 4, x + segmento, 14, fill=color, outline="")
        if nivel >= 0:
            nombre, color = self.NIVELES[nivel]
            self.create_text(0, 26, text=nombre, anchor="w", font=fuente(9, "bold"), fill=color)


class Plegable(tk.Frame):
    """Sección que se abre y se cierra: los detalles quedan ocultos hasta que se piden."""

    def __init__(self, contenedor, texto, abierto=False):
        super().__init__(contenedor, bg=colores.FONDO)
        self._texto = texto
        self._abierto = abierto
        self._boton = tk.Label(self, text="", font=fuente(9, "bold"), bg=colores.FONDO,
                               fg=colores.PRIMARIO, cursor="hand2", anchor="w")
        self._boton.pack(fill="x")
        self._boton.bind("<Button-1>", lambda evento: self.alternar())
        self.cuerpo = tk.Frame(self, bg=colores.FONDO)
        self._actualizar()

    def alternar(self):
        self._abierto = not self._abierto
        self._actualizar()

    def _actualizar(self):
        flecha = "▾ " if self._abierto else "▸ "
        self._boton.configure(text=flecha + self._texto)
        if self._abierto:
            self.cuerpo.pack(fill="both", expand=True, pady=(4, 0))
        else:
            self.cuerpo.pack_forget()


def texto_solo_lectura(contenedor, alto=6, mono=False):
    caja = tk.Text(contenedor, height=alto, wrap="word", relief="flat", bg=colores.BLANCO,
                   fg=colores.TEXTO, padx=8, pady=6, font=fuente_mono(10) if mono else fuente(10),
                   highlightthickness=1, highlightbackground=colores.BORDE, state="disabled")
    caja.tag_configure("titulo", font=fuente(10, "bold"), foreground=colores.PRIMARIO)
    caja.tag_configure("mono", font=fuente_mono(10))
    caja.tag_configure("gris", foreground=colores.TEXTO_SECUNDARIO)
    return caja


def escribir(caja, lineas):
    caja.configure(state="normal")
    caja.delete("1.0", "end")
    for texto, etiqueta in lineas:
        caja.insert("end", texto + "\n", etiqueta)
    caja.configure(state="disabled")
