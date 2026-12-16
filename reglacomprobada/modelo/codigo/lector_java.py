"""Lee un archivo de Java sin bibliotecas externas.

No es un compilador: un analizador léxico separa el texto en fichas (saltando comentarios
y cadenas) y un analizador descendente recursivo reconoce solo lo que importa para
revisar condiciones: if / else if / else, while, do-while, for, try, switch, los bloques
y, dentro de cada condición, los operadores !, && y ||.
"""
import re
from dataclasses import dataclass

from reglacomprobada.modelo.codigo.estructura import (
    BLOQUE, DO_WHILE, ELSE_IF, FOR, FUNCION, IF, SALIDA, WHILE, ArchivoAnalizado, Bloque, Rama,
    TablaAtomos)
from reglacomprobada.modelo.nodo import Nodo

PATRON_FICHA = re.compile(r"""
    (?P<espacio>\s+)
  | (?P<comentario>//[^\n]*|/\*.*?\*/)
  | (?P<bloque_texto>\"\"\".*?\"\"\")
  | (?P<cadena>"(?:\\.|[^"\\\n])*")
  | (?P<caracter>'(?:\\.|[^'\\\n])+')
  | (?P<numero>\d[\w.]*)
  | (?P<identificador>[A-Za-z_$][\w$]*)
  | (?P<operador>>>>=|<<=|>>=|>>>|->|::|\+\+|--|&&|\|\||==|!=|<=|>=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<|>>|[^\s\w])
""", re.VERBOSE | re.DOTALL)

COMPARADORES = ("==", "!=", "<", ">", "<=", ">=")
ASIGNACIONES = ("=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", ">>>=")
LITERALES = ("numero", "cadena", "caracter", "bloque_texto")
PALABRAS_LITERAL = ("true", "false", "null")
# Después de un bloque {...} que forma parte de una expresión (lambda, clase anónima,
# arreglo) sigue alguna de estas fichas; si no, el bloque era el cuerpo de un método o clase.
CONTINUAN_EXPRESION = (")", ",", ";", ".", "]")


@dataclass
class Ficha:
    texto: str
    clase: str
    linea: int
    inicio: int
    fin: int


def separar_fichas(codigo):
    fichas = []
    linea = 1
    for coincidencia in PATRON_FICHA.finditer(codigo):
        clase = coincidencia.lastgroup
        texto = coincidencia.group()
        if clase not in ("espacio", "comentario"):
            fichas.append(Ficha(texto, clase, linea, coincidencia.start(), coincidencia.end()))
        linea += texto.count("\n")
    return fichas


