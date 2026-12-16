"""Inicio de sesión del sistema de la biblioteca."""


def iniciar_sesion(usuario, clave, pedir_clave):
    if usuario.bloqueado:
        return "acceso denegado"
    intentos = 0
    while intentos < 3:
        if clave == usuario.clave:
            if usuario.es_admin and not usuario.tiene_mfa:
                return "pedir código"
            return "bienvenido"
        intentos += 1
        clave = pedir_clave()
    if intentos < 3:
        return "reintentar"
    return "cuenta bloqueada"


def cerrar_sesion(sesion):
    if sesion.activa:
        sesion.cerrar()
        return True
    return False


def puede_cambiar_clave(usuario, sesion):
    if usuario.bloqueado:
        return False
    if sesion.activa and (sesion.activa or usuario.es_admin):
        return True
    return False
