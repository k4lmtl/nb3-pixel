"""Gelo: os cristais brotam um depois do outro, seguram inteiros, e racham em cacos da própria figura, que voam, caem e param no chão."""
from pincel import *

TITULO, REPETE, MS = "Gelo", False, 800
CORES = {"principal": "gelo"}
CHEIO, QUADROS_4 = 4, (0, 2, 4, 6)
CHAO = 76
CRISTAIS = [(58, -128, 18, 4.0, -1, 1.2), (87, -50, 17, 3.8, -1, 1.4), (63, -112, 29, 5.0, -1, .9), (82, -66, 25, 4.6, -1, 1.1), (53, -140, 11, 3.0, 0, 1.7), (92, -38, 11, 3.0, 0, 1.8), (72, -90, 42, 6.0, 0, 0.3), (66, -100, 13, 3.4, 0, 1.9), (79, -78, 14, 3.4, 0, 1.6)]
#            pé, ângulo, comprimento, meia largura, tom, hora em que brota (os de trás primeiro)
CENTRO = (72, 66)


def inteiro(t):
    T = tela()
    for x, ang, comp, meia, tom, nasce in CRISTAIS:
        v = min(1, (t - nasce) / 1.5)
        if v > 0.1:
            cristal(T, x, CHAO, ang, comp * v ** 0.7, meia * min(1, 0.6 + 0.5 * v), tom)
    for j in range(9):                                                     # o chão gelado: lascas baixas de tamanhos diferentes
        z = [sorte(j, e, 860) for e in range(3)]
        x = 72 + (j - 4) * 5.4 + 3 * (z[0] - 0.5)
        if abs(x - 72) < pose(t, 7, 15, 22, 26):
            cristal(T, x, CHAO + 1, -90 + 3.2 * (x - 72) + 20 * (z[1] - 0.5), 4 + 4 * z[2], 2.4, -1)
    T[Y > CHAO + 1] = -1
    return junta(T, 3, 3)


def quadro(t):
    return inteiro(t) if t < 4.5 else racha(inteiro(4), t - 4.2, 26, (72, CHAO), chao=CHAO)
