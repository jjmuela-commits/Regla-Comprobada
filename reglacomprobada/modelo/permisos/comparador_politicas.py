import itertools
from dataclasses import dataclass
from typing import Optional

from reglacomprobada.modelo.comparador_equivalencia import ComparadorEquivalencia
from reglacomprobada.modelo.excepciones import ExpresionInvalidaError
from reglacomprobada.modelo.relacion_condicional import RelacionCondicional

SIEMPRE = "siempre"
CON_CONDICIONES = "con condiciones"
NUNCA = "nunca"
RANGO = {NUNCA: 0, CON_CONDICIONES: 1, SIEMPRE: 2}

GANA = "GANA"
PIERDE = "PIERDE"


@dataclass(frozen=True)
class CambioPermiso:
    sujeto: str          # nombre del usuario o del rol
    tipo_sujeto: str     # "usuario" o "rol"
    accion: str
    antes: str
    despues: str
    efecto: str          # GANA o PIERDE


@dataclass(frozen=True)
class AnalisisAccion:
    accion: str
    texto_antes: Optional[str]
    texto_despues: Optional[str]
    estado: str          # "sin cambios", "equivalente", "diferente", "nueva", "eliminada"
    detalle: str


class ComparadorPoliticas:
    """Compara dos versiones de una política de acceso y dice quién gana o pierde cada
    permiso. Para los roles usa cuantificadores sobre los atributos:
    «siempre» = para todo valor de los atributos (∀), «con condiciones» = existe alguno (∃),
    «nunca» = no existe ninguno.
    """

    def __init__(self):
        self._comparador = ComparadorEquivalencia()
        self._relacion = RelacionCondicional()

    def comparar(self, anterior, nueva):
        acciones = list(dict.fromkeys(anterior.acciones + nueva.acciones))
        analisis = [self._analizar_accion(anterior, nueva, accion) for accion in acciones]
        cambios = self._cambios_usuarios(anterior, nueva, acciones)
        cambios += self._cambios_roles(anterior, nueva, acciones)
        return analisis, cambios

    def clasificar_rol(self, politica, accion, rol):
        regla = politica.regla(accion)
        if regla is None or rol not in politica.roles:
            return NUNCA
        efectivos = politica.grafo.roles_efectivos([rol])
        base = {r: (r in efectivos) for r in politica.roles}
        libres = sorted(v for v in regla.variables() if v in politica.atributos)
        verdaderos = 0
        total = 0
        for valores in itertools.product([True, False], repeat=len(libres)):
            asignacion = dict(base)
            asignacion.update(zip(libres, valores))
            total += 1
            if regla.evaluar(asignacion):
                verdaderos += 1
        if verdaderos == total:
            return SIEMPRE
        if verdaderos == 0:
            return NUNCA
        return CON_CONDICIONES

    def _analizar_accion(self, anterior, nueva, accion):
        regla_a = anterior.regla(accion)
        regla_b = nueva.regla(accion)
        texto_a = anterior.texto_regla(accion)
        texto_b = nueva.texto_regla(accion)
        if regla_a is None:
            return AnalisisAccion(accion, None, texto_b, "nueva",
                                  "La acción aparece en la política nueva.")
        if regla_b is None:
            return AnalisisAccion(accion, texto_a, None, "eliminada",
                                  "La acción ya no existe: nadie podrá hacerla.")
        if regla_a == regla_b:
            return AnalisisAccion(accion, texto_a, texto_b, "sin cambios", "La regla es la misma.")
        try:
            resultado = self._comparador.comparar(regla_a, regla_b)
        except ExpresionInvalidaError as error:
            return AnalisisAccion(accion, texto_a, texto_b, "diferente",
                                  "No se comparó por tabla de verdad: " + error.mensaje)
        extra = self._relacion.explicar(regla_a, regla_b)
        if resultado.es_equivalente():
            detalle = ("Se escribió distinto pero es equivalente en las "
                       + str(resultado.total_filas) + " combinaciones.")
            estado = "equivalente"
        else:
            detalle = ("Cambia el resultado en " + str(len(resultado.filas_diferentes)) + " de "
                       + str(resultado.total_filas) + " combinaciones.")
            estado = "diferente"
        if extra:
            detalle += " " + extra
        return AnalisisAccion(accion, texto_a, texto_b, estado, detalle)

    def _cambios_usuarios(self, anterior, nueva, acciones):
        usuarios_a = {u.nombre: u for u in anterior.usuarios}
        usuarios_b = {u.nombre: u for u in nueva.usuarios}
        nombres = list(dict.fromkeys(list(usuarios_a) + list(usuarios_b)))
        cambios = []
        for accion in acciones:
            for nombre in nombres:
                antes = nombre in usuarios_a and anterior.permite(usuarios_a[nombre], accion)
                despues = nombre in usuarios_b and nueva.permite(usuarios_b[nombre], accion)
                if antes != despues:
                    cambios.append(CambioPermiso(
                        nombre, "usuario", accion, "sí" if antes else "no",
                        "sí" if despues else "no", GANA if despues else PIERDE))
        return cambios

    def _cambios_roles(self, anterior, nueva, acciones):
        roles = list(dict.fromkeys(anterior.roles + nueva.roles))
        cambios = []
        for accion in acciones:
            for rol in roles:
                antes = self.clasificar_rol(anterior, accion, rol)
                despues = self.clasificar_rol(nueva, accion, rol)
                if antes != despues:
                    efecto = GANA if RANGO[despues] > RANGO[antes] else PIERDE
                    cambios.append(CambioPermiso(rol, "rol", accion, antes, despues, efecto))
        return cambios
