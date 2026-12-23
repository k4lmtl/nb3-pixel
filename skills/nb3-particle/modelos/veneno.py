"""Veneno: uma poça de gosma; as bolhas incham nela e estouram, outras se soltam e sobem, e os respingos saltam e voltam."""
from pincel import *

TITULO, REPETE, MS = "Veneno", True, 960
CORES = {"principal": "toxico"}
C, RX, RY = (72, 68), 31, 7
NA_POCA = [(-12, 6.6, .10), (5, 7.4, .62), (16, 4.6, .50), (-2, 4.0, .95), (-21, 3.5, .30)]     # lugar, tamanho, hora em que estoura (de 0 a 1)
CENTRO = (72, 64)


def quadro(t):
    T = bolhas(tela(), t, C[0], 21, C[1] - 4, 24, n=6, r=(3.6, 6.0), tom=2)
    poca(T, t, C[0], C[1], RX, RY, tom=2)
    for j, (x, r, h) in enumerate(NA_POCA):
        v = (t / 8 - h) % 1
        if v > 0.22:
            q = (v - 0.22) / 0.78
            bolha(T, C[0] + x, C[1] - 1 - 0.5 * r * q, r * min(1, 0.25 + 0.95 * q), 3)
        else:
            estoura_bolha(T, C[0] + x, C[1] - 1 - 0.5 * r, r, v / 0.22, 3, j)
    return gotas(T, t, C[0], C[1], RX - 4, 4)
