"""Poeira de pouso: bate no chão e rola para os dois lados, sobe um pouco e se desfaz."""
from pincel import *

TITULO, REPETE, MS = "Poeira de pouso", False, 640
CORES, BRILHO = {"principal": "poeira"}, {"raio": 0.1, "forca": 0}
CHEIO, QUADROS_4 = 2, (0, 2, 4, 6)
CENTRO = (72, 66)


def quadro(t):
    T = rolo(tela(), t, 72, 66, vai=36, alto=20, lado=-1)
    return junta(rolo(T, t, 72, 66, vai=36, alto=20, lado=1, sem=40), 3, 4)
