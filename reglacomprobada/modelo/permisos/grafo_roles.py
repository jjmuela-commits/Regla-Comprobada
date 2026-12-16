from reglacomprobada.modelo.excepciones import PoliticaInvalidaError


class GrafoRoles:
    """Grafo dirigido de herencia de roles (Unidad 3: grafos).

    Una arista A -> B significa «A hereda los permisos de B». Los roles efectivos de un
    usuario son todos los vértices alcanzables desde sus roles (recorrido en profundidad).
    La jerarquía no puede tener ciclos: un ciclo haría que dos roles se hereden entre sí.
    """

    def __init__(self, herencia):
        self._adyacencia = {}
        for rol in herencia:
            self._adyacencia.setdefault(rol, [])
        for rol, padres in herencia.items():
            for padre in padres:
                if padre not in self._adyacencia:
                    raise PoliticaInvalidaError(
                        "El rol '" + rol + "' hereda de '" + padre + "', que no existe")
                if padre not in self._adyacencia[rol]:
                    self._adyacencia[rol].append(padre)

    @property
    def vertices(self):
        return list(self._adyacencia.keys())

    def aristas(self):
        return [(rol, padre) for rol, padres in self._adyacencia.items() for padre in padres]

    def sucesores(self, rol):
        return list(self._adyacencia.get(rol, []))

    def grado_salida(self, rol):
        return len(self._adyacencia.get(rol, []))

    def grado_entrada(self, rol):
        return sum(1 for padres in self._adyacencia.values() if rol in padres)

    def alcanzables(self, rol):
        """Roles efectivos de 'rol': él mismo y todo lo que hereda (DFS iterativo)."""
        visitados = []
        pila = [rol]
        while pila:
            actual = pila.pop()
            if actual in visitados:
                continue
            visitados.append(actual)
            for siguiente in reversed(self._adyacencia.get(actual, [])):
                if siguiente not in visitados:
                    pila.append(siguiente)
        return visitados

    def roles_efectivos(self, roles):
        resultado = set()
        for rol in roles:
            resultado.update(self.alcanzables(rol))
        return resultado

    def buscar_ciclo(self):
        """Devuelve un ciclo como lista de roles [a, b, ..., a] o None si el grafo es acíclico."""
        BLANCO, GRIS, NEGRO = 0, 1, 2
        color = {rol: BLANCO for rol in self._adyacencia}
        padre = {}

        def visitar(rol):
            color[rol] = GRIS
            for siguiente in self._adyacencia[rol]:
                if color[siguiente] == GRIS:
                    ciclo = [siguiente, rol]
                    actual = rol
                    while actual != siguiente:
                        actual = padre[actual]
                        ciclo.append(actual)
                    ciclo.reverse()
                    return ciclo
                if color[siguiente] == BLANCO:
                    padre[siguiente] = rol
                    encontrado = visitar(siguiente)
                    if encontrado:
                        return encontrado
            color[rol] = NEGRO
            return None

        for rol in self._adyacencia:
            if color[rol] == BLANCO:
                ciclo = visitar(rol)
                if ciclo:
                    return ciclo
        return None

    def niveles(self):
        """Nivel de cada rol para dibujarlo: 0 = no hereda de nadie; si no, 1 + nivel máximo
        de los roles que hereda (camino más largo en un grafo acíclico)."""
        memoria = {}

        def nivel(rol):
            if rol not in memoria:
                padres = self._adyacencia[rol]
                memoria[rol] = 0 if not padres else 1 + max(nivel(p) for p in padres)
            return memoria[rol]

        return {rol: nivel(rol) for rol in self._adyacencia}

    def matriz_adyacencia(self):
        orden = self.vertices
        return orden, [[1 if destino in self._adyacencia[origen] else 0 for destino in orden]
                       for origen in orden]