class LectorJava:

    def leer(self, codigo):
        self._codigo = codigo
        self._fichas = separar_fichas(codigo)
        self._atomos = TablaAtomos()
        self._errores = []
        bloques, _ = self._secuencia(0, hasta_llave=False)
        return ArchivoAnalizado("java", bloques, self._atomos, self._errores)

    # ------------------------------------------------------------------ utilidades
    def _texto(self, i):
        return self._fichas[i].texto if i < len(self._fichas) else ""

    def _cierre(self, i):
        """Índice del cierre que corresponde a la apertura en i: ( ), { } o [ ]."""
        pares = {"(": ")", "{": "}", "[": "]"}
        apertura = self._texto(i)
        cierre = pares[apertura]
        nivel = 0
        for j in range(i, len(self._fichas)):
            texto = self._fichas[j].texto
            if texto == apertura:
                nivel += 1
            elif texto == cierre:
                nivel -= 1
                if nivel == 0:
                    return j
        return len(self._fichas) - 1

    def _fuente(self, desde, hasta):
        """Texto original entre las fichas desde..hasta (inclusive), en una línea."""
        if desde > hasta:
            return ""
        texto = self._codigo[self._fichas[desde].inicio:self._fichas[hasta].fin]
        return " ".join(texto.split())

    # ------------------------------------------------------------------ estructura
    def _secuencia(self, i, hasta_llave=True):
        """Lee sentencias hasta la llave que cierra el bloque; devuelve (bloques, índice)."""
        bloques = []
        inicio = i
        ultimo = i          # dónde terminó la última sentencia que produjo bloques
        while i < len(self._fichas):
            if self._texto(i) == "}" and hasta_llave:
                return bloques, i + 1
            if self._texto(i) == "}":
                i += 1
                continue
            anterior = i
            nuevos, i = self._sentencia(i)
            if not nuevos:
                continue
            modificados = nombres_modificados(self._fichas[inicio:anterior])
            previos = nombres_modificados(self._fichas[ultimo:anterior])
            propios = nombres_modificados(self._fichas[anterior:i])
            for k, bloque in enumerate(nuevos):
                bloque.modificados_antes = modificados
                bloque.modificados_previos = previos if k == 0 else set()
                bloque.modificados_propios = propios
            ultimo = i
            bloques.extend(nuevos)
        return bloques, i

    def _sentencia(self, i):
        palabra = self._texto(i)
        if palabra == "{":
            bloques, fin = self._secuencia(i + 1)
            return [Bloque([Rama(BLOQUE, self._fichas[i].linea, cuerpo=bloques)])], fin
        if palabra == "if" and self._texto(i + 1) == "(":
            return self._si(i)
        if palabra in ("case", "default"):
            j = i
            while j < len(self._fichas) and self._texto(j) not in (":", "->", "{", "}"):
                j += 1
            return [], (j + 1 if self._texto(j) in (":", "->") else j)
        if palabra == "while" and self._texto(i + 1) == "(":
            cierre = self._cierre(i + 1)
            cuerpo, fin = self._sentencia(cierre + 1)
            rama = self._rama(WHILE, i, i + 2, cierre - 1, cuerpo)
            rama.modificados_cuerpo = nombres_modificados(self._fichas[cierre + 1:fin])
            return [Bloque([rama])], fin
        if palabra == "do":
            cuerpo, fin = self._sentencia(i + 1)
            if self._texto(fin) == "while" and self._texto(fin + 1) == "(":
                cierre = self._cierre(fin + 1)
                rama = self._rama(DO_WHILE, fin, fin + 2, cierre - 1, cuerpo)
                rama.condicion_vale_en_cuerpo = False
                rama.modificados_cuerpo = nombres_modificados(self._fichas[i:fin])
                return [Bloque([rama])], self._saltar_punto_y_coma(cierre + 1)
            return cuerpo, fin
        if palabra in ("for", "switch", "synchronized", "catch") and self._texto(i + 1) == "(":
            cierre = self._cierre(i + 1)
            cuerpo, fin = self._sentencia(cierre + 1)
            if palabra == "for":
                rama = Rama(FOR, self._fichas[i].linea, cuerpo=cuerpo)
                rama.modificados_cuerpo = nombres_modificados(self._fichas[i:fin])
            else:
                rama = Rama(BLOQUE, self._fichas[i].linea, cuerpo=cuerpo)
            return [Bloque([rama])], fin
        if palabra in ("try", "finally", "else") and self._texto(i + 1) != "(":
            cuerpo, fin = self._sentencia(i + 1)
            return [Bloque([Rama(BLOQUE, self._fichas[i].linea, cuerpo=cuerpo)])], fin
        if palabra == "try" and self._texto(i + 1) == "(":       # try-with-resources
            cierre = self._cierre(i + 1)
            cuerpo, fin = self._sentencia(cierre + 1)
            return [Bloque([Rama(BLOQUE, self._fichas[i].linea, cuerpo=cuerpo)])], fin
        if palabra in ("return", "throw", "break", "continue"):
            bloques, fin = self._sentencia_simple(i)
            hasta = fin - 2 if self._texto(fin - 1) == ";" else fin - 1
            salida = Rama(SALIDA, self._fichas[i].linea, self._fuente(i, hasta), nombre=palabra)
            return [Bloque([salida])] + bloques, fin
        return self._sentencia_simple(i)

    def _nombre_declaracion(self, desde, llave):
        """Nombre del método o clase cuya llave de apertura está en `llave`."""
        textos = [self._texto(k) for k in range(desde, llave)]
        for palabra in ("class", "interface", "enum", "record"):
            if palabra in textos:
                k = textos.index(palabra)
                return (textos[k + 1] if k + 1 < len(textos) else palabra), True
        if textos and textos[-1] == "->":
            return "lambda", False
        k = llave - 1
        while k >= desde and self._texto(k) != ")":
            k -= 1
        nivel = 0
        while k >= desde:
            if self._texto(k) == ")":
                nivel += 1
            elif self._texto(k) == "(":
                nivel -= 1
                if nivel == 0:
                    break
            k -= 1
        if k - 1 >= desde and self._fichas[k - 1].clase == "identificador":
            return self._texto(k - 1), False
        return "", False

    def _sentencia_simple(self, i):
        """Declaraciones, expresiones, métodos y clases. Los bloques {...} que aparecen
        aquí (cuerpos de métodos, lambdas, clases anónimas) empiezan sin saber nada."""
        bloques = []
        inicio = i
        while i < len(self._fichas):
            texto = self._texto(i)
            if texto == ";":
                return bloques, i + 1
            if texto == "}":
                return bloques, i
            if texto in ("(", "["):
                fin_grupo = self._cierre(i)
                bloques.extend(self._bloques_en_grupo(i + 1, fin_grupo))
                i = fin_grupo + 1
                continue
            if texto == "{":
                nombre, es_clase = self._nombre_declaracion(inicio, i)
                linea = self._fichas[i].linea
                cuerpo, i = self._secuencia(i + 1)
                bloques.append(Bloque([Rama(FUNCION, linea, cuerpo=cuerpo, nombre=nombre,
                                            es_clase=es_clase)]))
                if self._texto(i) not in CONTINUAN_EXPRESION:
                    return bloques, i
                continue
            i += 1
        return bloques, i

    def _bloques_en_grupo(self, desde, hasta):
        """Lambdas con cuerpo {...} dentro de paréntesis: x.forEach(y -> { if ... })."""
        bloques = []
        j = desde
        while j < hasta:
            if self._texto(j) == "{":
                cierre = self._cierre(j)
                cuerpo, _ = self._secuencia(j + 1)
                bloques.append(Bloque([Rama(FUNCION, self._fichas[j].linea, cuerpo=cuerpo,
                                            nombre="lambda")]))
                j = cierre + 1
            else:
                j += 1
        return bloques

    def _saltar_punto_y_coma(self, i):
        return i + 1 if self._texto(i) == ";" else i

    def _si(self, i):
        ramas = []
        tipo = IF
        cuerpo_else = []
        while True:
            cierre = self._cierre(i + 1)
            cuerpo, fin = self._sentencia(cierre + 1)
            ramas.append(self._rama(tipo, i, i + 2, cierre - 1, cuerpo))
            if self._texto(fin) != "else":
                return [Bloque(ramas, cuerpo_else)], fin
            if self._texto(fin + 1) == "if" and self._texto(fin + 2) == "(":
                i = fin + 1
                tipo = ELSE_IF
                continue
            cuerpo_else, fin = self._sentencia(fin + 1)
            return [Bloque(ramas, cuerpo_else)], fin

    def _rama(self, tipo, indice_palabra, desde, hasta, cuerpo):
        texto = self._fuente(desde, hasta)
        try:
            regla = self._expresion(desde, hasta + 1)
        except (IndexError, ValueError):
            regla = None
        return Rama(tipo, self._fichas[indice_palabra].linea, texto, regla, cuerpo)

    # ------------------------------------------------------------------ condición -> regla
    def _partir(self, desde, hasta, separador):
        """Divide desde..hasta (excluido) por el separador que esté fuera de paréntesis."""
        partes = []
        nivel = 0
        inicio = desde
        for j in range(desde, hasta):
            texto = self._fichas[j].texto
            if texto in ("(", "[", "{"):
                nivel += 1
            elif texto in (")", "]", "}"):
                nivel -= 1
            elif nivel == 0 and texto == separador:
                partes.append((inicio, j))
                inicio = j + 1
        partes.append((inicio, hasta))
        return partes

    def _hay_afuera(self, desde, hasta, textos):
        return any(len(self._partir(desde, hasta, texto)) > 1 for texto in textos)

    def _expresion(self, desde, hasta):
        if desde >= hasta:
            raise ValueError("condición vacía")
        # Un operador ternario o una asignación dentro de la condición: todo es un átomo.
        if self._hay_afuera(desde, hasta, ("?",) + ASIGNACIONES):
            return self._atomos.atomo(self._fuente(desde, hasta - 1))
        o = self._partir(desde, hasta, "||")
        if len(o) > 1:
            return Nodo.disyuncion([self._expresion(a, b) for a, b in o])
        y = self._partir(desde, hasta, "&&")
        if len(y) > 1:
            return Nodo.conjuncion([self._expresion(a, b) for a, b in y])
        if self._texto(desde) == "!":
            return Nodo.negacion(self._expresion(desde + 1, hasta))
        if self._texto(desde) == "(" and self._cierre(desde) == hasta - 1:
            return self._expresion(desde + 1, hasta - 1)
        return self._atomo(desde, hasta)

    def _atomo(self, desde, hasta):
        if hasta - desde == 1 and self._texto(desde) in ("true", "false"):
            return Nodo.constante(self._texto(desde) == "true")
        comparaciones = [j for j in range(desde, hasta)
                         if self._fichas[j].texto in COMPARADORES and self._nivel(desde, j) == 0]
        if len(comparaciones) == 1:
            j = comparaciones[0]
            return self._atomos.comparacion(
                self._fuente(desde, j - 1), self._fichas[j].texto, self._fuente(j + 1, hasta - 1),
                self._es_literal(desde, j), self._es_literal(j + 1, hasta))
        return self._atomos.atomo(self._fuente(desde, hasta - 1))

    def _nivel(self, desde, j):
        nivel = 0
        for k in range(desde, j):
            texto = self._fichas[k].texto
            if texto in ("(", "[", "{"):
                nivel += 1
            elif texto in (")", "]", "}"):
                nivel -= 1
        return nivel

    def _es_literal(self, desde, hasta):
        fichas = self._fichas[desde:hasta]
        if fichas and fichas[0].texto == "-":
            fichas = fichas[1:]
        return (len(fichas) == 1
                and (fichas[0].clase in LITERALES or fichas[0].texto in PALABRAS_LITERAL))


