import json
from dataclasses import dataclass, field
from typing import Dict, Tuple

from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.excepciones import ExpresionInvalidaError, PoliticaInvalidaError
from reglacomprobada.modelo.permisos.grafo_roles import GrafoRoles


@dataclass(frozen=True)
class Usuario:
    nombre: str
    roles: Tuple[str, ...]
    atributos: Dict[str, bool] = field(default_factory=dict)


class PoliticaAcceso:
    """Política de un sistema de permisos: roles (con herencia), atributos, usuarios y
    acciones. Cada acción tiene una regla lógica sobre roles y atributos, por ejemplo
    borrar_usuario: admin and mfa.
    """

    def __init__(self, nombre, herencia, atributos, usuarios, acciones, contexto=None):
        self._nombre = nombre
        self._grafo = GrafoRoles(herencia)
        ciclo = self._grafo.buscar_ciclo()
        if ciclo:
            raise PoliticaInvalidaError(
                "La herencia de roles tiene un ciclo: " + " -> ".join(ciclo)
                + ". Un rol no puede heredarse a sí mismo.")
        self._atributos = tuple(atributos)
        repetidos = set(self._atributos) & set(self._grafo.vertices)
        if repetidos:
            raise PoliticaInvalidaError(
                "Estos nombres son a la vez rol y atributo: " + ", ".join(sorted(repetidos)))
        self._contexto = dict(contexto or {})
        for clave in self._contexto:
            if clave not in self._atributos:
                raise PoliticaInvalidaError("El contexto usa '" + clave + "', que no es un atributo")
        self._usuarios = tuple(usuarios)
        for usuario in self._usuarios:
            for rol in usuario.roles:
                if rol not in self._grafo.vertices:
                    raise PoliticaInvalidaError(
                        "El usuario '" + usuario.nombre + "' tiene el rol '" + rol + "', que no existe")
            for clave in usuario.atributos:
                if clave not in self._atributos:
                    raise PoliticaInvalidaError(
                        "El usuario '" + usuario.nombre + "' usa el atributo '" + clave
                        + "', que no está declarado")
        analizador = AnalizadorExpresion()
        conocidos = set(self._grafo.vertices) | set(self._atributos)
        self._textos = {}
        self._reglas = {}
        for accion, texto in acciones.items():
            try:
                regla = analizador.analizar(texto)
            except ExpresionInvalidaError as error:
                raise PoliticaInvalidaError(
                    "La regla de '" + accion + "' no es válida: " + error.mensaje)
            desconocidas = regla.variables() - conocidos
            if desconocidas:
                raise PoliticaInvalidaError(
                    "La regla de '" + accion + "' usa nombres que no son roles ni atributos: "
                    + ", ".join(sorted(desconocidas)))
            self._textos[accion] = texto
            self._reglas[accion] = regla

    @staticmethod
    def desde_diccionario(datos):
        try:
            usuarios = [Usuario(u["nombre"], tuple(u.get("roles", [])),
                                {k: bool(v) for k, v in u.get("atributos", {}).items()})
                        for u in datos.get("usuarios", [])]
            return PoliticaAcceso(datos.get("nombre", "Política sin nombre"),
                                  datos["roles"], datos.get("atributos", []), usuarios,
                                  datos["acciones"], datos.get("contexto"))
        except KeyError as error:
            raise PoliticaInvalidaError("Al archivo le falta la sección " + str(error))
        except (TypeError, AttributeError):
            raise PoliticaInvalidaError("El archivo no tiene el formato esperado de una política")

    @staticmethod
    def desde_archivo(ruta):
        try:
            with open(ruta, encoding="utf-8") as archivo:
                datos = json.load(archivo)
        except json.JSONDecodeError as error:
            raise PoliticaInvalidaError("El JSON no es válido (línea " + str(error.lineno) + ")")
        except OSError:
            raise PoliticaInvalidaError("No se pudo abrir el archivo " + str(ruta))
        return PoliticaAcceso.desde_diccionario(datos)

    @property
    def nombre(self):
        return self._nombre

    @property
    def grafo(self):
        return self._grafo

    @property
    def roles(self):
        return self._grafo.vertices

    @property
    def atributos(self):
        return self._atributos

    @property
    def contexto(self):
        return dict(self._contexto)

    @property
    def usuarios(self):
        return self._usuarios

    @property
    def acciones(self):
        return list(self._reglas.keys())

    def regla(self, accion):
        return self._reglas.get(accion)

    def texto_regla(self, accion):
        return self._textos.get(accion)

    def asignacion(self, usuario):
        """Valores de verdad de cada variable para un usuario: sus roles efectivos (con
        herencia), el contexto del sistema y sus atributos personales."""
        valores = {rol: False for rol in self.roles}
        for rol in self._grafo.roles_efectivos(usuario.roles):
            valores[rol] = True
        for atributo in self._atributos:
            valores[atributo] = False
        valores.update(self._contexto)
        valores.update(usuario.atributos)
        return valores

    def permite(self, usuario, accion):
        regla = self._reglas.get(accion)
        if regla is None:
            return False
        return regla.evaluar(self.asignacion(usuario))

    def matriz_permisos(self):
        return {(u.nombre, a): self.permite(u, a) for u in self._usuarios for a in self.acciones}
