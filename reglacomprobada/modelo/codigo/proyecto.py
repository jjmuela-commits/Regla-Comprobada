"""Revisión de un proyecto completo: salud, explicaciones, arreglos, pruebas y reporte.

Todo lo que devuelve este módulo son diccionarios y listas simples para que la interfaz
web los reciba como JSON.
"""
import itertools
import re

from reglacomprobada.modelo.codigo.grafo_flujo import grafos_de
from reglacomprobada.modelo.codigo.revisor_condiciones import (
    INALCANZABLE, NUNCA, PARTE_SOBRA, REDUNDANTE, SIEMPRE, SIMPLIFICABLE, Escritor,
    RevisorCondiciones, lenguaje_de)
from reglacomprobada.modelo.nodo import Nodo

PENALIDAD = {"mal": 15, "aviso": 6, "info": 2}
COMPLEJIDAD_ALTA = 10
MAXIMO_COLUMNAS_TABLA = 5
EXTENSIONES = (".py", ".java")


def es_codigo(nombre):
    return nombre.lower().endswith(EXTENSIONES) and "__pycache__" not in nombre


# ====================================================================== un archivo
def analizar_archivo(nombre, codigo):
    lenguaje = lenguaje_de(nombre)
    lineas = codigo.splitlines()
    revisor = RevisorCondiciones()
    resultado = revisor.revisar(codigo, lenguaje)
    archivo = revisor.archivo
    atomos = archivo.atomos
    escritor = Escritor(lenguaje, atomos)

    funciones = []
    for grafo in grafos_de(archivo, lineas):
        grafo.aplicar_hallazgos(resultado.hallazgos)
        grafo.distribuir()
        funciones.append(grafo.como_dict(atomos))

    hallazgos = []
    for indice, hallazgo in enumerate(resultado.hallazgos):
        funcion = next((f["nombre"] for f in funciones
                        if any(v["linea"] == hallazgo.linea for v in f["vertices"])), "")
        hallazgos.append({
            "id": indice, "linea": hallazgo.linea, "tipo": hallazgo.tipo,
            "gravedad": hallazgo.gravedad, "titulo": hallazgo.titulo,
            "detalle": hallazgo.detalle, "condicion": hallazgo.condicion,
            "sugerencia": hallazgo.sugerencia, "relacionadas": hallazgo.lineas_relacionadas,
            "atomos": hallazgo.atomos, "funcion": funcion, "tipo_rama": hallazgo.tipo_rama,
            "porque": explicar(hallazgo, escritor),
            "arreglo": arreglar(hallazgo, codigo, lenguaje),
        })

    salud = 100
    for hallazgo in hallazgos:
        salud -= PENALIDAD[hallazgo["gravedad"]]
    for funcion in funciones:
        salud -= max(0, funcion["complejidad"] - COMPLEJIDAD_ALTA) * 2
    return {
        "nombre": nombre, "lenguaje": lenguaje, "codigo": codigo, "lineas": len(lineas),
        "condiciones": resultado.condiciones, "errores": resultado.errores,
        "hallazgos": hallazgos, "funciones": funciones,
        "salud": max(0, min(100, salud)) if not resultado.errores else None,
        "conteo": contar(hallazgos),
    }


def contar(hallazgos):
    conteo = {"mal": 0, "aviso": 0, "info": 0}
    for hallazgo in hallazgos:
        conteo[hallazgo["gravedad"]] += 1
    return conteo


# ====================================================================== proyecto
def analizar_proyecto(archivos, nombre="proyecto"):
    """archivos: {ruta: código}. Ignora lo que no sea .py o .java."""
    analizados = [analizar_archivo(ruta, codigo)
                  for ruta, codigo in sorted(archivos.items()) if es_codigo(ruta)]
    validos = [a for a in analizados if a["salud"] is not None]
    peso = sum(a["condiciones"] + 1 for a in validos)
    salud = round(sum(a["salud"] * (a["condiciones"] + 1) for a in validos) / peso) if peso else None
    hallazgos = [h for a in analizados for h in a["hallazgos"]]
    funciones = [dict(f, archivo=a["nombre"]) for a in analizados for f in a["funciones"]]
    caminos = [c for f in funciones for c in f["caminos"]]
    return {
        "nombre": nombre, "archivos": analizados, "salud": salud, "conteo": contar(hallazgos),
        "total_hallazgos": len(hallazgos), "total_funciones": len(funciones),
        "total_condiciones": sum(a["condiciones"] for a in analizados),
        "total_lineas": sum(a["lineas"] for a in analizados),
        "caminos": len(caminos), "caminos_cerrados": sum(1 for c in caminos if c["cerrado"]),
        "mas_compleja": max(({"nombre": f["nombre"], "archivo": f["archivo"],
                              "complejidad": f["complejidad"]} for f in funciones),
                            key=lambda f: f["complejidad"], default=None),
        "lenguajes": sorted({a["lenguaje"] for a in analizados}),
    }


