"""Fogo: o pé é firme, a ponta é viva, e tudo sobe no mesmo passo, inclusive os fios de dentro."""
from pincel import *

TITULO, REPETE, MS = "Fogo", True, 800
CORES = {"principal": "brasa"}
ANDA = (0, -2)
PE, ALTO, LARGO = (72, 74), 54, 18                                         # largo é a metade da largura
CENTRO = (72, 60)


def quadro(t):
    T = fagulhas(tela(), t, PE[0], PE[1] - 0.60 * ALTO, sobe=20, abre=9, n=5, tom=4)
    return chama(T, t, PE[0], PE[1], ALTO, LARGO, linguas=5)
