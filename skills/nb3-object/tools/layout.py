"""Planejamento das folhas: quantos objetos cabem numa imagem do site, onde fica cada caixa, e a carta de caixas.

A grade de cada imagem é escolhida para o pixel do desenho ficar com 7 a 10,5 px na imagem do site (a mesma faixa
em que a extração dos personagens funciona). Cada objeto ganha uma caixa do tamanho dele em pixels do jogo,
com folga entre as caixas, em fileiras, de cima para baixo.

As animações com manequim saem sempre em 16:9: os 8 quadros numa imagem só, em 2 fileiras de 4, na grade mais grossa em que
eles cabem (160x90 nos objetos de 32 e 48, 256x144 nos maiores), ou, se não couberem, em metades de 4 na de 256x144.

TAMANHOS e PORTES dão, para cada formato de personagem, o quadro do jogo (32, 48, 64 ou 128) e a medida comum de cada
objeto ao lado dele.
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
# só para um item que não cabe em nenhuma das de cima (até 128x128): o pixel dos personagens de 128, 5,25 px
GRANDE = ("16:9", (256, 144))
MAIOR = 128       # o maior lado de um item, em pixels do jogo
MARGIN = 3        # pixels do desenho entre as caixas e a borda da imagem
GAP = 4           # entre caixas
MAX_ITEMS = 12    # mais que isso numa imagem, o site erra a ordem e o tamanho
QUADROS = 8       # toda animação tem 8 quadros

ANIM_GRIDS = ((160, 90), (256, 144))    # 8,4 e 5,25 px por pixel do desenho, os dois já usados pelo site
ANIM_GRID = ANIM_GRIDS[-1]
ANIM_GAP = 8      # o mínimo de magenta entre dois quadros vizinhos
ANIM_FLOOR = 10   # magenta entre a base do quadro e o fim da vaga dele (o baú testado em 23/12/2026)
# (quadros por imagem, colunas, fileiras), na ordem de preferência; as metades, só na grade maior
ANIM_LAYOUTS = ((8, 4, 2), (4, 4, 1), (4, 2, 2), (2, 2, 1))

# o quadro do jogo de cada formato e a altura do personagem nele
TAMANHOS = {"chibi_32": (32, 24), "cozy_48": (48, 36), "studio_64": (64, 57), "heroic_128": (128, 90)}
POR_LADO = {q: arch for arch, (q, _) in TAMANHOS.items()}
# a medida (largura, altura) do objeto parado em 32, 48, 64 e 128; a coluna do 128 é a da folha de referência, medida
# (tocha, barril, baú, caixote, vaso e poção), e nos menores o objeto fica maior perto do personagem, para dar leitura
PORTES = {
    "bau": ((24, 20), (30, 25), (36, 30), (43, 36)),
    "barril": ((18, 24), (22, 30), (26, 35), (31, 42)),
    "caixote": ((20, 21), (24, 26), (28, 31), (34, 37)),
    "vaso": ((15, 19), (18, 23), (22, 28), (26, 33)),
    "pocao": ((10, 13), (11, 15), (13, 18), (15, 21)),
    "tocha": ((9, 27), (11, 33), (13, 39), (15, 47)),
    "porta": ((22, 32), (30, 46), (42, 62), (56, 104)),
    "moeda": ((8, 8), (10, 10), (12, 12), (16, 16)),
    "cristal": ((12, 16), (15, 20), (18, 24), (24, 32)),
    "alavanca": ((16, 14), (20, 17), (24, 20), (30, 25)),
}

BOX_BORDER = (74, 78, 87)
BOX_A = (200, 204, 210)
BOX_B = (187, 191, 197)
MAGENTA = (255, 0, 255)


def px_per_block(aspect, grid):
    return SITE[aspect][0] / grid[0]


def pack(sizes, grid, one_row=False, por=None):
    """Fileiras da esquerda para a direita, de cima para baixo, cada uma centrada; caixas apoiadas na base da fileira.
    sizes: [(w, h)] na ordem desejada. Devolve [(x, y)] ou None se não couber."""
    gw, gh = grid
    rows, cur, cur_w = [], [], 0
    for i, (w, h) in enumerate(sizes):
        need = w if not cur else cur_w + GAP + w
        if cur and (need > gw - 2 * MARGIN or len(cur) == por):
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


def best_grid(sizes, one_row=False, por=None):
    """A grade de pixel maior em que tudo cabe: (formato, grade, posições) ou None."""
    enorme = any(all(not pack([s], grid) for _, grid in GRIDS) for s in sizes)
    for aspect, grid in GRIDS + ([GRANDE] if enorme or por else []):
        pos = pack(sizes, grid, one_row, por)
        if pos and por and max(p[2] for p in pos) > -(-len(sizes) // por):      # os quadros de uma animação vão em fileiras iguais
            continue
        if pos:
            return aspect, grid, pos
    return None


def porte(nome, arch):
    """A medida comum de um objeto da lista neste formato: (largura, altura)."""
    if nome not in PORTES:
        raise SystemExit(f"porte '{nome}' não existe: {', '.join(PORTES)}")
    if arch not in TAMANHOS:
        raise SystemExit(f"o porte precisa do tamanho do grupo na ficha: \"arch\" {', '.join(TAMANHOS)}")
    return PORTES[nome][list(TAMANHOS).index(arch)]


def anim_layout(w, h, folha=None, fina=False):
    """Como os 8 quadros de w x h se dividem em imagens: (grade, (quadros por imagem, colunas, fileiras)), ou None se não couber.
    folha: a área do desenho na folha de objetos, que também tem de caber na grade; fina: vai direto à grade maior."""
    for grid in ANIM_GRIDS[-1:] if fina else ANIM_GRIDS:
        last = grid == ANIM_GRIDS[-1]
        if not last and folha and (folha[0] > grid[0] - 2 or folha[1] > grid[1] - 2):
            continue
        for n, cols, rows in ANIM_LAYOUTS if last else ANIM_LAYOUTS[:1]:
            if w + ANIM_GAP <= grid[0] // cols and h + ANIM_GAP <= grid[1] // rows:
                return grid, (n, cols, rows)
    return None


def anim_boxes(aid, w, h, grid, layout, start):
    """A caixa e a vaga de cada quadro de uma imagem: todos na mesma posição dentro de vagas iguais."""
    n, cols, rows = layout
    vw, vh = grid[0] // cols, grid[1] // rows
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


def draw_frames(gen, frames, path, pinta=None):
    """A carta de manequins: os quadros desta imagem sobre magenta, 10 px por bloco. pinta: a função que dá as cores do objeto aprovado."""
    import manequins as M
    gw, gh = gen["grid"]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    for b, f in zip(gen["boxes"], frames):
        X, Y = np.arange(f.shape[1])[None] + b["x"], np.arange(f.shape[0])[:, None] + b["y"]
        y, x = np.nonzero(f)
        a[y + b["y"], x + b["x"]] = (pinta or M.cor)(f, *np.broadcast_arrays(X, Y))[y, x]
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


def xadrez_deixado(rgb, m):
    """A parte da figura que ficou com o xadrez do manequim: blocos vizinhos que clareiam e escurecem alternados, do mesmo tanto."""
    c = rgb[..., :3].astype(int)
    d = c[:, 1:] - c[:, :-1]
    Y, X = np.mgrid[:d.shape[0], :d.shape[1]]
    d = d * np.where((X + Y) % 2 == 0, 1, -1)[..., None]
    par = m[:, 1:] & m[:, :-1]
    n = max(1, int(par.sum()))
    return max(float(((s * d > 5) & (s * d < 40)).all(2)[par].sum()) / n for s in (1, -1))
