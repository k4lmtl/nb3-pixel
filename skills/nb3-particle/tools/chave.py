"""A cor do fundo da pintura. As outras skills nb3 usam sempre magenta; um efeito rosa ou roxo sumiria nele.

O fundo pedido é a cor de chave mais longe das cores do efeito: magenta, verde, ciano ou azul."""

import numpy as np

import cores as C

CHAVES = {"magenta": (255, 0, 255), "verde": (0, 255, 0), "ciano": (0, 255, 255), "azul": (0, 0, 255)}
EN = {"magenta": "magenta", "verde": "green", "ciano": "cyan", "azul": "blue"}
LONGE = 60          # graus de matiz: mais perto que isso, a borda do efeito se perde no fundo


def distancia(cores, chave):
    """A menor distância de matiz, em graus, entre a cor de chave e as cores vivas do efeito."""
    h, s, v = C.matiz(np.asarray(cores, float))
    hk = C.matiz(np.array(CHAVES[chave], float))[0]
    d = np.abs((h - hk + 180) % 360 - 180)
    vivas = (s > 0.25) & (v > 0.25)
    return float(d[vivas].min()) if vivas.any() else 180.0


def escolhe(cores):
    """(chave, distância). O magenta fica quando serve: é o que o site mais acerta nas outras skills."""
    ds = {k: distancia(cores, k) for k in CHAVES}
    if ds["magenta"] >= LONGE:
        return "magenta", ds["magenta"]
    k = max(ds, key=lambda x: ds[x])
    return k, ds[k]
