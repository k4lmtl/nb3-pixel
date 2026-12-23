"""As cartas das gerações de cenário e a escolha da grade de cada uma.

Uma superfície (chão, parede, teto) é uma textura que se repete. Na amostra, a carta tem uma caixa só, do tamanho de
3x3 (ou 2x2) repetições do tile em pixels do jogo; os tons de cinza alternam a cada cópia, para o site ver onde cada
uma começa. Nas variações, a carta já traz o tile aprovado em cada caixa, e o site muda só o miolo. Na emenda, a carta
traz o tile deslocado meio tile, com a junta no meio, para o site redesenhar só essa faixa.

A grade é escolhida, como na nb3-objects-beta, para o pixel do desenho ter de 7 a 10,5 pixels na imagem do site; só as
peças grandes demais descem até 5,25 (a grade 256x144 da nb3-pixel-scene-craft).
"""

import numpy as np
from PIL import Image

SITE = {"4:3": (1152, 864), "16:9": (1344, 756)}   # o que o site grátis entrega

# (formato, grade em pixels do desenho), do pixel maior para o menor
GRIDS = [
    ("4:3", (120, 90)),    # 9,6 px por pixel do desenho
    ("16:9", (128, 72)),   # 10,5
    ("4:3", (144, 108)),   # 8,0
    ("16:9", (160, 90)),   # 8,4
    ("4:3", (160, 120)),   # 7,2
    ("16:9", (192, 108)),  # 7,0
]
BIG_GRIDS = [
    ("4:3", (192, 144)),   # 6,0
    ("16:9", (256, 144)),  # 5,25
]
MARGIN = 3        # pixels do desenho entre as caixas e a borda da imagem
GAP = 4           # entre caixas
MAX_VARIANTS = 6  # por geração

BOX_BORDER = (74, 78, 87)
TONES = [((200, 204, 210), (187, 191, 197)),    # cópia A: xadrez claro
         ((168, 172, 180), (156, 160, 168))]    # cópia B: xadrez um pouco mais escuro
BAND_LINE = (120, 124, 132)
MAGENTA = (255, 0, 255)


def px_per_block(aspect, grid):
    return SITE[aspect][0] / grid[0]


def pack_row(sizes, grid):
    """Caixas numa fileira só, centrada; devolve [(x, y)] ou None."""
    gw, gh = grid
    total = sum(w for w, _ in sizes) + GAP * (len(sizes) - 1)
    hmax = max(h for _, h in sizes)
    if total > gw - 2 * MARGIN or hmax > gh - 2 * MARGIN:
        return None
    x = (gw - total) // 2
    y0 = MARGIN + (gh - 2 * MARGIN - hmax) // 2
    out = []
    for w, h in sizes:
        out.append((x, y0 + hmax - h))
        x += w + GAP
    return out


def pack_rows(sizes, grid):
    """Uma fileira; se não couber, duas (metade em cima, metade embaixo)."""
    one = pack_row(sizes, grid)
    if one:
        return one
    if len(sizes) < 2:
        return None
    gw, gh = grid
    half = (len(sizes) + 1) // 2
    top, bot = sizes[:half], sizes[half:]
    h1, h2 = max(h for _, h in top), max(h for _, h in bot)
    if h1 + GAP + h2 > gh - 2 * MARGIN:
        return None
    out = []
    y = MARGIN + (gh - 2 * MARGIN - h1 - GAP - h2) // 2
    for row, rh in ((top, h1), (bot, h2)):
        total = sum(w for w, _ in row) + GAP * (len(row) - 1)
        if total > gw - 2 * MARGIN:
            return None
        x = (gw - total) // 2
        for w, h in row:
            out.append((x, y + rh - h))
            x += w + GAP
        y += rh + GAP
    return out


def best_grid(sizes, allow_big=False):
    """A grade de pixel maior em que tudo cabe: (formato, grade, posições) ou None."""
    for aspect, grid in GRIDS + (BIG_GRIDS if allow_big else []):
        pos = pack_rows(sizes, grid)
        if pos:
            return aspect, grid, pos
    return None


def sample_size(kind, w, h):
    """Quantas repetições do tile vão na caixa da amostra e em que grade: (reps_x, reps_y, formato, grade, pos)."""
    options = [(3, 1), (2, 1)] if kind == "parede" else [(3, 3), (3, 2), (2, 2)]
    for big in (False, True):
        for rx, ry in options:
            r = best_grid([(w * rx, h * ry)], allow_big=big)
            if r:
                return rx, ry, r[0], r[1], r[2][0]
    return None


def draw_card(gen, path, tiles=None):
    """A carta de uma geração. gen["boxes"]: x, y, w, h em pixels do desenho e, conforme o tipo:
    - amostra: rx, ry (cópias do tile; os tons alternam por cópia) e bands (alturas das faixas da parede);
    - variacoes e emenda: a imagem do tile em `tiles[id]` (RGBA, no tamanho da caixa) pintada dentro da caixa."""
    gw, gh = gen["grid"]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    yy, xx = np.mgrid[0:gh, 0:gw]
    checker = (yy + xx) % 2 == 0
    for b in gen["boxes"]:
        x0, y0, w, h = b["x"], b["y"], b["w"], b["h"]
        if gen["type"] == "amostra":
            tw, th = w // b["rx"], h // b["ry"]
            for cy in range(b["ry"]):
                for cx in range(b["rx"]):
                    ta, tb = TONES[(cx + cy) % 2]
                    sl = (slice(y0 + cy * th, y0 + (cy + 1) * th), slice(x0 + cx * tw, x0 + (cx + 1) * tw))
                    if gen.get("plain"):
                        a[sl] = ta
                    else:
                        a[sl] = np.where(checker[sl][..., None], np.array(ta, np.uint8), np.array(tb, np.uint8))
            y = y0
            for bh in (b.get("bands") or [])[:-1]:
                y += bh
                a[y, x0:x0 + w] = BAND_LINE
            a[y0, x0:x0 + w] = BOX_BORDER
            a[y0 + h - 1, x0:x0 + w] = BOX_BORDER
            a[y0:y0 + h, x0] = BOX_BORDER
            a[y0:y0 + h, x0 + w - 1] = BOX_BORDER
        else:
            t = tiles[b["id"]]
            rgb = t[..., :3].copy()
            rgb[t[..., 3] == 0] = MAGENTA
            a[y0:y0 + h, x0:x0 + w] = rgb
    scale = max(8, round(2304 / gw))
    Image.fromarray(a).resize((gw * scale, gh * scale), Image.NEAREST).save(path)
    return path


def card_greys(rgb):
    """Pixels com as cores da carta de amostra: o site deixou a caixa ou o xadrez no desenho."""
    rgb = rgb.astype(int)
    hit = np.zeros(rgb.shape[:2], bool)
    for pair in TONES:
        for c in pair:
            hit |= np.abs(rgb - np.array(c)).max(-1) <= 6
    return hit
