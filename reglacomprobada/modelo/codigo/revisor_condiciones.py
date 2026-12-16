"""Revisa las condiciones de un archivo de Python o Java.

Para cada if / elif / else if / while se conoce lo que ya es cierto en ese punto del
programa («hechos»): las condiciones de los if que lo rodean y la negación de las ramas
anteriores de la misma cadena. Con tablas de verdad se detecta:

  * NUNCA          la condición es una contradicción: el bloque es código muerto.
  * SIEMPRE        la condición es una tautología: el if no filtra nada.
  * INALCANZABLE   con lo que ya se sabe, la condición no puede cumplirse.
  * REDUNDANTE     con lo que ya se sabe, la condición siempre se cumple.
  * PARTE_SOBRA    una parte del and / or ya está decidida por lo que se sabe.
  * SIMPLIFICABLE  las leyes de la lógica dan una condición más corta y equivalente.

Cada comparación o llamada se trata como una variable independiente. Por eso el revisor
puede pasar por alto algún problema, pero lo que reporta es seguro: si una fórmula es
contradictoria para todas las combinaciones, también lo es para las que de verdad pueden
ocurrir. Lo que se sabe de una variable se olvida cuando el código la vuelve a asignar.
"""
import itertools
from dataclasses import dataclass, field
from typing import List, Optional

from reglacomprobada.modelo.codigo.estructura import (
    BLOQUE, DO_WHILE, ELIF, ELSE_IF, FUNCION, IF, SALIDA, TIPOS_BUCLE, WHILE, termina, tiene_break)
from reglacomprobada.modelo.codigo.lector_java import LectorJava
from reglacomprobada.modelo.codigo.lector_python import LectorPython
from reglacomprobada.modelo.nodo import Nodo
from reglacomprobada.modelo.simplificador import Simplificador
from reglacomprobada.modelo.tipo_nodo import TipoNodo

MAXIMO_VARIABLES = 14

NUNCA = "nunca"
SIEMPRE = "siempre"
INALCANZABLE = "inalcanzable"
REDUNDANTE = "redundante"
PARTE_SOBRA = "parte que sobra"
SIMPLIFICABLE = "simplificable"

GRAVEDAD = {NUNCA: "mal", INALCANZABLE: "mal", SIEMPRE: "aviso", REDUNDANTE: "aviso",
            PARTE_SOBRA: "aviso", SIMPLIFICABLE: "info"}


@dataclass
class Hecho:
    regla: Nodo
    linea: int
    texto: str
    de_cadena: bool = False     # negación de una rama anterior del mismo if / elif
    de_salida: bool = False     # viene de un return temprano o de un bucle que terminó


@dataclass
class Hallazgo:
    linea: int
    tipo: str
    titulo: str
    detalle: str
    condicion: str
    sugerencia: Optional[str] = None
    lineas_relacionadas: List[int] = field(default_factory=list)
    atomos: List[str] = field(default_factory=list)
    tipo_rama: str = ""                                   # if, elif, while...
    regla: Optional[Nodo] = None                          # la condición como regla lógica
    conocidos: List[Hecho] = field(default_factory=list)  # lo que se sabía y causa el hallazgo
    nueva: Optional[Nodo] = None                          # condición propuesta, si la hay

    @property
    def gravedad(self):
        return GRAVEDAD[self.tipo]


@dataclass
class ResultadoRevision:
    lenguaje: str
    hallazgos: List[Hallazgo]
    condiciones: int
    errores: List[str]


def es_tautologia(regla):
    """True / False, o None si tiene demasiadas variables para la tabla de verdad."""
    variables = sorted(regla.variables())
    if len(variables) > MAXIMO_VARIABLES:
        return None
    for valores in itertools.product((True, False), repeat=len(variables)):
        if not regla.evaluar(dict(zip(variables, valores))):
            return False
    return True


def es_contradiccion(regla):
    resultado = es_tautologia(Nodo.negacion(regla))
    return resultado


