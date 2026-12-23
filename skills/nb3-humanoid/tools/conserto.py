"""Consertos automáticos do heroic_128, depois da extração e sem gerar de novo.

Medidos em duas imagens reais do site (o andar na diagonal): o site desenha as 4 cabeças quase na mesma altura, mesmo
com o prompt pedindo a do boneco, e o contorno cinza de um sapato claro some com o fundo. O detalhe da roupa que some
em alguns quadros não tem conserto sozinho: `detalhe` só copia a caixa que alguém escolheu olhando a tira.
"""

import numpy as np

LEG_ZONE = (0.62, 0.86)   # do topo (0) ao pé (1): a coxa e a canela, abaixo da mão e acima do sapato
ROW_GAP = 5               # linhas tiradas (ou repetidas) ficam longe uma da outra
MAX_ROWS = 6              # acima disso não é balanço: o site errou o tamanho
FOOT_ZONE = 0.80          # daqui para baixo procura o contorno comido


def magenta(a):
    a = a.astype(int)
    return (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)


def sample(img, grid):
    """Uma imagem do site lida no meio de cada bloco da grade."""
    gw, gh = grid
    H, W = img.shape[:2]
    ys = ((np.arange(gh) + 0.5) * H / gh).astype(int)
    xs = ((np.arange(gw) + 0.5) * W / gw).astype(int)
    return img[ys][:, xs]


def span(mask):
    ys = np.nonzero(mask.any(1))[0]
    return (int(ys[0]), int(ys[-1])) if len(ys) else None


def head_left(mask):
    y0 = span(mask)[0]
    return int(np.nonzero(mask[y0 + 2:y0 + 18].any(0))[0][0])


