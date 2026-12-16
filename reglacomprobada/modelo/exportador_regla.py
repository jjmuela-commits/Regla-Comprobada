import re

from reglacomprobada.modelo.tipo_nodo import TipoNodo


class ExportadorRegla:
    """Convierte una regla en una condición lista para pegar en Python o en SQL.

    Ni Python ni SQL tienen -> o <->, así que se reescriben con not/and/or
    (implicación material y bicondicional).
    """

    def a_python(self, regla, nombre_funcion="cumple_regla", parametro="usuario"):
        expresion = self.expresion_python(regla, parametro)
        variables = ", ".join(sorted(regla.variables())) or "(ninguna)"
        return ("def " + self._identificador(nombre_funcion) + "(" + parametro + "):\n"
                + "    # Variables usadas: " + variables + "\n"
                + "    return " + expresion + "\n")

    def expresion_python(self, regla, parametro="usuario"):
        return self._python(regla, parametro, raiz=True)

    def a_sql(self, regla, tabla="usuarios", columnas="nombre"):
        return ("SELECT " + columnas + "\nFROM " + tabla + "\nWHERE "
                + self.expresion_sql(regla) + ";\n")

    def expresion_sql(self, regla):
        return self._sql(regla, raiz=True)

    def _python(self, nodo, parametro, raiz=False):
        tipo = nodo.tipo
        if tipo == TipoNodo.VARIABLE:
            return parametro + '["' + nodo.nombre + '"]'
        if tipo == TipoNodo.CONSTANTE:
            return "True" if nodo.valor else "False"
        if tipo == TipoNodo.NEGACION:
            return "not " + self._python(nodo.hijos[0], parametro)
        if tipo == TipoNodo.IMPLICACION:
            texto = ("not " + self._python(nodo.hijos[0], parametro) + " or "
                     + self._python(nodo.hijos[1], parametro))
        elif tipo == TipoNodo.BICONDICIONAL:
            texto = ("bool(" + self._python(nodo.hijos[0], parametro, True) + ") == bool("
                     + self._python(nodo.hijos[1], parametro, True) + ")")
        else:
            separador = " and " if tipo == TipoNodo.CONJUNCION else " or "
            texto = separador.join(self._python(hijo, parametro) for hijo in nodo.hijos)
        return texto if raiz else "(" + texto + ")"

    def _sql(self, nodo, raiz=False):
        tipo = nodo.tipo
        if tipo == TipoNodo.VARIABLE:
            return self._identificador(nodo.nombre)
        if tipo == TipoNodo.CONSTANTE:
            return "TRUE" if nodo.valor else "FALSE"
        if tipo == TipoNodo.NEGACION:
            return "NOT " + self._sql(nodo.hijos[0])
        if tipo == TipoNodo.IMPLICACION:
            texto = "NOT " + self._sql(nodo.hijos[0]) + " OR " + self._sql(nodo.hijos[1])
        elif tipo == TipoNodo.BICONDICIONAL:
            izquierda = self._sql(nodo.hijos[0])
            derecha = self._sql(nodo.hijos[1])
            texto = ("(" + izquierda + " AND " + derecha + ") OR (NOT " + izquierda
                     + " AND NOT " + derecha + ")")
        else:
            separador = " AND " if tipo == TipoNodo.CONJUNCION else " OR "
            texto = separador.join(self._sql(hijo) for hijo in nodo.hijos)
        return texto if raiz else "(" + texto + ")"

    def _identificador(self, texto):
        limpio = re.sub(r"\W", "_", texto)
        if limpio == "" or limpio[0].isdigit():
            limpio = "_" + limpio
        return limpio
