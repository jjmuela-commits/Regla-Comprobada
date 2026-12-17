from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.arboles.arbol_binario import NodoBinario, evaluar_postfija
from reglacomprobada.modelo.arboles.arbol_decision import (
    MAXIMO_VARIABLES_ORDEN, ConstructorArbolDecision)
from reglacomprobada.modelo.excepciones import ExpresionInvalidaError
from reglacomprobada.vista import colores

OPERADORES = {"¬", "∧", "∨", "→", "↔"}


class ControladorArboles:

    def __init__(self, pestana, mostrar_error):
        self._pestana = pestana
        self._mostrar_error = mostrar_error
        self._analizador = AnalizadorExpresion()
        self._constructor = ConstructorArbolDecision()

    def iniciar(self, regla_inicial=""):
        self._pestana.conectar(self.dibujar)
        if regla_inicial:
            self.recibir_regla(regla_inicial)

    def recibir_regla(self, texto):
        self._pestana.establecer_regla(texto)
        self.dibujar(avisar=False)

    def dibujar(self, avisar=True):
        try:
            regla = self._analizador.analizar(self._pestana.obtener_regla())
        except ExpresionInvalidaError as error:
            if avisar:
                self._mostrar_error(error.mensaje)
            return
        self._dibujar_expresion(regla)
        try:
            self._dibujar_decision(regla)
        except ExpresionInvalidaError as error:
            self._pestana.lienzo_decision.limpiar(error.mensaje)
            self._pestana.mostrar_resumen_decision([], "", error.mensaje)

    def _dibujar_expresion(self, regla):
        raiz = NodoBinario.desde_regla(regla)
        self._pestana.lienzo_expresion.dibujar(
            raiz,
            lambda nodo: [(hijo, "") for hijo in nodo.hijos()],
            lambda nodo: nodo.etiqueta,
            lambda nodo: colores.PRIMARIO_CLARO if nodo.etiqueta in OPERADORES else colores.FOCO_ENCENDIDO)
        postorden = raiz.postorden()
        todas_verdaderas = {nombre: True for nombre in regla.variables()}
        self._pestana.mostrar_recorridos(
            raiz.preorden(), raiz.inorden(), postorden,
            "Altura " + str(raiz.altura()) + " · " + str(raiz.contar_nodos()) + " nodos · "
            + str(raiz.contar_hojas()) + " hojas · la pila con todo en V da "
            + ("V" if evaluar_postfija(postorden, todas_verdaderas) else "F"))

    def _dibujar_decision(self, regla):
        resultado = self._constructor.mejor_orden(regla)
        arbol = resultado.arbol
        self._pestana.lienzo_decision.dibujar(
            arbol,
            lambda nodo: [] if nodo.es_hoja() else [(nodo.si_verdadero, "V"), (nodo.si_falso, "F")],
            lambda nodo: ("SÍ" if nodo.valor else "NO") if nodo.es_hoja() else nodo.variable,
            lambda nodo: ((colores.CELDA_VERDADERA if nodo.valor else colores.CELDA_DIFERENTE)
                          if nodo.es_hoja() else colores.BLANCO))
        n = len(resultado.orden)
        preguntas = (str(arbol.contar_preguntas()) + " preguntas · máximo "
                     + str(arbol.profundidad()) + " por decisión")
        if resultado.exhaustivo:
            dato = ("Mejor de " + str(n) + "! = " + str(resultado.ordenes_probados)
                    + " órdenes probados (el peor usa " + str(resultado.peor_tamano)
                    + " preguntas) · O(n!·2ⁿ)")
        else:
            dato = ("Con " + str(n) + " variables habría "
                    + str(self._constructor.cantidad_ordenes(n)) + " órdenes (límite "
                    + str(MAXIMO_VARIABLES_ORDEN) + "): se usa el orden alfabético.")
        self._pestana.mostrar_resumen_decision(list(resultado.orden), preguntas, dato)
