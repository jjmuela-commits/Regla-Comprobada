"""Estructura común que producen los lectores de Python y de Java.

Un archivo de código se reduce a lo que importa para revisar condiciones: una lista de
bloques. Cada bloque tiene una o más ramas (if, else if / elif, while, for...) y cada rama
tiene su condición convertida en una regla lógica y su propio cuerpo de bloques.

Las partes de una condición que no son lógicas (comparaciones, llamadas a métodos,
atributos) se tratan como variables proposicionales: «átomos». La misma comparación
escrita de dos formas (`edad >= 18` y `not edad < 18`) se reconoce como el mismo átomo.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional

from reglacomprobada.modelo.nodo import Nodo

# Tipos de rama
IF = "if"
ELSE_IF = "else if"
ELIF = "elif"
WHILE = "while"
DO_WHILE = "do-while"
FOR = "for"
BLOQUE = "bloque"        # try, with, switch...: conserva lo que se sabe
FUNCION = "función"      # cuerpo de función, clase o lambda: empieza sin saber nada
SALIDA = "salida"        # return, raise / throw, break, continue: no tiene condición

TERMINAN = ("return", "raise", "throw", "break", "continue")

TIPOS_BUCLE = (WHILE, DO_WHILE, FOR)

COMPLEMENTOS = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">",
                "is": "is not", "is not": "is", "in": "not in", "not in": "in"}
IDENTIFICADOR = re.compile(r"[A-Za-z_]\w*")


@dataclass
class Atomo:
    variable: str              # nombre interno (p1, p2...)
    texto: str                 # cómo se muestra: «edad < 18»
    izquierda: str = ""        # partes de la comparación, si lo es
    operador: str = ""
    derecha: str = ""

    def texto_negado(self):
        """`edad < 18` negado se escribe `edad >= 18`, no `not edad < 18`."""
        if self.operador in COMPLEMENTOS:
            return self.izquierda + " " + COMPLEMENTOS[self.operador] + " " + self.derecha
        return None

    @property
    def nombres(self):
        return set(IDENTIFICADOR.findall(self.texto))


class TablaAtomos:
    """Asigna una variable a cada átomo distinto del archivo."""

    def __init__(self):
        self._por_clave = {}
        self._por_variable = {}

    def atomo(self, texto, izquierda="", operador="", derecha=""):
        clave = re.sub(r"\s+", "", texto)
        if clave not in self._por_clave:
            variable = "p" + str(len(self._por_clave) + 1)
            nuevo = Atomo(variable, " ".join(texto.split()), izquierda, operador, derecha)
            self._por_clave[clave] = nuevo
            self._por_variable[variable] = nuevo
        return Nodo.variable(self._por_clave[clave].variable)

    def comparacion(self, izquierda, operador, derecha, es_literal_izq, es_literal_der):
        """Normaliza una comparación y devuelve el nodo (quizá negado) que la representa.

        Solo quedan ==, <, >, is e in: != es «no ==», >= es «no <» y <= es «no >». La
        constante va a la derecha y, si no hay constante, los lados se ordenan, para que
        `18 <= edad` y `edad >= 18` den el mismo átomo.
        """
        negar = False
        if operador in ("!=", "is not", "not in", ">=", "<="):
            operador = COMPLEMENTOS[operador]
            negar = True
        if operador in ("==", "is"):
            if es_literal_izq or (not es_literal_der and izquierda > derecha):
                izquierda, derecha = derecha, izquierda
        elif operador in ("<", ">"):
            if es_literal_izq and not es_literal_der:
                izquierda, derecha = derecha, izquierda
                operador = "<" if operador == ">" else ">"
            elif not es_literal_izq and not es_literal_der and izquierda > derecha:
                izquierda, derecha = derecha, izquierda
                operador = "<" if operador == ">" else ">"
        nodo = self.atomo(izquierda + " " + operador + " " + derecha, izquierda, operador, derecha)
        return Nodo.negacion(nodo) if negar else nodo

    def buscar(self, variable):
        return self._por_variable.get(variable)

    @property
    def atomos(self):
        return list(self._por_variable.values())


@dataclass
class Rama:
    tipo: str
    linea: int
    texto: str = ""                         # condición tal como está en el código
    regla: Optional[Nodo] = None            # None: sin condición o no se pudo traducir
    cuerpo: List["Bloque"] = field(default_factory=list)
    modificados_cuerpo: set = field(default_factory=set)   # nombres asignados en el cuerpo
    condicion_vale_en_cuerpo: bool = True   # en do-while el cuerpo corre antes de evaluar
    nombre: str = ""                        # función o clase; en una salida: return, break...
    es_clase: bool = False


@dataclass
class Bloque:
    ramas: List[Rama]
    cuerpo_else: List["Bloque"] = field(default_factory=list)
    modificados_antes: set = field(default_factory=set)    # asignados antes, en el mismo cuerpo
    modificados_previos: set = field(default_factory=set)  # asignados desde el bloque anterior
    modificados_propios: set = field(default_factory=set)  # asignados dentro de este bloque

    @property
    def tipo(self):
        return self.ramas[0].tipo


@dataclass
class ArchivoAnalizado:
    lenguaje: str
    bloques: List[Bloque]
    atomos: TablaAtomos
    errores: List[str] = field(default_factory=list)


def termina(cuerpo):
    """True si el cuerpo siempre sale antes de acabar (return, raise, break o continue),
    directamente o con un if / else cuyas ramas salen todas."""
    for bloque in cuerpo:
        if bloque.tipo == SALIDA and bloque.ramas[0].nombre in TERMINAN:
            return True
        if (bloque.tipo in (IF,) and bloque.cuerpo_else and termina(bloque.cuerpo_else)
                and all(termina(rama.cuerpo) for rama in bloque.ramas)):
            return True
    return False


def tiene_break(cuerpo):
    """True si hay un break que sale de este bucle (no cuenta los de bucles internos)."""
    for bloque in cuerpo:
        if bloque.tipo == SALIDA and bloque.ramas[0].nombre == "break":
            return True
        if bloque.tipo in TIPOS_BUCLE or bloque.tipo == FUNCION:
            continue
        if any(tiene_break(rama.cuerpo) for rama in bloque.ramas) or tiene_break(bloque.cuerpo_else):
            return True
    return False
