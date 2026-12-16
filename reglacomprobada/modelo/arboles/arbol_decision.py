import itertools
import math

from reglacomprobada.modelo.excepciones import ExpresionInvalidaError

MAXIMO_VARIABLES_ORDEN = 6     # 6! = 720 órdenes; con 7 ya serían 5040
MAXIMO_VARIABLES_ARBOL = 8


class NodoDecision:
    """Nodo de un árbol de decisión: pregunta por una variable y sigue la rama V o F.
    Las hojas guardan la decisión final (permitir = V, negar = F)."""

    def __init__(self, variable=None, si_verdadero=None, si_falso=None, valor=None):
        self.variable = variable
        self.si_verdadero = si_verdadero
        self.si_falso = si_falso
        self.valor = valor
        if self.es_hoja():
            self.clave = "V" if valor else "F"
        else:
            self.clave = variable + "?(" + si_verdadero.clave + "," + si_falso.clave + ")"

    def es_hoja(self):
        return self.variable is None

    def contar_preguntas(self):
        if self.es_hoja():
            return 0
        return 1 + self.si_verdadero.contar_preguntas() + self.si_falso.contar_preguntas()

    def contar_hojas(self):
        if self.es_hoja():
            return 1
        return self.si_verdadero.contar_hojas() + self.si_falso.contar_hojas()

    def profundidad(self):
        if self.es_hoja():
            return 0
        return 1 + max(self.si_verdadero.profundidad(), self.si_falso.profundidad())

    def decidir(self, asignacion):
        nodo = self
        while not nodo.es_hoja():
            nodo = nodo.si_verdadero if asignacion.get(nodo.variable, False) else nodo.si_falso
        return nodo.valor


class ResultadoOrden:

    def __init__(self, arbol, orden, ordenes_probados, peor_tamano, exhaustivo):
        self.arbol = arbol
        self.orden = tuple(orden)
        self.ordenes_probados = ordenes_probados
        self.peor_tamano = peor_tamano
        self.exhaustivo = exhaustivo


class ConstructorArbolDecision:
    """Construye el árbol de decisión de una regla preguntando las variables en un orden.

    Si las dos ramas de una pregunta llevan a lo mismo, la pregunta sobra y se elimina
    (árbol de decisión reducido). El tamaño del árbol depende del orden de las preguntas;
    para hallar el mejor se prueban los n! órdenes posibles (permutaciones), por eso este
    paso es O(n! · 2^n).
    """

    def construir(self, regla, orden=None):
        variables = sorted(regla.variables())
        if len(variables) > MAXIMO_VARIABLES_ARBOL:
            raise ExpresionInvalidaError(
                "El árbol de decisión admite hasta " + str(MAXIMO_VARIABLES_ARBOL) + " variables")
        orden = list(orden) if orden is not None else variables
        return self._construir(regla, orden, 0, {})

    def _construir(self, regla, orden, indice, asignacion):
        if indice == len(orden):
            return NodoDecision(valor=regla.evaluar(asignacion))
        variable = orden[indice]
        asignacion[variable] = True
        rama_v = self._construir(regla, orden, indice + 1, asignacion)
        asignacion[variable] = False
        rama_f = self._construir(regla, orden, indice + 1, asignacion)
        del asignacion[variable]
        if rama_v.clave == rama_f.clave:
            return rama_v
        return NodoDecision(variable, rama_v, rama_f)

    def mejor_orden(self, regla):
        variables = sorted(regla.variables())
        if len(variables) > MAXIMO_VARIABLES_ORDEN:
            arbol = self.construir(regla, variables)
            return ResultadoOrden(arbol, variables, 1, arbol.contar_preguntas(), False)
        mejor = None
        mejor_orden = None
        peor = 0
        probados = 0
        for orden in itertools.permutations(variables):
            probados += 1
            arbol = self.construir(regla, orden)
            tamano = arbol.contar_preguntas()
            peor = max(peor, tamano)
            if mejor is None or tamano < mejor.contar_preguntas():
                mejor = arbol
                mejor_orden = orden
        return ResultadoOrden(mejor, mejor_orden, probados, peor, True)

    @staticmethod
    def cantidad_ordenes(numero_variables):
        return math.factorial(numero_variables)
