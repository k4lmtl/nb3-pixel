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


# ---------------------------------------------------------------- as cores do desenho, sem trocar nenhuma
# ---------------------------------------------------------------- as cores que o site desenhou
# A imagem do site guarda a luz de cada bloco e espalha o tom dele nos vizinhos; na borda, o magenta do fundo também se espalha. A cor vista num
# bloco ao lado de outra cor é, então, uma mistura. Estas contas desfazem a mistura e acham os poucos tons com que o desenho foi feito.
RUIDO = np.array([4.0, 5.0, 5.0])   # quanto a luz e o tom de blocos da mesma cor variam no JPG do site
TETO = 14.0                 # o quanto pesa, no máximo, um bloco que nenhum tom explica
FALTA = 0.0155              # um tom só entra se explicar pelo menos isto do desenho, contado em ruído por bloco
EXTRA = 30.0                # o preço de um vizinho ter espalhado mais que o normal, para um espalhamento inteiro
VAZOU, PRECO = 0.45, 8.0    # quanto do magenta pode ter vazado num bloco da borda, e o preço disso
LIVRE = 6.0                 # e o preço dele na hora de separar um detalhe de um borrado
DETALHE = 5.0               # acima disso, um bloco de dentro não está explicado: ele é um detalhe e ganha o tom dele
SOZINHO = 4.0               # o preço de um bloco ter um tom que nenhum dos 8 vizinhos tem
JUNTO = 2.0                 # o desconto de um tom por vizinho que já o tem: só decide entre tons quase iguais
VOLTAS = 6
CENARIO = "cenario"         # fiel=CENARIO: mais tons (uma mancha na parede tem vários) e menos junção com os da outra imagem
TETO_TOM, NA_OUTRA_CENARIO = {False: 140.0, True: 24.0}, 5.0
NA_OUTRA = 9.0              # e até esta, o da outra metade da animação
NA_FOLHA = 5.0              # até esta distância, o tom é o da paleta da folha
OITO = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]


