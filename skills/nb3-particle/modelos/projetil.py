"""Projétil mágico: a bola, o anel de luz e a cauda são uma energia só, que corre para trás."""
from pincel import *

TITULO, REPETE, MS = "Projétil", True, 800
CORES = {"principal": "neon"}
ANDA = (-2, 0)                                                             # pixels por quadro da matéria, em x e em y: o make confere o sentido
BOLA, RAIO, CAUDA = (93, 48), 12.5, 58                                     # rumo: 0 vai para a direita, 180 para a esquerda, 90 para baixo
CENTRO = BOLA


def quadro(t):
    T = voador(tela(), t, BOLA, RAIO, CAUDA, rumo=0, linguas=3, abre=0.45)
    return fagulhas(T, t, BOLA[0] - 0.74 * CAUDA, BOLA[1], sobe=16, abre=12, n=5, tom=3, rumo=180)
