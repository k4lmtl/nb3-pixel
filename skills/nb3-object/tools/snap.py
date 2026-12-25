"""Snapper: põe uma imagem gerada numa grade de pixels limpa, nos quatro passos do Pixel Snapper da Sprite Fusion.

Porta em Python (numpy, sem scipy) de src/lib.rs de https://github.com/Hugo-Dz/spritefusion-pixel-snapper
(licença MIT, aviso completo em LICENSE-pixel-snapper). Os passos e os números são os de lá:

1. Quantizar as cores: k-means++ (semente fixa) nos pixels opacos, 16 cores por padrão.
2. Perfis de borda: para cada coluna (e cada linha), a soma da diferença de brilho entre os vizinhos;
   as emendas entre pixels do desenho aparecem como picos. O passo é a mediana da distância entre picos.
3. Walk cuts: anda pelo perfil de passo em passo e corta no pico mais forte perto de cada alvo; depois confere
   as duas direções juntas (passos parecidos nas duas).
4. Reamostragem: cada célula entre os cortes vira um pixel, da cor que mais aparece nela.

O que vem antes, e que o site não faz: o fundo magenta sai antes de tudo (vira transparente, e a franja rosa
da borda também), para o fundo não entrar nas cores nem nos cortes, e o contorno arroxeado pela mistura com o
magenta volta à cor escura do vizinho. clean_image devolve a imagem limpa no mesmo tamanho e no mesmo lugar,
para a extração de sempre (a grade da ficha, os quadros) ler cores limpas sem mudar o tamanho de nada. O que pode vir depois, opcional:
prioridade para pixels escuros no voto (dark), que segura contorno e linhas finas escuras.
Depois do voto, keep_edge devolve ao desenho o pixel de borda que a mistura com o magenta tinha dado ao fundo; lost_edge
confere se algum ainda falta.
"""

import numpy as np

K_COLORS = 16
K_SEED = 42
MAX_KMEANS_ITER = 15
PEAK_THRESHOLD = 0.2
PEAK_DISTANCE = 4
WALK_WINDOW_RATIO = 0.35
WALK_MIN_WINDOW = 2.0
WALK_STRENGTH = 0.5
MIN_CUTS = 4
FALLBACK_SEGMENTS = 64
MAX_STEP_RATIO = 1.8
DARK = {"nenhuma": 0.0, "media": 1.0, "forte": 3.0}


