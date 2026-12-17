import itertools
import math
import string
from dataclasses import dataclass

from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion


@dataclass(frozen=True)
class ClaseCaracter:
    clave: str       # nombre de la variable lógica
    nombre: str
    simbolos: str

    @property
    def tamano(self):
        return len(self.simbolos)


MAYUSCULA = ClaseCaracter("mayus", "una mayúscula", string.ascii_uppercase)        # 26
MINUSCULA = ClaseCaracter("minus", "una minúscula", string.ascii_lowercase)        # 26
DIGITO = ClaseCaracter("digito", "un dígito", string.digits)                     # 10
SIMBOLO = ClaseCaracter("simbolo", "un símbolo", string.punctuation)             # 32
CLASES = (MAYUSCULA, MINUSCULA, DIGITO, SIMBOLO)
TAMANO_ALFABETO = sum(clase.tamano for clase in CLASES)                            # 94


@dataclass(frozen=True)
class TerminoInclusionExclusion:
    clases_excluidas: tuple   # clases que se prohíben en este término
    signo: int
    base: int                 # símbolos que quedan disponibles
    valor: int                # signo * base ** n


@dataclass(frozen=True)
class ConteoContrasenas:
    longitud: int
    total: int                # 94^n
    validas: int              # las que cumplen la política
    terminos: tuple
    sin_repetir: int          # variaciones sin repetición V(94, n)

    @property
    def proporcion(self):
        return self.validas / self.total if self.total else 0.0


class PoliticaContrasena:
    """Política de contraseñas vista como una regla lógica y contada con combinatoria.

    La regla es una conjunción, por ejemplo: largo and mayus and minus and digito.
    El número de contraseñas que cumplen se obtiene con el principio de
    inclusión-exclusión, que nace de De Morgan:
        |A1 ∩ A2 ∩ ... ∩ Ak| = |U| - |¬A1 ∪ ¬A2 ∪ ... ∪ ¬Ak|
    """

    def __init__(self, longitud_minima=8, exigidas=(MAYUSCULA, MINUSCULA, DIGITO)):
        if longitud_minima < 1:
            raise ValueError("La longitud mínima debe ser al menos 1")
        self._longitud_minima = longitud_minima
        self._exigidas = tuple(exigidas)
        self._regla = AnalizadorExpresion().analizar(self.texto_regla())

    @property
    def longitud_minima(self):
        return self._longitud_minima

    @property
    def exigidas(self):
        return self._exigidas

    def texto_regla(self):
        partes = ["largo"] + [clase.clave for clase in self._exigidas]
        return " and ".join(partes)

    def regla(self):
        return self._regla

    def asignacion(self, contrasena):
        valores = {"largo": len(contrasena) >= self._longitud_minima}
        for clase in CLASES:
            valores[clase.clave] = any(c in clase.simbolos for c in contrasena)
        return valores

    def validar(self, contrasena):
        """Devuelve (cumple, lista de (requisito, cumplido))."""
        valores = self.asignacion(contrasena)
        requisitos = [("Al menos " + str(self._longitud_minima) + " caracteres", valores["largo"])]
        for clase in self._exigidas:
            requisitos.append(("Al menos " + clase.nombre, valores[clase.clave]))
        return self._regla.evaluar(valores), requisitos

    def alfabeto_usado(self, contrasena):
        """Tamaño del alfabeto que un atacante tendría que probar según las clases usadas."""
        valores = self.asignacion(contrasena)
        return sum(clase.tamano for clase in CLASES if valores[clase.clave])

    def contar(self, longitud, alfabeto=None):
        """Cuenta contraseñas de exactamente 'longitud' caracteres que cumplen las clases
        exigidas. Por defecto usa el alfabeto completo de 94 símbolos."""
        if alfabeto is None:
            tamanos = {clase.clave: clase.tamano for clase in CLASES}
        else:
            alfabeto = set(alfabeto)
            tamanos = {clase.clave: len(alfabeto & set(clase.simbolos)) for clase in CLASES}
        tamano_total = sum(tamanos.values())
        terminos = []
        validas = 0
        for k in range(len(self._exigidas) + 1):
            for excluidas in itertools.combinations(self._exigidas, k):
                base = tamano_total - sum(tamanos[clase.clave] for clase in excluidas)
                signo = -1 if k % 2 else 1
                valor = signo * base ** longitud
                terminos.append(TerminoInclusionExclusion(excluidas, signo, base, valor))
                validas += valor
        if longitud < self._longitud_minima:
            validas = 0
        sin_repetir = math.perm(tamano_total, longitud) if longitud <= tamano_total else 0
        return ConteoContrasenas(longitud, tamano_total ** longitud, validas,
                                 tuple(terminos), sin_repetir)

    def contar_fuerza_bruta(self, longitud, alfabeto):
        """Cuenta enumerando todas las cadenas (solo para comprobar con alfabetos pequeños)."""
        total = 0
        for tupla in itertools.product(alfabeto, repeat=longitud):
            if self.validar("".join(tupla))[0]:
                total += 1
        return total

    @staticmethod
    def entropia_bits(tamano_alfabeto, longitud):
        if tamano_alfabeto <= 1:
            return 0.0
        return longitud * math.log2(tamano_alfabeto)

    @staticmethod
    def tiempo_fuerza_bruta(cantidad, intentos_por_segundo):
        """Segundos para probar 'cantidad' contraseñas (peor caso)."""
        return cantidad / intentos_por_segundo


def formatear_tiempo(segundos):
    if segundos < 1e-3:
        return "menos de 1 ms"
    if segundos < 1:
        return "{:.0f} ms".format(segundos * 1000)
    unidades = [("años", 365.25 * 86400), ("días", 86400), ("horas", 3600),
                ("minutos", 60), ("segundos", 1)]
    for nombre, tamano in unidades:
        if segundos >= tamano:
            valor = segundos / tamano
            if nombre == "años" and valor >= 1e6:
                return formatear_numero(valor) + " años"
            return "{:,.1f} {}".format(valor, nombre).replace(",", "X").replace(".", ",").replace("X", ".")
    return "{:.1f} segundos".format(segundos)


def formatear_numero(valor):
    if abs(valor) < 1e6:
        return "{:,}".format(valor).replace(",", ".")
    exponente = int(math.floor(math.log10(abs(valor))))
    mantisa = valor / 10 ** exponente
    return "{:.2f} × 10^{}".format(mantisa, exponente).replace(".", ",", 1)
