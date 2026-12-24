"""Paleta travada: as cores do ref1 aprovado, para todas as gerações saírem com as mesmas cores.

O site devolve cada geração com tons um pouco diferentes, e a extração tira a mediana de cada bloco;
sem paleta, uma tira sai com centenas de cores parecidas. A paleta vem das áreas lisas do ref1
(longe das bordas borradas), fica na ficha como `palette_hex` e cada pixel extraído vai para a cor
mais próxima dela.
"""

import numpy as np
from PIL import Image

# cores por formato: o bastante para 3-4 tons por material, pouco para o ruído voltar
DEFAULT_COLORS = {"chibi_32": 16, "cozy_48": 20, "studio_64": 24, "heroic_128": 32, "side_chibi_64": 20}
MERGE_DIST = 8       # uma cor mais perto que isso de outra não ganha vaga
FAR_DIST = 48        # pixel mais longe que isso da paleta: cor que o ref1 não tem
FAR_WARN_PCT = 3.0   # acima disso, avisa


def is_magenta(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (r > 135) & (b > 125) & (g < np.minimum(r, b) - 30)


def flat_pixels(path, tol=12, reach=2):
    """Pixels do personagem cujos vizinhos até `reach` px têm a mesma cor: o miolo dos blocos."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    keep = ~is_magenta(a)
    for dy, dx in ((reach, 0), (-reach, 0), (0, reach), (0, -reach)):
        b = np.roll(np.roll(a, dy, 0), dx, 1)
        keep &= np.abs(a - b).max(2) <= tol
    keep[:reach] = keep[-reach:] = False
    keep[:, :reach] = keep[:, -reach:] = False
    return a[keep]


def dist(a, b):
    """Distância 'redmean', mais perto do olho que a RGB pura. a: (..., 3), b: (k, 3) -> (..., k)."""
    a = np.asarray(a, float)[..., None, :]
    b = np.asarray(b, float)
    rm = (a[..., 0] + b[..., 0]) / 2
    d = a - b
    return np.sqrt((2 + rm / 256) * d[..., 0] ** 2 + 4 * d[..., 1] ** 2 + (2 + (255 - rm) / 256) * d[..., 2] ** 2) / 3


def build(path, n):
    px = flat_pixels(path)
    if len(px) < 200:
        raise SystemExit(f"o ref1 quase não tem áreas lisas fora do magenta ({len(px)} px): está borrado ou sem fundo magenta?")
    cols = _tones(px, n)
    lum = cols @ np.array([0.299, 0.587, 0.114])
    cols = cols[np.argsort(lum)]
    return [to_hex(c) for c in cols], len(px)


def _tones(px, n):
    """As n cores que melhor contam a folha: a que mais aparece e, uma por vez, o tom que mais erraria sem cor própria; depois
    cada cor vai para a média dos tons dela. A redução de antes (FASTOCTREE) juntava a cor pequena à vizinha: a faixa vermelha
    do ferreiro virava marrom, e a bota do jardineiro, uma mistura com o verde da fita."""
    bins, inv, k = np.unique(px // 6, axis=0, return_inverse=True, return_counts=True)
    tones = np.stack([np.bincount(inv.ravel(), px[:, i], len(k)) / k for i in range(3)], 1)
    top = np.argsort(-k)[:3000]
    tones, k = tones[top], k[top]
    mass = np.concatenate([(dist(part, tones) <= MERGE_DIST / 2) @ k for part in np.array_split(tones, max(1, len(tones) // 300))])
    # a mancha de cada tom, com o ruído do site; o resto não pede cor. Num desenho pequeno (o miolo claro da chama) bastam menos px
    keep = mass >= max(4, min(12, 0.0012 * len(px)), 0.0003 * len(px))
    tones, k, mass = tones[keep], k[keep], mass[keep]
    cols = [tones[k.argmax()]]
    while len(cols) < n:
        off = dist(tones, np.array(cols)).min(1)
        far = (off > MERGE_DIST) & ((mass >= 0.0012 * len(px)) | (off > 1.5 * MERGE_DIST))    # a cor pequena só entra se é outra
        want = np.where(far, off ** 2 * np.sqrt(mass), 0)
        if not want.max():
            break
        cols.append(tones[want.argmax()])
    cols = np.array(cols)
    for _ in range(12):
        own = dist(tones, cols).argmin(1)
        cols = np.array([np.average(tones[own == i], axis=0, weights=k[own == i]) if (own == i).any() else cols[i] for i in range(len(cols))])
    return np.round(cols).astype(int)


def to_hex(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def from_hex(hs):
    return np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hs])


def snap(a, hexes):
    """Leva cada pixel opaco de `a` (RGBA) à cor mais próxima da paleta. Devolve a imagem e um resumo."""
    pal = from_hex(hexes)
    a = a.copy()
    m = a[..., 3] > 0
    px = a[m][:, :3].astype(int)
    before = len(np.unique(px, axis=0)) if len(px) else 0
    if not len(px):
        return a, {"before": 0, "after": 0, "far_pct": 0.0}
    uniq, inv = np.unique(px, axis=0, return_inverse=True)
    d = dist(uniq, pal)
    best = d.argmin(1)
    far = d[np.arange(len(uniq)), best] > FAR_DIST
    a[..., :3][m] = pal[best[inv.ravel()]]
    far_pct = float(far[inv.ravel()].mean() * 100)
    after = len(np.unique(a[m][:, :3], axis=0))
    return a, {"before": before, "after": after, "far_pct": round(far_pct, 1)}


def swatch(hexes, path, size=24):
    cols = from_hex(hexes)
    per = 8
    rows = (len(cols) + per - 1) // per
    im = np.zeros((rows * size, min(per, len(cols)) * size, 3), np.uint8)
    for i, c in enumerate(cols):
        r, k = divmod(i, per)
        im[r * size:(r + 1) * size, k * size:(k + 1) * size] = c
    Image.fromarray(im).save(path)
