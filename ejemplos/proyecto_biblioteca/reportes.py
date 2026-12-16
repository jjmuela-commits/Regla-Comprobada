"""Reportes mensuales de la biblioteca."""


def resumen_mensual(prestamos):
    vencidos = 0
    for prestamo in prestamos:
        if prestamo.vencido:
            vencidos += 1
    if vencidos == 0:
        return "Todo al día"
    if vencidos > 10:
        return "Revisar urgente"
    return str(vencidos) + " préstamos vencidos"


def paginas(total, por_pagina):
    pagina = 1
    while pagina * por_pagina < total:
        pagina += 1
    return pagina
