from enum import Enum


class LeyLogica(Enum):
    # El orden importa: el simplificador prueba las leyes en este orden, así que primero
    # elimina -> y <-> y después trabaja solo con not, and y or.
    IMPLICACION_MATERIAL = (
        "Implicación material",
        "Un 'si p entonces q' solo falla cuando p es verdadero y q es falso: "
        "p -> q equivale a not p or q")
    BICONDICIONAL = (
        "Bicondicional",
        "p <-> q es verdadero cuando las dos partes valen lo mismo: "
        "equivale a (p and q) or (not p and not q)")
    DOBLE_NEGACION = (
        "Doble negación",
        "Negar dos veces deja la frase como estaba: not not p equivale a p")
    DE_MORGAN = (
        "Ley de De Morgan",
        "Se niega cada parte y el conectivo cambia: not (p and q) equivale a not p or not q")
    NEGACION_CONSTANTE = (
        "Negación de una constante",
        "La negación de verdadero es falso y la de falso es verdadero")
    IDEMPOTENCIA = (
        "Idempotencia",
        "Repetir lo mismo no agrega nada: p or p equivale a p")
    COMPLEMENTO = (
        "Complemento",
        "Algo y su contrario: p or not p siempre es verdadero y p and not p siempre es falso")
    IDENTIDAD_DOMINACION = (
        "Identidad y dominación",
        "Un verdadero en un AND o un falso en un OR no cambia nada; lo contrario vuelve todo constante")
    ABSORCION = (
        "Absorción",
        "La parte repetida absorbe al resto: p or (p and q) equivale a p")
    DISTRIBUTIVA_COMPLEMENTO = (
        "Distributiva y complemento",
        "Si ya está p, no hace falta not p: p or (not p and q) equivale a p or q")
    DISTRIBUTIVA = (
        "Distributiva",
        "Se saca el factor común: (p and q) or (p and r) equivale a p and (q or r)")

    def __init__(self, nombre, explicacion):
        self.nombre = nombre
        self.explicacion = explicacion