def implica(antecedente, consecuente):
    return es_tautologia(Nodo.disyuncion([Nodo.negacion(antecedente), consecuente]))


class Escritor:
    """Escribe una regla con la sintaxis del lenguaje original y sus átomos reales."""

    def __init__(self, lenguaje, atomos):
        self._java = lenguaje == "java"
        self._atomos = atomos

    def escribir(self, regla, precedencia=0):
        tipo = regla.tipo
        if tipo == TipoNodo.VARIABLE:
            return self._atomo(regla.nombre)
        if tipo == TipoNodo.CONSTANTE:
            if self._java:
                return "true" if regla.valor else "false"
            return "True" if regla.valor else "False"
        if tipo == TipoNodo.NEGACION:
            hijo = regla.hijos[0]
            if hijo.tipo == TipoNodo.VARIABLE:
                atomo = self._atomos.buscar(hijo.nombre)
                negado = atomo.texto_negado() if atomo else None
                if negado:
                    return negado
                if self._java and not self._simple(atomo.texto if atomo else hijo.nombre):
                    return "!(" + self._atomo(hijo.nombre, envolver=False) + ")"
            texto = ("!" if self._java else "not ") + self.escribir(hijo, 3)
            return "(" + texto + ")" if precedencia > 3 else texto
        if tipo in (TipoNodo.IMPLICACION, TipoNodo.BICONDICIONAL):
            regla = Nodo.disyuncion([Nodo.negacion(regla.hijos[0]), regla.hijos[1]])
            tipo = TipoNodo.DISYUNCION
        if tipo == TipoNodo.CONJUNCION:
            propia, separador = 2, (" && " if self._java else " and ")
        else:
            propia, separador = 1, (" || " if self._java else " or ")
        texto = separador.join(self.escribir(hijo, propia + 1) for hijo in regla.hijos)
        return "(" + texto + ")" if precedencia > propia else texto

    def _atomo(self, variable, envolver=True):
        atomo = self._atomos.buscar(variable)
        texto = atomo.texto if atomo else variable
        if envolver and ("?" in texto or " = " in texto or " if " in texto):
            return "(" + texto + ")"
        return texto

    @staticmethod
    def _simple(texto):
        return all(caracter.isalnum() or caracter in "_.$()\"'," for caracter in texto.replace(" ", ""))


