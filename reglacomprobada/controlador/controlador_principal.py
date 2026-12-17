from reglacomprobada.modelo.analizador_expresion import AnalizadorExpresion
from reglacomprobada.modelo.comparador_equivalencia import ComparadorEquivalencia
from reglacomprobada.modelo.excepciones import ExpresionInvalidaError
from reglacomprobada.modelo.mapa_karnaugh import MapaKarnaugh
from reglacomprobada.modelo.notacion import Notacion
from reglacomprobada.modelo.relacion_condicional import RelacionCondicional
from reglacomprobada.modelo.simplificador import Simplificador

INDICE_PESTANA_LABORATORIO = 2
INDICE_PESTANA_MAPAS = 3
SIN_DATOS = "Primero compara dos reglas en Detective."


class ControladorPrincipal:

    def __init__(self, vista, catalogo):
        self._vista = vista
        self._catalogo = catalogo
        self._analizador = AnalizadorExpresion()
        self._comparador = ComparadorEquivalencia()
        self._simplificador = Simplificador()
        self._relacion = RelacionCondicional()
        self._oyentes_regla = []
        self._regla_original = None
        self._regla_nueva = None
        self._tabla = None
        self._escenario_actual = None

    def agregar_oyente_regla(self, oyente):
        """Otras pestañas (por ejemplo, Árboles) reciben la regla del caso elegido."""
        self._oyentes_regla.append(oyente)

    def iniciar(self):
        self._vista.conectar_acciones(
            self.elegir_escenario,
            self.investigar,
            self.limpiar,
            self.simplificar,
            self.cambiar_interruptor,
            self.cambiar_pestana)
        nombres = [escenario.nombre for escenario in self._catalogo.escenarios]
        self._vista.poblar_escenarios(nombres)
        self._vista.seleccionar_escenario(0)
        self.elegir_escenario()

    def elegir_escenario(self):
        nombre = self._vista.obtener_escenario_elegido()
        escenario = self._catalogo.buscar_por_nombre(nombre)
        if escenario is None:
            return
        self._escenario_actual = escenario
        self._vista.establecer_historia(escenario.historia, escenario.significado_variables)
        self._vista.establecer_reglas(escenario.regla_original, escenario.regla_nueva)
        self.investigar()
        self.simplificar()
        for oyente in self._oyentes_regla:
            oyente(escenario.regla_original)

    def investigar(self):
        resultado = self._analizar_y_comparar()
        if resultado is None:
            return
        tabla = resultado.tabla
        filas = []
        for fila in range(resultado.total_filas):
            valores = []
            for indice in range(len(tabla.variables)):
                valores.append(self._letra(tabla.valor_variable(fila, indice)))
            valores.append(self._letra(resultado.valor_a(fila)))
            valores.append(self._letra(resultado.valor_b(fila)))
            es_diferente = resultado.valor_a(fila) != resultado.valor_b(fila)
            valores.append("✘" if es_diferente else "")
            filas.append((tuple(valores), es_diferente))
        self._vista.mostrar_tabla(tabla.variables, filas)
        self._mostrar_veredicto(resultado)
        self._tabla = tabla
        self._preparar_laboratorio()
        self._preparar_mapas(resultado)

    def limpiar(self):
        self._vista.limpiar_reglas()
        self._vista.limpiar_tabla()
        self._vista.limpiar_veredicto()
        self._vista.mostrar_pasos("", [], "", True)
        self._vista.mostrar_resumen("—", "—", "—")
        self._vista.mostrar_mensaje_laboratorio(SIN_DATOS)
        self._vista.mostrar_mensaje_mapas(SIN_DATOS)
        self._regla_original = None
        self._regla_nueva = None
        self._tabla = None

    def simplificar(self):
        texto = self._vista.obtener_regla_simplificar()
        try:
            regla = self._analizador.analizar(texto)
        except ExpresionInvalidaError as error:
            self._vista.mostrar_error(error.mensaje)
            return
        resultado = self._simplificador.simplificar(regla)
        pasos = []
        anterior = resultado.original
        for paso in resultado.pasos:
            ok = self._comparador.comparar(anterior, paso.resultado).es_equivalente()
            pasos.append((paso.ley.nombre, paso.ley.explicacion, self._texto(paso.resultado), ok))
            anterior = paso.resultado
        final_ok = self._comparador.comparar(
            resultado.original, resultado.simplificada).es_equivalente()
        self._vista.mostrar_pasos(self._texto(resultado.original), pasos,
                                  self._texto(resultado.simplificada), final_ok)
        self._mostrar_resumen(resultado)

    def cambiar_interruptor(self):
        self._actualizar_focos()

    def cambiar_pestana(self, indice):
        if indice != INDICE_PESTANA_LABORATORIO and indice != INDICE_PESTANA_MAPAS:
            return
        try:
            regla_original = self._analizador.analizar(self._vista.obtener_regla_original())
            regla_nueva = self._analizador.analizar(self._vista.obtener_regla_nueva())
        except ExpresionInvalidaError as error:
            self._vista.mostrar_mensaje_laboratorio(error.mensaje)
            self._vista.mostrar_mensaje_mapas(error.mensaje)
            return
        if (self._regla_original is not None and regla_original == self._regla_original
                and regla_nueva == self._regla_nueva):
            return
        self.investigar()

    def _analizar_y_comparar(self):
        try:
            regla_original = self._analizador.analizar(self._vista.obtener_regla_original())
            regla_nueva = self._analizador.analizar(self._vista.obtener_regla_nueva())
            resultado = self._comparador.comparar(regla_original, regla_nueva)
        except ExpresionInvalidaError as error:
            self._vista.mostrar_error(error.mensaje)
            return None
        self._regla_original = regla_original
        self._regla_nueva = regla_nueva
        return resultado

    def _mostrar_veredicto(self, resultado):
        total = resultado.total_filas
        diferencias = resultado.filas_diferentes
        coincide_escenario = self._coincide_con_escenario()
        relacion = self._relacion.resumir(resultado.regla_a, resultado.regla_b)
        if resultado.es_equivalente():
            consecuencia = self._escenario_actual.mensaje_si_coinciden if coincide_escenario else ""
            self._vista.mostrar_veredicto(True, "Son equivalentes",
                                          "Coinciden en las " + str(total) + " combinaciones.",
                                          relacion, consecuencia)
            return
        primera = diferencias[0]
        detalle = ("Fallan " + str(len(diferencias)) + " de " + str(total) + " combinaciones.\n"
                   + "Ejemplo: " + self._describir_fila(resultado, primera)
                   + " → original " + self._letra(resultado.valor_a(primera))
                   + ", nueva " + self._letra(resultado.valor_b(primera)))
        consecuencia = self._escenario_actual.consecuencia_si_difieren if coincide_escenario else ""
        self._vista.mostrar_veredicto(False, "No son equivalentes", detalle, relacion, consecuencia)

    def _describir_fila(self, resultado, fila):
        tabla = resultado.tabla
        partes = []
        for indice, nombre in enumerate(tabla.variables):
            partes.append(nombre + "=" + self._letra(tabla.valor_variable(fila, indice)))
        return ", ".join(partes)

    def _coincide_con_escenario(self):
        if self._escenario_actual is None:
            return False
        original = self._vista.obtener_regla_original().strip()
        nueva = self._vista.obtener_regla_nueva().strip()
        return (original == self._escenario_actual.regla_original
                and nueva == self._escenario_actual.regla_nueva)

    def _mostrar_resumen(self, resultado):
        if len(resultado.pasos) == 0:
            ahorro = "sin cambios"
        elif resultado.porcentaje_ahorro > 0:
            ahorro = "−" + str(resultado.porcentaje_ahorro) + " %"
        else:
            ahorro = "0 %"
        self._vista.mostrar_resumen(str(resultado.operadores_antes),
                                    str(resultado.operadores_despues), ahorro)

    def _preparar_laboratorio(self):
        etiquetas = []
        for nombre in self._tabla.variables:
            etiquetas.append(self._etiqueta_variable(nombre))
        self._vista.preparar_laboratorio(etiquetas)
        self._actualizar_focos()

    def _etiqueta_variable(self, nombre):
        if self._escenario_actual is not None:
            for significado in self._escenario_actual.significado_variables:
                if significado.startswith(nombre + " = "):
                    return significado
        return nombre

    def _actualizar_focos(self):
        if self._regla_original is None or self._tabla is None:
            return
        estados = self._vista.obtener_estado_interruptores()
        asignacion = {}
        for indice, nombre in enumerate(self._tabla.variables):
            asignacion[nombre] = estados[indice]
        original = self._regla_original.evaluar(asignacion)
        nueva = self._regla_nueva.evaluar(asignacion)
        if original == nueva:
            mensaje = "Los focos coinciden"
        else:
            mensaje = "No coinciden: esta combinación es culpable"
        self._vista.mostrar_focos(original, nueva, mensaje, original == nueva)

    def _preparar_mapas(self, resultado):
        cantidad = len(resultado.tabla.variables)
        if not MapaKarnaugh.puede_generarse(cantidad):
            self._vista.mostrar_mensaje_mapas(
                "El mapa se dibuja con 2 a 4 variables; estas reglas tienen " + str(cantidad) + ".")
            return
        mapa_original = MapaKarnaugh(resultado.tabla, resultado.copiar_valores_a())
        mapa_nuevo = MapaKarnaugh(resultado.tabla, resultado.copiar_valores_b())
        indices = set(resultado.filas_diferentes)
        if len(indices) == 0:
            leyenda = "Mapas idénticos"
        else:
            leyenda = str(len(indices)) + " celdas distintas (en rojo)"
        self._vista.mostrar_mapas(mapa_original, mapa_nuevo, indices, leyenda)

    def _texto(self, nodo):
        return nodo.a_texto(Notacion.PYTHON)

    def _letra(self, valor):
        return "V" if valor else "F"
