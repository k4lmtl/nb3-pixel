"""Cura: o anel é o pé firme; os feixes nascem nele, sobem e somem; as cruzes sobem inteiras."""
from pincel import *

TITULO, REPETE, MS = "Cura", True, 960
CORES = {"principal": "cura"}
C = (72, 68)
CRUZES = [(-20, 2, 3, .10, 40, .90), (2, 5, 5, .52, 36, .94), (20, 3, 3, .80, 40, .90), (-10, 2, 3, .36, 40, .90)]
#          lugar, braço, grossura, hora de 0 a 1, quanto sobe, quando some
CENTRO = (72, 62)


def quadro(t):
    T = feixes(tela(), t, C, onde="tras")
    anel_no_chao(T, t, C, 13, 0.34, 2.6, tom=2)
    anel_no_chao(T, t, C, 26, 0.34, 5.2, tom=4)
    feixes(T, t, C, onde="frente")
    for x, b, g, hora, sobe, some in CRUZES:
        v = (t / 8 + hora) % 1
        if v <= some:
            k = min(1, 0.35 + v * 5)
            cruz(T, C[0] + x, C[1] - 9 - sobe * v, max(1, round(b * k)), max(1, round(g * k)), 0 if v < 0.76 else 1 if v < 0.87 else 2)
    return junta(T, 4, 2)
