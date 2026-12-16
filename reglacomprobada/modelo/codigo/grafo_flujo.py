"""Grafo de flujo de una función: el «mapa de la ciudad».

Es un grafo dirigido (tema 3.1). Sus vértices son el inicio, cada pregunta (if, elif,
else if), cada bucle (while, for), cada salida (return, raise / throw) y el final; sus
aristas son los caminos que puede seguir la ejecución, con la etiqueta «sí» o «no».

Con el grafo se calcula:
  * la complejidad ciclomática (decisiones + 1, que es igual a E - N + 2 con un solo final);
  * los caminos de inicio a una salida (combinatoria): cuántos hay, cuáles son imposibles
    y qué valores de las condiciones llevan por cada uno;
  * una posición (columna, fila) para dibujar cada vértice como un cruce de la ciudad.
"""
import itertools

from reglacomprobada.modelo.codigo.estructura import (
    BLOQUE, DO_WHILE, FOR, FUNCION, IF, SALIDA, TIPOS_BUCLE, WHILE)
from reglacomprobada.modelo.nodo import Nodo

INICIO = "inicio"
PREGUNTA = "pregunta"
BUCLE = "bucle"
FINAL = "salida"
FIN = "fin"

MAXIMO_CAMINOS = 40
MAXIMO_VARIABLES = 14

# Hallazgos que cierran una calle: la rama «sí» nunca se toma, o la rama «no» nunca se toma.
CIERRAN_SI = ("nunca", "inalcanzable")
CIERRAN_NO = ("siempre", "redundante")


