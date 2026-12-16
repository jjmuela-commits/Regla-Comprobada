import os
import textwrap
import unittest

from reglacomprobada.modelo.codigo.estructura import TablaAtomos
from reglacomprobada.modelo.codigo.lector_java import nombres_modificados, separar_fichas
from reglacomprobada.modelo.codigo.revisor_condiciones import (
    INALCANZABLE, NUNCA, PARTE_SOBRA, REDUNDANTE, SIEMPRE, SIMPLIFICABLE, RevisorCondiciones)

EJEMPLOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "ejemplos", "codigo")
ESPERADOS = [SIMPLIFICABLE, INALCANZABLE, INALCANZABLE, PARTE_SOBRA, SIEMPRE, NUNCA,
             SIMPLIFICABLE, REDUNDANTE]


def revisar(codigo, lenguaje="python"):
    return RevisorCondiciones().revisar(textwrap.dedent(codigo), lenguaje)


def tipos(resultado):
    return [hallazgo.tipo for hallazgo in resultado.hallazgos]


class PruebasEjemplos(unittest.TestCase):

    def test_ejemplo_python(self):
        resultado, _ = RevisorCondiciones().revisar_archivo(os.path.join(EJEMPLOS, "control_acceso.py"))
        self.assertEqual(ESPERADOS, tipos(resultado))
        self.assertEqual([], resultado.errores)

    def test_ejemplo_java_encuentra_lo_mismo(self):
        resultado, _ = RevisorCondiciones().revisar_archivo(os.path.join(EJEMPLOS, "ControlAcceso.java"))
        self.assertEqual(ESPERADOS, tipos(resultado))

    def test_sugerencias_en_el_lenguaje_original(self):
        python, _ = RevisorCondiciones().revisar_archivo(os.path.join(EJEMPLOS, "control_acceso.py"))
        java, _ = RevisorCondiciones().revisar_archivo(os.path.join(EJEMPLOS, "ControlAcceso.java"))
        self.assertEqual("usuario.es_estudiante and nota.publicada", python.hallazgos[6].sugerencia)
        self.assertEqual("usuario.esEstudiante() && nota.estaPublicada()", java.hallazgos[6].sugerencia)


class PruebasContexto(unittest.TestCase):

    def test_olvida_lo_que_se_reasigna(self):
        resultado = revisar("""
            if x > 5:
                x = x - 10
                if x > 5:
                    print(x)
        """)
        self.assertEqual([], resultado.hallazgos)

    def test_olvida_lo_que_se_reasigna_en_java(self):
        resultado = revisar("""
            class A { void f(int x) {
                if (x > 5) { x -= 10; if (x > 5) { g(); } }
            } }
        """, "java")
        self.assertEqual([], resultado.hallazgos)

    def test_lo_que_no_cambia_se_recuerda(self):
        resultado = revisar("""
            if x > 5:
                y = 1
                if x <= 5:
                    print(y)
        """)
        self.assertEqual([INALCANZABLE], tipos(resultado))

    def test_funcion_interna_empieza_sin_hechos(self):
        resultado = revisar("""
            if activo:
                def despues():
                    if not activo:
                        return 1
        """)
        self.assertEqual([], resultado.hallazgos)

    def test_while_true_es_intencional(self):
        self.assertEqual([], revisar("while True:\n    pass\n").hallazgos)
        self.assertEqual([], revisar("class A { void f() { while (true) { } } }", "java").hallazgos)

    def test_comparaciones_escritas_al_reves(self):
        resultado = revisar("""
            if 18 <= edad and edad < 18:
                pass
        """)
        self.assertEqual([NUNCA], tipos(resultado))

    def test_error_de_sintaxis(self):
        resultado = revisar("if x\n    pass\n")
        self.assertEqual(1, len(resultado.errores))


class PruebasJava(unittest.TestCase):

    def test_ignora_comentarios_y_cadenas(self):
        resultado = revisar("""
            class A { void f() {
                // if (a && !a) { }
                String s = "if (a && !a) {}";
                /* if (b || !b) */
            } }
        """, "java")
        self.assertEqual(0, resultado.condiciones)

    def test_lambda_dentro_de_parentesis(self):
        resultado = revisar("""
            class A { void f() {
                lista.forEach(x -> { if (x.ok() && !x.ok()) { } });
            } }
        """, "java")
        self.assertEqual([NUNCA], tipos(resultado))

    def test_nombres_modificados(self):
        fichas = separar_fichas("int x = 5; this.total += 2; i++; --j; cuenta.cerrar(); a.b[0] = 1;")
        self.assertEqual({"x", "this", "total", "i", "j", "cuenta", "a"}, nombres_modificados(fichas))

    def test_normaliza_comparaciones(self):
        tabla = TablaAtomos()
        uno = tabla.comparacion("edad", ">=", "18", False, True)
        otro = tabla.comparacion("18", ">", "edad", True, False)
        self.assertEqual(1, len(tabla.atomos))
        self.assertEqual("edad < 18", tabla.atomos[0].texto)
        self.assertNotEqual(uno, otro)      # uno es «no (edad < 18)», el otro «edad < 18»


if __name__ == "__main__":
    unittest.main()
