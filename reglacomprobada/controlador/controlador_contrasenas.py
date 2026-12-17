from reglacomprobada.modelo.seguridad.politica_contrasena import (
    MINUSCULA, TAMANO_ALFABETO, PoliticaContrasena, formatear_numero, formatear_tiempo)

LONGITUDES_TABLA = range(6, 14, 2)
# Umbrales de fuerza según el tiempo que tarda el atacante elegido en probarlas todas.
UNA_HORA = 3600
UN_ANIO = 365 * 24 * 3600
MIL_ANIOS = 1000 * UN_ANIO


def nivel_de_fuerza(segundos):
    if segundos < UNA_HORA:
        return 0
    if segundos < UN_ANIO:
        return 1
    if segundos < MIL_ANIOS:
        return 2
    return 3


def porcentaje(proporcion):
    return "{:.1f} %".format(proporcion * 100).replace(".", ",")


class ControladorContrasenas:

    def __init__(self, pestana):
        self._pestana = pestana

    def iniciar(self):
        self._pestana.conectar(self.actualizar)
        self.actualizar()

    def actualizar(self):
        longitud = self._pestana.obtener_longitud()
        exigidas = self._pestana.obtener_clases()
        _, velocidad = self._pestana.obtener_velocidad()
        politica = PoliticaContrasena(longitud, exigidas)
        self._validar(politica, velocidad)
        self._contar(politica, velocidad)
        self._llenar_tabla(politica, velocidad)

    def _validar(self, politica, velocidad):
        contrasena = self._pestana.obtener_contrasena()
        cumple, requisitos = politica.validar(contrasena)
        self._pestana.mostrar_requisitos(requisitos)
        if contrasena == "":
            self._pestana.mostrar_prueba("neutro", "", "", -1)
            return
        alfabeto = politica.alfabeto_usado(contrasena)
        combinaciones = alfabeto ** len(contrasena)
        segundos = politica.tiempo_fuerza_bruta(combinaciones, velocidad)
        bits = politica.entropia_bits(alfabeto, len(contrasena))
        detalle = ("Se descifra en " + formatear_tiempo(segundos) + "\n"
                   + str(alfabeto) + "^" + str(len(contrasena)) + " combinaciones · "
                   + "{:.0f}".format(bits) + " bits")
        if cumple:
            self._pestana.mostrar_prueba("bien", "Cumple la política", detalle,
                                         nivel_de_fuerza(segundos))
        else:
            faltan = sum(1 for _, ok in requisitos if not ok)
            titulo = "Falta " + str(faltan) + " requisito" + ("" if faltan == 1 else "s")
            self._pestana.mostrar_prueba("mal", titulo, detalle, nivel_de_fuerza(segundos))

    def _contar(self, politica, velocidad):
        n = politica.longitud_minima
        conteo = politica.contar(n)
        self._pestana.mostrar_conteo(
            n, formatear_numero(conteo.total), formatear_numero(conteo.validas),
            porcentaje(conteo.proporcion), conteo.proporcion,
            formatear_tiempo(conteo.validas / velocidad))
        lineas = [("Regla: " + politica.texto_regla(), "titulo"),
                  ("Alfabeto: 26 + 26 + 10 + 32 = " + str(TAMANO_ALFABETO) + " símbolos", None),
                  ("Todas: 94^" + str(n) + " = " + formatear_numero(conteo.total), None),
                  ("", None),
                  ("Inclusión-exclusión (se restan las que no tienen alguna clase):",
                   "titulo")]
        for termino in conteo.terminos:
            if termino.clases_excluidas:
                quitadas = "sin " + ", sin ".join(
                    c.nombre.split(" ", 1)[1] for c in termino.clases_excluidas)
            else:
                quitadas = "todas"
            signo = "+" if termino.signo > 0 else "−"
            lineas.append(("  " + signo + " " + str(termino.base).rjust(2) + "^" + str(n)
                           + "   " + quitadas, None))
        lineas.append(("  = " + formatear_numero(conteo.validas) + "  ("
                       + porcentaje(conteo.proporcion) + ")", "titulo"))
        lineas.append(("", None))
        lineas.append(("Fuerza bruta: " + formatear_tiempo(conteo.validas / velocidad)
                       + "  vs  " + formatear_tiempo(MINUSCULA.tamano ** n / velocidad)
                       + " si fueran solo minúsculas (26^" + str(n) + ")", None))
        lineas.append(("Sin repetir caracteres: V(94," + str(n) + ") = "
                       + formatear_numero(conteo.sin_repetir), "gris"))
        self._pestana.mostrar_explicacion(lineas)

    def _llenar_tabla(self, politica, velocidad):
        filas = []
        for n in LONGITUDES_TABLA:
            conteo = PoliticaContrasena(1, politica.exigidas).contar(n)
            filas.append(((n, formatear_numero(conteo.validas), porcentaje(conteo.proporcion),
                           formatear_tiempo(conteo.validas / velocidad)),
                          n == politica.longitud_minima))
        self._pestana.mostrar_tabla(filas)
