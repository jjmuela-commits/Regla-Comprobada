from pathlib import Path

from reglacomprobada.controlador.controlador_arboles import ControladorArboles
from reglacomprobada.controlador.controlador_codigo import ControladorCodigo
from reglacomprobada.controlador.controlador_complejidad import ControladorComplejidad
from reglacomprobada.controlador.controlador_contrasenas import ControladorContrasenas
from reglacomprobada.controlador.controlador_permisos import ControladorPermisos
from reglacomprobada.controlador.controlador_principal import ControladorPrincipal
from reglacomprobada.modelo.catalogo_escenarios import CatalogoEscenarios
from reglacomprobada.modelo.seguridad.politica_contrasena import CLASES
from reglacomprobada.vista.ventana_principal import VentanaPrincipal

CARPETA_EJEMPLOS = Path(__file__).resolve().parent / "ejemplos"


def iniciar_aplicacion():
    vista = VentanaPrincipal(CLASES)
    catalogo = CatalogoEscenarios()

    controlador_arboles = ControladorArboles(vista.pestana_arboles, vista.mostrar_error)
    controlador_arboles.iniciar()

    controlador = ControladorPrincipal(vista, catalogo)
    controlador.agregar_oyente_regla(controlador_arboles.recibir_regla)
    controlador.iniciar()

    ControladorCodigo(vista.pestana_codigo, vista.mostrar_error,
                      {"python": CARPETA_EJEMPLOS / "codigo" / "control_acceso.py",
                       "java": CARPETA_EJEMPLOS / "codigo" / "ControlAcceso.java"}).iniciar()
    ControladorPermisos(vista.pestana_permisos, vista.mostrar_error,
                        CARPETA_EJEMPLOS / "politica_notas_v1.json",
                        CARPETA_EJEMPLOS / "politica_notas_v2.json").iniciar()
    ControladorContrasenas(vista.pestana_contrasenas).iniciar()
    ControladorComplejidad(vista.pestana_complejidad).iniciar()
    vista.mainloop()


if __name__ == "__main__":
    iniciar_aplicacion()
