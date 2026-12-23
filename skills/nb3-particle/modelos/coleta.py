"""Coleta de item: uma estrela abre devagar, segura, e estrelinhas saem dela sem peso, sobem e piscam umas depois das outras."""
from pincel import *

TITULO, REPETE, MS = "Coleta de item", False, 640
CORES = {"principal": "ouro"}
CHEIO, QUADROS_4 = 3, (0, 2, 3, 5)
C = (72, 51)
PONTAS = [(-45, 14, 6.0), (45, 14, 6.0), (135, 14, 6.0), (-135, 14, 6.0), (-90, 29, 6.0), (0, 24, 6.0), (90, 28, 6.0), (180, 24, 6.0)]
SOLTAS = [(-132, 22, 7, 1.4), (-46, 24, 6, 1.6), (-176, 27, 5, 2.4), (-6, 26, 6, 2.2), (142, 23, 6, 2), (40, 24, 7, 1.8), (-92, 27, 5, 3.4)]
#          ângulo, distância, tamanho, hora em que nasce
CENTRO = C


def quadro(t):
    T, e = tela(), pose(t, 0.24, 0.58, 0.92, 1, 0.96, 0.60, 0.30, 0)
    if e > 0.05:
        raios_estrela(T, C, [(g, max(2.2, L * e), max(0.8, w * (0.45 + 0.55 * e))) for g, L, w in PONTAS])
    if e > 0.3:
        d = np.abs(X - C[0]) + np.abs(Y - C[1])
        T[d < 6.6 * e] = 4
        T[d < 4.6 * e] = 5
    for j, (g, d, r, nasce) in enumerate(SOLTAS):
        v = t - nasce
        if v < 0 or (t >= 7 and j % 3 == 1):
            continue
        a, dd = math.radians(g), d * min(1.22, 0.55 + 0.30 * v)
        z = int(round(r * min(1, 0.55 + 0.35 * v) * pose(t, 1, 1, 1, 1, 1, 0.92, 0.76, 0.55)))
        if t >= 4 and (int(t) + j) % 2:
            z = max(1, z - 2)
        brilho4(T, C[0] + dd * math.cos(a) * 1.08 + 1.3 * math.sin(1.3 * v + j), C[1] + dd * math.sin(a) * 0.86 - 3.0 * max(0, v - 0.6) ** 1.12, max(1, z), 4 if t < 6 else 3)
    return junta(T, 2, 1)
