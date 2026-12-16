import math
import unittest

from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.arboles.arbol_binario import NodoBinario, evaluar_postfija
from reglacomprobada.modelo.arboles.arbol_decision import ConstructorArbolDecision
from reglacomprobada.modelo.comparador_equivalencia import ComparadorEquivalencia
from reglacomprobada.modelo.complejidad.casos_complejidad import (
    CatalogoComplejidad, busqueda_binaria, formatear_log_segundos)
from reglacomprobada.modelo.seguridad.politica_contrasena import (
    DIGITO, MAYUSCULA, MINUSCULA, SIMBOLO, PoliticaContrasena)


class PruebasContrasenas(unittest.TestCase):

    def test_valida_requisitos(self):
        politica = PoliticaContrasena(8)
        self.assertTrue(politica.validar("Espe2026")[0])
        self.assertFalse(politica.validar("espe2026")[0])
        self.assertFalse(politica.validar("Espe26")[0])

    def test_cifras_del_resumen(self):
        conteo = PoliticaContrasena(8).contar(8)
        self.assertEqual(conteo.total, 94 ** 8)
        self.assertAlmostEqual(conteo.validas / 1e15, 2.97, places=2)
        self.assertAlmostEqual(conteo.proporcion, 0.487, places=3)
        dias = conteo.validas / 1e10 / 86400
        self.assertAlmostEqual(dias, 3.4, places=1)
        self.assertAlmostEqual(26 ** 8 / 1e10, 20.9, places=1)

    def test_inclusion_exclusion_coincide_con_fuerza_bruta(self):
        alfabeto = "aAbB1!"
        for exigidas in ((MAYUSCULA, MINUSCULA, DIGITO), (MAYUSCULA, SIMBOLO), ()):
            politica = PoliticaContrasena(4, exigidas)
            self.assertEqual(politica.contar(4, alfabeto).validas,
                             politica.contar_fuerza_bruta(4, alfabeto))

    def test_variaciones_sin_repeticion(self):
        self.assertEqual(PoliticaContrasena(8).contar(8).sin_repetir, math.perm(94, 8))


class PruebasArboles(unittest.TestCase):

    def setUp(self):
        self.analizador = AnalizadorExpresion()

    def test_notacion_polaca(self):
        arbol = NodoBinario.desde_regla(self.analizador.analizar("not (a and b) or c"))
        self.assertEqual(arbol.preorden(), ["∨", "¬", "∧", "a", "b", "c"])
        self.assertEqual(arbol.postorden(), ["a", "b", "∧", "¬", "c", "∨"])
        self.assertEqual(arbol.altura(), 3)
        self.assertEqual(arbol.contar_hojas(), 3)

    def test_pila_postfija_evalua_igual_que_la_regla(self):
        regla = self.analizador.analizar("(a -> b) <-> not (c or a)")
        postorden = NodoBinario.desde_regla(regla).postorden()
        for a in (True, False):
            for b in (True, False):
                for c in (True, False):
                    asignacion = {"a": a, "b": b, "c": c}
                    self.assertEqual(evaluar_postfija(postorden, asignacion), regla.evaluar(asignacion))

    def test_arbol_de_decision_decide_igual(self):
        regla = self.analizador.analizar("(r and m and p) or (r and m and c and not p)")
        constructor = ConstructorArbolDecision()
        resultado = constructor.mejor_orden(regla)
        tabla = ComparadorEquivalencia().comparar(regla, regla).tabla
        for fila in range(tabla.numero_filas):
            asignacion = tabla.crear_asignacion(fila)
            self.assertEqual(resultado.arbol.decidir(asignacion), regla.evaluar(asignacion))
        self.assertEqual(resultado.ordenes_probados, 24)
        self.assertLess(resultado.arbol.contar_preguntas(), resultado.peor_tamano)

    def test_preguntas_innecesarias_se_eliminan(self):
        regla = self.analizador.analizar("a or not a or b")
        self.assertEqual(ConstructorArbolDecision().construir(regla).contar_preguntas(), 0)


class PruebasComplejidad(unittest.TestCase):

    def test_busqueda_binaria_logaritmica(self):
        lista = list(range(1000))
        posicion, comparaciones = busqueda_binaria(lista, 999)
        self.assertEqual(posicion, 999)
        self.assertLessEqual(comparaciones, math.ceil(math.log2(1000)) + 1)

    def test_estima_lo_que_no_se_puede_medir(self):
        catalogo = CatalogoComplejidad()
        exponencial = [c for c in catalogo.casos if c.orden == "O(2ⁿ)"][0]
        mediciones = catalogo.tabla(exponencial, (10, 100))
        self.assertTrue(mediciones[0].medido)
        self.assertFalse(mediciones[1].medido)
        self.assertGreater(mediciones[1].log10_segundos, 10)

    def test_formato_de_tiempos(self):
        self.assertTrue(formatear_log_segundos(-5).endswith("µs"))
        self.assertTrue(formatear_log_segundos(300).endswith("años"))


if __name__ == "__main__":
    unittest.main()
