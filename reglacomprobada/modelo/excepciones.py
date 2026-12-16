class ExpresionInvalidaError(Exception):

    def __init__(self, mensaje):
        super().__init__(mensaje)
        self.mensaje = mensaje


class PoliticaInvalidaError(ExpresionInvalidaError):
    """La política de acceso (archivo JSON) tiene un error: rol inexistente, ciclo, etc."""
