"""Explosão: clarão de um quadro, abre num quadro, segura um, e as massas se rasgam do centro para fora, esfriam e sobem."""
from pincel import *

BRILHO = {"raio": 0.24, "forca": 2.0}
TITULO, REPETE, MS = "Explosão", False, 720
CORES = {"principal": "explosao"}
CHEIO, QUADROS_4 = 2, (0, 2, 4, 6)
C = (72, 48)
CENTRO = C


def quadro(t):
    if t < 0.5:
        return junta(clarao(tela(), C, 23, 10), 3)
    f = lambda *v: float(np.interp(t, range(1, 8), v))
    sobe = f(0, 0, 0.6, 2, 4.2, 7, 10)
    T = flor(tela(), C, f(0.90, 1.03, 1.10, 1.15, 1.19, 1.22, 1.24), f(0, 0, 8.5, 14, 18.5, 22, 25) if t > 2 else 0,
             f(-9, -9, -0.75, -0.38, 0.02, 0.42, 0.82), f(-0.5, 0, 0.3, 0.8, 1.4, 1.9, 2.3), sobe)
    T = junta(voam(T, t, C, 20, 27, 11), 4, 2)
    if t > 2.5:                                                            # o miolo também se rasga: nunca sobra um anel vazio
        T = brasas(T, C, f(1, 1, 1.10, 1.22, 1.33, 1.42, 1.5), f(0, 0, 12.5, 19, 24, 27, 29), f(-9, -9, -1.4, -0.55, 0.30, 0.95, 1.5), f(5, 5, 4.1, 3.0, 2.1, 1.4, 0.7), sobe)
    return T
