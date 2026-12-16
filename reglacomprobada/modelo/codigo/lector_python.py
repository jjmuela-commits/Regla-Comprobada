"""Lee un archivo de Python con el módulo ast de la biblioteca estándar."""
import ast

from reglacomprobada.modelo.codigo.estructura import (
    BLOQUE, ELIF, FOR, FUNCION, IF, SALIDA, WHILE, ArchivoAnalizado, Bloque, Rama, TablaAtomos)
from reglacomprobada.modelo.nodo import Nodo

OPERADORES = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">",
              ast.GtE: ">=", ast.Is: "is", ast.IsNot: "is not", ast.In: "in", ast.NotIn: "not in"}


class LectorPython:

    def leer(self, codigo):
        atomos = TablaAtomos()
        try:
            arbol = ast.parse(codigo)
        except SyntaxError as error:
            return ArchivoAnalizado("python", [], atomos,
                                    ["Error de sintaxis en la línea " + str(error.lineno) + ": "
                                     + str(error.msg)])
        self._codigo = codigo
        self._atomos = atomos
        return ArchivoAnalizado("python", self._cuerpo(arbol.body), atomos)

    # ------------------------------------------------------------------ estructura
    def _cuerpo(self, sentencias):
        bloques = []
        modificados = set()
        pendientes = set()
        for sentencia in sentencias:
            propios = nombres_modificados([sentencia])
            bloque = self._bloque(sentencia)
            if bloque is not None:
                bloque.modificados_antes = set(modificados)
                bloque.modificados_previos = pendientes
                bloque.modificados_propios = propios
                bloques.append(bloque)
                pendientes = set()
            else:
                pendientes = pendientes | propios
            modificados |= propios
        return bloques

    def _bloque(self, sentencia):
        if isinstance(sentencia, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            texto = ast.get_source_segment(self._codigo, sentencia) or type(sentencia).__name__.lower()
            return Bloque([Rama(SALIDA, sentencia.lineno, " ".join(texto.split()),
                                nombre=type(sentencia).__name__.lower())])
        if isinstance(sentencia, ast.If):
            ramas = []
            actual = sentencia
            tipo = IF
            while True:
                ramas.append(self._rama(tipo, actual.lineno, actual.test, actual.body))
                siguiente = actual.orelse
                if len(siguiente) == 1 and isinstance(siguiente[0], ast.If) and self._es_elif(siguiente[0]):
                    actual = siguiente[0]
                    tipo = ELIF
                    continue
                return Bloque(ramas, self._cuerpo(siguiente))
        if isinstance(sentencia, ast.While):
            rama = self._rama(WHILE, sentencia.lineno, sentencia.test, sentencia.body)
            rama.modificados_cuerpo = nombres_modificados(sentencia.body)
            return Bloque([rama], self._cuerpo(sentencia.orelse))
        if isinstance(sentencia, (ast.For, ast.AsyncFor)):
            texto = ast.unparse(sentencia.target) + " in " + ast.unparse(sentencia.iter)
            rama = Rama(FOR, sentencia.lineno, texto, cuerpo=self._cuerpo(sentencia.body))
            rama.modificados_cuerpo = (nombres_modificados(sentencia.body)
                                       | nombres_de_destino(sentencia.target))
            return Bloque([rama], self._cuerpo(sentencia.orelse))
        if isinstance(sentencia, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return Bloque([Rama(FUNCION, sentencia.lineno, cuerpo=self._cuerpo(sentencia.body),
                                nombre=sentencia.name,
                                es_clase=isinstance(sentencia, ast.ClassDef))])
        cuerpos = []
        if isinstance(sentencia, (ast.With, ast.AsyncWith)):
            cuerpos = [sentencia.body]
        elif isinstance(sentencia, ast.Try) or type(sentencia).__name__ == "TryStar":
            cuerpos = ([sentencia.body] + [manejador.body for manejador in sentencia.handlers]
                       + [sentencia.orelse, sentencia.finalbody])
        elif type(sentencia).__name__ == "Match":
            cuerpos = [caso.body for caso in sentencia.cases]
        if cuerpos:
            ramas = [Rama(BLOQUE, sentencia.lineno, cuerpo=self._cuerpo(c)) for c in cuerpos if c]
            return Bloque(ramas) if ramas else None
        return None

    def _es_elif(self, nodo_if):
        lineas = self._codigo.splitlines()
        if 0 < nodo_if.lineno <= len(lineas):
            return lineas[nodo_if.lineno - 1].lstrip().startswith("elif")
        return False

    def _rama(self, tipo, linea, prueba, cuerpo):
        texto = ast.get_source_segment(self._codigo, prueba) or ast.unparse(prueba)
        return Rama(tipo, linea, " ".join(texto.split()), self._traducir(prueba),
                    self._cuerpo(cuerpo))

    # ------------------------------------------------------------------ condición -> regla
    def _traducir(self, nodo):
        if isinstance(nodo, ast.BoolOp):
            partes = [self._traducir(valor) for valor in nodo.values]
            if isinstance(nodo.op, ast.And):
                return Nodo.conjuncion(partes)
            return Nodo.disyuncion(partes)
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.Not):
            return Nodo.negacion(self._traducir(nodo.operand))
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, bool):
            return Nodo.constante(nodo.value)
        if isinstance(nodo, ast.Compare) and len(nodo.ops) == 1 and type(nodo.ops[0]) in OPERADORES:
            izquierda, derecha = nodo.left, nodo.comparators[0]
            return self._atomos.comparacion(ast.unparse(izquierda), OPERADORES[type(nodo.ops[0])],
                                            ast.unparse(derecha), es_literal(izquierda),
                                            es_literal(derecha))
        return self._atomos.atomo(ast.unparse(nodo))


