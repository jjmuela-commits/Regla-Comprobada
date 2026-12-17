import itertools
import math
import random
import time
from dataclasses import dataclass
from typing import Callable

from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.ley_logica import LeyLogica
from reglacomprobada.modelo.nodo import Nodo
from reglacomprobada.modelo.simplificador import Simplificador

TAMANOS = (10, 100, 1000)
TIEMPO_MINIMO_MEDICION = 0.002   # se repite la operación hasta juntar al menos 2 ms
REPETICIONES_MAXIMAS = 20000
SEGUNDOS_POR_ANIO = 365.25 * 86400


def busqueda_binaria(lista_ordenada, objetivo):
    """Búsqueda binaria de un usuario por nombre. Devuelve (posición, comparaciones)."""
    izquierda, derecha = 0, len(lista_ordenada) - 1
    comparaciones = 0
    while izquierda <= derecha:
        medio = (izquierda + derecha) // 2
        comparaciones += 1
        if lista_ordenada[medio] == objetivo:
            return medio, comparaciones
        if lista_ordenada[medio] < objetivo:
            izquierda = medio + 1
        else:
            derecha = medio - 1
    return -1, comparaciones


def log10_factorial(n):
    return math.lgamma(n + 1) / math.log(10)


@dataclass(frozen=True)
class CasoComplejidad:
    orden: str
    nombre: str
    ejemplo: str
    log10_operaciones: Callable[[int], float]   # log10 de f(n), para no desbordar con 2^1000
    preparar: Callable[[int], object]
    ejecutar: Callable[[object], object]
    maximo_medible: int


@dataclass(frozen=True)
class Medicion:
    n: int
    log10_operaciones: float
    log10_segundos: float
    medido: bool               # False = estimado a partir del mayor tamaño que sí se midió

    def texto_tiempo(self):
        return formatear_log_segundos(self.log10_segundos)

    def texto_operaciones(self):
        return formatear_log_numero(self.log10_operaciones)


def formatear_log_numero(log10_valor):
    if log10_valor < 6:
        return "{:,}".format(round(10 ** log10_valor)).replace(",", ".")
    exponente = math.floor(log10_valor)
    mantisa = 10 ** (log10_valor - exponente)
    return "{:.1f}×10^{}".format(mantisa, exponente).replace(".", ",", 1)


def formatear_log_segundos(log10_segundos):
    if log10_segundos < -3:
        return "{:.1f} µs".format(10 ** (log10_segundos + 6)).replace(".", ",")
    if log10_segundos < 0:
        return "{:.2f} ms".format(10 ** (log10_segundos + 3)).replace(".", ",")
    if log10_segundos < math.log10(60):
        return "{:.2f} s".format(10 ** log10_segundos).replace(".", ",")
    if log10_segundos < math.log10(3600):
        return "{:.1f} min".format(10 ** log10_segundos / 60).replace(".", ",")
    if log10_segundos < math.log10(86400):
        return "{:.1f} h".format(10 ** log10_segundos / 3600).replace(".", ",")
    if log10_segundos < math.log10(SEGUNDOS_POR_ANIO):
        return "{:.1f} días".format(10 ** log10_segundos / 86400).replace(".", ",")
    log_anios = log10_segundos - math.log10(SEGUNDOS_POR_ANIO)
    if log_anios < 6:
        return "{:,.0f} años".format(10 ** log_anios).replace(",", ".")
    return formatear_log_numero(log_anios) + " años"