class GrafoFlujo:

    def __init__(self, nombre, linea, lineas_codigo):
        self.nombre = nombre
        self.linea = linea
        self.vertices = []
        self.aristas = []
        self.reglas = {}            # id de vértice -> regla lógica de su condición
        self._lineas = lineas_codigo

    # ------------------------------------------------------------------ construcción
    def _vertice(self, tipo, linea, texto, detalle=""):
        self.vertices.append({"id": len(self.vertices), "tipo": tipo, "linea": linea,
                              "texto": texto, "detalle": detalle})
        return len(self.vertices) - 1

    def _arista(self, origen, destino, etiqueta):
        self.aristas.append({"id": len(self.aristas), "origen": origen, "destino": destino,
                             "etiqueta": etiqueta, "vuelta": False, "cerrada": False})

    def construir(self, cuerpo):
        inicio = self._vertice(INICIO, self.linea, self.nombre)
        fin = self._vertice(FIN, None, "Termina")
        entrada = self._secuencia(cuerpo, fin, None)
        self._arista(inicio, entrada, "")
        self._podar(inicio)
        self._marcar_vueltas()
        return self

    def _secuencia(self, bloques, siguiente, bucle):
        entrada = siguiente
        for bloque in reversed(bloques):
            entrada = self._bloque(bloque, entrada, bucle)
        return entrada

    def _texto_linea(self, linea):
        if linea and 0 < linea <= len(self._lineas):
            return self._lineas[linea - 1].strip().rstrip("{:").strip()
        return ""

    def _bloque(self, bloque, siguiente, bucle):
        primera = bloque.ramas[0]
        tipo = primera.tipo
        if tipo == SALIDA:
            if primera.nombre == "break" and bucle:
                return bucle[1]
            if primera.nombre == "continue" and bucle:
                return bucle[0]
            if primera.nombre in ("break", "continue"):
                return siguiente
            return self._vertice(FINAL, primera.linea, primera.texto, primera.nombre)
        if tipo == FUNCION:
            return siguiente
        if tipo == BLOQUE:
            entrada = self._secuencia(bloque.cuerpo_else, siguiente, bucle)
            for rama in reversed(bloque.ramas):
                entrada = self._secuencia(rama.cuerpo, entrada, bucle)
            return entrada
        if tipo == IF:
            entrada_no = self._secuencia(bloque.cuerpo_else, siguiente, bucle)
            for rama in reversed(bloque.ramas):
                pregunta = self._vertice(PREGUNTA, rama.linea, rama.texto, rama.tipo)
                if rama.regla is not None:
                    self.reglas[pregunta] = rama.regla
                self._arista(pregunta, self._secuencia(rama.cuerpo, siguiente, bucle), "sí")
                self._arista(pregunta, entrada_no, "no")
                entrada_no = pregunta
            return entrada_no
        if tipo in TIPOS_BUCLE:
            texto = primera.texto or self._texto_linea(primera.linea)
            cabeza = self._vertice(BUCLE, primera.linea, texto, tipo)
            if primera.regla is not None:
                self.reglas[cabeza] = primera.regla
            despues = self._secuencia(bloque.cuerpo_else, siguiente, bucle)
            cuerpo = self._secuencia(primera.cuerpo, cabeza, (cabeza, despues))
            self._arista(cabeza, cuerpo, "otra vuelta" if tipo == FOR else "sí")
            self._arista(cabeza, despues, "termina" if tipo == FOR else "no")
            if tipo == DO_WHILE:
                return cuerpo
            return cabeza
        return siguiente

    def _podar(self, inicio):
        """Quita lo que no se alcanza desde el inicio (por ejemplo, código tras un return)."""
        alcanzados = self._alcanzables(inicio, lambda arista: True)
        nuevos = {}
        for vertice in self.vertices:
            if vertice["id"] in alcanzados:
                nuevos[vertice["id"]] = len(nuevos)
        self.vertices = [dict(v, id=nuevos[v["id"]]) for v in self.vertices if v["id"] in nuevos]
        self.aristas = [dict(a, origen=nuevos[a["origen"]], destino=nuevos[a["destino"]])
                        for a in self.aristas if a["origen"] in nuevos and a["destino"] in nuevos]
        for k, arista in enumerate(self.aristas):
            arista["id"] = k
        self.reglas = {nuevos[k]: v for k, v in self.reglas.items() if k in nuevos}

    def _salientes(self, vertice):
        return [a for a in self.aristas if a["origen"] == vertice]

    def _alcanzables(self, inicio, permitida):
        vistos = {inicio}
        pendientes = [inicio]
        while pendientes:
            actual = pendientes.pop()
            for arista in self.aristas:
                if arista["origen"] == actual and permitida(arista) and arista["destino"] not in vistos:
                    vistos.add(arista["destino"])
                    pendientes.append(arista["destino"])
        return vistos

    def _marcar_vueltas(self):
        """Aristas que regresan a un bucle (búsqueda en profundidad: llegan a un ancestro)."""
        en_pila = set()
        visitados = set()

        def visitar(vertice):
            visitados.add(vertice)
            en_pila.add(vertice)
            for arista in self._salientes(vertice):
                if arista["destino"] in en_pila:
                    arista["vuelta"] = True
                elif arista["destino"] not in visitados:
                    visitar(arista["destino"])
            en_pila.discard(vertice)

        visitar(0)

    # ------------------------------------------------------------------ hallazgos
    def aplicar_hallazgos(self, hallazgos):
        """Cierra las calles que el revisor demostró imposibles y marca los vértices."""
        por_linea = {}
        for hallazgo in hallazgos:
            por_linea.setdefault(hallazgo.linea, []).append(hallazgo)
        for vertice in self.vertices:
            propios = por_linea.get(vertice["linea"], []) if vertice["tipo"] in (PREGUNTA, BUCLE) else []
            vertice["hallazgos"] = [h.tipo for h in propios]
            for hallazgo in propios:
                cerrar = ("sí", "otra vuelta") if hallazgo.tipo in CIERRAN_SI else (
                    ("no", "termina") if hallazgo.tipo in CIERRAN_NO else ())
                for arista in self._salientes(vertice["id"]):
                    if arista["etiqueta"] in cerrar:
                        arista["cerrada"] = True
        vivos = self._alcanzables(0, lambda arista: not arista["cerrada"])
        for vertice in self.vertices:
            vertice["muerto"] = vertice["id"] not in vivos

    # ------------------------------------------------------------------ cifras
    @property
    def decisiones(self):
        return sum(1 for v in self.vertices if v["tipo"] in (PREGUNTA, BUCLE))

    @property
    def complejidad(self):
        return self.decisiones + 1

    # ------------------------------------------------------------------ caminos
    def caminos(self, atomos):
        """Caminos del inicio a cada salida. Una vuelta de bucle se recorre a lo sumo una
        vez por camino. Cada camino trae las condiciones que exige y, si se puede, valores
        de ejemplo para sus variables lógicas."""
        resultado = []

        def buscar(vertice, aristas, vueltas_usadas):
            if len(resultado) >= MAXIMO_CAMINOS:
                return
            salientes = self._salientes(vertice)
            if not salientes:
                resultado.append(list(aristas))
                return
            for arista in salientes:
                if arista["vuelta"]:
                    if arista["id"] in vueltas_usadas:
                        continue
                    buscar(arista["destino"], aristas + [arista["id"]], vueltas_usadas | {arista["id"]})
                elif arista["id"] not in aristas:
                    buscar(arista["destino"], aristas + [arista["id"]], vueltas_usadas)

        buscar(0, [], frozenset())
        return [self._describir_camino(ids, atomos) for ids in resultado]

    def _describir_camino(self, ids, atomos):
        aristas = [self.aristas[i] for i in ids]
        vertices = [0] + [a["destino"] for a in aristas]
        ultimo = self.vertices[vertices[-1]]
        condiciones = {}
        for arista in aristas:
            regla = self.reglas.get(arista["origen"])
            if regla is None or arista["etiqueta"] == "":
                continue
            # Si una pregunta se repite (bucles), vale la última respuesta.
            condiciones[arista["origen"]] = (regla if arista["etiqueta"] in ("sí", "otra vuelta")
                                            else Nodo.negacion(regla))
        valores = resolver(list(condiciones.values()), atomos)
        return {"aristas": ids, "vertices": vertices,
                "cerrado": any(a["cerrada"] for a in aristas),
                "vueltas": sum(1 for a in aristas if a["vuelta"]),
                "salida": ultimo["id"], "salida_texto": ultimo["texto"],
                "valores": valores}

    # ------------------------------------------------------------------ posiciones
    def distribuir(self):
        """Columna = distancia más larga desde el inicio sin contar vueltas; la respuesta
        «no» sigue recta en la misma fila y la respuesta «sí» sube una fila."""
        adelante = [a for a in self.aristas if not a["vuelta"]]
        columna = {0: 0}
        orden = self._orden_topologico(adelante)
        for vertice in orden:
            for arista in adelante:
                if arista["origen"] == vertice:
                    destino = arista["destino"]
                    columna[destino] = max(columna.get(destino, 0), columna[vertice] + 1)
        fila = {0: 0}
        ocupados = {(0, 0)}
        for vertice in orden:
            if vertice == 0:
                continue
            entrantes = [a for a in adelante if a["destino"] == vertice and a["origen"] in fila]
            preferida = 0
            if entrantes:
                principal = min(entrantes, key=lambda a: (a["etiqueta"] in ("sí", "otra vuelta"),
                                                        -columna[a["origen"]]))
                preferida = fila[principal["origen"]] - (
                    1 if principal["etiqueta"] in ("sí", "otra vuelta") else 0)
            for paso in itertools.count():
                candidatas = (preferida,) if paso == 0 else (preferida - paso, preferida + paso)
                libre = next((f for f in candidatas if (columna[vertice], f) not in ocupados), None)
                if libre is not None:
                    fila[vertice] = libre
                    ocupados.add((columna[vertice], libre))
                    break
        minima = min(fila.values())
        for vertice in self.vertices:
            vertice["columna"] = columna.get(vertice["id"], 0)
            vertice["fila"] = fila.get(vertice["id"], 0) - minima

    def _orden_topologico(self, aristas):
        grado = {v["id"]: 0 for v in self.vertices}
        for arista in aristas:
            grado[arista["destino"]] += 1
        listos = [v for v, g in grado.items() if g == 0]
        orden = []
        while listos:
            actual = listos.pop(0)
            orden.append(actual)
            for arista in aristas:
                if arista["origen"] == actual:
                    grado[arista["destino"]] -= 1
                    if grado[arista["destino"]] == 0:
                        listos.append(arista["destino"])
        return orden

    def como_dict(self, atomos):
        return {"nombre": self.nombre, "linea": self.linea, "vertices": self.vertices,
                "aristas": self.aristas, "decisiones": self.decisiones,
                "complejidad": self.complejidad, "caminos": self.caminos(atomos)}


