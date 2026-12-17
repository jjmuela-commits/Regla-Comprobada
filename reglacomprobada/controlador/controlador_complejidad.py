from reglacomprobada.modelo.complejidad.casos_complejidad import CatalogoComplejidad
from reglacomprobada.vista import colores

N_GRAFICA = 30
Y_MAXIMO_GRAFICA = 18


class ControladorComplejidad:

    def __init__(self, pestana):
        self._pestana = pestana
        self._catalogo = CatalogoComplejidad()

    def iniciar(self):
        self._pestana.conectar(self.medir)
        filas = [((caso.orden, caso.ejemplo, "—", "—", "—"), False)
                 for caso in self._catalogo.casos]
        self._pestana.mostrar_filas(filas)
        self._pestana.mostrar_nota("Pulsa «Medir tiempos» (tarda unos segundos). Pasa el mouse por la gráfica.")
        series = []
        for indice, caso in enumerate(self._catalogo.casos):
            valores = [caso.log10_operaciones(n) for n in range(1, N_GRAFICA + 1)]
            series.append((caso.orden, colores.SERIES[indice], valores))
        self._pestana.grafica.dibujar(series, N_GRAFICA, Y_MAXIMO_GRAFICA)

    def medir(self):
        self._pestana.mostrar_estado("Midiendo…")
        filas = []
        for caso in self._catalogo.casos:
            celdas = []
            inviable = False
            for medicion in self._catalogo.tabla(caso):
                prefijo = "" if medicion.medido else "≈ "
                celdas.append(prefijo + medicion.texto_tiempo())
                if not medicion.medido:
                    inviable = True
            filas.append(((caso.orden, caso.ejemplo) + tuple(celdas), inviable))
            self._pestana.mostrar_filas(filas)
            self._pestana.mostrar_estado("Midiendo… " + caso.orden)
        self._pestana.mostrar_estado("Listo · amarillo = estimado")
        self._pestana.mostrar_nota(
            "De n = 100 a 1000: O(n) tarda ×10, O(n²) ×100, O(2ⁿ) y O(n!) se vuelven imposibles. "
            "Por eso la tabla de verdad llega hasta 8 variables.")
