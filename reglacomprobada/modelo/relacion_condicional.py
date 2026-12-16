from reglacomprobada.modelo.nodo import Nodo
from reglacomprobada.modelo.tipo_nodo import TipoNodo

CONTRAPOSITIVA = "contrapositiva"
RECIPROCA = "recíproca"
INVERSA = "inversa"

EXPLICACIONES = {
    CONTRAPOSITIVA: ("La regla nueva es la CONTRAPOSITIVA de la original (p -> q equivale a "
                     "not q -> not p). Es una equivalencia válida."),
    RECIPROCA: ("La regla nueva es la RECÍPROCA de la original (q -> p en lugar de p -> q). "
                "Es un error común: la recíproca NO es equivalente."),
    INVERSA: ("La regla nueva es la INVERSA de la original (not p -> not q en lugar de p -> q). "
              "Tampoco es equivalente: es la contrapositiva de la recíproca."),
}


RESUMENES = {
    CONTRAPOSITIVA: ("Es la contrapositiva", "p → q equivale a ¬q → ¬p"),
    RECIPROCA: ("Es la recíproca", "q → p no equivale a p → q (error común)"),
    INVERSA: ("Es la inversa", "¬p → ¬q no equivale a p → q"),
}


class RelacionCondicional:
    """Reconoce si dos implicaciones son contrapositiva, recíproca o inversa una de la otra."""

    def resumir(self, original, nueva):
        """(título corto, detalle corto) o None, para mostrar en una tarjeta."""
        relacion = self.clasificar(original, nueva)
        return RESUMENES[relacion] if relacion else None

    def clasificar(self, original, nueva):
        if original.tipo != TipoNodo.IMPLICACION or nueva.tipo != TipoNodo.IMPLICACION:
            return None
        p, q = original.hijos
        a, b = nueva.hijos
        if a == self._negar(q) and b == self._negar(p):
            return CONTRAPOSITIVA
        if a == q and b == p:
            return RECIPROCA
        if a == self._negar(p) and b == self._negar(q):
            return INVERSA
        return None

    def explicar(self, original, nueva):
        relacion = self.clasificar(original, nueva)
        if relacion is None:
            return None
        return EXPLICACIONES[relacion]

    def _negar(self, nodo):
        if nodo.tipo == TipoNodo.NEGACION:
            return nodo.hijos[0]
        return Nodo.negacion(nodo)
