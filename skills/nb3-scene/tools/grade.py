"""Leitura da grade de pixels do desenho numa imagem do site e remoção do fundo magenta.

As funções de amostragem e de fundo vêm de tools/nb3/extract_nb3_strip.py da skill nb3-humanoid, que vem da
nb3-pixel-character-craft (licença MIT; o aviso completo está em LICENSE-nb3, que acompanha esta cópia).
Aqui elas recebem a grade da folha planejada, em vez da grade fixa de um formato de personagem.
"""

import hashlib
import math

import numpy as np
from PIL import Image


def is_magenta_bg(rgb):
    """Magenta forte (#FF00FF e vizinhos) e o halo rosa-arroxeado da borda."""
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    strong = (r > 155) & (b > 145) & (g < np.minimum(r, b) - 48)
    soft = (r > 135) & (b > 125) & (g < np.minimum(r, b) - 30) & (np.abs(r - b) < 75)
    return strong, soft


def find_best_grid_offset(arr, gw, gh, centered=False):
    """Procura a fase da grade (deslocamento de menos de um bloco) com a menor variação dentro dos blocos.
    centered: entre fases quase empatadas, fica a do meio delas (longe das emendas); é o que a medida de detalhe
    fino e a extração no pixel do desenho usam. Sem ele, a primeira melhor, como no original."""
    H, W = arr.shape[:2]
    sx, sy = W / float(gw), H / float(gh)
    shifts = (-0.45, -0.35, -0.25, -0.15, -0.05, 0.05, 0.15, 0.25, 0.35, 0.45)
    scores = {}
    for fy in shifts:
        for fx in shifts:
            ox, oy = fx * sx, fy * sy
            xs1 = np.clip(np.round((np.arange(gw) + 0.35) * sx + ox).astype(int), 0, W - 1)
            xs2 = np.clip(np.round((np.arange(gw) + 0.65) * sx + ox).astype(int), 0, W - 1)
            ys1 = np.clip(np.round((np.arange(gh) + 0.35) * sy + oy).astype(int), 0, H - 1)
            ys2 = np.clip(np.round((np.arange(gh) + 0.65) * sy + oy).astype(int), 0, H - 1)
            a = arr[np.ix_(ys1, xs1)].astype(np.float32)
            b = arr[np.ix_(ys2, xs2)].astype(np.float32)
            c = arr[np.ix_(ys1, xs2)].astype(np.float32)
            d = arr[np.ix_(ys2, xs1)].astype(np.float32)
            scores[(fx, fy)] = float((np.abs(a - b) + np.abs(c - d)).mean())
    best = min(scores.values())
    if not centered:
        fx, fy = min(scores, key=lambda k: (scores[k], shifts.index(k[1]), shifts.index(k[0])))
        return (fx * sx, fy * sy), best
    # várias fases empatam quando o miolo do bloco é liso: fica a do meio delas, longe das emendas dos blocos
    near = [k for k, v in scores.items() if v <= best * 1.05 + 0.5]
    fx = float(np.median([k[0] for k in near]))
    fy = float(np.median([k[1] for k in near]))
    return (fx * sx, fy * sy), best


def sample(path, gw, gh, centered=False):
    """A imagem do site reduzida à grade (gw x gh): mediana de 3x3 pontos no miolo de cada bloco."""
    arr = np.array(Image.open(path).convert("RGB"))
    H, W = arr.shape[:2]
    sx, sy = W / float(gw), H / float(gh)
    (ox, oy), _ = find_best_grid_offset(arr, gw, gh, centered)
    fr = (0.36, 0.50, 0.64)
    pts = []
    for fy in fr:
        ys = np.clip(np.round((np.arange(gh) + fy) * sy + oy).astype(int), 0, H - 1)
        for fx in fr:
            xs = np.clip(np.round((np.arange(gw) + fx) * sx + ox).astype(int), 0, W - 1)
            pts.append(arr[np.ix_(ys, xs)])
    stack = np.stack(pts, 0)
    grid = np.median(stack, 0).astype(np.uint8)
    mad = np.abs(stack.astype(np.int16) - grid[None].astype(np.int16)).mean(-1).mean(0)
    return grid, mad


