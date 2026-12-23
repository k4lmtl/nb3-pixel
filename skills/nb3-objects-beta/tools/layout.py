"""Planejamento das folhas: quantos objetos cabem numa imagem do site, onde fica cada caixa, e a carta de caixas.

A grade de cada imagem é escolhida para o pixel do desenho ficar com 7 a 10,5 px na imagem do site (a mesma faixa
em que a extração dos personagens funciona). Cada objeto ganha uma caixa do tamanho dele em pixels do jogo,
com folga entre as caixas, em fileiras, de cima para baixo.

As animações com manequim saem sempre em 16:9, na grade de 256x144 (5,25 px por pixel do desenho, o pixel em que o site
já desenha): os 8 quadros numa imagem só, em 2 fileiras de 4, ou, se não couberem, em metades de 4.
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
MARGIN = 3        # pixels do desenho entre as caixas e a borda da imagem
GAP = 4           # entre caixas
MAX_ITEMS = 12    # mais que isso numa imagem, o site erra a ordem e o tamanho
MAX_FRAMES = 6    # nas animações sem manequim, com uma caixa cinza por quadro

ANIM_GRID = (256, 144)
ANIM_GAP = 8      # o mínimo de magenta entre dois quadros vizinhos
ANIM_FLOOR = 10   # magenta entre a base do quadro e o fim da vaga dele (o baú testado em 23/12/2026)
# (quadros por imagem, colunas, fileiras), na ordem de preferência
ANIM_LAYOUTS = ((8, 4, 2), (4, 4, 1), (4, 2, 2), (2, 2, 1))

BOX_BORDER = (74, 78, 87)
BOX_A = (200, 204, 210)
BOX_B = (187, 191, 197)
MAGENTA = (255, 0, 255)


def px_per_block(aspect, grid):
    return SITE[aspect][0] / grid[0]


def pack(sizes, grid, one_row=False):
    """Fileiras da esquerda para a direita, de cima para baixo, cada uma centrada; caixas apoiadas na base da fileira.
    sizes: [(w, h)] na ordem desejada. Devolve [(x, y)] ou None se não couber."""
    gw, gh = grid
    rows, cur, cur_w = [], [], 0
    for i, (w, h) in enumerate(sizes):
        need = w if not cur else cur_w + GAP + w
        if cur and (need > gw - 2 * MARGIN):
            if one_row:
                return None
            rows.append(cur)
            cur, cur_w = [], 0
            need = w
        if w > gw - 2 * MARGIN:
            return None
        cur.append(i)
        cur_w = need
    if cur:
        rows.append(cur)
    heights = [max(sizes[i][1] for i in r) for r in rows]
    total_h = sum(heights) + GAP * (len(rows) - 1)
    if total_h > gh - 2 * MARGIN:
        return None
    pos = [None] * len(sizes)
    y = MARGIN + (gh - 2 * MARGIN - total_h) // 2
    for r, rh in zip(rows, heights):
        row_w = sum(sizes[i][0] for i in r) + GAP * (len(r) - 1)
        x = (gw - row_w) // 2
        for i in r:
            w, h = sizes[i]
            pos[i] = (x, y + rh - h, rows.index(r) + 1)
            x += w + GAP
        y += rh + GAP
    return pos


def best_grid(sizes, one_row=False):
    """A grade de pixel maior em que tudo cabe: (formato, grade, posições) ou None."""
    for aspect, grid in GRIDS:
        pos = pack(sizes, grid, one_row)
        if pos:
            return aspect, grid, pos
    return None


def anim_layout(w, h):
    """Como os 8 quadros de w x h se dividem em imagens: (quadros por imagem, colunas, fileiras), ou None se não couber."""
    for n, cols, rows in ANIM_LAYOUTS:
        if w + ANIM_GAP <= ANIM_GRID[0] // cols and h + ANIM_GAP <= ANIM_GRID[1] // rows:
            return n, cols, rows
    return None


def anim_boxes(aid, w, h, layout, start):
    """A caixa e a vaga de cada quadro de uma imagem: todos na mesma posição dentro de vagas iguais."""
    n, cols, rows = layout
    vw, vh = ANIM_GRID[0] // cols, ANIM_GRID[1] // rows
    x, y = (vw - w) // 2, vh - h - min(ANIM_FLOOR, (vh - h) // 2)
    if rows == 1:
        y = (vh - h) // 2
    return [{"id": f"{aid}_{start + i + 1}", "x": i % cols * vw + x, "y": i // cols * vh + y, "w": w, "h": h, "row": i // cols + 1,
             "cell": [i % cols * vw, i // cols * vh, (i % cols + 1) * vw, (i // cols + 1) * vh]} for i in range(n)]


def fits(sizes):
    return best_grid(sizes) is not None


def slot(box, grid):
    """A área de busca de uma caixa: a vaga inteira do quadro, nas animações com manequim, ou ela mais metade da folga em volta."""
    if box.get("cell"):
        return tuple(box["cell"])
    gw, gh = grid
    m = GAP // 2
    return (max(0, box["x"] - m), max(0, box["y"] - m), min(gw, box["x"] + box["w"] + m), min(gh, box["y"] + box["h"] + m))


def draw_frames(gen, frames, path):
    """A carta de manequins: os quadros desta imagem sobre magenta, 10 px por bloco."""
    import manequins as M
    gw, gh = gen["grid"]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    for b, f in zip(gen["boxes"], frames):
        X, Y = np.arange(f.shape[1])[None] + b["x"], np.arange(f.shape[0])[:, None] + b["y"]
        y, x = np.nonzero(f)
        a[y + b["y"], x + b["x"]] = M.cor(f, X, Y)[y, x]
    Image.fromarray(a).resize((gw * 10, gh * 10), Image.NEAREST).save(path)
    return path


def draw_card(gen, path):
    """A carta de caixas: magenta, caixas cinza com borda escura e um xadrez claro do tamanho de um pixel do desenho."""
    gw, gh = gen["grid"]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    yy, xx = np.mgrid[0:gh, 0:gw]
    checker = ((yy + xx) % 2 == 0)
    for b in gen["boxes"]:
        x0, y0, x1, y1 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
        a[y0:y1, x0:x1] = BOX_BORDER
        inner = (slice(y0 + 1, y1 - 1), slice(x0 + 1, x1 - 1))
        if gen.get("plain"):
            a[inner] = BOX_A
        else:
            a[inner] = np.where(checker[inner][..., None], np.array(BOX_A, np.uint8), np.array(BOX_B, np.uint8))
    scale = max(8, round(2304 / gw))
    Image.fromarray(a).resize((gw * scale, gh * scale), Image.NEAREST).save(path)
    return path


def box_grey(rgb):
    """Pixels com as cores da carta (cinza da caixa e borda): o site deixou a caixa no desenho."""
    rgb = rgb.astype(int)
    hit = np.zeros(rgb.shape[:2], bool)
    for c in (BOX_A, BOX_B):
        hit |= np.abs(rgb - np.array(c)).max(-1) <= 10
    return hit