# ====================================================================== ¿por qué?
CONCLUSIONES = {
    NUNCA: "En ninguna fila la condición es verdadera: es una contradicción.",
    SIEMPRE: "En todas las filas la condición es verdadera: es una tautología.",
    INALCANZABLE: "No hay ninguna fila donde lo que ya se sabe y la condición sean verdaderos a la vez.",
    REDUNDANTE: "En cada fila donde lo que ya se sabe es verdadero, la condición también lo es.",
    PARTE_SOBRA: "En las filas donde lo que ya se sabe es verdadero, la condición y la propuesta dan lo mismo.",
    SIMPLIFICABLE: "La condición y la propuesta dan lo mismo en todas las filas: son equivalentes.",
}


def explicar(hallazgo, escritor):
    """Tabla de verdad que demuestra el hallazgo, con columnas para cada variable lógica."""
    if hallazgo.regla is None:
        return None
    columnas = []
    if hallazgo.conocidos:
        sabido = Nodo.conjuncion([h.regla for h in hallazgo.conocidos]) \
            if len(hallazgo.conocidos) > 1 else hallazgo.conocidos[0].regla
        columnas.append(("Lo que ya se sabe", sabido))
    columnas.append(("La condición", hallazgo.regla))
    if hallazgo.nueva is not None:
        columnas.append(("Propuesta", hallazgo.nueva))
    variables = set()
    for _, regla in columnas:
        variables |= regla.variables()
    variables = sorted(variables, key=lambda v: int(v[1:]))
    pasos = [h.texto.replace("no se cumplió: ", "en la línea " + str(h.linea) + " no se cumplió: ")
             if h.de_cadena else "línea " + str(h.linea) + ": " + h.texto
             for h in hallazgo.conocidos]
    explicacion = {"conocido": pasos, "conclusion": CONCLUSIONES.get(hallazgo.tipo, ""),
                   "tabla": None,
                   "variables": [escritor.escribir(Nodo.variable(v)) for v in variables]}
    if len(variables) > MAXIMO_COLUMNAS_TABLA:
        return explicacion
    filas = []
    for combinacion in itertools.product((True, False), repeat=len(variables)):
        asignacion = dict(zip(variables, combinacion))
        resultados = [regla.evaluar(asignacion) for _, regla in columnas]
        filas.append({"valores": list(combinacion), "resultados": resultados,
                      "destacada": all(resultados[:2]) if hallazgo.conocidos else resultados[0]})
    explicacion["tabla"] = {
        "cabeceras": explicacion["variables"] + [titulo for titulo, _ in columnas],
        "formulas": [escritor.escribir(regla) for _, regla in columnas],
        "filas": filas,
    }
    return explicacion