def remove_magenta(grid_rgb):
    """Fundo fora por inundação a partir das bordas, buracos magenta fortes fora, franja rosa de 1 px fora."""
    gh, gw = grid_rgb.shape[:2]
    strong, soft = is_magenta_bg(grid_rgb)
    any_m = strong | soft
    bg = np.zeros((gh, gw), bool)
    queue = [(y, x) for x in range(gw) for y in (0, gh - 1) if any_m[y, x]]
    queue += [(y, x) for y in range(gh) for x in (0, gw - 1) if any_m[y, x]]
    for y, x in queue:
        bg[y, x] = True
    i = 0
    while i < len(queue):
        cy, cx = queue[i]
        i += 1
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < gh and 0 <= nx < gw and not bg[ny, nx] and any_m[ny, nx]:
                bg[ny, nx] = True
                queue.append((ny, nx))
    bg |= strong
    near = np.roll(bg, 1, 0) | np.roll(bg, -1, 0) | np.roll(bg, 1, 1) | np.roll(bg, -1, 1)
    r, g, b = (grid_rgb[..., k].astype(np.int16) for k in range(3))
    bg |= (~bg) & near & (r > 105) & (b > 95) & (g < np.minimum(r, b) - 22) & (np.abs(r - b) < 75)
    fg = ~bg
    nb = sum(np.roll(fg, s, ax).astype(int) for s in (1, -1) for ax in (0, 1))
    fg &= nb >= 1
    out = np.zeros((gh, gw, 4), np.uint8)
    out[..., :3] = grid_rgb
    out[..., 3] = np.where(fg, 255, 0)
    return out


def components(mask):
    """Rótulos de componentes ligados (vizinhança de 4) de uma máscara pequena; devolve (rótulos, tamanhos)."""
    lab = np.zeros(mask.shape, int)
    sizes = [0]
    h, w = mask.shape
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        st, cnt = [(y0, x0)], 0
        while st:
            y, x = st.pop()
            cnt += 1
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    st.append((ny, nx))
        sizes.append(cnt)
    return lab, sizes


def pixel_rhythm(a, lo, hi):
    """O ritmo das bordas nas colunas e nas linhas: (tamanho do pixel do desenho em px da imagem, se o ritmo é claro).
    Bordas a cada p px também batem em p/2 e p/3, nunca em 2p: vale o maior período com um pico de verdade."""
    a = a.astype(float)
    freq = np.linspace(1.0 / (hi * 1.08), 1.0 / (lo * 0.92), 900)
    power = np.zeros(len(freq))
    for axis in (1, 0):
        prof = np.minimum(np.abs(np.diff(a, axis=axis)).sum(2), 200).sum(1 - axis)
        prof = prof - prof.mean()
        wave = np.exp(-2j * np.pi * freq[:, None] * np.arange(len(prof))[None])
        power += 0.5 * np.abs(wave @ prof) / math.sqrt(max(1e-9, float((prof ** 2).sum()) * len(prof)))
    peak = (power >= np.roll(power, 1)) & (power >= np.roll(power, -1))
    peak &= (freq >= 1.0 / hi) & (freq <= 1.0 / lo)
    if not peak.any():
        return 0.0, False
    top = power[peak].max()
    clear = top >= max(0.2, 2.6 / math.sqrt(min(a.shape[:2])))
    return float(1.0 / freq[np.nonzero(peak & (power >= 0.75 * top))[0][0]]), bool(clear)


def native_period(a, lo, hi):
    """Tamanho do pixel do desenho, em px da imagem, pelo ritmo das bordas. Sem um ritmo claro (o site não desenhou
    numa grade regular), o menor período que explica as bordas, como antes."""
    p, clear = pixel_rhythm(a, lo, hi)
    if clear:
        return p
    g = np.abs(np.diff(a.astype(float), axis=1)).mean(2)
    prof = g.mean(0)
    L = len(prof)
    res = []
    for p in np.linspace(lo, hi, 241):
        s = max(float(prof[np.clip(np.round(np.arange(ph, L, p)).astype(int), 0, L - 1)].mean())
                for ph in np.arange(0, p, 0.5))
        res.append((p, s))
    top = max(s for _, s in res)
    return min(p for p, s in res if s >= 0.9 * top)