def es_literal(nodo):
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
        nodo = nodo.operand
    return isinstance(nodo, ast.Constant)


def nombres_de_destino(destino):
    """Nombre base de lo que se asigna: x, x.atributo, x[i] y tuplas (a, b)."""
    nombres = set()
    if isinstance(destino, (ast.Tuple, ast.List)):
        for elemento in destino.elts:
            nombres |= nombres_de_destino(elemento)
        return nombres
    if isinstance(destino, ast.Starred):
        return nombres_de_destino(destino.value)
    while isinstance(destino, (ast.Attribute, ast.Subscript)):
        destino = destino.value
    if isinstance(destino, ast.Name):
        nombres.add(destino.id)
    return nombres


def nombres_modificados(sentencias):
    """Nombres que pueden cambiar al ejecutar estas sentencias (asignaciones y llamadas
    a métodos como `usuario.activar()`, que pueden cambiar el objeto)."""
    nombres = set()
    for sentencia in sentencias:
        for nodo in ast.walk(sentencia):
            if isinstance(nodo, ast.Assign):
                for destino in nodo.targets:
                    nombres |= nombres_de_destino(destino)
            elif isinstance(nodo, (ast.AugAssign, ast.AnnAssign)):
                nombres |= nombres_de_destino(nodo.target)
            elif isinstance(nodo, (ast.For, ast.AsyncFor)):
                nombres |= nombres_de_destino(nodo.target)
            elif isinstance(nodo, ast.NamedExpr):
                nombres |= nombres_de_destino(nodo.target)
            elif isinstance(nodo, ast.Delete):
                for destino in nodo.targets:
                    nombres |= nombres_de_destino(destino)
            elif isinstance(nodo, (ast.With, ast.AsyncWith)):
                for elemento in nodo.items:
                    if elemento.optional_vars is not None:
                        nombres |= nombres_de_destino(elemento.optional_vars)
            elif isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Call):
                funcion = nodo.value.func
                if isinstance(funcion, ast.Attribute):
                    nombres |= nombres_de_destino(funcion.value)
            elif isinstance(nodo, (ast.Global, ast.Nonlocal)):
                nombres |= set(nodo.names)
    return nombres