def shoe_outline(raw, limpa, grid, palette=None):
    """O contorno do sapato que o snapper tomou por fundo: pixel que na imagem crua não é magenta e na limpa é, na zona
    dos pés e encostado na figura. Volta à imagem limpa numa cor só (a mais próxima na paleta).
    Devolve (imagem limpa consertada, pixels por quadro)."""
    g, r = sample(limpa, grid)[..., :3], sample(raw, grid)[..., :3]
    fig = ~magenta(g)
    dist = np.abs(r.astype(int) - np.array([255, 0, 255])).sum(2)
    lost = ~fig & (dist >= 120) & (r[..., 1] > 40)
    near = np.zeros_like(fig)
    near[1:] |= fig[:-1]; near[:-1] |= fig[1:]; near[:, 1:] |= fig[:, :-1]; near[:, :-1] |= fig[:, 1:]
    near[1:, 1:] |= fig[:-1, :-1]; near[1:, :-1] |= fig[:-1, 1:]; near[:-1, 1:] |= fig[1:, :-1]; near[:-1, :-1] |= fig[1:, 1:]
    lost &= near
    w = grid[0] // 4
    count = []
    for k in range(4):
        s = span(fig[:, k * w:(k + 1) * w])
        part = lost[:, k * w:(k + 1) * w]
        part[:int(s[0] + (s[1] - s[0]) * FOOT_ZONE) if s else None] = False
        count.append(int(part.sum()))
    if not lost.any():
        return limpa, count
    color = np.median(r[lost], 0)
    if palette is not None and len(palette):
        p = np.asarray(palette, float)[:, :3]
        color = p[((p - color) ** 2).sum(1).argmin()]
    out = limpa.copy()
    H, W = out.shape[:2]
    big = lost[(np.arange(H) * grid[1] // H)][:, (np.arange(W) * grid[0] // W)]
    out[big, :3] = np.round(color).astype(np.uint8)
    if out.shape[2] == 4:
        out[big, 3] = 255
    return out, count


def _leg_rows(f, n):
    """As n linhas da perna que menos mudam ao sair ou repetir: as mais parecidas com a de baixo."""
    top, bot = span(f[..., 3] > 0)
    H = bot - top
    lo, hi = int(top + H * LEG_ZONE[0]), int(top + H * LEG_ZONE[1])
    cost = {y: int((np.abs(f[y].astype(int) - f[y + 1].astype(int)).sum(1) > 30).sum()) for y in range(lo, hi)}
    rows = []
    for y in sorted(cost, key=lambda y: (cost[y], abs(y - (lo + hi) / 2))):
        if all(abs(y - r) >= ROW_GAP for r in rows):
            rows.append(y)
        if len(rows) == n:
            break
    return sorted(rows)


def bob(frames, card_frames, offset=0):
    """Põe o topo de cada cabeça na altura da cabeça do boneco daquele quadro, tirando ou repetindo linhas da perna: os
    pés e o corpo ficam como o site desenhou. offset: quanto o personagem parado é mais alto que o boneco (cabelo, chapéu).
    Muda `frames` no lugar e devolve quantas linhas saíram de cada um (negativo: entraram)."""
    got = [span(f[..., 3] > 0) for f in frames]
    want = [span(~magenta(m)) for m in card_frames]
    if any(g is None or w is None for g, w in zip(got, want)):
        return [0] * len(frames), []
    if abs(offset) <= 1:              # 1 px é a folga da medida
        offset = 0
    ground = int(np.floor(np.median([g[1] - w[1] for g, w in zip(got, want)]) + 0.5))
    moved, big = [], []
    for k, (f, g, w) in enumerate(zip(frames, got, want)):
        n = (w[0] + ground - offset) - g[0]
        if abs(n) > MAX_ROWS:
            big.append((k + 1, n))
            n = 0
        moved.append(n)
        if not n:
            continue
        rows = _leg_rows(f, abs(n))
        if n > 0:
            keep = np.delete(f, rows, axis=0)
            f[:] = np.concatenate([np.zeros((n,) + f.shape[1:], f.dtype), keep])
        else:
            f[:] = np.insert(f, rows, f[rows], axis=0)[-n:]
    return moved, big


def align_heads(frames, x=None):
    """A mesma coluna para a cabeça de todos os quadros (a extração alinha pelo tronco, que o braço aberto desloca)."""
    left = [head_left(f[..., 3] > 0) for f in frames]
    x = int(np.median(left)) if x is None else x
    for f, v in zip(frames, left):
        if v != x:
            f[:] = np.roll(f, x - v, axis=1)
    return x


def vivid(rgb):
    """Pixels de cor viva (estampa, adereço), fora a pele e os cinzas."""
    a = rgb.astype(int)
    hi, lo = a.max(-1), a.min(-1)
    return (hi - lo > 110) & (hi > 150)


def detail_gaps(frames):
    """Quadros em que uma cor viva da roupa cai a menos de metade do que tem nos outros: [(quadro, cor, tem, mediana)]."""
    counts = []
    for f in frames:
        m = (f[..., 3] > 0) & vivid(f[..., :3])
        cols, n = np.unique(f[m][:, :3], axis=0, return_counts=True)
        counts.append({tuple(int(v) for v in c): int(i) for c, i in zip(cols, n)})
    out = []
    for col in sorted({c for d in counts for c in d}):
        have = [d.get(col, 0) for d in counts]
        best = int(np.median(sorted(have)[len(have) // 2:]))
        if best >= 4:
            out += [(k + 1, "#%02X%02X%02X" % col, n, best) for k, n in enumerate(have) if n < best * 0.5]
    return out


def copy_detail(frames, src, box, dst, reach=2):
    """Copia a caixa (x0, y0, x1, y1, no quadro src) para os quadros dst, no mesmo lugar em relação à cabeça; procura até
    `reach` px em volta o encaixe em que o desenho mais bate. Devolve [(quadro, dy, dx, pixels mudados)]."""
    x0, y0, x1, y1 = box
    s = frames[src - 1]
    patch = s[y0:y1, x0:x1].copy()
    my, mx = span(s[..., 3] > 0)[0], head_left(s[..., 3] > 0)
    out = []
    for k in dst:
        f = frames[k - 1]
        by, bx = span(f[..., 3] > 0)[0] - my, head_left(f[..., 3] > 0) - mx
        best = None
        for dy in range(-reach, reach + 1):
            for dx in range(-reach, reach + 1):
                ty, tx = y0 + by + dy, x0 + bx + dx
                if ty < 0 or tx < 0 or ty + patch.shape[0] > f.shape[0] or tx + patch.shape[1] > f.shape[1]:
                    continue
                cur = f[ty:ty + patch.shape[0], tx:tx + patch.shape[1]]
                miss = int((np.abs(cur.astype(int) - patch.astype(int)).sum(2) > 40).sum())
                key = (miss, abs(dy) + abs(dx))
                if best is None or key < best[0]:
                    best = (key, ty, tx)
        if best is None:
            raise SystemExit(f"a caixa sai do quadro {k}")
        (miss, _), ty, tx = best
        cur = f[ty:ty + patch.shape[0], tx:tx + patch.shape[1]]
        put = patch[..., 3] > 0
        cur[put] = patch[put]
        out.append((k, ty - y0, tx - x0, miss))
    return out
