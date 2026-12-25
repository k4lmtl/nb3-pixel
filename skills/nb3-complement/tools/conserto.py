"""O que o extract acerta no heroic_128, como na nb3-humanoid: o contorno cinza de um sapato claro some com o fundo na
extração, e volta aqui.
"""

import numpy as np

FOOT_ZONE = 0.80          # do topo (0) ao pé (1): daqui para baixo procura o contorno comido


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


def shoe_outline(raw, limpa, grid, places, palette=None, fiel=False):
    """O contorno do sapato que o snapper tomou por fundo: pixel que na imagem crua não é magenta e na limpa é, na zona
    dos pés e encostado na figura. Volta à imagem limpa numa cor só: a mais próxima na paleta ou, com
    fiel, a do contorno que já está lá, na zona dos pés.
    places: a caixa de cada quadro na grade, (x0, y0, x1, y1). Devolve (imagem limpa consertada, pixels por quadro)."""
    g, r = sample(limpa, grid)[..., :3], sample(raw, grid)[..., :3]
    fig = ~magenta(g)
    dist = np.abs(r.astype(int) - np.array([255, 0, 255])).sum(2)
    lost = ~fig & (dist >= 120) & (r[..., 1] > 40)
    near = np.zeros_like(fig)
    near[1:] |= fig[:-1]; near[:-1] |= fig[1:]; near[:, 1:] |= fig[:, :-1]; near[:, :-1] |= fig[:, 1:]
    near[1:, 1:] |= fig[:-1, :-1]; near[1:, :-1] |= fig[:-1, 1:]; near[:-1, 1:] |= fig[1:, :-1]; near[:-1, :-1] |= fig[1:, 1:]
    lost &= near
    count = []
    for x0, y0, x1, y1 in places:
        s = span(fig[y0:y1, x0:x1])
        part = lost[y0:y1, x0:x1]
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
