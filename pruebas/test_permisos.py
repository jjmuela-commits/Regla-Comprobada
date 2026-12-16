import unittest
from pathlib import Path

from reglacomprobada.modelo.excepciones import PoliticaInvalidaError
from reglacomprobada.modelo.permisos.comparador_politicas import (
    CON_CONDICIONES, GANA, NUNCA, SIEMPRE, ComparadorPoliticas)
from reglacomprobada.modelo.permisos.grafo_roles import GrafoRoles
from reglacomprobada.modelo.permisos.politica_acceso import PoliticaAcceso

EJEMPLOS = Path(__file__).resolve().parent.parent / "ejemplos"


def politica_minima(**cambios):
    datos = {
        "roles": {"estudiante": [], "docente": [], "admin": ["docente"]},
        "atributos": ["mfa"],
        "usuarios": [{"nombre": "eva", "roles": ["admin"], "atributos": {"mfa": True}}],
        "acciones": {"borrar": "admin and mfa"},
    }
    datos.update(cambios)
    return PoliticaAcceso.desde_diccionario(datos)


class PruebasGrafoRoles(unittest.TestCase):

    def test_herencia_transitiva(self):
        grafo = GrafoRoles({"a": ["b"], "b": ["c"], "c": [], "d": []})
        self.assertEqual(set(grafo.alcanzables("a")), {"a", "b", "c"})
        self.assertEqual(grafo.roles_efectivos(["d"]), {"d"})

    def test_detecta_ciclo(self):
        grafo = GrafoRoles({"a": ["b"], "b": ["c"], "c": ["a"]})
        ciclo = grafo.buscar_ciclo()
        self.assertEqual(ciclo[0], ciclo[-1])
        self.assertEqual(set(ciclo), {"a", "b", "c"})

    def test_grafo_aciclico(self):
        grafo = GrafoRoles({"a": ["b", "c"], "b": ["c"], "c": []})
        self.assertIsNone(grafo.buscar_ciclo())
        self.assertEqual(grafo.niveles(), {"a": 2, "b": 1, "c": 0})
        self.assertEqual(grafo.grado_entrada("c"), 2)
        self.assertEqual(grafo.grado_salida("a"), 2)

    def test_matriz_adyacencia(self):
        orden, matriz = GrafoRoles({"a": ["b"], "b": []}).matriz_adyacencia()
        self.assertEqual(orden, ["a", "b"])
        self.assertEqual(matriz, [[0, 1], [0, 0]])


class PruebasPoliticaAcceso(unittest.TestCase):

    def test_herencia_da_permisos(self):
        politica = politica_minima(acciones={"calificar": "docente"})
        eva = politica.usuarios[0]
        self.assertTrue(politica.permite(eva, "calificar"))

    def test_rechaza_ciclo(self):
        with self.assertRaises(PoliticaInvalidaError):
            PoliticaAcceso.desde_archivo(EJEMPLOS / "politica_con_ciclo.json")

    def test_rechaza_variable_desconocida(self):
        with self.assertRaises(PoliticaInvalidaError):
            politica_minima(acciones={"borrar": "admin and huella"})

    def test_rechaza_rol_inexistente_en_usuario(self):
        with self.assertRaises(PoliticaInvalidaError):
            politica_minima(usuarios=[{"nombre": "x", "roles": ["jefe"]}])

    def test_rechaza_json_sin_acciones(self):
        with self.assertRaises(PoliticaInvalidaError):
            PoliticaAcceso.desde_diccionario({"roles": {}})


class PruebasComparadorPoliticas(unittest.TestCase):

    def setUp(self):
        self.anterior = PoliticaAcceso.desde_archivo(EJEMPLOS / "politica_notas_v1.json")
        self.nueva = PoliticaAcceso.desde_archivo(EJEMPLOS / "politica_notas_v2.json")
        self.comparador = ComparadorPoliticas()

    def test_detecta_la_implicacion_mal_usada(self):
        _, cambios = self.comparador.comparar(self.anterior, self.nueva)
        ganan_borrar = {c.sujeto for c in cambios
                        if c.tipo_sujeto == "usuario" and c.accion == "borrar_usuario"}
        self.assertEqual(ganan_borrar, {"ana", "bruno", "carla", "fabian"})
        self.assertTrue(all(c.efecto == GANA for c in cambios))

    def test_detecta_error_de_precedencia(self):
        _, cambios = self.comparador.comparar(self.anterior, self.nueva)
        exportar = [c.sujeto for c in cambios
                    if c.tipo_sujeto == "usuario" and c.accion == "exportar_notas"]
        self.assertEqual(exportar, ["diego"])

    def test_estados_de_las_acciones(self):
        analisis, _ = self.comparador.comparar(self.anterior, self.nueva)
        estados = {a.accion: a.estado for a in analisis}
        self.assertEqual(estados["ver_notas"], "equivalente")
        self.assertEqual(estados["publicar_notas"], "sin cambios")
        self.assertEqual(estados["borrar_usuario"], "diferente")

    def test_cuantificadores_por_rol(self):
        self.assertEqual(self.comparador.clasificar_rol(self.anterior, "borrar_usuario", "admin"),
                         CON_CONDICIONES)
        self.assertEqual(self.comparador.clasificar_rol(self.anterior, "borrar_usuario", "estudiante"),
                         NUNCA)
        self.assertEqual(self.comparador.clasificar_rol(self.nueva, "borrar_usuario", "estudiante"),
                         SIEMPRE)

    def test_politica_igual_no_tiene_cambios(self):
        _, cambios = self.comparador.comparar(self.anterior, self.anterior)
        self.assertEqual(cambios, [])


if __name__ == "__main__":
    unittest.main()
