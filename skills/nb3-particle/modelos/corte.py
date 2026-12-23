"""Corte de lâmina: o desenho não anda; a lâmina o descobre em três quadros e a cauda o apaga no mesmo sentido, abrindo em riscos."""
from pincel import *

TITULO, REPETE, MS = "Corte de lâmina", False, 480
CORES = {"principal": "aco"}
CHEIO, QUADROS_4 = 2, (0, 2, 3, 5)
GOLPE = dict(c=(68, 62), r=33, a0=-178, a1=22, grosso=17, achata=0.86)    # começo e fim do golpe em graus: -90 é o alto, 0 a direita
CENTRO = (72, 48)


def quadro(t):
    return lamina(tela(), ate=pose(t, 0.24, 0.68, 1), de=pose(t, 0, 0, 0, 0.26, 0.52, 0.72, 0.86, 0.95), gasto=pose(t, 0, 0, 0, 0.35, 0.6, 0.75, 0.9, 1),
                  frio=pose(t, 0, 0, 0, 0, 0.4, 1, 1.7, 2.4), **GOLPE)
