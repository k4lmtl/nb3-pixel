"""Impacto: de frente, o clarão estala, vira um anel grosso que abre rápido, racha e se esfarela para fora até sumir."""
from pincel import *

BRILHO = {"raio": 0.16, "forca": 0.85}
TITULO, REPETE, MS = "Impacto", False, 560
CORES = {"principal": "impacto"}
CHEIO, QUADROS_4 = 2, (0, 1, 2, 4)
C = (72, 48)
PONTAS = [(-88, .80, 20), (-58, 1.0, 17), (-22, .78, 18), (8, .98, 16), (36, .70, 17), (62, 1.0, 19), (101, .76, 17), (134, .96, 18), (171, .72, 20), (-151, 1.0, 17), (-118, .74, 16)]
CENTRO = C


def quadro(t):
    T, (rho, an) = tela(), polar(*C)
    no = R([an / 360 % 1 * 9, rho / 6], [9, 0], 620) - 0.5
    T = anel_de_choque(T, t, C) if t >= 1.5 else T
    abre = pose(t, 0, 20, 28, 34, 38, 40.5, 42, 43)
    for j in range(12):                                                    # riscos de força entre o miolo e o anel
        z = [sorte(j, e, 624) for e in range(4)]
        l = (4 + 11 * z[2] ** 1.5) * pose(t, 0, 0, 1, 0.95, 0.70, 0.45, 0)
        if l < 2 or z[3] < pose(t, 0, 0, 0.15, 0.22, 0.40, 0.62, 1):
            continue
        g = j * 30 + 34 * (z[0] - 0.5)
        d = abre * (0.36 + 0.24 * z[1]) + l / 2
        lasca(T, C[0] + d * math.cos(math.radians(g)), C[1] + d * math.sin(math.radians(g)), g, l, 1.5, ((5, 4), (5, 4), (5, 3), (4, 3), (3, 2), (2, 1), (1, 1), (1, 1))[int(t)])
    if t < 3.5:
        F = np.full((H, W), 0.5)
        for g, L, w in PONTAS:
            F = np.maximum(F, 0.5 + (L - 0.5) * np.clip(1 - np.abs((an - g + 180) % 360 - 180) / w, 0, 1))
        q = rho / (pose(t, 11, 27, 14, 11) * (F if t < 2 else 0.5 + 0.5 * F)) * (1 + 0.30 * no)
        m = (q < 1) & (no > pose(t, -1, -1, -1, -0.05))
        T[m] = np.clip(np.round(np.where(q < 0.60, 5, np.where(q < 0.80, 4, 3 if t >= 1 else 4)) - (0 if t < 3 else 1.2)), 1, 5)[m].astype(int)
    return junta(T, 4, 4) if t < 3 else T