def _dist2(a, b):
    return np.maximum((a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T, 0)


def _lideres(e, raio=1.6):
    """Pontos de partida: do mais comum ao mais raro, um tom para cada grupo de cores a mais de um raio dos outros."""
    u, n = np.unique((e / 0.8).round(), axis=0, return_counts=True)
    u = u * 0.8
    c = [u[n.argmax()]]
    d = ((u - c[0]) ** 2).sum(1)
    while d.max() > raio ** 2 and len(c) < 400:
        c.append(u[np.where(d > raio ** 2, n, 0).argmax()])
        d = np.minimum(d, ((u - c[-1]) ** 2).sum(1))
    return np.array(c)


def _reduz(d, c, falta):
    """Tira, um a um, os tons que não fazem falta: sem eles, outro tom explica quase tão bem os mesmos blocos."""
    d = np.minimum(d, TETO)
    n = np.arange(len(d))
    while len(c) > 2:
        o = np.argpartition(d, 1, axis=1)[:, :2]
        a, b = d[n, o[:, 0]], d[n, o[:, 1]]
        perde = np.bincount(np.where(a <= b, o[:, 0], o[:, 1]), np.abs(b - a), minlength=len(c))
        i = perde.argmin()
        if perde[i] > falta:
            break
        c, d = np.delete(c, i, 0), np.delete(d, i, 1)
    return c


def _ajusta(e, c):
    """Cada tom vai para o meio dos blocos dele, sem os que ele não explica."""
    c = c.copy()
    for _ in range(3):
        d = _dist2(e, c)
        lab, ok = d.argmin(1), d.min(1) < TETO / 2
        for i in range(len(c)):
            m = (lab == i) & ok
            if m.any():
                c[i] = np.median(e[m], 0) if m.sum() < 9 else e[m].mean(0)
    return c


def _meios(rgba, cortes, eixo):
    """O meio de cada célula com fração de pixel. Os cortes caem em pixels inteiros e às vezes atrasam um ou dois; aqui a grade regular do site é
    ajustada nas beiradas de luz da imagem, e cada célula fica com o meio do bloco em que ela caiu. Se a grade da imagem não é a dos cortes, vale o
    meio dos cortes. Devolve (meios, lado do bloco, se achou a grade)."""
    cortes = np.asarray(cortes, float)
    m = (cortes[:-1] + cortes[1:]) / 2 + 0.5            # o corte é o pixel onde a beirada começa
    p0 = float(np.median(np.diff(cortes)))
    luz = rgba[..., :3].astype(float) @ LUZ_E_TOM[0]
    g = np.abs(np.diff(luz, axis=eixo)).sum(1 - eixo)   # g[i]: a beirada entre os pixels i e i + 1, na posição i + 1
    if len(m) < 8 or g.sum() == 0:
        return m, p0, True
    n = np.arange(len(m))
    p0 = np.polyfit(n, m, 1)[0]
    lado, pos, melhor = len(g) + 1, np.arange(len(g)) + 1.0, None
    for p in np.arange(p0 * 0.975, p0 * 1.025, max(0.3 * p0 / lado, 1e-3)):
        for fase in np.arange(0, p, 0.25):
            v = np.interp(np.arange(fase, lado, p), pos, g).mean()
            if melhor is None or v > melhor[0]:
                melhor = (v, p, fase)
    _, p, fase = melhor
    k = ((m - fase) / p - 0.5).round()
    novo = fase + (k + 0.5) * p
    return (novo, p, True) if (np.abs(novo - m) <= 0.5 * p).all() and np.mean(np.diff(k) == 1) > 0.9 else (m, p0, False)


def cores_do_meio(rgba, cols, rows, cells):
    """A cor do meio de cada célula (linha, coluna), lida nos 40% do centro, onde ela menos se mistura com as vizinhas. Se o site desenhou em blocos
    de outro tamanho, a beirada deles cai no meio de umas células: ali vale a cor do lado que cobre mais a célula, e não a mistura dos dois."""
    (mx, px, gx), (my, py, gy) = _meios(rgba, cols, 1), _meios(rgba, rows, 0)
    H, W = rgba.shape[:2]
    if not (gx and gy):
        c = np.pad(rgba[..., :3].astype(float), ((1, 1), (1, 1), (0, 0)), mode="edge")
        muda = np.abs(c[2:, 1:-1] - c[:-2, 1:-1]).sum(-1) + np.abs(c[1:-1, 2:] - c[1:-1, :-2]).sum(-1)
    f = 0.2 if gx and gy else 0.5
    out = []
    for y, x in cells:
        ya, xa = int(np.clip(round(my[y] - f * py), 0, H - 1)), int(np.clip(round(mx[x] - f * px), 0, W - 1))
        yb, xb = max(int(round(my[y] + f * py)), ya + 1), max(int(round(mx[x] + f * px)), xa + 1)
        q = rgba[ya:yb, xa:xb, :3].reshape(-1, 3).astype(float)
        if f == 0.5:
            m = muda[ya:yb, xa:xb].ravel()
            q = q[m <= np.median(m)]                    # os trechos lisos, longe das beiradas
            igual = np.abs(q[:, None] - q[None]).sum(-1) < 30
            q = q[igual[igual.sum(1).argmax()]]
        out.append(np.median(q, 0))
    return np.array(out, float).reshape(-1, 3)


def sem_mistura(obs, fig, cenario=False):
    """obs: a cor vista em cada bloco (H x W x 3, em luz e tom); fig: quais são do desenho. Devolve (tons, qual tom é cada bloco de fig)."""
    mag = LUZ_E_TOM @ np.array([255.0, 0, 255.0])
    obs = np.where(fig[..., None], obs, mag)
    y, x = np.nonzero(fig)
    o, visto = obs[y, x], obs.copy()
    peso = 1 / RUIDO
    k0, kx, ky, kq = 0.78, 0.06, 0.04, 0.0              # quanto do tom fica no bloco e quanto vai para o lado, para cima e baixo e para as quinas
    fp = np.pad(fig, 1, mode="edge")                    # o que encosta no fim da imagem continua para lá
    fora = np.stack([~fp[y + 1 + dy, x + 1 + dx] for dy, dx in OITO], 1)
    borda = fora.any(1)
    f2 = np.pad(fig, 2, mode="edge")
    beira = ~np.all([f2[y + 2 + dy, x + 2 + dx] for dy in range(-2, 3) for dx in range(-2, 3) if abs(dy) + abs(dx) <= 2], 0)
    dentro = ~borda if (~borda).sum() >= 30 else np.ones(len(o), bool)
    falta = min(max(FALTA * len(o), 24.0), TETO_TOM[cenario])
    lab = c = None
    for volta in range(VOLTAS):
        K = {(dy, dx): kq if dy and dx else ky if dy else kx for dy, dx in OITO}
        p = np.pad(visto, ((1, 1), (1, 1), (0, 0)), mode="edge")
        viz = {v: p[y + 1 + v[0], x + 1 + v[1]] for v in OITO}
        soma = sum(K[v] * viz[v] for v in OITO)
        e = o.copy()
        e[:, 1:] = (o[:, 1:] - soma[:, 1:]) / k0        # o tom de cada bloco sem o que veio dos vizinhos
        esc = peso * np.array([1, k0, k0])
        e *= esc

        def custo(c, m, extra=EXTRA):
            cc = c / esc
            dl = ((o[m][:, 0, None] - cc[None, :, 0]) * peso[0]) ** 2
            d = _dist2(e[m], c)
            for v in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                for j in (0.1, 0.2, 0.3):
                    alvo = (o - soma - j * viz[v])[m][:, 1:] * peso[1:]
                    np.minimum(d, dl + _dist2(alvo, (k0 - j) * cc[:, 1:] * peso[1:]) + extra * j, out=d)
            q = beira[m]                                # a dois blocos do fundo ainda chega um pouco do magenta
            if q.any():
                for j in (0.05, 0.1, 0.15):
                    alvo = ((o - soma)[m][q][:, 1:] - j * mag[1:]) * peso[1:]
                    d[q] = np.minimum(d[q], dl[q] + _dist2(alvo, (k0 - j) * cc[:, 1:] * peso[1:]) + EXTRA * j)
            return d

        ei = e[dentro]
        if volta < VOLTAS - 2 or c is None:             # nas últimas voltas os tons só se ajustam
            c = _lideres(ei)
            c = _ajusta(ei, _reduz(_dist2(ei, c), c, falta / 8))
            for _ in range(2):
                c = _ajusta(ei, _reduz(custo(c, dentro), c, falta))
        else:
            c = _ajusta(ei, c * esc)
        if borda.any() and not dentro.all():
            ob = o[borda] - sum(K[v] * np.where(fora[borda, i, None], 0, viz[v][borda]) for i, v in enumerate(OITO))
            sobra = k0 + sum(K[v] * fora[borda, i] for i, v in enumerate(OITO))

            def custo_todos(c):
                """custo, e na borda também o magenta que vazou, que muda de bloco para bloco"""
                d, cc, best = custo(c, slice(None)), c / esc, None
                dl = ((o[borda][:, 0, None] - cc[None, :, 0]) * peso[0]) ** 2
                for k in np.linspace(0, VAZOU, 19):
                    alvo = (ob[:, 1:] / sobra[:, None] - k * mag[1:]) * peso[1:]
                    dd = dl + _dist2(alvo, (1 - k) * cc[:, 1:] * peso[1:]) * sobra[:, None] ** 2 + PRECO * k
                    best = dd if best is None else np.minimum(best, dd)
                d[borda] = np.minimum(d[borda], best)
                return d

            d = custo_todos(c)
            ruins = borda & (d.min(1) > 5)
            if volta < VOLTAS - 2 and ruins.sum() >= 8:     # um tom que só o contorno tem, como o de baixo da bota
                mais = _ajusta(e[ruins], _lideres(e[ruins]))
                c = np.concatenate([c, mais])
                c = _reduz(custo_todos(c), c, falta)
                d = custo_todos(c)
        else:
            d = custo(c, slice(None))
        if volta == VOLTAS - 2:                         # a boca, o brilho do olho: poucos blocos, que não pagariam um tom
            solto = dentro & ~beira & (d.min(1) > DETALHE)      # perto do fundo a sobra é magenta
            if solto.any():                             # menos o que um vizinho que espalhou mais explica
                solto[solto] = custo(c, solto, LIVRE).min(1) > DETALHE
            if solto.any():
                c = np.concatenate([c, _ajusta(e[solto], _lideres(e[solto], 2.2))])
                d = custo_todos(c) if borda.any() and not dentro.all() else custo(c, slice(None))
        if lab is not None:                             # um ponto de cor sem nenhum parente em volta costuma ser borrado
            perto = _dist2(c, c) < 9.0
            lp = np.full(fp.shape, -1)
            lp[y + 1, x + 1] = d.argmin(1)
            tem = np.zeros(d.shape, bool)
            for dy, dx in OITO:
                q = lp[y + 1 + dy, x + 1 + dx]
                tem |= np.where(q[:, None] >= 0, perto[q], False)
            d = d + np.where(tem, 0, SOZINHO)
            for _ in range(3):                          # entre dois tons quase iguais, vale o que os blocos do lado têm
                lp[y + 1, x + 1] = (d - junto if _ else d).argmin(1)
                junto = np.zeros(d.shape)
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    q = lp[y + 1 + dy, x + 1 + dx]
                    tem = q >= 0
                    junto[np.nonzero(tem)[0], q[tem]] += JUNTO
            d = d - junto
        lab = d.argmin(1)
        c = c / esc
        visto[y, x] = c[lab]
        p = np.pad(visto, ((1, 1), (1, 1), (0, 0)), mode="edge")
        bom = (d.min(1) < 4) & dentro                   # quanto esta imagem espalha, medido nos blocos já explicados
        if bom.sum() >= 200:
            v = {q: p[y + 1 + q[0], x + 1 + q[1]][bom][:, 1:].T.ravel() for q in OITO}
            A = np.stack([visto[y, x][bom][:, 1:].T.ravel(), v[0, 1] + v[0, -1], v[1, 0] + v[-1, 0], v[1, 1] + v[1, -1] + v[-1, 1] + v[-1, -1]], 1)
            w = np.clip(np.linalg.lstsq(A, o[bom][:, 1:].T.ravel(), rcond=None)[0], 0, None)
            w = 0.5 * w + 0.5 * np.array([k0, kx, ky, kq])
            k0, kx, ky, kq = w / (w * [1, 2, 2, 4]).sum()
            k0 = max(k0, 0.5)
    return c, lab


def _cores(obs, fig, palette=None, outra=None, cenario=False):
    """A cor de cada bloco de fig, na ordem de np.nonzero(fig), e quantos tons não estão na paleta."""
    tons, lab = sem_mistura(obs, fig, cenario)
    tons = (tons @ np.linalg.inv(LUZ_E_TOM).T).clip(0, 255).round()
    novos = 0
    if palette is not None and len(palette):
        pal = np.asarray(palette, float)[:, :3]
        d = np.sqrt(((tons[:, None] - pal[None]) ** 2).sum(-1))
        na_folha = d.min(1) <= NA_FOLHA
        tons = np.where(na_folha[:, None], pal[d.argmin(1)], tons)
        novos = len(set(lab[~na_folha[lab]].tolist()))
    if outra is not None and len(outra):
        d = np.sqrt(((tons[:, None] - np.asarray(outra, float)[None]) ** 2).sum(-1))
        tons = np.where((d.min(1) <= (NA_OUTRA_CENARIO if cenario else NA_OUTRA))[:, None], np.asarray(outra, float)[d.argmin(1)], tons)
    return tons[lab].astype(np.uint8), novos


def cores_na_grade(rgba, fig, palette=None, outra=None):
    """O mesmo que como_desenhado, para quem já leu a imagem numa grade regular: fig (H x W) diz quais blocos são do desenho.
    Devolve (cores H x W x 3, os tons usados)."""
    H, W = rgba.shape[:2]
    gh, gw = fig.shape
    obs = np.zeros(fig.shape + (3,))
    for y, x in np.argwhere(fig):
        ya, yb = int(round((y + 0.3) * H / gh)), int(round((y + 0.7) * H / gh))
        xa, xb = int(round((x + 0.3) * W / gw)), int(round((x + 0.7) * W / gw))
        obs[y, x] = np.median(rgba[ya:max(yb, ya + 1), xa:max(xb, xa + 1), :3].reshape(-1, 3), 0)
    out = np.zeros(fig.shape + (3,), np.uint8)
    if fig.any():
        out[fig] = _cores(obs @ LUZ_E_TOM.T, fig, palette, outra)[0]
    return out, np.unique(out[fig], axis=0)


def guarda_tons(tons, limpa):
    """Os tons de uma imagem, ao lado da limpa, para as outras partes da mesma animação saírem com os mesmos."""
    import json
    with open(limpa[:-4] + "_tons.json", "w") as f:
        json.dump([[int(v) for v in t] for t in tons], f)


def tons_guardados(*limpas):
    import json
    import os
    out = [t for p in limpas if os.path.exists(p[:-4] + "_tons.json") for t in json.load(open(p[:-4] + "_tons.json"))]
    return out or None


def como_desenhado(out, rgba, cols, rows, palette=None, outra=None, cenario=False):
    """As cores de out trocadas pelas que o site desenhou: os tons são tirados da própria imagem, e o que era só tom do vizinho (ou magenta do fundo)
    espalhado num bloco sai. Um tom que está na paleta da folha fica com a cor dela; um que não está entra como veio, em vez de virar o mais próximo.
    outra: os tons da outra metade da mesma animação; os iguais saem iguais nas duas. Devolve (imagem, tons usados, quantos deles não estavam
    na paleta)."""
    op = out[..., 3] > 0
    cells = np.argwhere(op)
    if not len(cells):
        return out, np.zeros((0, 3)), 0
    obs = np.zeros(op.shape + (3,))
    obs[tuple(cells.T)] = cores_do_meio(rgba, cols, rows, cells) @ LUZ_E_TOM.T
    cor, novos = _cores(obs, op, palette, outra, cenario)
    out = out.copy()
    out[tuple(cells.T) + (slice(0, 3),)] = cor
    return out, np.unique(cor, axis=0), novos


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


# ---------------------------------------------------------------- as cores são as do site?
FORA_DENTRO, FORA_BORDA, FORA_PEDACOS = 1.0, 3.0, 0.15  # % de blocos com outra cor a partir da qual o extract avisa


def confere_cores(out, rgba, cols, rows, cenario=False):
    """O alarme: cada bloco pronto contra o que o site desenhou nele. O site guarda a luz de cada bloco e espalha o tom nos vizinhos, então dentro do
    desenho a luz tem de ser a mesma, e o tom, o do bloco com um pouco do dos vizinhos; na borda, com um pouco de magenta. cenario: numa textura as
    trocas são sutis (a ferrugem que vira verde), e aí conta também cada pedaço de uma cor só em que, na média, o site pôs outra.
    Devolve {"dentro": %, "borda": %, "pedacos": %}."""
    fig = out[..., 3] > 0
    if not fig.any():
        return {"dentro": 0.0, "borda": 0.0, "pedacos": 0.0}
    H, W = fig.shape
    visto = np.zeros(fig.shape + (3,))
    visto[:] = MAGENTA[:3]
    visto[fig] = cores_do_meio(rgba, cols, rows, np.argwhere(fig))
    S = np.where(fig[..., None], out[..., :3], MAGENTA[:3]).astype(float)
    luz = LUZ_E_TOM[0] / LUZ_E_TOM[0].sum()
    tom = lambda c: c - (c @ luz)[..., None]
    lados = lambda a: [np.pad(a, ((1, 1), (1, 1)) + ((0, 0),) * (a.ndim - 2), mode="edge")[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy, dx in OITO]
    vz, vs = lados(visto), lados(S)
    dentro = fig & np.all(lados(fig), 0)
    liso = sum((_norma(v - visto) < 8).astype(int) for v in vz) >= 5
    so_tom = np.min([_norma((1 - k) * tom(S) + k * tom(v) - tom(visto)) for v in vz + [_cruz(vz)] for k in np.linspace(0, 0.6, 13)], 0)
    e = np.where(liso, _norma(visto - S), np.maximum(so_tom, np.abs((visto - S) @ luz) * 1.5))
    borda = fig & ~dentro
    eb = np.min([_norma((1 - k) * S + k * MAGENTA[:3].astype(float) - visto) for k in np.linspace(0, 0.6, 13)], 0)
    pc = lambda m, ruim: 100.0 * float((ruim & m).sum()) / max(1, int(m.sum()))
    res = {"dentro": pc(dentro, e > 16), "borda": pc(borda, eb > 24), "pedacos": 0.0}
    if not cenario:
        return res
    # um pedaço de uma cor só: a média dos blocos dele desfaz o ruído do site, e sobra a troca
    bom = dentro & (np.abs((visto - S) @ luz) < 6)
    if bom.sum() < 200:
        return res
    A = np.stack([tom(q)[bom].ravel() for q in (S, vs[3] + vs[4], vs[1] + vs[6], vs[0] + vs[2] + vs[5] + vs[7])], 1)
    peso = np.clip(np.linalg.lstsq(A, tom(visto)[bom].ravel(), rcond=None)[0], 0, None)     # quanto do tom fica no bloco, medido na própria imagem
    fica = max(peso[0] / max((peso * [1, 2, 2, 4]).sum(), 1e-6), 0.5)
    falta = tom(visto) - (fica * tom(S) + (1 - fica) * tom(_cruz(vs)))
    vale, feito, ruins = dentro & (np.abs((visto - S) @ luz) < 8), np.zeros(fig.shape, bool), 0
    for y, x in np.argwhere(vale):
        if feito[y, x]:
            continue
        feito[y, x], fila, ped = True, [(y, x)], []
        while fila:
            i, j = fila.pop()
            ped.append((i, j))
            for k, l in ((i, j + 1), (i, j - 1), (i + 1, j), (i - 1, j)):
                if 0 <= k < H and 0 <= l < W and vale[k, l] and not feito[k, l] and (S[k, l] == S[y, x]).all():
                    feito[k, l] = True
                    fila.append((k, l))
        if len(ped) > 1 and _norma(falta[tuple(np.array(ped).T)].mean(0)) > 7:
            ruins += len(ped)
    res["pedacos"] = 100.0 * ruins / int(dentro.sum())
    return res


def _norma(v):
    return np.sqrt((v ** 2).sum(-1))


def _cruz(lados):
    """A média dos vizinhos de cima, de baixo e dos lados, na ordem de OITO."""
    return (lados[1] + lados[3] + lados[4] + lados[6]) / 4


def nota_cores(cores, fiel=True):
    """A linha sobre as cores que o extract imprime."""
    d, b, p = cores["dentro"], cores["borda"], cores["pedacos"]
    n = lambda v: f"{v:.1f}".replace(".", ",")
    if d <= FORA_DENTRO and b <= FORA_BORDA and p <= FORA_PEDACOS:
        return "CORES OK: as cores são as que o Gemini desenhou"
    diz = f"CORES: {n(d)}% dos blocos de dentro e {n(b)}% dos da borda saíram com outra cor que não a do Gemini" + (f"; {n(p)}% em pedaços inteiros" if p > FORA_PEDACOS else "")
    return diz + ("   <- compare a imagem limpa com a do site, ampliadas" if fiel else "   <- é o que a paleta travada troca; sem ela, ficam as do Gemini")


# ---------------------------------------------------------------- tudo junto
def snap(rgba, k=K_COLORS, pixel=None, palette=None, dark=0.0, background=True, steps=None, outline=None, max_pixel=None, borrado=False, fiel=False, outra=None):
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
    tons, novos = [], 0
    if fiel:
        out, tons, novos = como_desenhado(out, rgba, cols, rows, palette, outra, fiel == CENARIO)
    if steps is not None:
        steps.update(sem_fundo=img, cores=q, perfil_x=px, perfil_y=py, cortes=(cols, rows))
    info = {"pixel": sx, "cols": cols, "rows": rows, "colors": len(cents), "size": (out.shape[1], out.shape[0]), "edge_back": back, "borrado": limpos, "tons": len(tons), "tons_do_desenho": tons, "tons_novos": novos}
    return out, info


def cell_of(cuts, v):
    """Em que célula do snapper cai a coordenada v da imagem original."""
    return int(np.searchsorted(cuts, v, side="right") - 1)


MAGENTA = np.array([255, 0, 255, 255], np.uint8)


def clean_image(rgba, k=K_COLORS, palette=None, dark=DARK["media"], outline=None, max_pixel=None, pixel=None, borrado=False, fiel=False, outra=None, cenario=False):
    """A imagem limpa pelo snapper no mesmo tamanho e no mesmo lugar: cada célula pintada com a cor que ganhou nela,
    e o fundo de volta a magenta puro. Assim a extração de sempre (a grade da ficha, os quadros, as metades) lê
    cores limpas sem mudar o tamanho de nada. Devolve (imagem, info)."""
    out, info = snap(rgba, k=k, palette=palette, dark=dark, outline=outline, max_pixel=max_pixel, pixel=pixel, borrado=borrado, fiel=fiel, outra=outra)
    H, W = rgba.shape[:2]
    xi = np.clip(np.searchsorted(info["cols"], np.arange(W), side="right") - 1, 0, out.shape[1] - 1)
    yi = np.clip(np.searchsorted(info["rows"], np.arange(H), side="right") - 1, 0, out.shape[0] - 1)
    img = out[yi][:, xi].copy()
    img[img[..., 3] == 0] = MAGENTA
    img[..., 3] = 255
    info["cores"], info["fiel"] = confere_cores(out, rgba, info["cols"], info["rows"], cenario), bool(fiel)
    info["edge_lost"] = int(lost_edge(rgba, img, 0, 0, cuts=(info["cols"], info["rows"])).sum())
    return img, info


def edge_note(info):
    """As linhas sobre o contorno e as cores que o extract imprime, ou "" quando não há nada a dizer."""
    out = []
    if info.get("edge_back"):
        out.append(f"{info['edge_back']} pixels da borda, misturados com o magenta, ficaram no desenho")
    if info.get("edge_lost", 0) > 20:
        out.append(f"{info['edge_lost']} ainda faltam   <- compare a borda com a imagem do site")
    linhas = ["contorno: " + "; ".join(out)] if out else []
    if "cores" in info:
        linhas.append(nota_cores(info["cores"], info["fiel"]))
    return "\n".join(linhas)
