"""Buraco negro: o núcleo é escuro e parado, e a luz corre em volta: passa na frente, sobe pelos lados e volta pelo arco."""
from pincel import *

BRILHO = {"raio": 0.27, "forca": 2.4}
TITULO, REPETE, MS = "Buraco negro", True, 800
CORES = {"principal": ["#1C0524", "#430C52", "#B0127E", "#FF3F8F", "#FFA9C6", "#FFF4F8"], "segunda": ["#0A0626", "#1D1158", "#2B3FC4", "#2196FF", "#2FF0FF", "#F2FFFF"],
         "terceira": ["#160A30", "#2A1060", "#6B35C9", "#A77BE8", "#D8C2FA", "#F6F0FF"]}
C, RN, INCLINA = (72, 49), 12.5, -11
NUCLEO = (72, 49, 12, 12)
CENTRO = C


def quadro(t):
    """Devolve também a família de cor de cada pixel: 0 principal (direita), 1 segunda (esquerda), 2 terceira (a passagem)."""
    a = math.radians(INCLINA)
    dx, dy = X - C[0], Y - C[1]
    u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    au, rho, an = np.abs(u), np.hypot(u, v), np.arctan2(v * 1.9, u) / TAU % 1
    cima, baixo = 18.8 / (1 + (au / 17.0) ** 2.9) + 0.9, 9.4 / (1 + (au / 24) ** 3.2) + 0.6
    c = np.where(v < 0, -v / cima, -v / baixo)
    lv = np.where(v < 0, c * 17, c * 11)
    ruga, beira = fio(an * 120, lv, 15, 2.0, 4, t / 8, 96), fio(an * 120, np.where(v < 0, 17.0, 11.0), 15, 2.0, 4, t / 8, 96)
    p2, lim = fio(an * 120, lv, 30, 3.4, 2, t / 8, 97), 1 + 0.17 * beira   # a beira muda só ao longo do arco: nenhum fio se separa dele
    corpo = (c < lim) & (c > -lim) & (au < 41 * (1 - 0.12 * R([c * 4 + 9, 0 * c], [0, 0], 98))) & (rho > RN - 0.2)
    perto = np.exp(-((au - 16.5) / 5.5) ** 2) * np.exp(-((v - 1.5) / 4.5) ** 2)
    luz = 3.7 - 2.6 * np.clip((np.hypot(u, v * 1.5) - RN) / 27, 0, 1) ** 1.1 + 1.35 * ruga + 0.8 * p2 + 1.8 * perto - 1.2 * (np.abs(c) > 0.80)
    T = np.where(corpo, np.clip(np.round(luz), 1, 5).astype(int), -1)
    lente = (v > baixo * 0.9) & (rho > RN + 0.6) & (rho < RN + 4.0 + 0.8 * ruga) & (au < 10) & (T < 0)
    T[lente] = np.where(rho < RN + 1.9, 4, np.where(rho < RN + 3.0, 2, 1))[lente]
    solto = (v < 0) & (T > 0) & (rho > RN + 1.5) & (c > 0.80)
    T[solto] = np.minimum(T[solto], 3)
    T = junta(T, 4, 4)
    nuc, frente = (rho <= RN) & (v < 4.2), (rho <= RN) & (v >= 4.2)
    T[frente] = np.where(v < baixo * lim, np.clip(np.round(4.4 - 0.8 * np.abs(v - 5.2) + 1.2 * ruga), 1, 5), -1).astype(int)[frente]
    lado = u + 3.3 * ruga - 1
    F = np.where((np.abs(lado) < 6.5) & (T <= 2), 2, np.where(lado < 0, 1, 0))
    O = orbita(tela(), t, C, ((38, .10, 3, 1, 4), (33, .31, 2, 2, 3), (41, .22, 2, 1, 2), (30, .43, 1, 1, 4), (36, .02, 2, 1, 3), (43, .36, 3, 1, 1)), 0.56, INCLINA)
    novo = (O >= 0) & (T < 0) & ~nuc
    T, F = np.where(novo, O, T), np.where(novo, np.where(X < C[0], 1, 0), F)
    T[nuc], F[nuc] = 0, 0
    aro_ = nuc & (vizinhos4(nuc) < 4)
    T[aro_] = 4
    return T, F
