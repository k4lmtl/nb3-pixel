"""Onde fica cada quadro na imagem do site e a carta: caixas cinza com o boneco da pose dentro.

O site grátis entrega ~1 megapixel (1152x864 em 4:3, 1344x756 em 16:9). A grade da carta fica perto de 6 pixels da
imagem por pixel do desenho, que é o pixel que o site costuma desenhar sozinho (as tiras de 64 px da nb3-humanoid
saem a 5,25). Cada quadro ganha uma caixa do tamanho do quadro do jogo; dentro dela vai o boneco cinza da pose.
"""

import numpy as np
from PIL import Image

import rig

SITE = {"4:3": (1152, 864), "16:9": (1344, 756)}

# (formato, grade em pixels do desenho): primeiro as de ~6 px por pixel, depois as mais finas
GRIDS = [
    ("4:3", (192, 144)),    # 6,0 px por pixel do desenho
    ("16:9", (224, 126)),   # 6,0
    ("4:3", (216, 162)),    # 5,33
    ("16:9", (256, 144)),   # 5,25
]
# para uma fileira de 4 quadros grandes lado a lado (como as metades da nb3-humanoid): mais finas, ainda perto do pixel
# que o site desenha sozinho (~5 px)
ROW_GRIDS = [("16:9", (224, 126)), ("16:9", (256, 144)), ("16:9", (280, 158)), ("16:9", (288, 162))]
ROW_MAX = 4
MARGIN = 3
GAP = 4
MAX_BOXES = 12

BOX_BORDER = (74, 78, 87)
BOX_A = (200, 204, 210)
BOX_B = (187, 191, 197)
MAGENTA = (255, 0, 255)


def px_per_block(aspect, grid):
    return SITE[aspect][0] / grid[0]


def _rows_fit(rows, w, h, grid):
    """rows: quantas caixas em cada fileira. Devolve as posições [(x, y, fileira)] ou None."""
    gw, gh = grid
    if max(rows) * w + (max(rows) - 1) * GAP > gw - 2 * MARGIN:
        return None
    total_h = len(rows) * h + (len(rows) - 1) * GAP
    if total_h > gh - 2 * MARGIN:
        return None
    pos = []
    y = MARGIN + (gh - 2 * MARGIN - total_h) // 2
    for r, n in enumerate(rows, 1):
        row_w = n * w + (n - 1) * GAP
        x = (gw - row_w) // 2
        for _ in range(n):
            pos.append((x, y, r))
            x += w + GAP
        y += h + GAP
    return pos


def plan_boxes(n_dirs, n_frames, w, h, grouped):
    """grouped: uma fileira por direção. Senão uma direção só, quebrando em fileiras se precisar.
    Devolve (formato, grade, posições) ou None."""
    options = []
    if grouped:
        options.append([n_frames] * n_dirs)
    else:
        for nrows in range(1, n_frames + 1):
            base, extra = divmod(n_frames, nrows)
            rows = [base + (1 if i < extra else 0) for i in range(nrows)]
            if rows not in options:
                options.append(rows)
    for rows in options:
        for aspect, grid in GRIDS:
            pos = _rows_fit(rows, w, h, grid)
            if pos:
                return aspect, grid, pos, rows
    return None


def plan_row(n, w, h):
    """n caixas lado a lado numa fileira, na grade mais grossa em que cabem no tamanho do quadro: (formato, grade,
    posições) ou None."""
    for aspect, grid in ROW_GRIDS:
        pos = _rows_fit([n], w, h, grid)
        if pos:
            return aspect, grid, pos
    return None


SLOTS = 4      # o recorte dos bonecos da nb3-humanoid: cada figura no meio do seu quarto da largura da imagem
FLOOR = 0.87   # e os pés na mesma linha do chão, a 87% da altura


def quarters(n, w, h, grid, apoio, body=None):
    """n lugares de quadro numa fileira no recorte da nb3-humanoid (com menos de 4, os quartos do meio). Os voadores
    também ficam embaixo, com a caixa encostada na base da imagem, perto da linha do chão do cão: no meio da altura, pequenos, o site os desenhava
    bem maiores (21/12)."""
    gw, gh = grid
    sw = gw / SLOTS
    first = (SLOTS - n) / 2
    if body == "voador":        # a caixa do voador tem folga embaixo (as asas descem ao bater): vai até a base
        y = gh - h - MARGIN
    else:
        y = round(gh * FLOOR) - h + 2 if apoio == "chao" else (gh - h) // 2
    y = max(MARGIN, min(y, gh - h - MARGIN))
    return [(round(((first + i) * sw + (first + i + 1) * sw - w) / 2), y, 0) for i in range(n)]


