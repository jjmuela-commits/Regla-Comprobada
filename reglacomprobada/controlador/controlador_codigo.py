import os

from reglacomprobada.modelo.codigo.revisor_condiciones import RevisorCondiciones, lenguaje_de

GRAVES = "mal"
AVISOS = "aviso"
INFO = "info"


class ControladorCodigo:

    def __init__(self, pestana, mostrar_error, ejemplos):
        """ejemplos: {"python": ruta, "java": ruta}."""
        self._pestana = pestana
        self._mostrar_error = mostrar_error
        self._ejemplos = ejemplos
        self._revisor = RevisorCondiciones()

    def iniciar(self):
        self._pestana.conectar(self.abrir, self.revisar, self.cargar_ejemplo)
        self.cargar_ejemplo("python")

    def cargar_ejemplo(self, lenguaje):
        self.abrir(self._ejemplos[lenguaje])

    def abrir(self, ruta):
        try:
            with open(ruta, encoding="utf-8") as archivo:
                codigo = archivo.read()
        except (OSError, UnicodeDecodeError) as error:
            self._mostrar_error("No se pudo leer el archivo: " + str(error))
            return
        self._pestana.establecer_codigo(codigo, os.path.basename(str(ruta)), lenguaje_de(str(ruta)))
        self.revisar()

    def revisar(self):
        lenguaje = self._pestana.obtener_lenguaje()
        resultado = self._revisor.revisar(self._pestana.obtener_codigo(), lenguaje)
        if resultado.errores:
            self._pestana.mostrar_hallazgos([])
            self._pestana.mostrar_resumen("mal", "No se pudo leer el código",
                                          resultado.errores[0], 0, 0, 0)
            return
        hallazgos = [{"linea": h.linea, "gravedad": h.gravedad, "titulo": h.titulo,
                      "detalle": h.detalle, "condicion": h.condicion, "sugerencia": h.sugerencia,
                      "relacionadas": h.lineas_relacionadas, "atomos": h.atomos}
                     for h in resultado.hallazgos]
        graves = sum(1 for h in hallazgos if h["gravedad"] == GRAVES)
        avisos = sum(1 for h in hallazgos if h["gravedad"] == AVISOS)
        info = sum(1 for h in hallazgos if h["gravedad"] == INFO)
        revisadas = str(resultado.condiciones) + " condiciones revisadas"
        if not hallazgos:
            estado, titulo = "bien", "Sin problemas"
        elif graves:
            estado = "mal"
            titulo = str(graves) + (" bloque nunca se ejecuta" if graves == 1
                                    else " bloques nunca se ejecutan")
        elif avisos:
            estado, titulo = "aviso", str(avisos) + " condiciones sobran o no filtran"
        else:
            estado, titulo = "info", str(info) + " condiciones se pueden acortar"
        self._pestana.mostrar_hallazgos(hallazgos)
        self._pestana.mostrar_resumen(estado, titulo, revisadas + " en " + lenguaje.capitalize(),
                                      graves, avisos, info)
