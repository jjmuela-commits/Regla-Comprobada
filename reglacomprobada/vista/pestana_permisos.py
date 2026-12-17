import tkinter as tk
from tkinter import filedialog, ttk

from reglacomprobada.vista import colores
from reglacomprobada.vista.componentes import (
    Cifra, Plegable, Tarjeta, escribir, fuente, fuente_mono, pista, texto_solo_lectura,
    titulo_seccion)
from reglacomprobada.vista.lienzo_arbol import LienzoGrafo

# estado de una celda -> (relleno, símbolo, texto de la leyenda)
CELDAS = {
    "gana": (colores.CELDA_GANA, "+", "gana el permiso"),
    "pierde": (colores.CELDA_PIERDE, "−", "pierde el permiso"),
    "tiene": (colores.CELDA_TIENE, "✔", "lo tiene (sin cambio)"),
    "nada": (colores.CELDA_NADA, "", "no lo tiene"),
}
ANCHO_NOMBRE = 90
ANCHO_CELDA = 104
ALTO_CELDA = 28
ALTO_CABECERA = 38


class MatrizPermisos(tk.Canvas):
    """Usuarios (filas) × acciones (columnas). El color dice qué cambia con la política nueva."""

    def __init__(self, contenedor):
        super().__init__(contenedor, bg=colores.FONDO, highlightthickness=0, height=260)

    def dibujar(self, usuarios, acciones, celdas):
        self.delete("all")
        for columna, accion in enumerate(acciones):
            x = ANCHO_NOMBRE + columna * ANCHO_CELDA + ANCHO_CELDA / 2
            self.create_text(x, ALTO_CABECERA / 2, text=accion.replace("_", " "),
                             font=fuente(9, "bold"), fill=colores.TEXTO_SECUNDARIO,
                             width=ANCHO_CELDA - 6)
        for fila, usuario in enumerate(usuarios):
            y = ALTO_CABECERA + fila * ALTO_CELDA
            self.create_text(4, y + ALTO_CELDA / 2, text=usuario, anchor="w",
                             font=fuente(10), fill=colores.TEXTO)
            for columna, accion in enumerate(acciones):
                estado = celdas[(usuario, accion)]
                relleno, simbolo, _ = CELDAS[estado]
                x = ANCHO_NOMBRE + columna * ANCHO_CELDA
                self.create_rectangle(x + 2, y + 2, x + ANCHO_CELDA - 2, y + ALTO_CELDA - 2,
                                      fill=relleno, outline="")
                if simbolo:
                    self.create_text(x + ANCHO_CELDA / 2, y + ALTO_CELDA / 2, text=simbolo,
                                     font=fuente(11, "bold"), fill=colores.TEXTO)
        alto = ALTO_CABECERA + len(usuarios) * ALTO_CELDA + 4
        self.configure(height=alto, width=ANCHO_NOMBRE + len(acciones) * ANCHO_CELDA + 4)