# As grades do recorte: a imagem inteira é a do site (1344x756) e os bonecos ficam do tamanho que o site aceita sem
# desenhar maior que o pedido: 256x144 blocos (5,25 px por pixel do desenho, o mesmo das metades aprovadas do cão),
# em todos os corpos, o fantasma também.
QUARTER_GRIDS = [(256, 144), (288, 162)]


# O fantasma grande (flutuante do tipo "grande") é do tamanho de um personagem da nb3-humanoid e segue o padrão de
# imagem dela: grade de 160x90 blocos e a carta em 2560x1440, com o quadro de 40x64 no seu quarto da largura.
HUMANO_GRID = (160, 90)
CARD_SIZE = {HUMANO_GRID: (2560, 1440), (256, 144): (1280, 720), (288, 162): (1440, 810), (336, 189): (1344, 756)}   # sempre um número inteiro de px por bloco
XADREZ = 12         # quanto os dois tons do xadrez dos bonecos se afastam da cor da parte


def xadrez(rgb, X, Y, forca=XADREZ):
    """Os bonecos em xadrez de 1 bloco, a régua do site: cada quadradinho é um pixel do desenho. O contorno, os olhos e o nariz ficam lisos.
    X, Y: a coluna e a linha de cada bloco na imagem inteira."""
    out = rgb.astype(int)
    m = out.sum(-1) >= 80
    out[m] += np.where((X + Y) % 2 == 0, forca, -forca)[m][:, None]
    return np.clip(out, 0, 250).astype(np.uint8)


def quarter_grid(w, h, body=None, apoio=None):
    if body == "flutuante" and rig.TIPO == "grande":
        return "16:9", HUMANO_GRID
    for g in QUARTER_GRIDS:
        if g[0] / SLOTS >= w and g[1] >= h + 2 * MARGIN:
            return "16:9", g
    return None


def plan_quarters(n, w, h, apoio, body=None):
    """No recorte da nb3-humanoid: a grade de quarter_grid (a mesma em todas as gerações da criatura), com os quadros
    nos quartos da largura. None se nem 4 cabem."""
    got = quarter_grid(w, h, body, apoio)
    if not got:
        return None
    aspect, grid = got
    return aspect, grid, quarters(n, w, h, grid, apoio, body)


FILEIRAS = 2        # os 8 quadros numa imagem só: 2 fileiras de 4
VAO_LADO, VAO_ALTO = 4, 6       # o magenta que sobra entre dois vizinhos e entre as duas fileiras, em blocos


def vagas(n, caixa, grid, filas, cols, vao=VAO_ALTO):
    """n quadros em filas x cols vagas iguais da imagem, a criatura no meio de cada uma: [(x, y, fileira)], ou None se ela não couber.
    caixa: (x0, y0, x1, y1), a área que a criatura ocupa dentro do quadro, com o contorno."""
    x0, y0, x1, y1 = caixa
    vw, vh = grid[0] / cols, grid[1] / filas
    if x1 - x0 + VAO_LADO > vw or y1 - y0 + vao > vh:
        return None
    folga = vh - (y1 - y0)
    embaixo = max(vao / 2, min(folga / 2, 7 if filas > 1 else grid[1] * (1 - FLOOR)))
    pos = []
    for i in range(n):
        f, k = divmod(i, cols)
        pos.append((round((k + .5) * vw - (x0 + x1) / 2), int((f + 1) * vh - embaixo - y1), f + 1))
    if all(x + x0 >= 1 and x + x1 <= grid[0] - 1 and y + y0 >= 1 and y + y1 <= grid[1] - 1 for x, y, _ in pos):
        return pos
    return None


