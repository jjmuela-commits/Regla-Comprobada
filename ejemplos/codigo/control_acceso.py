"""Control de acceso del sistema de notas (ejemplo para el revisor de condiciones)."""


class AccesoDenegado(Exception):
    pass


def puede_editar_notas(usuario, curso):
    if usuario.es_docente or (usuario.es_docente and curso.abierto):
        return True
    return False


def puede_borrar_usuario(usuario):
    if usuario.es_admin and usuario.tiene_mfa:
        return True
    elif usuario.es_admin and usuario.tiene_mfa and usuario.activo:
        print("borrado con cuenta activa")
        return True
    return False


def registrar_intento(usuario, intentos):
    if intentos >= 3:
        usuario.bloquear()
        if intentos < 3:
            print("todavía puede intentar")


def mostrar_panel(usuario):
    if usuario.activo:
        if usuario.activo and usuario.es_docente:
            return "panel docente"
        return "panel general"
    return "inicio de sesión"


def acceso_biblioteca(edad):
    if edad >= 18 or edad < 18:
        return "permitido"


def aplicar_beca(estudiante):
    if estudiante.becado and not estudiante.becado:
        return 0.5
    return 0.0


def puede_ver_notas(usuario, nota):
    if not (not usuario.es_estudiante or not nota.publicada):
        return True
    if usuario.es_docente:
        return True
    elif not usuario.es_docente:
        return False


def validar_sesion(sesion):
    if sesion.expirada:
        sesion.renovar()
        if sesion.expirada:
            raise AccesoDenegado("no se pudo renovar")
    while True:
        if sesion.lista():
            return sesion
