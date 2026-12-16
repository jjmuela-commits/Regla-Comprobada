from enum import Enum


class Notacion(Enum):
    PYTHON = ("not ", " and ", " or ", " -> ", " <-> ", "True", "False")
    LOGICA = ("¬", " ∧ ", " ∨ ", " → ", " ↔ ", "V", "F")

    def __init__(self, simbolo_negacion, simbolo_conjuncion, simbolo_disyuncion,
                 simbolo_implicacion, simbolo_bicondicional, texto_verdadero, texto_falso):
        self.simbolo_negacion = simbolo_negacion
        self.simbolo_conjuncion = simbolo_conjuncion
        self.simbolo_disyuncion = simbolo_disyuncion
        self.simbolo_implicacion = simbolo_implicacion
        self.simbolo_bicondicional = simbolo_bicondicional
        self.texto_verdadero = texto_verdadero
        self.texto_falso = texto_falso
