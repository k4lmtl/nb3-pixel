"""O que o extract acerta no heroic_128, sem gerar de novo e sem redesenhar: o contorno cinza de um sapato claro, que some
com o fundo no recorte, e a coluna de cada quadro inteiro. Também aponta o detalhe da roupa que some em alguns quadros.
O que o site desenhou errado (a altura de uma cabeça, um detalhe que faltou) se corrige com um pedido ao Gemini.
"""

import numpy as np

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


def shoe_outline(raw, limpa, grid, palette=None, fiel=False):
    """O contorno do sapato que o snapper tomou por fundo: pixel que na imagem crua não é magenta e na limpa é, na zona
    dos pés e encostado na figura. Volta à imagem limpa numa cor só: a mais próxima na paleta ou, com
    fiel, a do contorno que já está lá, na zona dos pés.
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
    if fiel:
        perto = np.zeros_like(fig)
        perto[1:] |= lost[:-1]; perto[:-1] |= lost[1:]; perto[:, 1:] |= lost[:, :-1]; perto[:, :-1] |= lost[:, 1:]
        viz = g[perto & fig]
        if len(viz):
            escuro = viz[viz.astype(int).sum(1) <= np.percentile(viz.astype(int).sum(1), 60)]
            u, n = np.unique(escuro, axis=0, return_counts=True)
            color = u[n.argmax()]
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
