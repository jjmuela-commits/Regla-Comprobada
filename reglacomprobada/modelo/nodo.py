from reglacomprobada.modelo.notacion import Notacion
from reglacomprobada.modelo.tipo_nodo import TipoNodo


class Nodo:
    """Nodo inmutable del árbol de expresión de una regla.

    Las hojas son variables o constantes. Los nodos internos son la negación (un hijo),
    la conjunción y la disyunción (dos o más hijos), y la implicación y el bicondicional
    (exactamente dos hijos: antecedente y consecuente).
    """

    def __init__(self, tipo, nombre="", valor=False, hijos=None):
        self._tipo = tipo
        self._nombre = nombre
        self._valor = valor
        self._hijos = tuple(hijos) if hijos is not None else ()
        self._clave = self._calcular_clave()

    @staticmethod
    def variable(nombre):
        return Nodo(TipoNodo.VARIABLE, nombre=nombre)

    @staticmethod
    def constante(valor):
        return Nodo(TipoNodo.CONSTANTE, valor=valor)

    @staticmethod
    def negacion(hijo):
        return Nodo(TipoNodo.NEGACION, hijos=[hijo])

    @staticmethod
    def conjuncion(operandos):
        return Nodo._combinar(TipoNodo.CONJUNCION, operandos)

    @staticmethod
    def disyuncion(operandos):
        return Nodo._combinar(TipoNodo.DISYUNCION, operandos)

    @staticmethod
    def implicacion(antecedente, consecuente):
        return Nodo(TipoNodo.IMPLICACION, hijos=[antecedente, consecuente])

    @staticmethod
    def bicondicional(izquierda, derecha):
        return Nodo(TipoNodo.BICONDICIONAL, hijos=[izquierda, derecha])

    @staticmethod
    def _combinar(tipo, operandos):
        planos = []
        for operando in operandos:
            if operando.tipo == tipo:
                planos.extend(operando.hijos)
            else:
                planos.append(operando)
        if len(planos) == 0:
            return Nodo.constante(tipo == TipoNodo.CONJUNCION)
        if len(planos) == 1:
            return planos[0]
        return Nodo(tipo, hijos=planos)

    def _calcular_clave(self):
        if self._tipo == TipoNodo.VARIABLE:
            return self._nombre
        if self._tipo == TipoNodo.CONSTANTE:
            return "V" if self._valor else "F"
        if self._tipo == TipoNodo.NEGACION:
            return "!" + self._hijos[0].clave
        if self._tipo == TipoNodo.IMPLICACION:
            # La implicación no es conmutativa: se respeta el orden de los hijos.
            return ">(" + self._hijos[0].clave + "," + self._hijos[1].clave + ")"
        claves = sorted(hijo.clave for hijo in self._hijos)
        if self._tipo == TipoNodo.BICONDICIONAL:
            prefijo = "=("
        elif self._tipo == TipoNodo.CONJUNCION:
            prefijo = "&("
        else:
            prefijo = "|("
        return prefijo + ",".join(claves) + ")"

    def evaluar(self, asignacion):
        if self._tipo == TipoNodo.VARIABLE:
            return asignacion.get(self._nombre, False) is True
        if self._tipo == TipoNodo.CONSTANTE:
            return self._valor
        if self._tipo == TipoNodo.NEGACION:
            return not self._hijos[0].evaluar(asignacion)
        if self._tipo == TipoNodo.IMPLICACION:
            return (not self._hijos[0].evaluar(asignacion)) or self._hijos[1].evaluar(asignacion)
        if self._tipo == TipoNodo.BICONDICIONAL:
            return self._hijos[0].evaluar(asignacion) == self._hijos[1].evaluar(asignacion)
        if self._tipo == TipoNodo.CONJUNCION:
            for hijo in self._hijos:
                if not hijo.evaluar(asignacion):
                    return False
            return True
        for hijo in self._hijos:
            if hijo.evaluar(asignacion):
                return True
        return False

    def recolectar_variables(self, destino):
        if self._tipo == TipoNodo.VARIABLE:
            destino.add(self._nombre)
        for hijo in self._hijos:
            hijo.recolectar_variables(destino)

    def variables(self):
        nombres = set()
        self.recolectar_variables(nombres)
        return nombres

    def contar_operadores(self):
        total = 0
        if self._tipo == TipoNodo.NEGACION or self.es_condicional():
            total = 1
        elif self.es_compuesto():
            total = len(self._hijos) - 1
        for hijo in self._hijos:
            total = total + hijo.contar_operadores()
        return total

    def es_compuesto(self):
        return self._tipo == TipoNodo.CONJUNCION or self._tipo == TipoNodo.DISYUNCION

    def es_condicional(self):
        return self._tipo == TipoNodo.IMPLICACION or self._tipo == TipoNodo.BICONDICIONAL

    def necesita_parentesis(self):
        return self.es_compuesto() or self.es_condicional()

    def a_texto(self, notacion):
        if self._tipo == TipoNodo.VARIABLE:
            return self._nombre
        if self._tipo == TipoNodo.CONSTANTE:
            return notacion.texto_verdadero if self._valor else notacion.texto_falso
        if self._tipo == TipoNodo.NEGACION:
            interior = self._hijos[0]
            if interior.necesita_parentesis():
                return notacion.simbolo_negacion + "(" + interior.a_texto(notacion) + ")"
            return notacion.simbolo_negacion + interior.a_texto(notacion)
        if self.es_condicional():
            if self._tipo == TipoNodo.IMPLICACION:
                separador = notacion.simbolo_implicacion
            else:
                separador = notacion.simbolo_bicondicional
            partes = []
            for hijo in self._hijos:
                if hijo.es_condicional():
                    partes.append("(" + hijo.a_texto(notacion) + ")")
                else:
                    partes.append(hijo.a_texto(notacion))
            return separador.join(partes)
        if self._tipo == TipoNodo.CONJUNCION:
            separador = notacion.simbolo_conjuncion
        else:
            separador = notacion.simbolo_disyuncion
        partes = []
        for hijo in self._hijos:
            if hijo.necesita_parentesis():
                partes.append("(" + hijo.a_texto(notacion) + ")")
            else:
                partes.append(hijo.a_texto(notacion))
        return separador.join(partes)

    @property
    def tipo(self):
        return self._tipo

    @property
    def nombre(self):
        return self._nombre

    @property
    def valor(self):
        return self._valor

    @property
    def hijos(self):
        return self._hijos

    @property
    def clave(self):
        return self._clave

    def __eq__(self, otro):
        if self is otro:
            return True
        if not isinstance(otro, Nodo):
            return False
        return self._clave == otro._clave

    def __hash__(self):
        return hash(self._clave)

    def __str__(self):
        return self.a_texto(Notacion.PYTHON)