class RevisorCondiciones:

    def __init__(self):
        self._simplificador = Simplificador()

    def revisar(self, codigo, lenguaje):
        lector = LectorJava() if lenguaje == "java" else LectorPython()
        archivo = lector.leer(codigo)
        self.archivo = archivo
        self._atomos = archivo.atomos
        self._escritor = Escritor(lenguaje, archivo.atomos)
        self._hallazgos = []
        self._condiciones = 0
        self._recorrer(archivo.bloques, [])
        self._hallazgos.sort(key=lambda hallazgo: hallazgo.linea)
        return ResultadoRevision(lenguaje, self._hallazgos, self._condiciones, archivo.errores)

    def revisar_archivo(self, ruta):
        with open(ruta, encoding="utf-8") as archivo:
            codigo = archivo.read()
        return self.revisar(codigo, lenguaje_de(ruta)), codigo

    # ------------------------------------------------------------------ recorrido
    def _recorrer(self, bloques, hechos):
        ganados = []    # lo que se sabe después de un return temprano o de un bucle terminado
        for bloque in bloques:
            ganados = self._olvidar(ganados, bloque.modificados_previos)
            hechos_bloque = self._olvidar(hechos, bloque.modificados_antes) + ganados
            previas = []
            for rama in bloque.ramas:
                if rama.tipo == SALIDA:
                    continue
                if rama.tipo == FUNCION:
                    self._recorrer(rama.cuerpo, [])
                    continue
                if rama.tipo == BLOQUE:
                    self._recorrer(rama.cuerpo, hechos_bloque)
                    continue
                contexto = hechos_bloque + previas
                if rama.tipo in TIPOS_BUCLE:
                    contexto = self._olvidar(contexto, rama.modificados_cuerpo)
                if rama.regla is not None:
                    self._condiciones += 1
                    self._analizar(rama, contexto)
                dentro = list(contexto)
                if rama.regla is not None and rama.condicion_vale_en_cuerpo:
                    dentro.append(Hecho(rama.regla, rama.linea, rama.texto))
                self._recorrer(rama.cuerpo, dentro)
                if rama.regla is not None:
                    previas.append(Hecho(Nodo.negacion(rama.regla), rama.linea,
                                         "no se cumplió: " + rama.texto, de_cadena=True))
            self._recorrer(bloque.cuerpo_else, hechos_bloque + previas)
            ganados = self._olvidar(ganados, bloque.modificados_propios) + self._ganados(bloque)

    @staticmethod
    def _ganados(bloque):
        """Hechos que valen justo después del bloque.

        * Un if / elif cuyas ramas salen todas (return, raise...) y que no tiene else que
          también salga: después del bloque ninguna de sus condiciones se cumplió.
        * Un while sin break: si se sale del bucle es porque su condición dejó de cumplirse.
        """
        primera = bloque.ramas[0]
        if primera.tipo == IF and all(termina(rama.cuerpo) for rama in bloque.ramas):
            if bloque.cuerpo_else and termina(bloque.cuerpo_else):
                return []
            return [Hecho(Nodo.negacion(rama.regla), rama.linea, "sale antes si " + rama.texto,
                          de_salida=True)
                    for rama in bloque.ramas if rama.regla is not None]
        if (primera.tipo in (WHILE, DO_WHILE) and primera.regla is not None
                and primera.regla.tipo != TipoNodo.CONSTANTE and not tiene_break(primera.cuerpo)):
            return [Hecho(Nodo.negacion(primera.regla), primera.linea,
                          "el bucle termina cuando deja de cumplirse " + primera.texto,
                          de_salida=True)]
        return []

    def _nombres(self, regla):
        nombres = set()
        for variable in regla.variables():
            atomo = self._atomos.buscar(variable)
            if atomo is not None:
                nombres |= atomo.nombres
        return nombres

    def _olvidar(self, hechos, modificados):
        if not modificados:
            return list(hechos)
        return [hecho for hecho in hechos if not (self._nombres(hecho.regla) & modificados)]

    def _relevantes(self, hechos, regla):
        """Solo los hechos que comparten variables (directa o indirectamente) con la regla."""
        variables = set(regla.variables())
        elegidos = []
        cambio = True
        restantes = list(hechos)
        while cambio:
            cambio = False
            for hecho in list(restantes):
                if hecho.regla.variables() & variables:
                    elegidos.append(hecho)
                    variables |= hecho.regla.variables()
                    restantes.remove(hecho)
                    cambio = True
        if len(variables) > MAXIMO_VARIABLES:
            return []
        return elegidos

    # ------------------------------------------------------------------ análisis de una rama
    def _analizar(self, rama, hechos):
        regla = rama.regla
        if regla.tipo == TipoNodo.CONSTANTE:      # while True: / if (false) son intencionales
            return
        atomos = [self._atomos.buscar(v).texto for v in sorted(regla.variables(),
                                                                key=lambda v: int(v[1:]))]

        def reportar(tipo, titulo, detalle, sugerencia=None, lineas=(), conocidos=(), nueva=None):
            self._hallazgos.append(Hallazgo(rama.linea, tipo, titulo, detalle, rama.texto,
                                            sugerencia, sorted(set(lineas)), atomos, rama.tipo,
                                            regla, list(conocidos), nueva))

        if es_contradiccion(regla):
            reportar(NUNCA, "Nunca se cumple",
                     "Es una contradicción: el bloque es código muerto.",
                     "Quitar el bloque o corregir la condición")
            return
        if es_tautologia(regla):
            reportar(SIEMPRE, "Siempre se cumple",
                     "Es una tautología: el " + rama.tipo + " no filtra nada.",
                     "Quitar el " + rama.tipo + " y dejar solo su contenido")
            return
        hechos = self._relevantes(hechos, regla)
        if hechos:
            conocido = Nodo.conjuncion([hecho.regla for hecho in hechos])
            if es_contradiccion(Nodo.conjuncion([conocido, regla])):
                culpables = ([h for h in hechos if es_contradiccion(Nodo.conjuncion([h.regla, regla]))]
                             or hechos)
                if all(h.de_cadena for h in culpables):
                    detalle = self._citar(culpables).capitalize() + " ya atrapa todos estos casos."
                elif all(h.de_cadena or h.de_salida for h in culpables):
                    detalle = ("A este punto solo se llega si no se cumplió lo de "
                               + self._citar(culpables) + ", y entonces esta condición es imposible.")
                else:
                    detalle = "Choca con " + self._citar(culpables) + "."
                reportar(INALCANZABLE, "Este bloque nunca se ejecuta", detalle,
                         "Quitar el bloque o revisar el orden de las condiciones",
                         [h.linea for h in culpables], culpables)
                return
            if implica(conocido, regla):
                culpables = [h for h in hechos if implica(h.regla, regla)] or hechos
                if rama.tipo in (ELIF, ELSE_IF) and all(h.de_cadena for h in culpables):
                    sugerencia = "Cambiar el " + rama.tipo + " por else"
                else:
                    sugerencia = "Quitar este " + rama.tipo + " y dejar solo su contenido"
                reportar(REDUNDANTE, "Ya se cumple en este punto",
                         "Lo garantiza " + self._citar(culpables) + ".", sugerencia,
                         [h.linea for h in culpables], culpables)
                return
            if self._parte_que_sobra(regla, conocido, hechos, reportar):
                return
        self._simplificable(regla, reportar)

    def _parte_que_sobra(self, regla, conocido, hechos, reportar):
        if regla.tipo == TipoNodo.CONJUNCION:
            sobran = [h for h in regla.hijos if implica(conocido, h)]
            explicacion = "ya se sabe que es verdadero"
        elif regla.tipo == TipoNodo.DISYUNCION:
            sobran = [h for h in regla.hijos if implica(conocido, Nodo.negacion(h))]
            explicacion = "ya se sabe que es falso"
        else:
            return False
        if not sobran or len(sobran) == len(regla.hijos):
            return False
        quedan = [h for h in regla.hijos if h not in sobran]
        nueva = (Nodo.conjuncion(quedan) if regla.tipo == TipoNodo.CONJUNCION
                 else Nodo.disyuncion(quedan))
        partes = ", ".join(self._escritor.escribir(h) for h in sobran)
        reportar(PARTE_SOBRA, "Una parte sobra",
                 partes + ": " + explicacion + " por " + self._citar(hechos) + ".",
                 self._escritor.escribir(nueva), [h.linea for h in hechos], hechos, nueva)
        return True

    def _simplificable(self, regla, reportar):
        resultado = self._simplificador.simplificar(regla)
        if resultado.operadores_despues >= resultado.operadores_antes:
            return
        leyes = list(dict.fromkeys(paso.ley.nombre for paso in resultado.pasos))
        reportar(SIMPLIFICABLE, "Se puede simplificar",
                 "Equivale a algo más corto: " + ", ".join(leyes) + ".",
                 self._escritor.escribir(resultado.simplificada), nueva=resultado.simplificada)

    @staticmethod
    def _citar(hechos):
        lineas = sorted({h.linea for h in hechos})
        if len(lineas) == 1:
            return "la línea " + str(lineas[0])
        return "las líneas " + ", ".join(str(l) for l in lineas)


def lenguaje_de(ruta):
    return "java" if ruta.lower().endswith(".java") else "python"
