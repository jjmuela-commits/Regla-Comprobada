from reglacomprobada.modelo.excepciones import PoliticaInvalidaError
from reglacomprobada.modelo.exportador_regla import ExportadorRegla
from reglacomprobada.modelo.permisos.comparador_politicas import ComparadorPoliticas
from reglacomprobada.modelo.permisos.politica_acceso import PoliticaAcceso

ESTADOS_MALOS = ("diferente", "eliminada")


class ControladorPermisos:

    def __init__(self, pestana, mostrar_error, ruta_anterior=None, ruta_nueva=None):
        self._pestana = pestana
        self._mostrar_error = mostrar_error
        self._comparador = ComparadorPoliticas()
        self._exportador = ExportadorRegla()
        self._politicas = {"anterior": None, "nueva": None}
        self._rutas_iniciales = {"anterior": ruta_anterior, "nueva": ruta_nueva}

    def iniciar(self):
        self._pestana.conectar(self.cargar, self.comparar, self.exportar)
        for cual, ruta in self._rutas_iniciales.items():
            if ruta:
                self.cargar(cual, ruta, avisar=False)
        self.comparar(avisar=False)

    def cargar(self, cual, ruta, avisar=True):
        try:
            self._politicas[cual] = PoliticaAcceso.desde_archivo(ruta)
        except PoliticaInvalidaError as error:
            self._pestana.limpiar_grafo(error.mensaje)
            if avisar:
                self._mostrar_error(error.mensaje)
            return
        self._actualizar_nombres()
        if cual == "nueva":
            self._pestana.mostrar_grafo(self._politicas["nueva"].grafo)
            self._pestana.poblar_acciones(self._politicas["nueva"].acciones)
        if avisar:
            self.comparar()

    def comparar(self, avisar=True):
        anterior = self._politicas["anterior"]
        nueva = self._politicas["nueva"]
        if anterior is None or nueva is None:
            if avisar:
                self._mostrar_error("Carga las dos políticas (anterior y nueva) para compararlas.")
            return
        analisis, cambios = self._comparador.comparar(anterior, nueva)
        self._mostrar_matriz(anterior, nueva)
        self._mostrar_resumen(analisis, cambios)
        self._pestana.mostrar_detalle(self._lineas_detalle(analisis))

    def _mostrar_matriz(self, anterior, nueva):
        usuarios_a = {u.nombre: u for u in anterior.usuarios}
        usuarios_b = {u.nombre: u for u in nueva.usuarios}
        nombres = list(dict.fromkeys(list(usuarios_b) + list(usuarios_a)))
        acciones = list(dict.fromkeys(nueva.acciones + anterior.acciones))
        celdas = {}
        for nombre in nombres:
            for accion in acciones:
                antes = (nombre in usuarios_a and accion in anterior.acciones
                         and anterior.permite(usuarios_a[nombre], accion))
                despues = (nombre in usuarios_b and accion in nueva.acciones
                           and nueva.permite(usuarios_b[nombre], accion))
                if despues and not antes:
                    celdas[(nombre, accion)] = "gana"
                elif antes and not despues:
                    celdas[(nombre, accion)] = "pierde"
                else:
                    celdas[(nombre, accion)] = "tiene" if despues else "nada"
        self._pestana.mostrar_matriz(nombres, acciones, celdas)

    def _mostrar_resumen(self, analisis, cambios):
        de_usuarios = [c for c in cambios if c.tipo_sujeto == "usuario"]
        ganan = [c for c in de_usuarios if c.efecto == "GANA"]
        pierden = [c for c in de_usuarios if c.efecto == "PIERDE"]
        reglas = sum(1 for a in analisis if a.estado in ESTADOS_MALOS)
        if not de_usuarios:
            estado, titulo = "bien", "Cambio seguro"
            detalle = "Nadie gana ni pierde permisos."
        else:
            estado = "mal" if ganan else "aviso"
            titulo = ("Revisar antes de publicar" if ganan else "Hay permisos que se pierden")
            peor = max({c.accion for c in de_usuarios},
                       key=lambda a: sum(1 for c in de_usuarios if c.accion == a))
            afectados = [c.sujeto for c in de_usuarios if c.accion == peor]
            detalle = (peor.replace("_", " ") + ": " + ", ".join(afectados))
        self._pestana.mostrar_resumen(estado, titulo, detalle, len(ganan), len(pierden), reglas)

    def exportar(self, formato):
        nueva = self._politicas["nueva"]
        accion = self._pestana.obtener_accion_exportar()
        if nueva is None or not accion:
            self._mostrar_error("Primero carga la política nueva y elige una acción.")
            return
        regla = nueva.regla(accion)
        if formato == "python":
            codigo = self._exportador.a_python(regla, "puede_" + accion)
        else:
            codigo = ("-- Usuarios que pueden: " + accion + "\n"
                      + self._exportador.a_sql(regla, tabla="usuarios_con_roles"))
        self._pestana.mostrar_codigo("# Regla: " + nueva.texto_regla(accion) + "\n" + codigo
                                     if formato == "python" else codigo)

    def _actualizar_nombres(self):
        nombres = [self._nombre_corto(self._politicas[c].nombre) if self._politicas[c]
                   else "(sin cargar)" for c in ("anterior", "nueva")]
        self._pestana.mostrar_nombres(*nombres)

    @staticmethod
    def _nombre_corto(nombre):
        """«Sistema de notas - versión 1 (en producción)» -> «versión 1 (en producción)»."""
        corto = nombre.rsplit(" - ", 1)[-1]
        return corto if len(corto) <= 34 else corto[:33] + "…"

    def _lineas_detalle(self, analisis):
        lineas = []
        for item in analisis:
            malo = item.estado in ESTADOS_MALOS
            icono = "✘ " if malo else "✔ "
            lineas.append((icono + item.accion + "  (" + item.estado + ")", "mal" if malo else "bien"))
            if item.texto_antes is not None and item.texto_antes != item.texto_despues:
                lineas.append(("   antes:   " + item.texto_antes, "mono"))
            if item.texto_despues is not None:
                lineas.append(("   ahora:   " + item.texto_despues, "mono"))
            if malo or item.estado == "equivalente":
                lineas.append(("   " + item.detalle, "gris"))
        return lineas