# ====================================================================== arreglar
def arreglar(hallazgo, codigo, lenguaje):
    """Propone el código corregido. Devuelve None si el cambio hay que hacerlo a mano."""
    lineas = codigo.splitlines()
    indice = hallazgo.linea - 1
    if not 0 <= indice < len(lineas):
        return None
    nuevas = None
    explicacion = ""
    if hallazgo.tipo in (SIMPLIFICABLE, PARTE_SOBRA) and hallazgo.sugerencia:
        if hallazgo.condicion in lineas[indice]:
            nuevas = list(lineas)
            nuevas[indice] = lineas[indice].replace(hallazgo.condicion, hallazgo.sugerencia, 1)
            if hallazgo.tipo == SIMPLIFICABLE:
                n = len(hallazgo.regla.variables())
                explicacion = ("La condición nueva da el mismo resultado en las " + str(2 ** n)
                               + " combinaciones posibles (2^" + str(n) + "), así que el programa hace lo mismo.")
            else:
                explicacion = ("En ese punto del programa la parte quitada ya estaba decidida: "
                               "el resultado es el mismo en todos los casos que pueden ocurrir.")
    elif hallazgo.tipo == REDUNDANTE and hallazgo.sugerencia and "por else" in hallazgo.sugerencia:
        if lenguaje == "python":
            patron = r"elif\s+" + re.escape(hallazgo.condicion) + r"\s*:"
            reemplazo = "else:"
        else:
            patron = r"else\s+if\s*\(\s*" + re.escape(hallazgo.condicion) + r"\s*\)"
            reemplazo = "else"
        if re.search(patron, lineas[indice]):
            nuevas = list(lineas)
            nuevas[indice] = re.sub(patron, reemplazo, lineas[indice], count=1)
            explicacion = "Si se llega a esa rama, la condición ya es verdadera: un else hace lo mismo."
    elif hallazgo.tipo in (NUNCA, INALCANZABLE) and hallazgo.tipo_rama == "else if":
        cierre = _cierre_else_if(lineas, indice)
        if cierre is not None:
            nuevas = lineas[:indice] + lineas[cierre:]
            explicacion = "Esa rama nunca se ejecutaba: quitarla no cambia lo que hace el programa."
    elif hallazgo.tipo in (NUNCA, INALCANZABLE) and hallazgo.tipo_rama in ("if", "elif"):
        rango = _rango_bloque(lineas, indice, lenguaje)
        if rango is not None:
            desde, hasta = rango
            nuevas = lineas[:desde] + lineas[hasta + 1:]
            explicacion = "Ese bloque nunca se ejecutaba: quitarlo no cambia lo que hace el programa."
    elif hallazgo.tipo in (SIEMPRE, REDUNDANTE) and hallazgo.tipo_rama == "if":
        rango = _rango_bloque(lineas, indice, lenguaje)
        if rango is not None and not _sigue_else(lineas, rango[1], indice, lenguaje):
            desde, hasta = rango
            cuerpo = lineas[desde + 1:hasta] if lenguaje == "java" else lineas[desde + 1:hasta + 1]
            sangria = len(lineas[desde]) - len(lineas[desde].lstrip())
            nuevas = lineas[:desde] + [_quitar_sangria(l, sangria) for l in cuerpo] + lineas[hasta + 1:]
            explicacion = "El if dejaba pasar siempre: su contenido se ejecuta igual sin él."
    if nuevas is None:
        return None
    final = "\n".join(nuevas) + ("\n" if codigo.endswith("\n") else "")
    return {"codigo": final, "diferencias": diferencias(lineas, nuevas), "explicacion": explicacion}


def _sangria(linea):
    return len(linea) - len(linea.lstrip())


def _rango_bloque(lineas, indice, lenguaje):
    """(primera, última) línea del bloque que empieza en `indice`; None si es dudoso."""
    if lenguaje == "python":
        if not lineas[indice].rstrip().endswith(":"):
            return None
        base = _sangria(lineas[indice])
        fin = indice
        for k in range(indice + 1, len(lineas)):
            if lineas[k].strip() == "":
                continue
            if _sangria(lineas[k]) <= base:
                break
            fin = k
        return (indice, fin) if fin > indice else None
    texto = lineas[indice].rstrip()
    if not texto.endswith("{") or texto.lstrip().startswith("}"):
        return None
    nivel = 0
    for k in range(indice, len(lineas)):
        sin_cadenas = re.sub(r'"(?:\\.|[^"\\])*"', '""', lineas[k])
        nivel += sin_cadenas.count("{") - sin_cadenas.count("}")
        if nivel == 0:
            return (indice, k) if lineas[k].strip() == "}" else None
    return None


def _cierre_else_if(lineas, indice):
    """En Java, `} else if (...) {` en la línea `indice`: línea que cierra esa rama
    (`}` o `} else ...`). Quitar las líneas indice..cierre-1 deja el código correcto."""
    texto = lineas[indice].strip()
    if not (texto.startswith("}") and texto.endswith("{")):
        return None
    nivel = 0
    for k in range(indice, len(lineas)):
        sin_cadenas = re.sub(r'"(?:\\.|[^"\\])*"', '""', lineas[k].strip())
        if k == indice:
            sin_cadenas = sin_cadenas[1:]
        elif sin_cadenas.startswith("}") and nivel == 1:
            return k
        nivel += sin_cadenas.count("{") - sin_cadenas.count("}")
    return None


def _sigue_else(lineas, fin, indice, lenguaje):
    for k in range(fin + 1, len(lineas)):
        if lineas[k].strip():
            siguiente = lineas[k].strip()
            if lenguaje == "python":
                return _sangria(lineas[k]) == _sangria(lineas[indice]) and siguiente.startswith(("elif", "else"))
            return siguiente.startswith("else")
    return False