def plan_inteira(n, w, h, caixa, apoio, body=None):
    """Os n quadros numa imagem só, em 2 fileiras de 4, cada um no meio da sua vaga: (formato, grade, posições), ou None se não couberem.
    caixa: (x0, y0, x1, y1), a área que a criatura ocupa dentro do quadro no ciclo inteiro."""
    got = quarter_grid(w, h, body, apoio)
    for grid in dict.fromkeys(([tuple(got[1])] if got else []) + QUARTER_GRIDS):
        pos = vagas(n, caixa, grid, FILEIRAS, -(-n // FILEIRAS))
        if pos:
            return "16:9", grid, pos
    return None


FORMAS = [(1, 4), (2, 2), (1, 3), (1, 2), (1, 1)]       # quando os 8 não cabem: quantas fileiras e quantas por fileira


FOLHA_GRIDS = QUARTER_GRIDS + [(336, 189)]        # a folha de poses de uma criatura muito grande: 4 px por bloco, o mais fino que ainda se lê


def plan_partes(caixa, formas=FORMAS, grades=QUARTER_GRIDS, vao=VAO_ALTO):
    """Uma criatura grande demais para os quartos: a forma com mais quadros por imagem em que ela cabe: (formato, grade, fileiras, por fileira) ou None."""
    for filas, cols in formas:
        for grid in grades:
            if vagas(filas * cols, caixa, grid, filas, cols, vao):
                return "16:9", grid, filas, cols
    return None


def slot(box, grid):
    gw, gh = grid
    m = GAP // 2
    return (max(0, box["x"] - m), max(0, box["y"] - m), min(gw, box["x"] + box["w"] + m), min(gh, box["y"] + box["h"] + m))


def mannequin(body, box, params, apoio):
    return rig.draw(body, box["dir"], box["w"], box["h"], params, apoio)


def draw_card(gen, body, apoio, poses, path, veste=None):
    """A carta: magenta, caixas cinza com borda e xadrez de um pixel do desenho, e o boneco da pose em cada caixa. Numa
    geração no recorte da nb3-humanoid (gen["recorte"]), sem caixa: só os bonecos, como nas cartas dos humanoides. veste: a função que
    desenha o boneco com a criatura aprovada."""
    gw, gh = gen["grid"]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    yy, xx = np.mgrid[0:gh, 0:gw]
    checker = ((yy + xx) % 2 == 0)
    for b in gen["boxes"]:
        x0, y0, x1, y1 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
        if veste or gen.get("recorte"):
            Y, X = np.mgrid[y0:y1, x0:x1]      # a folga vazia de um quadro alto pode passar da borda da imagem: só o desenho conta
            if veste:              # com a criatura aprovada: a cor de cada bloco já vem com o xadrez
                rgb, m = veste(b, poses[b["frame"]], X, Y)
            else:
                m = mannequin(body, b, poses[b["frame"]], apoio)
                rgb = xadrez(rig.to_rgb(m, rig.palette_of(body)), X, Y)
            m = (m > 0) & (Y >= 0) & (Y < gh) & (X >= 0) & (X < gw)
            a[Y[m], X[m]] = rgb[m]
            continue
        a[y0:y1, x0:x1] = BOX_BORDER
        inner = (slice(y0 + 1, y1 - 1), slice(x0 + 1, x1 - 1))
        a[inner] = np.where(checker[inner][..., None], np.array(BOX_A, np.uint8), np.array(BOX_B, np.uint8))
        if poses is None:          # carta só de caixas (os bonecos gerados no Gemini saem dela)
            continue
        m = mannequin(body, b, poses[b["frame"]], apoio)
        rgb = rig.to_rgb(m, rig.palette_of(body))
        sub = a[y0:y1, x0:x1]
        sub[m > 0] = rgb[m > 0]
    # a carta tem perto do tamanho da imagem que o site devolve (1344x756 em 16:9), com um número inteiro de px por bloco: o site não
    # desenha maior que o pedido, e cada quadradinho do xadrez sai do mesmo tamanho
    Image.fromarray(a).resize(CARD_SIZE.get(tuple(gen["grid"]), SITE[gen["aspect"]]), Image.NEAREST).save(path)
    return path


def box_grey(rgb):
    """Pixels com o cinza da caixa: o site deixou a caixa ou o xadrez no desenho."""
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


def mannequin_grey(rgb):
    """Pixels com os cinzas do boneco: o site deixou o boneco no desenho."""
    rgb = rgb.astype(int)
    hit = np.zeros(rgb.shape[:2], bool)
    for c in list(rig.COLORS.values()) + [rig.HUMANO[k] for k in (rig.FAR, rig.BODY, rig.NEAR)]:
        for tom in (0, XADREZ, -XADREZ):               # liso (cartas antigas) e os dois tons do xadrez
            hit |= np.abs(rgb - np.clip(np.array(c) + tom, 0, 250)).max(-1) <= 7
    return hit