def nombres_modificados(fichas):
    """Nombres que pueden cambiar en estas fichas: asignaciones (x = ..., x.y += ...),
    incrementos (x++, --x) y llamadas a métodos que empiezan una sentencia (x.metodo();)."""
    nombres = set()
    inicio_sentencia = True
    for k, ficha in enumerate(fichas):
        texto = ficha.texto
        if texto in ASIGNACIONES or texto in ("++", "--"):
            # Retrocede hasta el comienzo de x.y[z] para quedarse con x.
            j = k - 1
            nivel = 0
            while j >= 0:
                anterior = fichas[j]
                if anterior.texto in ("]", ")"):
                    nivel += 1
                elif anterior.texto in ("[", "("):
                    if nivel == 0:
                        break
                    nivel -= 1
                elif nivel == 0 and anterior.texto != ".":
                    if anterior.clase != "identificador":
                        break
                    # «int x = 5»: dos identificadores seguidos; el de la izquierda es el tipo.
                    if j + 1 < k and fichas[j + 1].clase == "identificador":
                        break
                j -= 1
            base = fichas[j + 1] if j + 1 < k else None
            if base is not None and base.clase == "identificador":
                nombres.add(base.texto)
                if base.texto == "this" and j + 3 < k:
                    nombres.add(fichas[j + 3].texto)
            elif texto in ("++", "--") and k + 1 < len(fichas) and fichas[k + 1].clase == "identificador":
                nombres.add(fichas[k + 1].texto)
        if (inicio_sentencia and ficha.clase == "identificador" and k + 1 < len(fichas)
                and fichas[k + 1].texto == "."):
            nombres.add(texto)
        inicio_sentencia = texto in (";", "{", "}")
    return nombres