def _quitar_sangria(linea, sangria_if):
    actual = _sangria(linea)
    quitar = min(4, max(0, actual - sangria_if))
    return linea[quitar:] if linea.strip() else linea


def diferencias(antes, despues):
    """Líneas que cambian, con un poco de contexto, para mostrar el antes y el después."""
    inicio = 0
    while inicio < min(len(antes), len(despues)) and antes[inicio] == despues[inicio]:
        inicio += 1
    fin_a, fin_d = len(antes) - 1, len(despues) - 1
    while fin_a >= inicio and fin_d >= inicio and antes[fin_a] == despues[fin_d]:
        fin_a -= 1
        fin_d -= 1
    desde = max(0, inicio - 2)
    return {"desde": desde + 1,
            "antes": antes[desde:min(len(antes), fin_a + 3)],
            "despues": despues[desde:min(len(despues), fin_d + 3)],
            "quitadas": list(range(inicio + 1, fin_a + 2)),
            "puestas": list(range(inicio + 1, fin_d + 2))}


# ====================================================================== pruebas
LITERAL = re.compile(r"""^(?:"[^"]*"|'[^']*'|-?\d+(?:\.\d+)?|True|False|None|true|false|null)$""")


def generar_pruebas(archivo, funcion):
    """Un caso de prueba por cada camino posible de la función (unittest o JUnit 5)."""
    java = archivo["lenguaje"] == "java"
    lineas = archivo["codigo"].splitlines()
    nombre = funcion["nombre"].split(".")[-1]
    clase = funcion["nombre"].split(".")[0] if "." in funcion["nombre"] else ""
    parametros = _parametros(lineas[funcion["linea"] - 1] if funcion["linea"] else "", java)
    vertices = {v["id"]: v for v in funcion["vertices"]}
    casos = []
    for numero, camino in enumerate([c for c in funcion["caminos"] if not c["cerrado"]], start=1):
        recorrido = " → ".join(_paso(vertices, funcion["aristas"][i]) for i in camino["aristas"]
                               if funcion["aristas"][i]["etiqueta"])
        salida = vertices[camino["salida"]]
        casos.append({"numero": numero, "recorrido": recorrido or "directo",
                      "valores": camino["valores"], "salida": salida["texto"]})
    if java:
        codigo = _junit(clase or "Clase", nombre, parametros, casos)
    else:
        codigo = _unittest(archivo["nombre"], clase, nombre, parametros, casos)
    return {"casos": casos, "codigo": codigo, "marco": "JUnit 5" if java else "unittest",
            "cerrados": sum(1 for c in funcion["caminos"] if c["cerrado"])}


def _paso(vertices, arista):
    origen = vertices[arista["origen"]]
    return "L" + str(origen["linea"]) + " " + arista["etiqueta"]


def _parametros(linea, java):
    coincidencia = re.search(r"\(([^)]*)\)", linea)
    if not coincidencia:
        return []
    nombres = []
    for parte in coincidencia.group(1).split(","):
        parte = parte.strip()
        if not parte:
            continue
        if java:
            nombres.append(parte.split()[-1])
        else:
            nombre = parte.split(":")[0].split("=")[0].strip().lstrip("*")
            if nombre not in ("self", "cls"):
                nombres.append(nombre)
    return nombres


def _valor_esperado(salida, java):
    partes = salida.split(None, 1)
    if len(partes) == 2 and partes[0] == "return" and LITERAL.match(partes[1].rstrip(";").strip()):
        return partes[1].rstrip(";").strip()
    return None


def _comentarios(caso, prefijo):
    lineas = [prefijo + "Recorrido: " + caso["recorrido"] + " → " + caso["salida"]]
    if caso["valores"]:
        lineas.append(prefijo + "Prepara los datos para que:")
        for atomo, valor in caso["valores"]:
            lineas.append(prefijo + "    " + atomo + "  sea  " + ("verdadero" if valor else "falso"))
    elif caso["valores"] is None:
        lineas.append(prefijo + "Las condiciones dependen de valores que cambian en el camino (bucle).")
    return lineas