def block_spread(path, gw, gh):
    """Quanto os cantos de cada bloco (a 20% e 80% dele) diferem entre si: a maior diferença num canal, por bloco."""
    arr = np.array(Image.open(path).convert("RGB")).astype(int)
    H, W = arr.shape[:2]
    sx, sy = W / float(gw), H / float(gh)
    (ox, oy), _ = find_best_grid_offset(arr.astype(np.uint8), gw, gh, centered=True)
    pts = []
    for fy in (0.22, 0.78):
        ys = np.clip(np.round((np.arange(gh) + fy) * sy + oy).astype(int), 0, H - 1)
        for fx in (0.22, 0.78):
            xs = np.clip(np.round((np.arange(gw) + fx) * sx + ox).astype(int), 0, W - 1)
            pts.append(arr[np.ix_(ys, xs)])
    st = np.stack(pts, 0)
    return (st.max(0) - st.min(0)).max(-1)


def fine_detail(path, gw, gh, fg):
    """Quanto do miolo do desenho tem detalhe menor que um bloco: % dos blocos internos cujos cantos (a 20% e 80%
    do bloco) diferem muito entre si. Num desenho na grade certa, o miolo de cada bloco é liso."""
    spread = block_spread(path, gw, gh)
    inner = fg & np.roll(fg, 1, 0) & np.roll(fg, -1, 0) & np.roll(fg, 1, 1) & np.roll(fg, -1, 1)
    if not inner.any():
        return 0.0
    return float((spread[inner] > 45).mean() * 100)


FINEST = 2.5       # o menor pixel do desenho que se procura, em px da imagem
FINE_RATIO = 1.5   # quantas vezes o pixel do desenho pode ser menor que o lido antes de a imagem ser barrada
FINE_REAL = 5      # abaixo desta % de detalhe perdido, com a borda, um ritmo fino não conta: não há o que perder


def edge_detail(path, gw, gh, fg):
    """Como fine_detail, mas com a borda do desenho: numa silhueta de uma cor só, o detalhe fino está todo nela."""
    return float((block_spread(path, gw, gh)[fg] > 45).mean() * 100) if fg.any() else 0.0


def finer_pixel(arr, block, pct, loose=10, much=20, near=FINE_RATIO, edge=0):
    """O desenho tem pixel mais fino que o bloco em que a extração lê? None se não, ou {"px": o pixel do desenho na imagem
    (None sem um ritmo claro), "pede": o bloco lido, "pct": a % do miolo com detalhe menor que ele}.
    Quem decide é o ritmo das bordas; só a % não basta, porque uma folha com 4 ou 5 pixels do desenho em cada bloco já deu 16%.
    Sem ritmo claro, barra com mais de `much` % ou, se o ritmo fraco também é fino, com mais de `loose` %.
    near: com mais de `much` % e um ritmo claro, a razão que já barra. edge: a % contando a borda (edge_detail)."""
    if min(arr.shape[:2]) < 8 or block / FINE_RATIO <= FINEST or max(pct, edge) <= FINE_REAL:
        return None
    p, clear = pixel_rhythm(arr, FINEST, block * 1.6)
    ratio = block / p if p else 0.0
    out = {"px": p if clear else None, "pede": block, "pct": pct}
    if clear:
        return out if ratio >= FINE_RATIO or (pct > much and ratio >= near) else None
    return out if pct > much or (pct > loose and ratio >= FINE_RATIO) else None


def image_key(path):
    """A impressão digital de uma imagem: diz se a que o usuário aceitou com pixel fino ainda é a mesma."""
    with Image.open(path) as im:
        return hashlib.sha1(im.convert("RGB").tobytes()).hexdigest()[:16]


def num(v):
    return f"{v:.1f}".replace(".", ",")