class CatalogoComplejidad:
    """Un ejemplo de cada orden de crecimiento tomado del propio programa."""

    def __init__(self):
        self._analizador = AnalizadorExpresion()
        self._simplificador = Simplificador()
        self._casos = (
            CasoComplejidad(
                "O(1)", "Constante",
                "Buscar un rol en el diccionario",
                lambda n: 0.0,
                lambda n: {"rol" + str(i): [] for i in range(n)},
                lambda roles: roles.get("rol0"),
                10 ** 6),
            CasoComplejidad(
                "O(log n)", "Logarítmica",
                "Búsqueda binaria de un usuario",
                lambda n: math.log10(max(math.log2(n), 1)),
                lambda n: (sorted("usuario" + str(i).zfill(7) for i in range(n)),
                           "usuario" + str(n - 1).zfill(7)),
                lambda datos: busqueda_binaria(datos[0], datos[1]),
                10 ** 6),
            CasoComplejidad(
                "O(n)", "Lineal",
                "Leer una regla (analizador)",
                lambda n: math.log10(n),
                lambda n: " and ".join("v" + str(i) for i in range(n)),
                lambda texto: self._analizador.analizar(texto),
                10 ** 4),
            CasoComplejidad(
                "O(n log n)", "Linearítmica",
                "Ordenar a los usuarios",
                lambda n: math.log10(max(n * math.log2(n), 1)),
                lambda n: random.Random(n).sample(range(10 ** 7), n),
                lambda lista: sorted(lista),
                10 ** 5),
            CasoComplejidad(
                "O(n²)", "Cuadrática",
                "Ley de absorción",
                lambda n: 2 * math.log10(n),
                self._preparar_absorcion,
                lambda nodo: self._simplificador.aplicar_ley(nodo, LeyLogica.ABSORCION),
                1000),
            CasoComplejidad(
                "O(2ⁿ)", "Exponencial",
                "Tabla de verdad (todas las filas)",
                lambda n: n * math.log10(2),
                lambda n: (self._analizador.analizar(" or ".join("v" + str(i) for i in range(n))), n),
                self._recorrer_tabla,
                14),
            CasoComplejidad(
                "O(n!)", "Factorial",
                "Mejor orden de preguntas",
                log10_factorial,
                lambda n: n,
                lambda n: sum(1 for _ in itertools.permutations(range(n))),
                10),
        )

    @property
    def casos(self):
        return self._casos

    def medir(self, caso, n):
        """Segundos promedio de una ejecución con tamaño n."""
        datos = caso.preparar(n)
        repeticiones = 0
        inicio = time.perf_counter()
        transcurrido = 0.0
        while transcurrido < TIEMPO_MINIMO_MEDICION and repeticiones < REPETICIONES_MAXIMAS:
            caso.ejecutar(datos)
            repeticiones += 1
            transcurrido = time.perf_counter() - inicio
        return max(transcurrido / repeticiones, 1e-9)

    def tabla(self, caso, tamanos=TAMANOS):
        """Mide los tamaños posibles. Los que tardarían demasiado se estiman con
        t(n) ≈ t(m) · f(n) / f(m), donde m es el mayor tamaño que sí se puede medir."""
        mediciones = []
        referencia = None
        for n in tamanos:
            log_ops = caso.log10_operaciones(n)
            if n <= caso.maximo_medible:
                medicion = Medicion(n, log_ops, math.log10(self.medir(caso, n)), True)
            else:
                if referencia is None or referencia.n != caso.maximo_medible:
                    m = caso.maximo_medible
                    referencia = Medicion(m, caso.log10_operaciones(m),
                                          math.log10(self.medir(caso, m)), True)
                log_segundos = referencia.log10_segundos + (log_ops - referencia.log10_operaciones)
                medicion = Medicion(n, log_ops, log_segundos, False)
            mediciones.append(medicion)
        return mediciones

    def _preparar_absorcion(self, n):
        terminos = [Nodo.conjuncion([Nodo.variable("x" + str(i)), Nodo.variable("y" + str(i))])
                    for i in range(n)]
        return Nodo.disyuncion(terminos)

    def _recorrer_tabla(self, datos):
        regla, n = datos
        nombres = ["v" + str(i) for i in range(n)]
        verdaderas = 0
        for valores in itertools.product((True, False), repeat=n):
            if regla.evaluar(dict(zip(nombres, valores))):
                verdaderas += 1
        return verdaderas
