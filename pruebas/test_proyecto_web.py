"""Pruebas del grafo de flujo (mapa), del análisis de proyectos y del puente web."""
import io
import json
import os
import unittest
import zipfile

from reglacomprobada import web_api
from reglacomprobada.modelo.codigo.proyecto import (
    analizar_archivo, analizar_proyecto, generar_pruebas, reporte_markdown)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EJEMPLO = os.path.join(RAIZ, "ejemplos", "proyecto_biblioteca")


def leer_ejemplo():
    archivos = {}
    for nombre in sorted(os.listdir(EJEMPLO)):
        with open(os.path.join(EJEMPLO, nombre), encoding="utf-8") as f:
            archivos[nombre] = f.read()
    return archivos


def funcion(archivo, nombre):
    return next(f for f in archivo["funciones"] if f["nombre"] == nombre)


class PruebasGrafoFlujo(unittest.TestCase):
    CODIGO = (
        "def clasificar(edad, socio):\n"
        "    if edad < 18:\n"
        "        return 'menor'\n"
        "    elif socio:\n"
        "        return 'socio'\n"
        "    return 'adulto'\n")

    def setUp(self):
        self.archivo = analizar_archivo("c.py", self.CODIGO)
        self.funcion = funcion(self.archivo, "clasificar")

    def test_complejidad_es_decisiones_mas_uno(self):
        self.assertEqual(self.funcion["complejidad"], 3)

    def test_un_camino_por_cada_return(self):
        self.assertEqual(len(self.funcion["caminos"]), 3)
        self.assertFalse(any(c["cerrado"] for c in self.funcion["caminos"]))

    def test_aristas_dirigidas_con_si_y_no(self):
        etiquetas = sorted(a["etiqueta"] for a in self.funcion["aristas"] if a["etiqueta"])
        self.assertEqual(etiquetas, ["no", "no", "sí", "sí"])

    def test_cada_camino_trae_valores_de_ejemplo(self):
        primero = self.funcion["caminos"][0]
        self.assertIn(["edad < 18", True], [list(v) for v in primero["valores"]])

    def test_bucle_tiene_arista_de_vuelta(self):
        archivo = analizar_archivo("b.py", "def f(n):\n    while n > 0:\n        n -= 1\n    return n\n")
        aristas = funcion(archivo, "f")["aristas"]
        self.assertTrue(any(a["vuelta"] for a in aristas))

    def test_rama_imposible_cierra_la_calle(self):
        codigo = ("def f(x):\n    if x > 5:\n        if x <= 5:\n            return 1\n"
                  "        return 2\n    return 3\n")
        f = funcion(analizar_archivo("i.py", codigo), "f")
        self.assertTrue(any(a["cerrada"] for a in f["aristas"]))
        self.assertTrue(any(c["cerrado"] for c in f["caminos"]))
        self.assertTrue(any(v["muerto"] for v in f["vertices"]))

    def test_todos_los_vertices_tienen_posicion(self):
        for v in self.funcion["vertices"]:
            self.assertGreaterEqual(v["columna"], 0)
            self.assertGreaterEqual(v["fila"], 0)


class PruebasProyecto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proyecto = analizar_proyecto(leer_ejemplo(), "biblioteca")

    def test_salud_y_conteo_del_ejemplo(self):
        self.assertEqual(self.proyecto["salud"], 80)
        self.assertEqual(self.proyecto["conteo"], {"mal": 4, "aviso": 3, "info": 2})

    def test_archivos_sanos_tienen_cien(self):
        sanos = {a["nombre"] for a in self.proyecto["archivos"] if a["salud"] == 100}
        self.assertEqual(sanos, {"Usuarios.java", "reportes.py"})

    def test_guardia_despues_del_bucle_es_inalcanzable(self):
        login = next(a for a in self.proyecto["archivos"] if a["nombre"] == "login.py")
        hallazgo = next(h for h in login["hallazgos"] if h["linea"] == 15)
        self.assertEqual(hallazgo["tipo"], "inalcanzable")
        self.assertIsNotNone(hallazgo["porque"]["tabla"])

    def test_cada_arreglo_mejora_la_salud(self):
        for archivo in self.proyecto["archivos"]:
            for hallazgo in archivo["hallazgos"]:
                if not hallazgo["arreglo"]:
                    continue
                nuevo = analizar_archivo(archivo["nombre"], hallazgo["arreglo"]["codigo"])
                self.assertGreater(nuevo["salud"], archivo["salud"],
                                   f"{archivo['nombre']} línea {hallazgo['linea']}")

    def test_pruebas_generadas_por_camino_posible(self):
        multas = next(a for a in self.proyecto["archivos"] if a["nombre"] == "Multas.java")
        f = funcion(multas, "Multas.calcular")
        datos = generar_pruebas(multas, f)
        self.assertEqual(datos["marco"], "JUnit 5")
        self.assertEqual(len(datos["casos"]), sum(1 for c in f["caminos"] if not c["cerrado"]))
        self.assertIn("@Test", datos["codigo"])

    def test_pruebas_python_usan_unittest(self):
        login = next(a for a in self.proyecto["archivos"] if a["nombre"] == "login.py")
        datos = generar_pruebas(login, funcion(login, "iniciar_sesion"))
        self.assertIn("import unittest", datos["codigo"])

    def test_reporte_markdown(self):
        texto = reporte_markdown(self.proyecto)
        self.assertIn("80", texto)
        self.assertIn("login.py", texto)


class PruebasPuenteWeb(unittest.TestCase):
    def test_analizar_devuelve_json(self):
        datos = json.loads(web_api.analizar(json.dumps({"a.py": "def f(x):\n    return x\n"}), "p"))
        self.assertEqual(datos["salud"], 100)

    def test_leer_zip_quita_carpeta_raiz(self):
        memoria = io.BytesIO()
        with zipfile.ZipFile(memoria, "w") as z:
            z.writestr("proyecto/a.py", "x = 1\n")
            z.writestr("proyecto/notas.txt", "no es código")
        archivos = json.loads(web_api.leer_zip(memoria.getvalue()))
        self.assertEqual(list(archivos), ["a.py"])

    def test_comparar_politicas(self):
        rutas = [os.path.join(RAIZ, "ejemplos", n) for n in ("politica_notas_v1.json", "politica_notas_v2.json")]
        textos = []
        for ruta in rutas:
            with open(ruta, encoding="utf-8") as f:
                textos.append(f.read())
        datos = json.loads(web_api.comparar_politicas(*textos))
        self.assertIn("gana", datos["celdas"].values())
        self.assertIsNone(datos["roles"]["ciclo"])

    def test_contrasena(self):
        datos = json.loads(web_api.contrasena("Hola1234", 8, json.dumps(["mayus", "minus", "digito"]), 1e10))
        self.assertTrue(datos["prueba"]["cumple"])
        self.assertEqual(datos["prueba"]["alfabeto"], 62)


if __name__ == "__main__":
    unittest.main()
