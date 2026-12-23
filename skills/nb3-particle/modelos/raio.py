"""Raio: desce num quadro, solta galhos finos, corre pelo chão em correntes e se apaga do alto para baixo. Só amarelos."""
from pincel import *

TITULO, REPETE, MS = "Raio", False, 640
CORES = {"principal": "raio"}
CHEIO, QUADROS_4 = 1, (0, 1, 3, 5)
CHAO = 77
TRONCO = [(82, 19), (70, 35), (80, 38), (65, 55), (76, 59), (71, 76)]      # do alto ao chão; o zigue-zague é torto, nunca igual dos dois lados
GALHOS = [([(71, 34), (62, 41), (65, 46), (51, 51), (54, 57), (46, 64)], 0.28), ([(78, 41), (87, 47), (85, 52), (97, 56), (95, 61), (103, 67)], 0.38),
          ([(67, 56), (58, 62), (61, 66), (54, 72)], 0.62), ([(65, 46), (61, 53), (63, 57)], 0.30), ([(85, 52), (86, 59), (82, 64)], 0.42)]
#          pontos do galho, e a altura do tronco de onde sai (0 no alto, 1 no chão)
CENTRO = (71, CHAO)


def quadro(t):
    topo = pose(t, -0.05, -0.05, -0.05, 0.02, 0.32, 0.70, 1.2, 1.3)        # o que já se apagou, do alto para baixo
    T = raio(tela(), t, TRONCO, 4.4, pose(t, 0.42, 1, 1.05, 0.84, 0.66, 0.5, 0.35), topo, 0.62 if t < 0.5 else 1)
    if t < 0.5:
        return T
    for g, (pts, onde) in enumerate(GALHOS):
        if onde > topo - 0.15:
            galho(T, pts, pose(t, 1.1, 1.1, 1.1, 0.86, 0.5, 0), int(t > 3.5), g < 3, g)
    T = correntes(T, t, 71, CHAO, 37, pose(t, 0.78, 0.78, 1, 1, 0.94, 0.82, 0.60, 0.34))
    return faisca(T, 71, CHAO, int(t)) if t < 4.5 else T