def resolver(condiciones, atomos):
    """Busca valores de las variables lógicas que cumplan todas las condiciones.

    Devuelve una lista [(texto del átomo, True/False)], [] si no hay condiciones o None
    si no existe combinación (o hay demasiadas variables para probarlas todas)."""
    if not condiciones:
        return []
    regla = Nodo.conjuncion(condiciones) if len(condiciones) > 1 else condiciones[0]
    variables = sorted(regla.variables(), key=lambda v: int(v[1:]) if v[1:].isdigit() else 0)
    if len(variables) > MAXIMO_VARIABLES:
        return None
    for combinacion in itertools.product((True, False), repeat=len(variables)):
        asignacion = dict(zip(variables, combinacion))
        if regla.evaluar(asignacion):
            return [[atomos.buscar(v).texto if atomos.buscar(v) else v, asignacion[v]]
                    for v in variables]
    return None


def grafos_de(archivo, lineas_codigo):
    """Un grafo por cada función o método del archivo (las clases solo agrupan)."""
    grafos = []

    def recorrer(bloques, prefijo):
        for bloque in bloques:
            for rama in bloque.ramas:
                if rama.tipo == FUNCION:
                    nombre = rama.nombre or "función"
                    completo = (prefijo + "." + nombre) if prefijo else nombre
                    if rama.es_clase:
                        recorrer(rama.cuerpo, completo)
                        continue
                    if nombre != "lambda":
                        grafos.append(GrafoFlujo(completo, rama.linea, lineas_codigo).construir(rama.cuerpo))
                    recorrer(rama.cuerpo, completo)
                else:
                    recorrer(rama.cuerpo, prefijo)
            recorrer(bloque.cuerpo_else, prefijo)

    recorrer(archivo.bloques, "")
    return grafos
