"""Carregar energia: riscos de luz entram em curva de todos os lados e acabam na borda da esfera, que fica na frente e incha."""
from pincel import *

TITULO, REPETE, MS = "Carregar energia", True, 800
CORES = {"principal": "eletrico"}
C = (72, 48)
CENTRO = C


def quadro(t):
    pul = 0.5 - 0.5 * math.cos(TAU * t / 8)
    T = sugados(tela(), t, C, perto=14, longe=30, n=11, comp=11, grosso=3.4)
    anel_no_chao(T, t, C, 13.4, 1.0, 3.4, tom=2)
    return junta(esfera(T, t, C, 12.5 + 1.2 * pul), 4, 3)
