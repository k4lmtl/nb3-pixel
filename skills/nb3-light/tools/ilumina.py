"""A luz simulada para conferir o mapa antes do jogo: a mesma conta do motor, em degraus chapados."""

import numpy as np

import volume as V

CORES = {"fogo": (1.0, .60, .26), "luar": (.45, .68, 1.0), "lampada": (1.0, .86, .62), "magia": (.72, .42, 1.0),
         "veneno": (.55, 1.0, .35), "branca": (1.0, 1.0, 1.0)}
NOITE = (.26, .29, .42)


def cor(nome):
    if nome in CORES:
        return CORES[nome]
    h = nome.lstrip("#")
    if len(h) == 6:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    raise SystemExit(f"cor de luz {nome!r}: use {', '.join(CORES)} ou #RRGGBB")


def degrau(n, m, x, y, z, alcance, degraus=4):
    """Em que degrau de luz cai cada pixel de um quadro. A luz fica em (x, y), z pixels à frente do desenho."""
    H, W = m.shape
    yy, xx = np.mgrid[:H, :W] + .5
    d = np.stack([x - xx, y - yy, np.full((H, W), float(z))], -1)
    r = np.linalg.norm(d, axis=-1)
    k = np.clip((n * d).sum(-1) / r, 0, 1) * np.clip(1 - (r / alcance) ** 2, 0, 1) ** .6
    return np.where(m, np.floor(k * degraus + .5), 0) if degraus else np.where(m, k, 0)


def acende(im, n, luzes, ambiente=NOITE, degraus=4):
    """luzes: (x, y, z, cor, força, alcance). Devolve o quadro como o jogo mostra."""
    m = im[..., 3] > 0
    tot = np.zeros(m.shape + (3,)) + ambiente
    for x, y, z, c, f, alc in luzes:
        tot += (degrau(n, m, x, y, z, alc, degraus) / (degraus or 1))[..., None] * np.array(c) * f
    return np.dstack([np.clip(im[..., :3] * tot, 0, 255), im[..., 3]]).astype(np.uint8)


def liso(im):
    n = np.zeros(im.shape[:2] + (3,))
    n[..., 2] = 1
    return n


# ---------------------------------------------------------------- luz ja pintada no desenho
def _ajuste(im, n, grade):
    """A reta que melhor explica o claro e escuro de cada parte pela direção dos pixels: (coeficientes, partes por quadro)."""
    cx = [(y, x) for _, _, y, x in grade.caixas()]
    rot = V.todas_partes([im[c] for c in cx], im)
    A, B = [], []
    for c, r in zip(cx, rot):
        m = im[c][..., 3] > 0
        cheio = np.pad(m, 1)
        miolo = m & np.all([np.roll(cheio, s, a)[1:-1, 1:-1] for s, a in V.VIZ], 0)          # sem o contorno
        L = V.lab(im[c][..., :3])[..., 0]
        for k in np.unique(r[r >= 0]):
            z = miolo & (r == k)
            if z.sum() >= 20:
                X = n[c][z][:, :2]
                w = 100 / max(20.0, L[z].mean())                                             # escuro muda menos em número, igual para o olho
                A.append(X - X.mean(0))
                B.append((L[z] - L[z].mean()) * w)
    if not A:
        return np.zeros(2), rot
    return np.linalg.lstsq(np.concatenate(A), np.concatenate(B), rcond=None)[0], rot


def luz_pintada(im, n, grade):
    """Quanto o claro e escuro do desenho já acompanha o volume, e de onde vem essa luz: (força, x, y).
    Força: diferença de claridade, em %, entre um pixel de frente e um virado de lado para a luz."""
    c, _ = _ajuste(im, n, grade)
    f = float(np.hypot(*c))
    return f, float(c[0] / max(f, 1e-6)), float(c[1] / max(f, 1e-6))


def de_onde(x, y):
    v = "cima" if y < -.38 else "baixo" if y > .38 else ""
    h = "esquerda" if x < -.38 else "direita" if x > .38 else ""
    return " e ".join(a for a in (v, h) if a) or "frente"