# ---------------------------------------------------------------- 0. fundo fora (antes do snapper)
def remove_background(rgba, outline=None):
    """Fundo magenta (ligado às bordas da imagem) e buracos magenta fortes viram transparentes, e a franja
    rosa de 1-2 px em volta dos objetos também."""
    rgb = rgba[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    strong = (r > 155) & (b > 145) & (g < np.minimum(r, b) - 48)
    soft = (r > 135) & (b > 125) & (g < np.minimum(r, b) - 30) & (np.abs(r - b) < 75)
    any_m = strong | soft
    bg = np.zeros_like(any_m)
    bg[0], bg[-1], bg[:, 0], bg[:, -1] = any_m[0], any_m[-1], any_m[:, 0], any_m[:, -1]
    while True:
        grow = bg.copy()
        grow[1:] |= bg[:-1]
        grow[:-1] |= bg[1:]
        grow[:, 1:] |= bg[:, :-1]
        grow[:, :-1] |= bg[:, 1:]
        grow &= any_m
        if (grow == bg).all():
            break
        bg = grow
    bg |= strong
    for _ in range(2):  # franja: rosa-arroxeado encostado no fundo
        near = np.zeros_like(bg)
        near[1:] |= bg[:-1]
        near[:-1] |= bg[1:]
        near[:, 1:] |= bg[:, :-1]
        near[:, :-1] |= bg[:, 1:]
        bg |= near & (r > 105) & (b > 95) & (g < np.minimum(r, b) - 22) & (np.abs(r - b) < 75)
    out = rgba.copy()
    out[..., 3] = np.where(bg, 0, 255)
    out[bg] = 0
    return defringe(out, outline)


def _grow(m):
    n = m.copy()
    n[1:] |= m[:-1]
    n[:-1] |= m[1:]
    n[:, 1:] |= m[:, :-1]
    n[:, :-1] |= m[:, 1:]
    return n


def defringe(rgba, outline=None, reach=3, tint=12, dark_lum=80):
    """O contorno misturado com o magenta (arroxeado, até `reach` px do fundo): o escuro vira a cor do contorno
    (outline, quando dada), o resto ganha a cor do vizinho sólido mais escuro, para o roxo não virar uma cor da
    paleta nem um contorno roxo."""
    out = rgba.copy()
    x = out[..., :3].astype(np.int16)
    op = out[..., 3] > 0
    near = ~op
    for _ in range(reach):
        near = _grow(near)
    bad = op & near & (x[..., 0] - x[..., 1] > tint) & (x[..., 2] - x[..., 1] > tint)
    lum = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
    if outline is not None:
        dk = bad & (lum < dark_lum)
        out[dk, :3] = outline[:3]
        bad &= ~dk
    H, W = bad.shape
    for _ in range(6):
        if not bad.any():
            break
        solid = op & ~bad
        best = np.full((H, W), np.inf)
        src = np.zeros((H, W, 2), np.int64)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ys, xs = np.mgrid[0:H, 0:W]
            ny, nx = ys + dy, xs + dx
            ok = (ny >= 0) & (ny < H) & (nx >= 0) & (nx < W)
            ny, nx = np.clip(ny, 0, H - 1), np.clip(nx, 0, W - 1)
            cand = ok & solid[ny, nx] & (lum[ny, nx] < best)
            best = np.where(cand, lum[ny, nx], best)
            src[cand] = np.stack([ny[cand], nx[cand]], -1)
        fill = bad & np.isfinite(best)
        out[fill] = out[src[fill][:, 0], src[fill][:, 1]]
        lum[fill] = best[fill]
        bad &= ~fill
    return out


# ---------------------------------------------------------------- 1. quantizar
def kmeans_palette(rgba, k=K_COLORS, seed=K_SEED):
    px = rgba[rgba[..., 3] > 0][:, :3].astype(np.float64)
    if not len(px):
        return np.zeros((0, 3))
    rng = np.random.default_rng(seed)
    k = min(k, len(px))
    cents = [px[rng.integers(len(px))]]
    dist = np.full(len(px), np.inf)
    for _ in range(1, k):
        dist = np.minimum(dist, ((px - cents[-1]) ** 2).sum(1))
        s = dist.sum()
        cents.append(px[rng.integers(len(px))] if s <= 0 else px[rng.choice(len(px), p=dist / s)])
    cents = np.array(cents)
    prev = cents.copy()
    for it in range(MAX_KMEANS_ITER):
        lab = nearest(px, cents)
        for i in range(k):
            m = lab == i
            if m.any():
                cents[i] = px[m].mean(0)
        if it > 0 and ((cents - prev) ** 2).sum(1).max() < 0.01:
            break
        prev = cents.copy()
    return np.round(cents).clip(0, 255)


def nearest(px, cents):
    out = np.empty(len(px), np.int64)
    for i in range(0, len(px), 200000):
        c = px[i:i + 200000]
        out[i:i + 200000] = ((c[:, None, :] - cents[None]) ** 2).sum(-1).argmin(1)
    return out


def quantize(rgba, cents):
    """Cada pixel opaco vira a cor mais perto da paleta; devolve a imagem e o índice de cor (-1 = transparente)."""
    op = rgba[..., 3] > 0
    idx = np.full(rgba.shape[:2], -1, np.int64)
    out = np.zeros_like(rgba)
    if len(cents):
        idx[op] = nearest(rgba[op][:, :3].astype(np.float64), cents)
        out[op, :3] = cents[idx[op]].astype(np.uint8)
        out[op, 3] = 255
    return out, idx


# ---------------------------------------------------------------- 2. perfis de borda
def profiles(q):
    gray = np.where(q[..., 3] > 0, 0.299 * q[..., 0] + 0.587 * q[..., 1] + 0.114 * q[..., 2], 0.0)
    col = np.zeros(gray.shape[1])
    row = np.zeros(gray.shape[0])
    col[1:-1] = np.abs(gray[:, 2:] - gray[:, :-2]).sum(0)
    row[1:-1] = np.abs(gray[2:] - gray[:-2]).sum(1)
    return col, row


def estimate_step(profile):
    mx = profile.max() if len(profile) else 0
    if mx == 0:
        return None
    t = mx * PEAK_THRESHOLD
    p = profile
    peaks = [i for i in range(1, len(p) - 1) if p[i] > t and p[i] > p[i - 1] and p[i] > p[i + 1]]
    if len(peaks) < 2:
        return None
    clean = [peaks[0]]
    for x in peaks[1:]:
        if x - clean[-1] > PEAK_DISTANCE - 1:
            clean.append(x)
    if len(clean) < 2:
        return None
    diffs = sorted(b - a for a, b in zip(clean, clean[1:]))
    return float(diffs[len(diffs) // 2])


def resolve_steps(sx, sy, w, h, override=None):
    if override:
        return override, override
    if sx and sy:
        if max(sx, sy) / min(sx, sy) > MAX_STEP_RATIO:
            s = min(sx, sy)
            return s, s
        s = (sx + sy) / 2
        return s, s
    if sx or sy:
        s = sx or sy
        return s, s
    s = max(1.0, min(w, h) / FALLBACK_SEGMENTS)
    return s, s


# ---------------------------------------------------------------- 3. walk cuts
def walk(profile, step, limit):
    cuts, pos = [0], 0.0
    window = max(step * WALK_WINDOW_RATIO, WALK_MIN_WINDOW)
    mean = profile.mean()
    while pos < limit:
        target = pos + step
        if target >= limit:
            cuts.append(limit)
            break
        a = max(int(target - window), int(pos + 1))
        b = min(int(target + window), limit)
        if b <= a:
            pos = target
            continue
        i = a + int(np.argmax(profile[a:b]))
        if profile[i] > mean * WALK_STRENGTH:
            cuts.append(i)
            pos = float(i)
        else:
            cuts.append(int(target))
            pos = target
    return cuts


def sanitize(cuts, limit):
    cuts = sorted({min(c, limit) for c in cuts} | {0, limit})
    return cuts


def snap_uniform(profile, limit, step, min_req):
    cells = int(round(limit / step)) if step > 0 else 0
    cells = min(max(cells, min_req - 1, 1), limit)
    cw = limit / cells
    window = max(cw * WALK_WINDOW_RATIO, WALK_MIN_WINDOW)
    mean = profile.mean() if len(profile) else 0
    cuts = [0]
    for k in range(1, cells):
        target = cw * k
        prev = cuts[-1]
        if prev + 1 >= limit:
            break
        a = max(int(np.floor(target - window)), prev + 1, 0)
        b = min(int(np.ceil(target + window)), limit - 1)
        if b < a:
            a = b = prev + 1
        seg = profile[a:min(b, len(profile) - 1) + 1]
        best = a + int(np.argmax(seg)) if len(seg) else a
        if (seg.max() if len(seg) else -1) < mean * WALK_STRENGTH:
            best = int(round(target))
            best = max(best, prev + 1)
            if best >= limit:
                best = max(limit - 1, prev + 1)
        cuts.append(best)
    if cuts[-1] != limit:
        cuts.append(limit)
    return sanitize(cuts, limit)


def stabilize(profile, cuts, limit, sib, sib_limit):
    cuts = sanitize(cuts, limit)
    min_req = min(max(MIN_CUTS, 2), limit + 1)
    cells, sib_cells = len(cuts) - 1, len(sib) - 1
    sib_ok = sib_limit > 0 and sib_cells >= min_req - 1 and sib_cells > 0
    skew = False
    if sib_ok and cells > 0:
        ratio = (limit / cells) / (sib_limit / sib_cells)
        skew = ratio > MAX_STEP_RATIO or ratio < 1 / MAX_STEP_RATIO
    if len(cuts) >= min_req and not skew:
        return cuts
    if sib_ok:
        step = sib_limit / sib_cells
    elif FALLBACK_SEGMENTS > 1:
        step = limit / FALLBACK_SEGMENTS
    else:
        step = limit / max(cells, 1)
    return snap_uniform(profile, limit, step if step > 0 else 1.0, min_req)


def stabilize_both(px, py, cx, cy, w, h):
    c1 = stabilize(px, cx, w, cy, h)
    r1 = stabilize(py, cy, h, cx, w)
    cs, rs = w / max(len(c1) - 1, 1), h / max(len(r1) - 1, 1)
    if max(cs, rs) / min(cs, rs) > MAX_STEP_RATIO:
        t = min(cs, rs)
        if cs > t * 1.2:
            c1 = snap_uniform(px, w, t, MIN_CUTS)
        if rs > t * 1.2:
            r1 = snap_uniform(py, h, t, MIN_CUTS)
    return c1, r1


# ---------------------------------------------------------------- 4. reamostragem
def resample(q, idx, cols, rows, dark=0.0):
    """Cada célula vira a cor que mais aparece nela (transparente conta como cor). Empate: a menor cor em bytes,
    como no original (o transparente ganha). dark > 0 dá mais peso aos pixels escuros no voto."""
    H, W = len(rows) - 1, len(cols) - 1
    out = np.zeros((H, W, 4), np.uint8)
    ncol = int(idx.max()) + 2 if idx.size else 1
    pal = np.zeros((ncol, 4), np.uint8)              # índice 0 = transparente
    for i in range(1, ncol):
        ys, xs = np.nonzero(idx == i - 1)
        if len(ys):
            pal[i] = q[ys[0], xs[0]]
    weight = np.ones(ncol)
    if dark:
        lum = (0.299 * pal[:, 0] + 0.587 * pal[:, 1] + 0.114 * pal[:, 2]) / 255.0
        weight[1:] = 1 + dark * (1 - lum[1:]) ** 2
    # empate pela ordem dos bytes da cor, como o sort do original
    order = np.lexsort((pal[:, 3], pal[:, 2], pal[:, 1], pal[:, 0]))
    rank = np.empty(ncol, np.int64)
    rank[order] = np.arange(ncol)
    lab = idx + 1
    for yi in range(H):
        band = lab[rows[yi]:rows[yi + 1]]
        for xi in range(W):
            cell = band[:, cols[xi]:cols[xi + 1]].ravel()
            if not cell.size:
                continue
            votes = np.bincount(cell, minlength=ncol) * weight
            best = votes.max()
            cands = np.nonzero(np.isclose(votes, best) & (votes > 0))[0]
            out[yi, xi] = pal[cands[np.argmin(rank[cands])]]
    return out


# ---------------------------------------------------------------- 5. o contorno que o fundo levou
CORE = (0.25, 0.75)         # o miolo da célula, longe da mistura com as vizinhas
MIXED = 0.38                # até quanto de magenta no miolo o pixel ainda é do desenho


def magenta_part(rgb):
    """Quanto de magenta há em cada cor (0 = nada, 1 = o fundo puro): o que o vermelho e o azul têm a mais que o verde."""
    x = np.asarray(rgb).astype(np.int16)
    return np.clip(np.minimum(x[..., 0], x[..., 2]) - x[..., 1], 0, 255) / 255.0


def core_colors(rgba, cols, rows, cells):
    """A cor do miolo de cada célula (linha, coluna) na imagem crua."""
    out = []
    for yi, xi in cells:
        y0, y1, x0, x1 = rows[yi], rows[yi + 1], cols[xi], cols[xi + 1]
        ya, yb = y0 + int((y1 - y0) * CORE[0]), max(y0 + int((y1 - y0) * CORE[0]) + 1, y0 + int(np.ceil((y1 - y0) * CORE[1])))
        xa, xb = x0 + int((x1 - x0) * CORE[0]), max(x0 + int((x1 - x0) * CORE[0]) + 1, x0 + int(np.ceil((x1 - x0) * CORE[1])))
        out.append(np.median(rgba[ya:yb, xa:xb, :3].reshape(-1, 3), 0))
    return np.array(out).reshape(-1, 3)


def keep_edge(out, rgba, idx, cents, cols, rows, outline=None, dark_lum=80):
    """O pixel da borda do desenho mistura com o magenta dos dois lados: a franja sai, os escuros que sobram se dividem
    entre cores parecidas, e o transparente ganhava o voto da célula. Aqui, a célula transparente encostada no desenho cujo
    miolo, na imagem crua, não é fundo volta a ser do desenho. Devolve (imagem, quantos pixels voltaram)."""
    out = out.copy()
    total = 0
    for _ in range(2):                                  # a segunda volta pega a quina que só encosta em outro contorno
        op = out[..., 3] > 0
        edge = np.zeros_like(op)
        edge[1:] |= op[:-1]
        edge[:-1] |= op[1:]
        edge[:, 1:] |= op[:, :-1]
        edge[:, :-1] |= op[:, 1:]
        cells = np.argwhere(edge & ~op)
        if not len(cells):
            break
        core = core_colors(rgba, cols, rows, cells)
        m = magenta_part(core)
        back = 0
        for (yi, xi), c, k in zip(cells, core, m):
            if k > MIXED:
                continue
            pure = np.clip((c - k * np.array([255.0, 0, 255.0])) / max(1e-6, 1 - k), 0, 255)     # a cor sem o magenta
            lum = 0.299 * pure[0] + 0.587 * pure[1] + 0.114 * pure[2]
            votes = idx[rows[yi]:rows[yi + 1], cols[xi]:cols[xi + 1]]
            votes = votes[votes >= 0]
            if k > 0.05 and lum < dark_lum and outline is not None:
                pure = np.asarray(outline[:3], float)
            elif len(votes):
                pure = np.asarray(cents[np.bincount(votes).argmax()], float)
            if len(cents):
                pure = cents[int(((np.asarray(cents, float)[:, :3] - pure[:3]) ** 2).sum(1).argmin())]
            out[yi, xi] = (*np.round(np.asarray(pure[:3], float)).astype(np.uint8), 255)
            back += 1
        total += back
        if not back:
            break
    return out, total


BORRADO = 0.6               # até quanto do tom das vizinhas cabe num bloco de 5 px
CUSTO = 25.0                # quanto custa explicar o tom pela mistura, em distância de cor, para uma mistura inteira
LUZ = 0.6                   # o peso da diferença de luz: a imagem do site guarda a luz de cada bloco, e borra o tom
LUZ_E_TOM = np.array([[0.299, 0.587, 0.114], [-0.169, -0.331, 0.5], [0.5, -0.419, -0.081]])


def sem_borrado(out, rgba, cents, cols, rows):
    """Num bloco de 5 px, a imagem do site guarda a luz de cada um e borra o tom com o dos vizinhos, e a cor mais próxima da paleta sai trocada:
    o friso dourado ao lado do aço virava tom de pele, e a linha escura, marrom. Aqui cada bloco de dentro do desenho fica com a cor da paleta que,
    com um pouco do tom em volta, melhor explica o que o site desenhou. A borda, que mistura com o magenta, fica como estava. Devolve (imagem,
    quantos blocos mudaram)."""
    op = out[..., 3] > 0
    dentro = op.copy()
    dentro[[0, -1]] = dentro[:, [0, -1]] = False
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        dentro &= np.roll(op, (dy, dx), (0, 1))
    cells = np.argwhere(dentro)
    if not len(cells):
        return out, 0
    raw = np.zeros(out.shape[:2] + (3,))
    todas = np.argwhere(op)
    raw[tuple(todas.T)] = core_colors(rgba, cols, rows, todas)
    raw = raw @ LUZ_E_TOM.T
    y, x = cells.T
    s, c = raw[y, x], np.asarray(cents, float)[:, :3] @ LUZ_E_TOM.T
    lados = [raw[y + dy, x + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    ts, peso = np.linspace(0, BORRADO, 9), np.array([LUZ, 1.0, 1.0])
    erro = np.full((len(s), len(c)), np.inf)
    for m in lados + [sum(lados) / 4]:                    # a mistura vem de um lado só ou de todos
        feito = (1 - ts)[:, None, None, None] * c[None, None] + ts[:, None, None, None] * m[None, :, None]
        feito[..., 0] = c[None, None, :, 0]
        erro = np.minimum(erro, (np.sqrt((((feito - s[None, :, None]) * peso) ** 2).sum(-1)) + CUSTO * ts[:, None, None]).min(0))
    novo = np.asarray(cents)[:, :3][erro.argmin(1)].round().astype(np.uint8)
    out = out.copy()
    mudou = int((out[y, x, :3] != novo).any(1).sum())
    out[y, x, :3] = novo
    return out, mudou


def lost_edge(raw, clean, gw, gh, limit=0.30, cuts=None):
    """Conferência: os pixels do desenho que estão na imagem crua e faltam na limpa, encostados na figura, lidos no meio de
    cada bloco da grade gw x gh, ou das células do snapper em cuts (cols, rows). clean: a imagem limpa, do mesmo tamanho,
    com o fundo em magenta. Devolve a máscara dos blocos."""
    H, W = raw.shape[:2]
    gh, gw = max(1, gh), max(1, gw)
    ys = np.clip(((np.arange(gh) + 0.5) * H / gh).astype(int), 1, H - 2)
    xs = np.clip(((np.arange(gw) + 0.5) * W / gw).astype(int), 1, W - 2)
    if cuts is not None:
        cols, rows = (np.asarray(c) for c in cuts)
        ys, xs = np.clip((rows[:-1] + rows[1:]) // 2, 1, H - 2), np.clip((cols[:-1] + cols[1:]) // 2, 1, W - 2)
    pts = np.stack([raw[ys + dy][:, xs + dx, :3] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    c = clean[ys][:, xs, :3].astype(int)
    gone = (c[..., 0] > 200) & (c[..., 1] < 60) & (c[..., 2] > 200)
    return gone & _grow(~gone) & (magenta_part(np.median(pts, 0)) < limit)


# ---------------------------------------------------------------- tudo junto
def snap(rgba, k=K_COLORS, pixel=None, palette=None, dark=0.0, background=True, steps=None, outline=None, max_pixel=None, borrado=False):
    """rgba: HxWx4 uint8. Devolve (imagem limpa, info). steps: dict onde guardar as imagens de cada passo."""
    img = remove_background(rgba, outline) if background else rgba.copy()
    if palette is not None and len(palette):
        cents = np.asarray(palette, float)
    else:
        cents = kmeans_palette(img, k)
    q, idx = quantize(img, cents)
    px, py = profiles(q)
    h, w = q.shape[:2]
    sx, sy = resolve_steps(estimate_step(px), estimate_step(py), w, h, pixel)
    if max_pixel and not pixel and sx > max_pixel:
        # um passo maior que o pixel pedido juntaria pixels do desenho: fica no pedido
        sx = sy = float(max_pixel)
    cx, cy = walk(px, sx, w), walk(py, sy, h)
    cols, rows = stabilize_both(px, py, cx, cy, w, h)
    out = resample(q, idx, cols, rows, dark)
    back = 0
    if background:
        out, back = keep_edge(out, rgba, idx, cents, cols, rows, outline)
    limpos = 0
    if borrado and len(cents):
        out, limpos = sem_borrado(out, rgba, cents, cols, rows)
    if steps is not None:
        steps.update(sem_fundo=img, cores=q, perfil_x=px, perfil_y=py, cortes=(cols, rows))
    info = {"pixel": sx, "cols": cols, "rows": rows, "colors": len(cents), "size": (out.shape[1], out.shape[0]), "edge_back": back, "borrado": limpos}
    return out, info


def cell_of(cuts, v):
    """Em que célula do snapper cai a coordenada v da imagem original."""
    return int(np.searchsorted(cuts, v, side="right") - 1)


MAGENTA = np.array([255, 0, 255, 255], np.uint8)


def clean_image(rgba, k=K_COLORS, palette=None, dark=DARK["media"], outline=None, max_pixel=None, pixel=None, borrado=False):
    """A imagem limpa pelo snapper no mesmo tamanho e no mesmo lugar: cada célula pintada com a cor que ganhou nela,
    e o fundo de volta a magenta puro. Assim a extração de sempre (a grade da ficha, os quadros, as metades) lê
    cores limpas sem mudar o tamanho de nada. Devolve (imagem, info)."""
    out, info = snap(rgba, k=k, palette=palette, dark=dark, outline=outline, max_pixel=max_pixel, pixel=pixel, borrado=borrado)
    H, W = rgba.shape[:2]
    xi = np.clip(np.searchsorted(info["cols"], np.arange(W), side="right") - 1, 0, out.shape[1] - 1)
    yi = np.clip(np.searchsorted(info["rows"], np.arange(H), side="right") - 1, 0, out.shape[0] - 1)
    img = out[yi][:, xi].copy()
    img[img[..., 3] == 0] = MAGENTA
    img[..., 3] = 255
    info["edge_lost"] = int(lost_edge(rgba, img, 0, 0, cuts=(info["cols"], info["rows"])).sum())
    return img, info


def edge_note(info):
    """A linha sobre o contorno que o extract imprime, ou "" quando não há nada a dizer."""
    out = []
    if info.get("edge_back"):
        out.append(f"{info['edge_back']} pixels da borda, misturados com o magenta, ficaram no desenho")
    if info.get("edge_lost", 0) > 20:
        out.append(f"{info['edge_lost']} ainda faltam   <- compare a borda com a imagem do site")
    return "contorno: " + "; ".join(out) if out else ""