class PestanaPermisos(ttk.Frame):
    """Compara dos versiones de la política de permisos de un sistema real."""

    def __init__(self, contenedor):
        super().__init__(contenedor)
        self._al_cargar = None
        self._al_comparar = None
        self._al_exportar = None
        self._nombre_anterior = tk.StringVar(value="(sin cargar)")
        self._nombre_nueva = tk.StringVar(value="(sin cargar)")
        self._accion_exportar = tk.StringVar()
        self._construir()

    def conectar(self, cargar, comparar, exportar):
        self._al_cargar = cargar
        self._al_comparar = comparar
        self._al_exportar = exportar

    # ------------------------------------------------------------------ construcción
    def _construir(self):
        pista(self, "¿Qué cambia si publico la política nueva? "
                    "Cada celda es un usuario y una acción.")
        archivos = ttk.Frame(self)
        archivos.pack(fill="x", padx=14)
        for columna, (titulo, variable, cual) in enumerate(
                (("ANTES", self._nombre_anterior, "anterior"),
                 ("DESPUÉS", self._nombre_nueva, "nueva"))):
            caja = tk.Frame(archivos, bg=colores.BLANCO, highlightthickness=1,
                            highlightbackground=colores.BORDE)
            caja.grid(row=0, column=columna * 2, sticky="ew")
            tk.Label(caja, text=titulo, font=fuente(8, "bold"), bg=colores.BLANCO,
                     fg=colores.TEXTO_SECUNDARIO).pack(side="left", padx=(10, 6), pady=6)
            tk.Label(caja, textvariable=variable, font=fuente(10, "bold"), bg=colores.BLANCO,
                     fg=colores.TEXTO).pack(side="left")
            ttk.Button(caja, text="Cambiar…",
                       command=lambda c=cual: self._elegir_archivo(c)).pack(side="right", padx=6)
            if columna == 0:
                tk.Label(archivos, text="→", font=fuente(16, "bold"), bg=colores.FONDO,
                         fg=colores.TEXTO_SECUNDARIO).grid(row=0, column=1, padx=10)
        ttk.Button(archivos, text="Comparar", style="Accion.TButton",
                   command=self._notificar_comparar).grid(row=0, column=3, padx=(12, 0))
        archivos.columnconfigure(0, weight=1)
        archivos.columnconfigure(2, weight=1)

        resumen = ttk.Frame(self)
        resumen.pack(fill="x", padx=14, pady=(10, 0))
        self._tarjeta = Tarjeta(resumen, ancho_texto=430)
        self._tarjeta.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self._cifra_ganan = Cifra(resumen, "permisos ganados")
        self._cifra_ganan.pack(side="left", fill="y", padx=(0, 8))
        self._cifra_pierden = Cifra(resumen, "permisos perdidos")
        self._cifra_pierden.pack(side="left", fill="y", padx=(0, 8))
        self._cifra_reglas = Cifra(resumen, "reglas que cambian")
        self._cifra_reglas.pack(side="left", fill="y")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=10)
        izquierda = ttk.Frame(cuerpo)
        izquierda.pack(side="left", fill="both", expand=True)
        titulo_seccion(izquierda, "Usuarios × acciones").pack(fill="x")
        self._matriz = MatrizPermisos(izquierda)
        self._matriz.pack(anchor="w", pady=(4, 4))
        leyenda = tk.Frame(izquierda, bg=colores.FONDO)
        leyenda.pack(anchor="w")
        for relleno, simbolo, texto in CELDAS.values():
            tk.Label(leyenda, text=simbolo or " ", bg=relleno, width=2, font=fuente(9, "bold"),
                     highlightthickness=1, highlightbackground=colores.BORDE).pack(side="left")
            tk.Label(leyenda, text=texto, bg=colores.FONDO, fg=colores.TEXTO_SECUNDARIO,
                     font=fuente(9)).pack(side="left", padx=(4, 12))

        self._plegable_reglas = Plegable(izquierda, "Ver la regla de cada acción (antes / después)")
        self._plegable_reglas.pack(fill="both", expand=True, pady=(10, 0))
        self._detalle = texto_solo_lectura(self._plegable_reglas.cuerpo, alto=7)
        self._detalle.tag_configure("mal", foreground=colores.ROJO)
        self._detalle.tag_configure("bien", foreground=colores.VERDE)
        self._detalle.pack(fill="both", expand=True)

        derecha = ttk.Frame(cuerpo)
        derecha.pack(side="left", fill="both", padx=(14, 0))
        titulo_seccion(derecha, "Herencia de roles").pack(fill="x")
        self._grafo = LienzoGrafo(derecha, ancho=300, alto=200)
        self._grafo.pack(fill="x", pady=(4, 0))
        self._plegable_codigo = Plegable(derecha, "Exportar una regla a Python o SQL")
        self._plegable_codigo.pack(fill="both", expand=True, pady=(10, 0))
        fila = ttk.Frame(self._plegable_codigo.cuerpo)
        fila.pack(fill="x", pady=(0, 4))
        self._combo_acciones = ttk.Combobox(fila, textvariable=self._accion_exportar,
                                            state="readonly", width=16)
        self._combo_acciones.pack(side="left")
        ttk.Button(fila, text="Python", command=lambda: self._notificar_exportar("python")).pack(
            side="left", padx=4)
        ttk.Button(fila, text="SQL", command=lambda: self._notificar_exportar("sql")).pack(side="left")
        ttk.Button(fila, text="Copiar", command=self._copiar).pack(side="left", padx=4)
        self._codigo = tk.Text(self._plegable_codigo.cuerpo, height=6, width=38, wrap="none",
                               font=fuente_mono(9), bg=colores.BLANCO, fg=colores.TEXTO,
                               relief="flat", highlightthickness=1,
                               highlightbackground=colores.BORDE)
        self._codigo.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ API para el controlador
    def mostrar_nombres(self, anterior, nueva):
        self._nombre_anterior.set(anterior)
        self._nombre_nueva.set(nueva)

    def mostrar_resumen(self, estado, titulo, detalle, ganan, pierden, reglas):
        self._tarjeta.mostrar(estado, titulo, detalle)
        self._cifra_ganan.mostrar(str(ganan), color=colores.ROJO if ganan else None)
        self._cifra_pierden.mostrar(str(pierden), color=colores.AMBAR if pierden else None)
        self._cifra_reglas.mostrar(str(reglas))

    def mostrar_matriz(self, usuarios, acciones, celdas):
        self._matriz.dibujar(usuarios, acciones, celdas)

    def mostrar_detalle(self, lineas):
        escribir(self._detalle, lineas)

    def mostrar_grafo(self, grafo):
        self._grafo.dibujar(grafo)

    def limpiar_grafo(self, mensaje):
        self._grafo.limpiar(mensaje)

    def poblar_acciones(self, acciones):
        self._combo_acciones["values"] = list(acciones)
        if acciones:
            self._combo_acciones.current(0)

    def obtener_accion_exportar(self):
        return self._accion_exportar.get()

    def mostrar_codigo(self, texto):
        self._codigo.delete("1.0", "end")
        self._codigo.insert("1.0", texto)

    # ------------------------------------------------------------------ eventos
    def _copiar(self):
        self.clipboard_clear()
        self.clipboard_append(self._codigo.get("1.0", "end").strip())

    def _elegir_archivo(self, cual):
        ruta = filedialog.askopenfilename(
            parent=self, title="Elegir política " + cual,
            filetypes=[("Política JSON", "*.json"), ("Todos los archivos", "*.*")])
        if ruta and self._al_cargar is not None:
            self._al_cargar(cual, ruta)

    def _notificar_comparar(self):
        if self._al_comparar is not None:
            self._al_comparar()

    def _notificar_exportar(self, formato):
        if self._al_exportar is not None:
            self._al_exportar(formato)
