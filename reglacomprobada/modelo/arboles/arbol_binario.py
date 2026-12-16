from reglacomprobada.modelo.excepciones import ExpresionInvalidaError
from reglacomprobada.modelo.tipo_nodo import TipoNodo

SIMBOLOS = {
    TipoNodo.NEGACION: "¬",
    TipoNodo.CONJUNCION: "∧",
    TipoNodo.DISYUNCION: "∨",
    TipoNodo.IMPLICACION: "→",
    TipoNodo.BICONDICIONAL: "↔",
}
BINARIOS = {"∧", "∨", "→", "↔"}


class NodoBinario:
    """Árbol binario de la regla (Unidad 3: árboles binarios y notación polaca).

    Los AND y OR de varios operandos se convierten en binarios asociando a la izquierda:
    a ∧ b ∧ c  ->  (a ∧ b) ∧ c. La negación tiene un solo hijo (el izquierdo).
    """

    def __init__(self, etiqueta, izquierdo=None, derecho=None):
        self.etiqueta = etiqueta
        self.izquierdo = izquierdo
        self.derecho = derecho

    @staticmethod
    def desde_regla(nodo):
        if nodo.tipo == TipoNodo.VARIABLE:
            return NodoBinario(nodo.nombre)
        if nodo.tipo == TipoNodo.CONSTANTE:
            return NodoBinario("V" if nodo.valor else "F")
        simbolo = SIMBOLOS[nodo.tipo]
        if nodo.tipo == TipoNodo.NEGACION:
            return NodoBinario(simbolo, NodoBinario.desde_regla(nodo.hijos[0]))
        hijos = [NodoBinario.desde_regla(hijo) for hijo in nodo.hijos]
        actual = hijos[0]
        for siguiente in hijos[1:]:
            actual = NodoBinario(simbolo, actual, siguiente)
        return actual

    def es_hoja(self):
        return self.izquierdo is None and self.derecho is None

    def hijos(self):
        return [h for h in (self.izquierdo, self.derecho) if h is not None]

    def preorden(self):
        """Raíz, izquierdo, derecho: da la notación polaca (prefija)."""
        resultado = [self.etiqueta]
        for hijo in self.hijos():
            resultado.extend(hijo.preorden())
        return resultado

    def inorden(self):
        """Izquierdo, raíz, derecho (orden simétrico): da la notación infija."""
        if self.es_hoja():
            return [self.etiqueta]
        if self.derecho is None:
            return [self.etiqueta] + self._con_parentesis(self.izquierdo)
        return (self._con_parentesis(self.izquierdo) + [self.etiqueta]
                + self._con_parentesis(self.derecho))

    def postorden(self):
        """Izquierdo, derecho, raíz: da la notación polaca inversa (postfija)."""
        resultado = []
        for hijo in self.hijos():
            resultado.extend(hijo.postorden())
        resultado.append(self.etiqueta)
        return resultado

    def _con_parentesis(self, hijo):
        if hijo.es_hoja() or hijo.derecho is None:
            return hijo.inorden()
        return ["("] + hijo.inorden() + [")"]

    def altura(self):
        if self.es_hoja():
            return 0
        return 1 + max(hijo.altura() for hijo in self.hijos())

    def contar_nodos(self):
        return 1 + sum(hijo.contar_nodos() for hijo in self.hijos())

    def contar_hojas(self):
        if self.es_hoja():
            return 1
        return sum(hijo.contar_hojas() for hijo in self.hijos())


def evaluar_postfija(fichas, asignacion):
    """Evalúa una regla escrita en notación polaca inversa usando una pila."""
    pila = []
    for ficha in fichas:
        if ficha == "¬":
            if not pila:
                raise ExpresionInvalidaError("Falta un operando para la negación")
            pila.append(not pila.pop())
        elif ficha in BINARIOS:
            if len(pila) < 2:
                raise ExpresionInvalidaError("Faltan operandos para " + ficha)
            derecho = pila.pop()
            izquierdo = pila.pop()
            if ficha == "∧":
                pila.append(izquierdo and derecho)
            elif ficha == "∨":
                pila.append(izquierdo or derecho)
            elif ficha == "→":
                pila.append((not izquierdo) or derecho)
            else:
                pila.append(izquierdo == derecho)
        elif ficha == "V" or ficha == "F":
            pila.append(ficha == "V")
        else:
            pila.append(asignacion.get(ficha, False) is True)
    if len(pila) != 1:
        raise ExpresionInvalidaError("La expresión postfija está mal formada")
    return pila[0]
