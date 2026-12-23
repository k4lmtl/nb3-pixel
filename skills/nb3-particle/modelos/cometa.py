"""Cometa: uma bola em brasa que se lê sozinha, e a cauda de fogo que nasce colada nela, corre para trás e se parte."""
from pincel import *

TITULO, REPETE, MS = "Cometa", True, 800
CORES = {"principal": "cometa"}
ANDA = (-2, 0)
BOLA, RAIO, CAUDA = (104, 48), 11.5, 66
CENTRO = BOLA


def quadro(t):
    return voador(tela(), t, BOLA, RAIO, CAUDA, rumo=0, linguas=3, abre=0, afina=0.45, brasa=True)