def _unittest(ruta, clase, nombre, parametros, casos):
    modulo = re.sub(r"\.py$", "", ruta.replace("\\", "/").split("/")[-1])
    importado = clase or nombre
    texto = ["import unittest", "", "from " + modulo + " import " + importado, "", "",
             "class Prueba" + "".join(p.capitalize() for p in nombre.split("_")) + "(unittest.TestCase):"]
    llamada = (clase + "()." if clase else "") + nombre + "(" + ", ".join(parametros) + ")"
    for caso in casos:
        texto += ["", "    def test_camino_" + str(caso["numero"]) + "(self):"]
        texto += _comentarios(caso, "        # ")
        for parametro in parametros:
            texto.append("        " + parametro + " = None  # completa este dato")
        esperado = _valor_esperado(caso["salida"], False)
        if caso["salida"].startswith("raise"):
            texto.append("        with self.assertRaises(Exception):")
            texto.append("            " + llamada)
        elif esperado is not None:
            texto.append("        self.assertEqual(" + esperado + ", " + llamada + ")")
        else:
            texto.append("        resultado = " + llamada)
            texto.append("        # Esperado: " + caso["salida"])
    texto += ["", "", 'if __name__ == "__main__":', "    unittest.main()"]
    return "\n".join(texto) + "\n"


def _junit(clase, nombre, parametros, casos):
    texto = ["import org.junit.jupiter.api.Test;", "import static org.junit.jupiter.api.Assertions.*;",
             "", "class " + clase + "Test {"]
    if nombre == clase:
        llamada = "new " + clase + "(" + ", ".join(parametros) + ")"
    else:
        llamada = "new " + clase + "()." + nombre + "(" + ", ".join(parametros) + ")"
    for caso in casos:
        texto += ["", "    @Test", "    void camino" + str(caso["numero"]) + "() {"]
        texto += _comentarios(caso, "        // ")
        for parametro in parametros:
            texto.append("        var " + parametro + " = /* completa este dato */ null;")
        esperado = _valor_esperado(caso["salida"], True)
        if caso["salida"].startswith("throw"):
            texto.append("        assertThrows(Exception.class, () -> " + llamada + ");")
        elif esperado is not None:
            texto.append("        assertEquals(" + esperado + ", " + llamada + ");")
        else:
            texto.append("        var resultado = " + llamada + ";")
            texto.append("        // Esperado: " + caso["salida"])
        texto.append("    }")
    texto.append("}")
    return "\n".join(texto) + "\n"


# ====================================================================== reporte
def reporte_markdown(proyecto):
    texto = ["# Revisión de condiciones: " + proyecto["nombre"], "",
             "Generado con Regla Comprobada. Salud del proyecto: **" + str(proyecto["salud"]) + "/100**.", "",
             "| Archivo | Salud | Problemas graves | Avisos | Simplificables |", "|---|---|---|---|---|"]
    for archivo in sorted(proyecto["archivos"], key=lambda a: (a["salud"] is None, a["salud"] or 0)):
        conteo = archivo["conteo"]
        texto.append("| " + archivo["nombre"] + " | " + str(archivo["salud"] if archivo["salud"] is not None else "error")
                     + " | " + str(conteo["mal"]) + " | " + str(conteo["aviso"]) + " | " + str(conteo["info"]) + " |")
    for archivo in proyecto["archivos"]:
        if not archivo["hallazgos"] and not archivo["errores"]:
            continue
        texto += ["", "## " + archivo["nombre"], ""]
        for error in archivo["errores"]:
            texto.append("- **Error:** " + error)
        for hallazgo in archivo["hallazgos"]:
            texto.append("- **Línea " + str(hallazgo["linea"]) + " — " + hallazgo["titulo"] + "**"
                         + (" (`" + hallazgo["funcion"] + "`)" if hallazgo["funcion"] else "")
                         + ": `" + hallazgo["condicion"] + "`. " + hallazgo["detalle"])
            if hallazgo["sugerencia"]:
                texto.append("  - Sugerencia: `" + hallazgo["sugerencia"] + "`")
    texto += ["", "## Funciones", "", "| Función | Archivo | Complejidad ciclomática | Caminos | Imposibles |",
              "|---|---|---|---|---|"]
    for archivo in proyecto["archivos"]:
        for funcion in archivo["funciones"]:
            texto.append("| " + funcion["nombre"] + " | " + archivo["nombre"] + " | " + str(funcion["complejidad"])
                         + " | " + str(len(funcion["caminos"])) + " | "
                         + str(sum(1 for c in funcion["caminos"] if c["cerrado"])) + " |")
    return "\n".join(texto) + "\n"
