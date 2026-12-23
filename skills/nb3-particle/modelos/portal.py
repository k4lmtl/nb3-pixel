"""Portal: o aro fica no lugar, com a luz correndo nele, e três braços giram para dentro do centro escuro."""
from pincel import *

TITULO, REPETE, MS = "Portal", True, 960
CORES = {"principal": "portal"}
C, R_ = (72, 48), (15.75, 23.9)
NUCLEO = (72, 48, 5, 8)                                                    # um miolo escuro de propósito: centro, meia largura, meia altura
CENTRO = C


def quadro(t):
    T = tela()
    for j in range(9):                                                     # pontinhos que são sugados
        z = [sorte(j, e, 850) for e in range(3)]
        v = (t / 8 + j / 9) % 1
        g, d = TAU * (j * 0.382 + 0.1 * z[0]), 1.95 - 0.85 * v ** 1.6
        bloco(T, C[0] + R_[0] * d * math.cos(g), C[1] + R_[1] * d * math.sin(g), 1 + (z[1] > .5), 1, 4)
    vortice(T, t, C, R_)
    return aro(T, t, C, (R_[0] + 0.6, R_[1] + 0.6))
