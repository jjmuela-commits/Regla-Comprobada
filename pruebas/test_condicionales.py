import unittest

from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.comparador_equivalencia import ComparadorEquivalencia
from reglacomprobada.modelo.excepciones import ExpresionInvalidaError
from reglacomprobada.modelo.exportador_regla import ExportadorRegla
from reglacomprobada.modelo.ley_logica import LeyLogica
from reglacomprobada.modelo.notacion import Notacion
from reglacomprobada.modelo.relacion_condicional import (
    CONTRAPOSITIVA, INVERSA, RECIPROCA, RelacionCondicional)
from reglacomprobada.modelo.simplificador import Simplificador


class PruebasImplicacionYBicondicional(unittest.TestCase):

    def setUp(self):
        self.analizador = AnalizadorExpresion()
        self.comparador = ComparadorEquivalencia()

    def regla(self, texto):
        return self.analizador.analizar(texto)

    def equivalentes(self, uno, otro):
        return self.comparador.comparar(self.regla(uno), self.regla(otro)).es_equivalente()

    def test_tabla_de_la_implicacion(self):
        regla = self.regla("p -> q")
        self.assertTrue(regla.evaluar({"p": True, "q": True}))
        self.assertFalse(regla.evaluar({"p": True, "q": False}))
        self.assertTrue(regla.evaluar({"p": False, "q": True}))
        self.assertTrue(regla.evaluar({"p": False, "q": False}))

    def test_tabla_del_bicondicional(self):
        regla = self.regla("p <-> q")
        self.assertTrue(regla.evaluar({"p": False, "q": False}))
        self.assertFalse(regla.evaluar({"p": True, "q": False}))

    def test_todas_las_notaciones(self):
        base = self.regla("(a -> b) <-> c")
        for texto in ("(a => b) <=> c", "(a → b) ↔ c", "(a implies b) iff c",
                      "(a implica b) ssi c"):
            self.assertEqual(self.regla(texto), base, texto)

    def test_precedencia_y_asociatividad(self):
        self.assertEqual(str(self.regla("a and b -> c or d")), "a and b -> c or d")
        self.assertEqual(self.regla("a -> b -> c"), self.regla("a -> (b -> c)"))
        self.assertNotEqual(self.regla("a -> b -> c"), self.regla("(a -> b) -> c"))

    def test_error_implicacion_incompleta(self):
        with self.assertRaises(ExpresionInvalidaError):
            self.regla("a ->")
        with self.assertRaises(ExpresionInvalidaError):
            self.regla("a - b")

    def test_leyes_clasicas(self):
        self.assertTrue(self.equivalentes("p -> q", "not p or q"))
        self.assertTrue(self.equivalentes("p -> q", "not q -> not p"))
        self.assertFalse(self.equivalentes("p -> q", "q -> p"))
        self.assertTrue(self.equivalentes("p <-> q", "(p -> q) and (q -> p)"))
        self.assertTrue(self.equivalentes("not (p -> q)", "p and not q"))

    def test_simplificador_elimina_condicionales(self):
        resultado = Simplificador().simplificar(self.regla("not (a -> b)"))
        self.assertEqual(resultado.pasos[0].ley, LeyLogica.IMPLICACION_MATERIAL)
        self.assertEqual(resultado.simplificada.a_texto(Notacion.PYTHON), "a and not b")

    def test_bicondicional_simplificado_es_equivalente(self):
        original = self.regla("r <-> (h and not u)")
        resultado = Simplificador().simplificar(original)
        self.assertTrue(self.comparador.comparar(original, resultado.simplificada).es_equivalente())

    def test_texto_logico(self):
        self.assertEqual(self.regla("a -> b <-> c").a_texto(Notacion.LOGICA),
                         "(a → b) ↔ c")


class PruebasRelacionCondicional(unittest.TestCase):

    def setUp(self):
        self.analizador = AnalizadorExpresion()
        self.relacion = RelacionCondicional()

    def clasificar(self, uno, otro):
        return self.relacion.clasificar(self.analizador.analizar(uno), self.analizador.analizar(otro))

    def test_reconoce_las_tres_variantes(self):
        self.assertEqual(self.clasificar("a -> m", "not m -> not a"), CONTRAPOSITIVA)
        self.assertEqual(self.clasificar("a -> m", "m -> a"), RECIPROCA)
        self.assertEqual(self.clasificar("a -> m", "not a -> not m"), INVERSA)
        self.assertEqual(self.clasificar("not a -> m", "not m -> a"), CONTRAPOSITIVA)

    def test_no_clasifica_reglas_sin_implicacion(self):
        self.assertIsNone(self.clasificar("a and m", "m and a"))


class PruebasExportador(unittest.TestCase):

    def setUp(self):
        self.analizador = AnalizadorExpresion()
        self.exportador = ExportadorRegla()

    def test_python_ejecutable_y_equivalente(self):
        regla = self.analizador.analizar("(admin -> mfa) and not (a <-> b)")
        codigo = self.exportador.a_python(regla, "puede")
        espacio = {}
        exec(codigo, espacio)
        for admin in (True, False):
            for mfa in (True, False):
                for a in (True, False):
                    for b in (True, False):
                        usuario = {"admin": admin, "mfa": mfa, "a": a, "b": b}
                        self.assertEqual(espacio["puede"](usuario), regla.evaluar(usuario))

    def test_sql(self):
        regla = self.analizador.analizar("admin -> mfa")
        self.assertEqual(self.exportador.expresion_sql(regla), "NOT admin OR mfa")
        self.assertIn("WHERE NOT admin OR mfa;", self.exportador.a_sql(regla))


if __name__ == "__main__":
    unittest.main()
