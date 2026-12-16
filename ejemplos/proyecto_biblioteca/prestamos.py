"""Préstamos y multas de la biblioteca."""


def renovar_prestamo(prestamo, usuario):
    if prestamo.vencido and usuario.tiene_multa:
        return "pagar multa primero"
    elif prestamo.vencido and usuario.tiene_multa and prestamo.reservado:
        return "libro reservado"
    elif prestamo.reservado:
        return "libro reservado"
    return "renovado"


def calcular_multa(dias_retraso, es_docente):
    if dias_retraso <= 0:
        return 0
    if dias_retraso > 0 and es_docente:
        return dias_retraso * 0.25
    return dias_retraso * 0.50


def puede_prestar(usuario, libro):
    if libro.disponible:
        if not libro.disponible:
            return "error de inventario"
        if usuario.prestamos < 3:
            return "prestar"
        return "límite alcanzado"
    return "no disponible"
