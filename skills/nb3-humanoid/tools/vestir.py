"""O manequim da animação vestido de acordo com a folha aprovada.

O boneco careca ganha, em cores lisas, o que o Gemini costuma mudar de um quadro para outro: a forma do cabelo, do capacete ou
do chapéu, o branco dos olhos, a armadura ou a roupa de cima, a saia, a altura das botas e das luvas. Tudo é medido na folha: cada
peça vira uma mancha de uma cor só, em xadrez, e nenhum traço do desenho (sombra, brilho, rosto, estampa) passa para cá.

A cabeça e o que fica preso no tronco andam inteiros com o boneco, a saia anda com o quadril, e a bota e a luva seguem o
comprimento da perna e do braço de cada quadro.
"""

import heapq
import re

import numpy as np

import cabeca as CB
import formats as F
import regua as R

PELE, RISCO, NADA = -2, -1, -3
IRIS = 10                               # o código da íris, na cor dela na folha
BRANCO = 9                              # o código do branco do olho no quadro
PRIMEIRA = 20                           # a peça i é PRIMEIRA + 2 i no lado claro e + 1 no escuro
ESCURECE = 0.72
CINZAS = (F.SILVER, F.SLATE, F.HEAD_GREY)
SAIA = r"\b(skirt|dress|gown|robe|kilt|tunic|coat|cloak|tabard|apron|poncho)\b"
IRIS_GRAUS, IRIS_COR = 12, 60          # quanto a cor dos olhos pode mudar numa geração: no matiz, e na paleta


def _ycc(rgb):
    r, g, b = (rgb[..., i].astype(float) for i in range(3))
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return np.stack([0.6 * y, 1.6 * (b - y) * 0.564, 1.6 * (r - y) * 0.713], -1)


def _lum(rgb):
    return rgb @ np.array([0.299, 0.587, 0.114])


def _croma(a, b):
    """A diferença entre duas cores sem contar a luz: a sombra de uma peça fica perto da peça."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.abs(a / max(1.0, a.sum()) - b / max(1.0, b.sum())).sum())


def _viz(m, n=8):
    """Quantos dos 8 vizinhos estão na máscara."""
    q = np.pad(m, 1).astype(int)
    return sum(np.roll(np.roll(q, y, 0), x, 1) for y in (-1, 0, 1) for x in (-1, 0, 1) if y or x)[1:-1, 1:-1]


# ------------------------------------------------------------------------------------------------ a folha em manchas
def _riscos(p):
    """(linhas finas quase pretas, contorno de fora) de uma pose."""
    lum = _lum(p.rgb)
    dark = p.m & (lum < 66)
    return dark & ~(R.cresce8(R.CB_erode(dark)) & dark), p.m & ~R.CB_erode(p.m) & (lum < 120)


def pecas_da_folha(poses, sheet):
    """[(nome, cor)] das peças: as da ficha e, quando uma cor cobre muito e não se parece com nenhuma delas, essa também, sem nome."""
    parts = [(n, c) for n, c, _ in R._partes_da_ficha(sheet)]
    skin = [q.skin_hex for q in poses[:1] if q.skin_hex is not None]
    px = np.concatenate([q.rgb[q.m & ~_riscos(q)[0] & ~_riscos(q)[1]] for q in poses])
    y, left = _ycc(px[None])[0], np.ones(len(px), bool)
    for c in [c for _, c in parts] + skin:
        left &= np.abs(y - _ycc(np.asarray(c, float)[None, None])[0]).sum(1) > 42
    for _ in range(6):
        if left.sum() < 0.03 * len(px):
            break
        tones, n = np.unique(px[left] // 24, axis=0, return_counts=True)
        c = px[left][(px[left] // 24 == tones[n.argmax()]).all(1)].mean(0)
        k = _ycc(c[None, None])[0, 0]
        kin = [q for q in [c for _, c in parts] + skin
               if np.abs(k - _ycc(np.asarray(q, float)[None, None])[0, 0])[1:].sum() < 16 and abs(_lum(c) - _lum(np.asarray(q, float))) < 75]
        rosa = any(_croma(c, q) < 0.13 and _lum(c) < _lum(np.asarray(q, float)) for q in skin)      # a bochecha e a sombra do rosto são pele
        if not kin and not rosa:                # um brilho ou uma sombra de uma peça que já está na lista não é outra peça
            parts.append(("", c))
        left &= np.abs(y - k).sum(1) > 42
    return parts


def sombras(pecs):
    """{cor sem nome: peça com nome}: a cor que a ficha não diz e que quase só encosta numa peça dela é a sombra dessa peça."""
    names, out = pecs[0].names, {}
    for i in [i for i, n in enumerate(names) if not n]:
        near, mine = np.zeros(len(names)), 0
        for q in pecs:
            m = q.raw == i
            mine += int(m.sum())
            ring = R.cresce(m) & ~m
            for k in range(len(names)):
                near[k] += (q.raw[ring] == k).sum()
        k = int(near.argmax())
        if names[k] and near[k] >= 0.5 * near.sum() and mine < sum(int((q.raw == k).sum()) for q in pecs):
            out[i] = k
    for i in [i for i, n in enumerate(names) if n and i not in pecs[0].hair]:    # a sombra do aço que caiu na cor da calça azul-marinho da ficha
        px = np.concatenate([q.p.rgb[q.raw == i] for q in pecs])
        if len(px) < 4:
            continue
        c, ref = np.median(px, 0), pecs[0].cols[i]
        kin = [k for k, n in enumerate(names) if n and k != i and _lum(np.asarray(pecs[0].cols[k], float)) > _lum(c)]
        if kin and np.abs(c - ref).sum() > 60:
            k = min(kin, key=lambda k: _croma(c, pecs[0].cols[k]))
            if _croma(c, pecs[0].cols[k]) < 0.6 * _croma(c, ref) and k not in out:
                out[i] = k
    return out


class Pecas:
    """As peças de uma pose da folha: onde cada uma está, numa cor só."""

    def __init__(self, p, sheet, parts, neck=None, junta=None):
        self.p, self.cell = p, p.cell
        self.neck = neck if neck is not None else min(p.chin + 1 if p.chin else 999, p.top + int(p.height * {32: 0.5, 48: 0.42, 64: 0.36, 128: 0.28}[p.cell]))
        self.hair = [i for i, (_, c) in enumerate(parts) if any(np.abs(c - R._rgb(h)).sum() < 12 for h in R._hexes(sheet.get("hair")))]
        self.junta = junta or {}
        self.lab = self._manchas(parts)
        self.eyes, self.white = self._olhos()

    def _manchas(self, parts):
        p = self.p
        skin = [p.skin_hex] if p.skin_hex is not None else []
        y = _ycc(p.rgb)
        thin, edge = _riscos(p)
        body = p.m & ~thin & ~edge
        self.names, self.cols = [n for n, _ in parts], [c for _, c in parts]
        cols = np.stack([np.asarray(c, float) for c in [c for _, c in parts] + skin])
        who = np.abs(y[:, :, None] - _ycc(cols)[None, None]).sum(3).argmin(2)
        if skin:
            who[who == len(parts)] = PELE
        for i, k in self.junta.items():                 # a sombra de uma peça é a peça
            if parts[i][0]:                             # a cor da ficha que juntou a sombra de várias: cada bloco vai para a peça do tom dele
                other = [n for n in range(len(parts)) if n != i and n not in self.junta]
                tom = lambda c: np.asarray(c, float) / np.maximum(1.0, np.asarray(c, float).sum(-1, keepdims=True))
                m = who == i
                who[m] = np.array(other)[np.abs(tom(p.rgb[m])[:, None] - tom(cols[other])[None]).sum(2).argmin(1)]
            else:
                who[who == i] = k
        if p.cell >= 128:                               # a bota marrom não aparece perto do pescoço: ali o marrom é a sombra do cabelo loiro
            ys = np.mgrid[:p.m.shape[0], :p.m.shape[1]][0]
            middle = self.neck + (p.sole - self.neck) * 0.5
            dist = np.abs(y[:, :, None] - _ycc(cols)[None, None]).sum(3)
            low = [i for i, (n, _) in enumerate(parts) if i not in self.hair and (not n or i in self.junta
                   or (body & (who == i)).any() and (ys[body & (who == i)] > middle).mean() > 0.5)]
            up = np.isin(who, low) & (ys < middle)
            dist[:, :, low] = np.inf
            if skin:                                    # abaixo do queixo, o marrom ao lado da mecha não é pele
                dist[ys >= self.neck, -1] = np.inf
            other = dist.argmin(2)
            other[other == len(parts)] = PELE
            who = np.where(up, other, who)
        for i in range(len(parts)):                     # duas peças da mesma cor são uma só (o friso dourado e o cabelo loiro)
            for k in range(i):
                if np.abs(_ycc(cols[i][None, None]) - _ycc(cols[k][None, None])).sum() < 26:
                    who[who == i] = k
        self.raw = np.where(body & (np.abs(y[:, :, None] - _ycc(cols)[None, None]).sum(3).min(2) < 60), who, NADA)
        lab = np.where(body, who, np.where(p.m, RISCO, NADA))
        least = {32: 3, 48: 4, 64: 6, 128: 8}[p.cell]
        fine = max(2, p.cell // 21)                     # na cabeça, uma tira fina do capacete ou uma mecha também contam
        for turn in range(2):
            for v in [v for v in np.unique(lab) if v >= 0 or v == PELE]:
                m = lab == v
                if turn == 0:                           # um friso de 1 bloco some na peça em que está
                    slim = _viz(m) <= 2
                    slim[:self.neck + (p.cell // 6 if v in self.hair else 0)] = False       # na cabeça, a franja e a fita finas ficam
                    m &= ~slim
                    lab[(lab == v) & ~m] = RISCO
                g, sizes = R._manchas(m, diag=False)
                for i, n in enumerate(sizes, 1):
                    if n < (fine if np.nonzero(g == i)[0].mean() < self.neck + (p.cell // (6 if p.cell >= 128 else 10) if v in self.hair else 0) else least):
                        lab[g == i] = RISCO
            lab = self._enche(lab)
        return lab

    def _enche(self, lab):
        """Cada bloco sem peça, dentro da figura, fica com a peça que mais o cerca; o contorno de fora continua contorno."""
        inside = R.CB_erode(self.p.m)
        vals = [v for v in np.unique(lab) if v >= 0 or v == PELE]
        for _ in range(12):
            todo = (lab == RISCO) & inside
            if not todo.any() or not vals:
                break
            votes = np.stack([_viz(lab == v) for v in vals])
            go = todo & (votes.max(0) >= 1)
            if not go.any():
                break
            lab = lab.copy()
            lab[go] = np.array(vals)[votes.argmax(0)[go]]
        lab[self.p.m & ~inside] = RISCO
        return lab

    def _olhos(self):
        """(caixas dos olhos, blocos brancos). A régua acha o olho escuro inteiro; o que tem branco e cor escapa dela, e aí vale
        o branco cercado de pele, com a parte escura ou colorida ao lado."""
        p = self.p
        none = np.zeros_like(p.m)
        if p.d == "N":
            return None, none
        end = self.neck
        want = 1 if p.d == "E" else 2
        lum, sat = _lum(p.rgb), p.rgb.max(2) - p.rgb.min(2)
        skin = p.skin.copy()
        skin[end:] = False
        if skin.sum() < 6:
            return p.eyes, none
        tall, wide = {32: 2, 48: 3, 64: 5, 128: 5}[p.cell], {32: 2, 48: 2, 64: 3, 128: 4}[p.cell]
        skin = R._maior(skin | R.cresce(R.CB_erode(skin))) & skin
        rows, cols = np.nonzero(skin.any(1))[0], np.nonzero(skin.any(0))[0]
        pale = p.m & ~p.skin & (lum > 200) & (sat < 62)
        pale[:rows[0]] = pale[end:] = False
        for r in np.nonzero(pale.any(1))[0]:            # o branco do olho fica entre a pele da linha; o do capacete, fora
            c = np.nonzero(skin[max(0, r - 3):r + 4].any(0))[0]
            pale[r, :c[0] if len(c) else None] = False
            if len(c):
                pale[r, c[-1] + 1:] = False
        span = cols[-1] - cols[0] + 1

        def good(e):
            if not e or len(e) != want or any(b > end or a < rows[0] - 1 for a, b, _, _ in e):
                return False
            return want == 1 or 1 <= e[1][2] - e[0][3] <= max(4, span * 0.55)

        eyes = list(p.eyes) if good(p.eyes) else []
        kept = eyes
        if p.cell >= 128 and pale.any():                # em 128 a régua só acha o cílio: o branco e a íris dizem melhor onde está o olho
            eyes = []
        if not eyes and pale.any():
            other = p.m & ~p.skin
            g, sizes = R._manchas(pale, diag=True)
            boxes = []
            for i, n in enumerate(sizes, 1):
                ys, xs = np.nonzero(g == i)
                boxes.append([int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1, int(n)])
            boxes = sorted((t for t in boxes if t[1] - t[0] <= tall and t[3] - t[2] <= wide), key=lambda t: t[2])
            one = []
            for t in boxes:                             # dois brancos do mesmo olho, um de cada lado da íris
                q = one[-1] if one else None
                if q and t[3] - q[2] <= wide and max(q[1], t[1]) - min(q[0], t[0]) <= tall:
                    one[-1] = [min(q[0], t[0]), max(q[1], t[1]), q[2], t[3], q[4] + t[4]]
                else:
                    one.append(t)
            for t in one:                               # a íris encosta no branco: cresce até a pele, sem passar do tamanho de um olho
                a, b, c, e, _ = t
                for side in (1, -1):
                    while e - c < wide:
                        x = e if side > 0 else c - 1
                        if not (0 <= x < other.shape[1]) or other[a:b, x].mean() < 0.6 or not skin[a:b, max(0, x - 2):x + 3].any():
                            break
                        c, e = (c, e + 1) if side > 0 else (c - 1, e)
                t[2:4] = c, e
            one = [t for t in one if t[3] - t[2] >= 2 or p.cell < 64]
            if want == 1 and one:
                one = [max(one, key=lambda t: (t[4], t[2]))]
            elif want == 2 and len(one) > 2:
                one = sorted(sorted(one, key=lambda t: -t[4])[:2], key=lambda t: t[2])
            elif want == 2 and len(one) == 1:           # na diagonal, o olho de longe pode não ter branco à vista
                a, b, c, e = one[0][:4]
                full = np.nonzero(other[a:b].mean(0) >= 0.6)[0]
                best = None
                for run in np.split(full, np.nonzero(np.diff(full) > 1)[0] + 1):
                    if len(run) and run[0] > e and run[0] - e <= max(4, span * 0.55) and skin[a:b, e:run[0]].any():
                        best = run
                        break
                if best is not None:
                    one.append([a, b, int(best[0]), int(best[0]) + min(len(best), e - c), 0])
            one = [tuple(t[:4]) for t in one]
            if good(one):
                eyes = one
        eyes = eyes or kept
        if p.cell >= 128:                               # o cílio, escuro, em cima do branco e da íris
            taller = []
            for a, b, c, e in eyes:
                top = a
                while a - top < 2 and b - top < tall and (lum[top - 1, c:e] < 100).mean() >= 0.5:
                    top -= 1
                taller.append((top, b, c, e))
            eyes = taller
        if p.cell >= 128 and len(eyes) == 2:
            a, b = min(t[0] for t in eyes), max(t[1] for t in eyes)
            eyes = [(a, b, c, e) for _, _, c, e in eyes] if b - a <= tall + 1 else eyes
        white = none.copy()
        claro = _lum(np.median(p.rgb[p.skin], 0)) + 8 if p.cell <= 48 and p.skin.any() else None
        for a, b, c, e in eyes:
            white[a:b, c:e] = pale[a:b, c:e]
            if claro and e - c >= 2:                    # em 48 px o branco sai creme, quase pele: vale o bloco mais claro que ela, ao lado da íris
                white[a:b, c:e] |= lum[a:b, c:e] > claro
            if p.cell >= 128 and p.d == "SE" and white[a:b, c].any():       # o branco fica de um lado da íris, igual nos dois olhos
                white[a:b, c + 1:e] = False
                white[max(a + 1, b - 2):b, c] = True
        return eyes or None, white


def cores_da_folha(pecs):
    """A cor lisa de cada peça, a mesma nas 4 poses: a que mais aparece nela, clareada para o xadrez aparecer. Uma cor quase igual
    aos cinzas do boneco (aço, jeans claro) fica mais viva, para não se confundir com o rosto dele."""
    out = {}
    for name in range(max(len(q.cols) for q in pecs)):
        px = [q.p.rgb[(q.lab == name) & (_lum(q.p.rgb) > 40)] for q in pecs if name < len(q.cols)]
        px = np.concatenate(px) if px else np.zeros((0, 3))
        base = next((q.cols[name] for q in pecs if name < len(q.cols)))
        c = np.median(px, 0) if len(px) >= 4 else np.asarray(base, float)
        light = float(_lum(np.asarray(c, float)))
        span = float(c.max() - c.min())
        near = span < 60 and any(np.abs(c - np.array(g)).sum() < 95 for g in CINZAS)
        if light < 76:                                  # escuro: só clareia até o xadrez aparecer
            c = c + (255 - c) * (76 - light) / (255 - light)
        elif near and span >= 12:                       # aço, jeans claro: o tom da ficha, mais vivo
            c = np.asarray(base, float)
            c = np.clip(c.mean() + (c - c.mean()) * 62 / max(12.0, float(c.max() - c.min())), 0, 250)
        elif near:                                      # cinza e branco sem cor: longe dos três cinzas do boneco
            c = np.full(3, 246.0) if light > 185 else np.full(3, 126.0)
        out[name] = tuple(int(k) for k in c)
    return out


# ------------------------------------------------------------------------------------------------ o boneco por partes
def _geo(cost, seeds):
    """Distância de cada bloco às sementes, andando de lado e de canto; cost: o preço de entrar no bloco (inf = não entra)."""
    d = np.full(cost.shape, np.inf)
    heap = []
    for y, x in seeds:
        d[y, x] = 0
        heap.append((0.0, int(y), int(x)))
    heapq.heapify(heap)
    H, W = cost.shape
    while heap:
        v, y, x = heapq.heappop(heap)
        if v > d[y, x]:
            continue
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and np.isfinite(cost[ny, nx]):
                n = v + cost[ny, nx] * (1.41 if dy and dx else 1)
                if n < d[ny, nx]:
                    d[ny, nx] = n
                    heapq.heappush(heap, (n, ny, nx))
    return d


# De lado, o braço de cá, o tronco e a coxa do boneco são uma mancha só, e a mão some nela. O cotovelo e a ponta da mão de cada quadro vão
# escritos aqui, (linha, coluna), lidos dos quadros de studio_64; em 48 px a pose é a mesma, e as contas saem do pescoço e do meio da cabeça.
JUNTAS = {"run": [((35, 26.5), (41, 30.0)), ((36, 28.0), (42, 32.0)), ((37, 31.5), (39, 38.5)), ((34.5, 34.5), (34.5, 43.5)),
                  ((35, 36.5), (33, 45.5)), ((36, 34.5), (36.5, 43.5)), ((37, 31.5), (39, 38.5)), ((35, 27.5), (40.5, 31.0))],
          "walk": [((36, 30.5), (43, 31.0)), ((36.5, 31.0), (43, 32.0)), ((36, 31.5), (42, 34.0)), ((35, 33.0), (40, 38.5)),
                   ((35, 33.5), (40, 40.5)), ((36, 33.0), (41.5, 39.5)), ((36, 31.5), (42, 34.5)), ((35.5, 31.0), (42, 31.5))],
          "idle": [((35, 32), (42, 35))] * 4 + [((34, 32), (41, 35))] + [((35, 32), (42, 35))] * 3}
ALTO = {64: 44, 48: 32}         # as linhas que dizem de que quadro são: da cabeça ao joelho


def juntas_do_lado(arch, view):
    """{quadro: (cotovelo, ponta da mão)} dos quadros de lado, nas 3 animações."""
    cell = F.fmt(arch)["cell"]
    if cell not in ALTO:
        return {}
    out, ver = {}, lambda a, cycle: (F.walk2_frames if cycle == "walk" and a in F.LAYOUT else lambda a, v, d: F.atlas_frames(a, v, cycle, d))(a, F.card_view(view, "E"), "E")
    for cycle, at in JUNTAS.items():
        for q, big, js in zip(ver(arch, cycle), ver("studio_64", cycle), at):
            if cell != 64:
                b, g = Boneco(q, cell), Boneco(big, 64)
                s = (b.low - b.neck) / (g.low - g.neck)
                js = tuple((b.neck + (y - g.neck) * s, b.mid + (x - g.mid) * s) for y, x in js)
            out[q[:ALTO[cell]].tobytes()] = js
    return out


class Boneco:
    """As partes de um quadro do boneco cinza: cabeça, pernas e braços, com a distância de cada bloco à ponta do pé ou da mão."""

    def __init__(self, q, cell):
        self.q, self.cell = q, cell
        self.head, self.top, self.mid = R._cabeca(q, cell)
        ys = np.nonzero((q > 0).any(1))[0]
        self.low, h = int(ys[-1]), int(np.ptp(ys)) + 1
        self.neck = int(np.nonzero(self.head.any(1))[0][-1]) + 1
        self.hip = self.neck + int((self.low - self.neck) * 0.50)
        self.legs, self.arms = {}, {}
        for tone in (R.CLARO, R.ESCURO):
            g, sizes = R._manchas((q == tone) & ~self.head, diag=False)
            leg, arm = np.zeros(q.shape, bool), np.zeros(q.shape, bool)
            at = lambda part: self.neck + (self.low - self.neck) * part
            alto = any(n >= cell // 6 and np.nonzero((g == i).any(1))[0][0] < at(0.2) for i, n in enumerate(sizes, 1))     # o braço deste lado já apareceu
            for i, n in enumerate(sizes, 1):
                m = g == i
                yy = np.nonzero(m.any(1))[0]
                if (cell >= 128 or alto) and yy[0] >= at(0.33):
                    leg |= m                    # um pedaço da coxa que aparece entre o braço e o corpo
                elif yy[-1] < at(0.70) and yy[0] < at(0.38):
                    arm |= m
                elif yy[0] >= at(0.22):
                    leg |= m
                else:                           # o braço, o tronco e a perna numa mancha só: a perna são as colunas dela, do quadril para baixo
                    down = m.copy()
                    down[:int(at(0.72))] = False
                    x = np.nonzero(down.any(0))[0]
                    one = m.copy()
                    one[:int(at(0.46))] = False
                    one[:, :max(0, x[0] - 1)] = one[:, x[-1] + 2:] = False
                    leg |= one
                    arm |= m & ~one
            if cell <= 48 and not leg.any() and arm.any() and np.nonzero(arm.any(1))[0][-1] >= at(0.55):      # de costas, a perna levantada encosta na mão
                leg = arm & (np.mgrid[:q.shape[0], :q.shape[1]][0] >= at(0.5))
                arm &= ~leg
            self.legs[tone] = self._ponta(leg, "pé")
            self.arms[tone] = self._ponta(arm, "mão")

    def _ponta(self, m, what):
        """(máscara, distância à ponta): a ponta é o bloco mais longe do quadril (perna) ou do pescoço (braço)."""
        if m.sum() < 3:
            return m, np.full(m.shape, np.inf)
        cost = np.where(m, 1.0, np.where(self.q == R.LINHA, 3.0, np.where(self.q > 0, 2.0, np.inf)))
        if what == "pé":
            y = int(np.nonzero(m.any(1))[0][0])
            seeds = [(y, x) for x in np.nonzero(m[y])[0]]
        else:
            seeds = [(self.neck + 1, int(round(self.mid)))]
            cost[seeds[0]] = 1.0
        d = _geo(cost, seeds)
        d[~m] = -1
        d[~np.isfinite(d)] = -1
        tip = np.unravel_index(int(np.argmax(d)), d.shape)
        only = np.where(m, 1.0, np.where(self.q == R.LINHA, 3.0, np.inf))
        return m, np.where(m, _geo(only, [tip]), np.inf)


def _alturas(lab, cols, sole, up):
    """A peça de cada linha, da sola (ou da ponta da mão) para cima, nas colunas cols da folha: [peça ou None]."""
    out = []
    for y in range(sole, max(-1, sole - up), -1):
        got = lab[y, cols]
        got = got[(got >= 0) | (got == PELE)]
        out.append(int(np.bincount(got + 2).argmax()) - 2 if len(got) else None)
    return out


def _regua_do_membro(b, limb):
    """Para um membro do boneco parado: a distância à ponta em cada altura (em blocos acima da ponta)."""
    m, t = limb
    ys = np.nonzero(m.any(1))[0]
    out = []
    for y in range(int(ys[-1]), int(ys[0]) - 1, -1):
        d = t[y][m[y] & np.isfinite(t[y])] if m[y].any() else []
        out.append(max(float(np.median(d)), out[-1] if out else 0) if len(d) else (out[-1] if out else 0))
    return out


def _corta(seq, least):
    """A sequência de peças por distância em trechos sem saltos: [(peça, fim)]. Um trecho curto demais some no vizinho."""
    runs = []
    for i, v in enumerate(seq):
        if v is None and runs:
            v = runs[-1][0]
        if runs and runs[-1][0] == v:
            runs[-1][1] = i + 1
        else:
            runs.append([v, i + 1])
    out, last = [], 0
    for v, end in runs:
        if out and (end - last < least or out[-1][0] == v):
            out[-1][1] = end
        elif v is not None:
            out.append([v, end])
        last = end
    return [(v, e) for v, e in out]


def _move(m, dy, dx, fill=0):
    """A matriz deslocada, sem dar a volta."""
    out = np.full(m.shape, fill, m.dtype)
    H, W = m.shape
    ys, xs = np.mgrid[max(0, -dy):min(H, H - dy), max(0, -dx):min(W, W - dx)]
    out[ys + dy, xs + dx] = m[ys, xs]
    return out


class Roupa:
    """O que o personagem veste, medido na pose parada em cima do boneco parado, para vestir cada quadro."""

    def __init__(self, pec, idle, tints, medidas):
        """pec: as peças da pose desta direção; tints: a cor de cada uma; medidas: o que medidas_da_frente achou."""
        p, cell = pec.p, pec.cell
        self.pec, self.cell, self.tints = pec, cell, tints
        self.reto = p.d in ("S", "N")
        self.b = b = Boneco(idle, cell)
        dy, dx = R._encaixe(p, idle)
        c = idle.shape[0]
        lab, eye = np.full((c, c), NADA), np.zeros((c, c), int)
        ys, xs = np.nonzero(p.m)
        ok = (ys + dy >= 0) & (ys + dy < c) & (xs + dx >= 0) & (xs + dx < c)
        lab[ys[ok] + dy, xs[ok] + dx] = pec.lab[ys[ok], xs[ok]]
        for a, e, l, r in pec.eyes or ():
            eye[a + dy:e + dy, l + dx:r + dx] = R.LINHA
        self.iris = None
        if pec.eyes:                                    # com a pupila toda preta, o Gemini puxa a íris para o roxo do contorno
            cor = lambda px: _colorido(px, _pele(p)) & ~_do_cabelo(px, self)
            tons = _tom_do_olho(np.concatenate(_blocos_dos_olhos(self)), _pele(p), True)
            for a, e, l, r in pec.eyes if tons else ():
                self.iris = tuple(int(x) for x in (tons[0] + tons[1]) / 2)
                box = np.zeros(p.m.shape, bool)
                box[a:e, l:r] = cor(p.rgb[a:e, l:r].astype(float))
                iy, ix = np.nonzero(box)
                eye[iy + dy, ix + dx] = IRIS
        wy, wx = np.nonzero(pec.white)
        eye[wy + dy, wx + dx] = BRANCO
        self.lab, self.eye = lab, eye
        Y = np.mgrid[:c, :c][0]
        inside = idle > 0
        neck, hip = b.neck, b.hip
        # a cabeça inteira e o cabelo que desce dela
        self.cabeca = np.where(Y < neck, lab, NADA)
        hair = np.isin(lab, pec.hair)
        g, _ = R._manchas(hair | (hair & (Y < neck)))
        tops = set(np.unique(g[(Y < neck + 1) & hair])) - {0}
        fall = np.isin(g, list(tops)) & (Y >= neck)
        if p.d == "N" and fall.any():                   # de costas, o friso dourado da ombreira e a sombra ao lado da mecha não são cabelo
            x = np.nonzero(fall[neck:neck + max(2, cell // 32)].any(0))[0]
            if len(x):
                fall[:, :x[0]] = fall[:, x[-1] + 1:] = False
        near = R.cresce8(fall) & (lab == RISCO) & (Y >= neck)
        self.mecha = np.where(fall, lab, np.where(near & ~inside, RISCO, NADA))
        self.solta = (self.mecha != NADA) & ~R.CB_erode(inside)          # cai por trás ou por fora do corpo
        self.queda = int(np.nonzero(fall.any(1))[0][-1]) - neck + 1 if fall.any() else 0
        # a luva e as peças da perna, medidas de frente em altura, viram distância à ponta da mão e do pé deste boneco
        self.reach = (hip - neck) * 1.15
        self.braco = np.zeros((c, c), bool)
        self.manga = []
        arm = max(b.arms.values(), key=lambda l: l[0].sum())
        for m, t in b.arms.values():
            self.braco |= m & (t < self.reach * 0.75)
        far = lambda rule, h: rule[min(len(rule) - 1, max(0, h - 1))] + 0.7 if rule else h + 1.0
        rule = _regua_do_membro(b, arm) if arm[0].any() else []
        self.manga = [(v, min(far(rule, h), h + 1.0) if v == PELE and cell == 32 else far(rule, h)) for v, h in medidas["manga"]]
        if self.reto:                                   # de frente e de costas o braço cai reto: a altura na folha já é a distância à mão
            self.manga = [(v, h + 0.7) for v, h in medidas["manga"]]
        self.faixas, self.comprido = [(v, h - 0.7 if i + 1 < len(medidas["manga"]) and i % 2 == 0 else h + 0.7) for i, (v, h) in enumerate(medidas["manga"])], medidas.get("braco")      # em 128, da ponta da mão à ombreira
        leg = max(b.legs.values(), key=lambda l: l[0].sum())
        rule = _regua_do_membro(b, leg) if leg[0].any() else []
        self.perna = [(v, far(rule, h)) for v, h in medidas["perna"]]
        self.fundo = medidas["fundo"]
        # a saia, o avental ou o casaco que cobre o alto das pernas
        self.saia, self.nome_saia = np.full((c, c), NADA), None
        best, k = None, medidas["saia"]
        belt = hip + 1
        seen = np.zeros((c, c), bool)                   # o que dela aparece de verdade, também do outro lado da mão
        if k is not None:
            seen[ys[ok] + dy, xs[ok] + dx] = pec.raw[ys[ok], xs[ok]] == k
            seen &= (Y >= neck) & (_viz(seen) >= 1)
            lado = cell == 64 and p.d == "E"            # de lado em 64, a mão parte a saia em duas, e o cinto é onde a parte da frente começa
            top = np.nonzero((R._maior(seen) if seen.any() and not lado else seen).sum(1) >= 3)[0]       # a manga da mesma cor não é o cinto
            if len(top):
                belt = int(top[0])
                if belt < neck + (hip - neck) * 0.5:    # um vestido ou avental que sobe pelo peito: em cima do quadril anda com o tronco
                    belt = hip - 1
        if k is not None and cell == 48 and p.d == "E" and seen.any():       # em 48, a mão tapa quase toda a saia: ela vai de um lado ao outro do corpo
            rows = np.nonzero(seen.any(1))[0]
            rows = rows[rows >= hip - 2]
            for y in range(rows[0], rows[-1] + 1) if len(rows) else ():
                x = np.nonzero((lab[y] != NADA) & (lab[y] != RISCO))[0]
                if len(x):
                    seen[y, x[0]:x[-1] + 1], lab[y, x[0]:x[-1] + 1], belt = True, k, min(belt, int(rows[0]))
        low = Y >= belt
        if k is not None and ((lab == k) & low).sum() >= cell // 3:
            word = re.search(SAIA, pec.names[k].lower())
            best = (0, k, word[1] if word else "skirt")
        if best:
            m = self._saia(seen & low, (lab == k) & low, b.mid, cell // 16 if self.reto else 1)
            border = R.cresce(m) & (lab == RISCO) & low
            self.saia = np.where(m, best[1], np.where(border, RISCO, NADA))
            self.nome_saia = best[2]
            self.barra = int(np.nonzero(m.any(1))[0][-1])
            thigh = (b.legs[R.CLARO][0] | b.legs[R.ESCURO][0]) & (Y >= np.nonzero(m.any(1))[0][0]) & (Y < self.barra)
            self.cobre = (thigh & m).sum() >= 0.8 * thigh.sum()     # uma saia fechada, e não um avental: a coxa nunca aparece do lado dela
        # a armadura ou a roupa de cima: do pescoço ao quadril, sem os braços
        chest = (Y >= neck) & (Y <= hip) & (lab >= 0) & ~hair & ~self.braco & (Y < max(min(belt, hip + 1), neck + 3))
        g, sizes = R._manchas(chest)                    # pontas soltas do braço de trás não são tronco
        chest &= np.isin(g, [n for n in np.unique(g[g > 0]) if (g == n).sum() >= cell // 5])
        if chest.any():                                 # a ombreira desce por cima do alto do braço até onde a folha a mostra
            top = np.bincount(lab[chest]).argmax()
            ombro = (lab == top) & (Y >= neck) & (Y < neck + cell // 6) & (idle == R.CLARO)
            g, _ = R._manchas(ombro | chest)
            chest |= ombro & np.isin(g, np.unique(g[chest]))
        self.juntas, self.manga_de_lado = {}, medidas["manga"][-2][1] + 1.0 if len(medidas["manga"]) > 2 else medidas["manga"][-1][1] + 1.0 if cell == 48 and medidas["manga"] else 13.0
        self.longe = chest & (idle == R.ESCURO)          # a ombreira do lado de trás
        self.ombreira = self._ombreira(ys, xs, dy, dx, ok, neck, lab)
        if cell == 64 and len(medidas["manga"]) < 3 or cell == 48 and len(medidas["manga"]) < 2:    # sem uma manga de outra cor embaixo, é a roupa, e não uma ombreira
            self.ombreira = None
        chest, lab = self._tronco(chest, lab, inside)
        rim = R.cresce(chest) & (lab == RISCO) & ~inside & (Y >= neck) & (Y <= hip)
        self.peito = np.where(chest, lab, np.where(rim, RISCO, NADA))
        if cell in ALTO and self.ombreira is not None:    # atrás do braço da pose parada, a manga e a luva não são tronco
            self.peito[np.isin(self.peito, [v for v, _ in medidas["manga"]])] = medidas["fundo"]
        if self.reto and chest.any():                   # de frente e de costas, as mãos da folha comem os lados do tronco: ele vai cheio até o cinto
            top = np.nonzero((self.saia >= 0).any(1))[0]
            fim = int(top[0]) if len(top) else hip + 1
            self.peito[fim:] = NADA
            meio = [y for y in range(neck + cell // 8, fim) if chest[y].any()]
            if meio:
                x = np.nonzero(chest[meio[0]:fim].any(0))[0]
                box = np.zeros((c, c), bool)
                box[meio[0]:fim, x[0]:x[-1] + 1] = True
                box &= inside & (np.abs(np.mgrid[:c, :c][1] - b.mid) < cell * 0.14) & (self.peito < 0)
                self.peito[box] = medidas["fundo"] if medidas["fundo"] is not None else np.bincount(lab[chest]).argmax()
        if self.reto and medidas["fundo"] is not None:   # o marrom da bota, no ombro, é a sombra do cabelo
            self.peito[np.isin(self.peito, [v for v, _ in medidas["perna"] if v is not None and v >= 0 and v != medidas["fundo"]])] = medidas["fundo"]
            leg = [v for v, _ in medidas["perna"] if v is not None and v >= 0 and v not in pec.hair]
            self.cabeca[np.isin(self.cabeca, leg) & (Y >= neck - cell // 8)] = pec.hair[0] if pec.hair else medidas["fundo"]
            # a linha do queixo do boneco com a do pescoço dele parecia uma boca: o rosto encosta na gola, sem linha
            gola = (p.d == "S") & (Y >= neck) & (Y <= neck + cell // 8) & (np.abs(np.mgrid[:c, :c][1] - b.mid) < cell * 0.12) & (self.peito < 0) & (idle > 0)
            self.peito[gola] = medidas["fundo"]
            self.peito[gola & (Y == neck) & (np.abs(np.mgrid[:c, :c][1] - b.mid) < cell * 0.08)] = PELE      # a ponta do queixo
        self.hip_x = self._quadril(idle)
        self.faixa_reta = [(v, h - 0.7 if i + 1 < len(medidas["manga"]) and i % 2 == 0 else h + 0.7) for i, (v, h) in enumerate(medidas["manga"])]
        self.alto_braco = {}
        if self.reto:
            for tone in (R.CLARO, R.ESCURO):
                got = self._braco_reto(idle, b, tone)
                if got:
                    self.alto_braco[tone] = got[3]

    @staticmethod
    def _saia(seen, lab, mid, alto=1):
        """A área cheia da saia, do cinto à barra: abre em linha reta do cinto até a parte mais larga, e a mão na frente não faz buraco."""
        m = np.zeros(seen.shape, bool)
        rows = [int(y) for y in np.nonzero(seen.sum(1) >= 3)[0]]
        if not rows:
            return lab
        ends = {y: np.nonzero(seen[y])[0][[0, -1]] for y in rows}
        y0, y1 = rows[0], rows[-1]
        a, e = ends[y0]                                 # no cinto, a mão pode tapar um lado: ele vai tão longe do meio quanto o outro
        far = max(max(mid - ends[y][0], ends[y][1] - mid) for y in rows[:alto])          # de frente, as mãos tapam os dois lados do cinto
        wide = min(t[0] for t in ends.values()), max(t[1] for t in ends.values())
        ends[y0] = np.array([max(min(a, int(round(mid - far))), wide[0]), min(max(e, int(round(mid + far))), wide[1])])
        for side, best in ((0, min), (1, max)):
            wide = best(t[side] for t in ends.values())
            at = [y for y in rows if abs(ends[y][side] - wide) <= 1]
            for y in range(y0, y1 + 1):
                if y <= at[0]:
                    x = ends[y0][side] + (wide - ends[y0][side]) * (y - y0) / max(1, at[0] - y0)
                elif y <= at[-1]:
                    x = wide
                else:
                    x = ends[min(rows, key=lambda r: abs(r - y))][side]
                x = int(round(x))
                if side == 0:
                    m[y, x:] = True
                else:
                    m[y, x + 1:] = False
        return m

    def _ombreira(self, ys, xs, dy, dx, ok, neck, lab):
        """Em 128, e de lado em 64, a ombreira do lado de cá como a folha a mostra: uma peça com contorno próprio. (máscara, peça) ou None."""
        cell, pec = self.cell, self.pec
        if cell in ALTO and pec.p.d == "E":
            raw = np.full(lab.shape, NADA)
            raw[ys[ok] + dy, xs[ok] + dx] = pec.raw[ys[ok], xs[ok]]
            row = np.mgrid[:cell, :cell][0]
            best = None
            for v in [v for v in np.unique(raw) if v >= 0 and v not in pec.hair]:
                g, sizes = R._manchas((raw == v) & (row >= neck) & (row < neck + 10 * cell // 64), diag=False)
                for i, n in enumerate(sizes, 1):
                    y, x = np.nonzero(g == i)
                    if 16 * cell // 64 <= n <= 60 and abs(x.mean() - self.b.mid) <= 4 and 4 <= np.ptp(y) + 1 <= 9 and 4 <= np.ptp(x) + 1 <= 9 and (best is None or n > best[0]):
                        best = n, g == i, int(v)
            return (best[1] | (_viz(best[1]) >= 5), best[2]) if best else None
        if cell < 128 or self.reto:
            return None
        raw = np.full(lab.shape, NADA)
        raw[ys[ok] + dy, xs[ok] + dx] = pec.raw[ys[ok], xs[ok]]
        best = None
        for v in [v for v in np.unique(raw) if v >= 0 and v not in pec.hair]:
            flat = (raw == v) & (np.mgrid[:cell, :cell][0] >= neck - 2) & (np.mgrid[:cell, :cell][0] < neck + cell // 7)
            g, sizes = R._manchas(R.CB_erode(flat), diag=False)         # um bloco de ligação não junta a ombreira com o peito
            for i, n in enumerate(sizes, 1):
                m = R.cresce(g == i) & flat
                y, x = np.nonzero(m)
                if 24 <= len(y) <= 110 and x.mean() < self.b.mid and np.ptp(y) >= 5 and np.ptp(x) <= cell // 8 and (best is None or len(y) > best[0]):
                    best = len(y), m, int(v)
        if not best:
            return None
        m = best[1]
        for _ in range(2):                              # os brilhos e riscos de dentro dela
            m = m | (_viz(m) >= 5)
        return m, best[2]

    def _braco_reto(self, q, b, tone):
        """De frente e de costas: (o braço, a altura de cada bloco acima da ponta da mão, a linha de dentro dele), ou None. O braço cai ao lado do
        tronco: vai do contorno de fora até a primeira linha do boneco; onde o boneco não a tem, tem a largura das linhas vizinhas."""
        cell = self.cell
        fig = (q > 0) & ~b.head
        rows, cols = np.mgrid[:cell, :cell]
        side = np.sign(cols[b.arms[tone][0]] - b.mid)[np.abs(cols[b.arms[tone][0]] - b.mid) >= cell * 0.08]
        if len(side) < 3:
            return None
        side = 1 if side.sum() > 0 else -1
        at = {}
        for y in range(b.neck - cell // 10, min(cell, b.hip + int((b.low - b.hip) * 0.4))):
            x = np.nonzero(fig[y])[0]
            x = x[(x - b.mid) * side > 0]
            if len(x):
                out = int(x[-1] if side > 0 else x[0])
                run = [out - side * k for k in range(1, cell // 7 + 1)]
                if any(q[y, k] == tone for k in run[:2]):
                    at[y] = out, next((i for i, k in enumerate(run) if i > 1 and q[y, k] == R.LINHA), None)
        if not at:
            return None
        far = max((o - b.mid) * side for o, _ in at.values())
        ys = [y for y in sorted(at) if far - (at[y][0] - b.mid) * side <= max(1, cell // 40)]
        ys = [y for y in ys if all(k in ys for k in range(y, ys[len(ys) // 2] + 1)) and all(k in ys for k in range(ys[len(ys) // 2], y + 1))]
        wide = [at[y][1] for y in ys if at[y][1] is not None]
        if len(ys) < 3 or not wide:
            return None
        wide = int(round(np.median(wide)))
        arm, line = np.zeros(q.shape, bool), np.zeros(q.shape, bool)
        for y in ys:
            out, w = at[y]
            w = w if w is not None and w - wide <= max(1, cell // 32) else wide
            for k in range(1, w + 1):
                arm[y, out - side * k] = q[y, out - side * k] in (tone, R.LINHA)
        y = ys[-1] + 1                                  # a ponta arredondada da mão, até o contorno
        fora = lambda y: np.nonzero(arm[y])[0][::-side][:2]           # onde o contorno de baixo da mão cobre a beirada, o que segue é a coxa
        while y < cell and arm[y - 1].any() and (q[y, fora(y - 1)] == tone).any() and y - ys[-1] <= max(1, cell // 32):
            arm[y] = arm[y - 1] & (q[y] == tone)
            y += 1
        arm &= ~b.head
        tall = np.nonzero(arm.any(1))[0]
        if len(tall) < 3:
            return None
        ref = tall[0] + int(0.6 * len(tall))            # perto da mão, o que entra para dentro mais que o braço de cima é a coxa, da mesma cor
        x = np.nonzero(arm[ref])[0]
        dentro = (int(x[-1]) if side < 0 else int(x[0])) - side * max(1, cell // 64) if len(x) else b.mid
        arm[ref:][(cols[ref:] - dentro) * side < 0] = False
        for y in range(tall[0] + max(2, cell // 12), tall[-1] + 1):
            x = np.nonzero(arm[y])[0]
            if len(x):
                line[y, (x[-1] if side < 0 else x[0]) - side] = True
        tall = np.nonzero(arm.any(1))[0]
        return arm, tall[-1] - rows + 0.5, line & ~arm & ~b.head, len(tall)

    def _braco_de_ca(self, q, b, dy, dx):
        """Em 128, na diagonal e de lado: (máscara do braço de cá, distância de cada bloco à ponta da mão, pelo eixo do braço). O boneco tem o
        braço e o tronco na mesma mancha; o eixo vai da mão ao cotovelo e do cotovelo à ombreira."""
        if self.cell in ALTO and not self.reto:
            at = self.juntas.get(q[:ALTO[self.cell]].tobytes())
            if at is None:
                return None
            E, T = (np.array(k, float) for k in at)
            cap = _move(self.ombreira[0], dy, dx, False) if self.ombreira else np.zeros(q.shape, bool)
            S = np.argwhere(cap).mean(0) if cap.any() else np.array([b.neck + 5.5 * self.cell / 64, b.mid - 0.5])
            yx = np.stack(np.mgrid[:q.shape[0], :q.shape[1]], -1).astype(float)
            best, along, start = np.full(q.shape, np.inf), np.zeros(q.shape), 0.0
            for a, e in ((T, E), (E, S)):
                d = e - a
                n = float(np.hypot(*d)) or 1.0
                k = np.clip(((yx - a) @ d) / (n * n), 0, 1)
                far = np.hypot(*np.moveaxis(yx - (a + k[..., None] * d), -1, 0))
                near = far < best
                best, along = np.where(near, far, best), np.where(near, start + k * n, along)
                start += n
            arm = (best <= {64: 2.9, 48: 2.3}[self.cell]) & ~b.head
            out = arm & ~R.cresce(cap)
            return arm, along * self.manga_de_lado / max(4.0, float(along[out].max())) if out.any() else along
        if self.ombreira is None:
            return None
        m, t = b.arms[R.CLARO]
        if m.sum() < 20:
            return None
        near = np.argwhere(m & (t >= 10) & (t < 15))    # o cotovelo fica atrás: na diagonal e de lado, à esquerda
        if len(near) < 6:
            return None
        E = near[near[:, 1] <= near[:, 1].min() + 5].mean(0)
        T = np.argwhere(m & (t <= 1.5)).mean(0)
        S = np.argwhere(self.ombreira[0]).mean(0) + [dy, dx]
        yx = np.stack(np.mgrid[:q.shape[0], :q.shape[1]], -1).astype(float)
        best, along, start = np.full(q.shape, np.inf), np.zeros(q.shape), 0.0
        for a, e in ((T, E), (E, S)):
            d = e - a
            n = float(np.hypot(*d)) or 1.0
            k = np.clip(((yx - a) @ d) / (n * n), 0, 1)
            far = np.hypot(*np.moveaxis(yx - (a + k[..., None] * d), -1, 0))
            near = far < best
            best, along = np.where(near, far, best), np.where(near, start + k * n, along)
            start += n
        wide = max(2.6, (m & (t < 12)).sum() / 24.0 + 0.4)
        arm = (best <= wide) & (m | (q == R.MEIO) & ~b.head | (q == R.LINHA) & R.cresce(m))
        if self.comprido:                               # o braço do boneco à vista é mais curto ou mais longo que o da folha: as faixas vão junto
            out = arm & ~R.cresce(_move(self.ombreira[0], dy, dx, False))
            if out.any():
                along = along * self.comprido / max(4.0, float(along[out].max()))
        return arm, along

    @staticmethod
    def _tronco(chest, lab, inside):
        """O tronco cheio: onde o braço da pose parada o tapava, a borda vai em linha reta de um pedaço visto ao outro. Sem isso, quando o
        braço levanta sobra um vão ao lado do cinto, e o Gemini desenha nele uma peça solta."""
        rows = [int(y) for y in np.nonzero(chest.any(1))[0]]
        if len(rows) < 3:
            return chest, lab
        chest, lab = chest.copy(), lab.copy()
        ends = {y: np.nonzero(chest[y])[0][[0, -1]].astype(int) for y in rows}
        for side, sign in ((0, -1), (1, 1)):
            for y in rows:
                line = [(ends[a][side] * (b - y) + ends[b][side] * (y - a)) / (b - a) for a in rows for b in rows if a < y < b]
                x0 = ends[y][side]
                x1 = int(round(sign * max([sign * x0] + [sign * t for t in line])))
                for x in range(x0 + sign, x1 + sign, sign):
                    if inside[y, x]:
                        chest[y, x], lab[y, x] = True, lab[y, x0]
        return chest, lab

    def _quadril(self, q):
        """O meio do quadril, pelo cinza médio embaixo da cabeça; se um braço o tapa, None."""
        m = (q == R.MEIO) & ~Boneco(q, self.cell).head
        m[:self.b.neck] = False
        return float(np.nonzero(m)[1].mean()) if m.sum() >= self.cell // 6 else None

    def bota(self):
        """(peça, altura em blocos) do que calça o pé."""
        return self.perna[0] if self.perna else None

    def veste(self, q):
        """O quadro q vestido."""
        pec, cell = self.pec, self.cell
        b = Boneco(q, cell)
        dy = b.top - self.b.top
        dx = int(np.floor(b.mid - self.b.mid + 0.5))
        o = q.copy()
        code = lambda v, dark=False: (PRIMEIRA + 2 * v + int(dark)) if v is not None and v >= 0 and self.tints.get(v) else None
        # sem a cabeça do boneco
        o[b.head] = R.VAZIO
        body = (o > 0) & (o != R.LINHA)
        o[(o == R.LINHA) & ~R.cresce(body)] = R.VAZIO
        o[R.cresce(body) & (o == R.VAZIO)] = R.LINHA
        anel = None
        frente = np.zeros(q.shape, bool)                # a mão e o antebraço, que passam na frente da roupa
        retas = np.zeros(q.shape, bool)                 # a linha entre o braço e o tronco, de frente e de costas
        for tone, (m, t) in b.legs.items():
            last = -1
            for n, (v, end) in enumerate(self.perna):
                k = code(v, tone == R.ESCURO)
                if k:                                   # a última peça vai até o quadril
                    o[m & (t > last) & ((t <= end) | (n == len(self.perna) - 1))] = k
                last = end
        for tone, (m, t) in b.arms.items():
            if m.sum() < 3:
                continue
            reto = self._braco_reto(q, b, tone) if self.reto and self.alto_braco.get(tone) else None
            if reto:
                arm, t, risco, tall = reto
                o[m & ~arm] = code(self.fundo) or o[m & ~arm]
                o[risco] = R.LINHA
                m, t = arm, t * self.alto_braco[tone] / tall         # um braço dobrado aparece mais curto: as faixas encolhem com ele
                last = -1
                for v, end in self.faixa_reta + [(self.fundo, np.inf)]:
                    o[m & (t > last) & (t <= end)] = code(v, tone == R.ESCURO) or tone
                    last = end
                frente |= m
                retas |= risco
                continue
            if self.reto:                               # o tronco, da cor do braço claro, não é braço
                g, sizes = R._manchas(m, diag=False)
                cols = np.mgrid[:cell, :cell][1]
                lados = [i for i in range(1, len(sizes) + 1) if abs(cols[g == i].mean() - b.mid) >= cell * 0.1]
                if lados and sum(sizes[i - 1] for i in lados) >= cell // 8:
                    solto = np.isin(g, lados) & (np.abs(cols - b.mid) >= cell * 0.1)
                    resto = m & ~solto                  # o tronco e, em 128, o pedaço do quadril que encosta na mão escura
                    o[resto] = code(self.fundo, tone == R.ESCURO) or o[resto]
                    baixo = resto & (np.mgrid[:cell, :cell][0] > b.hip)
                    if tone == R.ESCURO and self.perna:
                        o[baixo] = code(self.perna[-1][0], True) or o[baixo]
                    m = solto
            fore = m if self.reto else m & (t < self.reach * 0.6)
            if self.reto:                               # de frente e de costas o braço fica ao lado do tronco, e não em cima dele
                fore &= np.abs(np.mgrid[:q.shape[0], :q.shape[1]][1] - b.mid) >= cell * 0.1
            if cell == 32 and self.nome_saia and not self.reto:         # em 32 px o antebraço inteiro taparia a saia de 3 linhas: só a mão passa na frente dela
                s = _move(self.saia, dy, dx, NADA) >= 0
                fore &= (t <= (self.manga[0][1] if self.manga else 2)) | (np.mgrid[:q.shape[0], :q.shape[1]][0] < np.nonzero(s.any(1))[0][0])
            own = self._braco_de_ca(q, b, dy, dx) if tone == R.CLARO else None
            if own:
                o[m] = code(self.fundo) or o[m]
                whole, (m, t) = m, own
                if cell in ALTO:                        # os riscos do braço do boneco, dentro do tronco e da coxa
                    whole = whole | m
                    dentro = (q == R.LINHA) & ~b.head & (_viz(q > 0) == 8) & ~R.cresce(b.arms[R.ESCURO][0]) & (np.mgrid[:cell, :cell][0] < b.hip + cell // 11)
                    o[dentro] = code(self.fundo) or R.CLARO
                fore, anel = m, R.cresce8(m) & ~m & (q > 0) & ~b.head
                g, sizes = R._manchas(whole & ~m & ~anel, diag=False)
                for i, n in enumerate(sizes, 1):        # a beirada do braço do boneco que ficou para fora do contorno novo
                    if n < cell // 6:
                        o[g == i] = R.VAZIO
                o[(q == R.LINHA) & ~anel & ~m & R.cresce8(R.cresce8(m)) & (o == R.LINHA) & ~R.cresce((o > 0) & (o != R.LINHA) & ~m)] = R.VAZIO
                o[anel] = R.LINHA
            if cell in ALTO and tone == R.ESCURO and self.juntas.get(q[:ALTO[cell]].tobytes()):        # a lasca do braço de lá que sobra atrás das costas
                m = m & (np.mgrid[:cell, :cell][1] > b.mid)
            frente |= fore if tone == R.CLARO else m
            last = -1
            de_la = cell in ALTO and tone == R.ESCURO and self.ombreira is not None and self.juntas.get(q[:ALTO[cell]].tobytes())
            for v, end in (self.faixas if own or de_la else self.manga) + [(self.fundo, np.inf)]:
                k = code(v, tone == R.ESCURO)
                if k:                                   # pele: fica o cinza do braço, que diz qual é o direito
                    o[m & (t > last) & (t <= end)] = k
                elif own:
                    o[m & (t > last) & (t <= end)] = tone
                last = end
        hips = (q == R.MEIO) & ~b.head
        if anel is not None:
            hips &= ~frente & ~anel
        k = code(self.fundo)
        if k:
            o[hips] = k
        luva = np.zeros(q.shape, bool)
        if cell == 48 and not self.reto and self.manga and self.manga[0][0] == self.fundo:      # a luva da cor da couraça some nela: ganha contorno
            m, t = b.arms[R.CLARO]
            if m.sum() >= 3:
                mao = m & (t <= self.manga[0][1])
                luva = R.cresce(mao) & ~mao & (q > 0) & ~b.head & ~(m & (t <= self.manga[-1][1]))
        frente_l = R.cresce(frente) & (q == R.LINHA)
        if anel is not None:
            frente_l |= anel
        frente_l |= retas
        fixed = frente | frente_l

        def poe(src, y, x, where):
            """Pinta as manchas de src, deslocadas, só onde where deixa."""
            s = _move(src, y, x, NADA)
            for v in np.unique(s):
                m = (s == v) & where
                if v == RISCO:
                    o[m & (o == R.VAZIO)] = R.LINHA
                elif v == PELE:
                    o[m] = R.MEIO
                elif v >= 0:
                    o[m] = code(v) or R.MEIO
        # a saia anda com o quadril
        if self.nome_saia:
            hx = self._quadril(q)
            sx = int(round(hx - self.hip_x)) if hx is not None and self.hip_x is not None else dx
            sx = max(dx - cell // 32, min(dx + cell // 32, sx))        # o braço na frente do quadril engana a medida dele
            s = _move(self.saia, dy, sx, NADA)
            under = R.cresce(s >= 0) & (s < 0) & (o > 0)
            poe(self.saia, dy, sx, ~fixed)
            low = int(np.nonzero((s >= 0).any(1))[0][-1])
            top = int(np.nonzero((s >= 0).any(1))[0][0])
            thigh = ((q == R.MEIO) & ~b.head) | b.legs[R.CLARO][0] | b.legs[R.ESCURO][0]
            k = code(int(self.saia.max()))
            for x in np.nonzero((s >= 0).any(0))[0]:    # a perna não aparece entre o cinto e a saia
                first = int(np.nonzero(s[:, x] >= 0)[0][0])
                gap = thigh[top:first, x] & ~fixed[top:first, x]
                o[top:first, x][gap] = k
            if self.cobre:                              # a perna que vai à frente leva a saia junto
                near = R.cresce(s >= 0)
                for _ in range(cell // 12):
                    near |= R.cresce(near)
                side = thigh & near & ~fixed
                side[:top] = side[low + 1:] = False
                o[side] = k
                for x in np.nonzero(side.any(0))[0]:
                    under[low + 1, x] |= thigh[low + 1, x]
                # entre as duas pernas a barra continua inteira: com um vão ali, o Gemini desenha um short
                for y in range(top, low + 1):
                    xs = np.nonzero((o[y] == k) & ~fixed[y])[0]
                    if len(xs) > 1:
                        row = np.zeros(o.shape[1], bool)
                        row[xs[0]:xs[-1] + 1] = True
                        row &= ~fixed[y] & (o[y] != k)
                        o[y][row] = k
                        if y == low:
                            under[y + 1] |= row
            hem = under & ~fixed
            hem[:low] = False                           # a linha da barra, onde a perna sai dela
            o[hem] = R.LINHA
            if cell >= 128:                             # um risco do boneco solto dentro da saia
                for _ in range(3):
                    mine = o == k
                    loose = (o == R.LINHA) & ~fixed & (_viz(mine) >= 5)
                    loose[:top] = loose[low:] = False
                    o[loose] = k
                if low + 1 < cell:
                    o[low, (o[low] == R.LINHA) & (o[low + 1] == R.LINHA) & (o[low - 1] == k) & ~fixed[low]] = k
        far = _move(self.longe, dy, dx, False)
        # a ombreira do braço que passa na frente fica inteira: só a mão e o antebraço a cobrem, e a linha do braço não a corta. Sem isso, o
        # Gemini encurta a ombreira nesse quadro, e ela pisca na animação.
        rows = np.mgrid[:q.shape[0], :q.shape[1]][0]
        cap = (rows < b.neck + cell // 6) & (np.mgrid[:q.shape[0], :q.shape[1]][1] < b.mid) & frente_l & ~frente if not self.reto and anel is None else False
        poe(self.peito, dy, dx, (~fixed | far | cap))
        if self.ombreira is not None and (cell >= 128 or anel is not None):      # por cima do alto do braço, com o contorno dela
            s = _move(self.ombreira[0], dy, dx, False)
            hand = b.arms[R.CLARO][0] & (b.arms[R.CLARO][1] < 12) if cell >= 128 else frente & ~R.cresce(s) if anel is not None else np.zeros(q.shape, bool)
            o[R.cresce(s) & ~s & (o > 0) & ~hand] = R.LINHA
            o[s & ~hand] = code(self.ombreira[1]) or R.CLARO
        poe(np.where(self.solta, self.mecha, NADA), dy, dx, (o == R.VAZIO) | (o == R.LINHA) & ~R.cresce((o > 0) & (o != R.LINHA) & (o < PRIMEIRA)))
        poe(np.where(self.solta, NADA, self.mecha), dy, dx, ~fixed | (np.mgrid[:q.shape[0], :q.shape[1]][0] < b.neck + cell // 8))
        if cell in ALTO and anel is not None and self.nome_saia and k:       # o que o braço do boneco tapava embaixo do cinto é saia, e não couraça
            rows = np.mgrid[:cell, :cell][0]
            resto = np.isin(o, [code(self.fundo), code(self.fundo, True)]) & (rows >= top) & ~frente & (np.mgrid[:cell, :cell][1] < b.mid + cell // 16)
            o[resto & (rows <= low)] = k
            o[resto & (rows > low)] = R.LINHA
        if cell in ALTO and anel is not None:             # de lado, só o braço de cá passa na frente do cabelo
            poe(self.mecha, dy, dx, ~frente & ~anel | (np.mgrid[:cell, :cell][1] < b.mid - cell // 21))
        # a cabeça por cima de tudo
        o[luva & (o > 0)] = R.LINHA
        h = _move(self.cabeca, dy, dx, NADA)
        for v in np.unique(h):
            m = h == v
            if v == RISCO:
                o[m] = R.LINHA
            elif v == PELE:
                o[m] = R.MEIO
            elif v >= 0:
                o[m] = code(v) or R.MEIO
        for y, x in zip(*np.nonzero(o >= PRIMEIRA)):    # um bloco sozinho no meio de outra peça vira ela
            around = [int(n) for n in (o[y - 1, x], o[y + 1, x], o[y, x - 1], o[y, x + 1])]
            if o[y, x] not in around and max(map(around.count, around)) >= 3 and max(around, key=around.count) >= PRIMEIRA:
                o[y, x] = max(around, key=around.count)
        e = _move(self.eye, dy, dx, 0)
        o[e > 0] = e[e > 0]
        # uma lasca de roupa solta na beirada, que o Gemini copia como um ponto claro
        for v in np.unique(o[o >= PRIMEIRA]):
            g, sizes = R._manchas((o == v) | (o == v + 1 - 2 * (v % 2)), diag=False)
            for i, n in enumerate(sizes, 1):
                m = g == i
                if n <= max(1, cell // 40) and (R.cresce(m) & ~m & ((o == R.LINHA) | (o == R.VAZIO))).sum() >= 2 and (R.cresce8(m) & (o == R.VAZIO)).any():
                    o[m] = R.VAZIO
        if cell == 32 or cell in ALTO and anel is not None:       # um ponto de contorno sozinho no meio da roupa
            for y, x in np.argwhere((o == R.LINHA) & (_viz(o >= PRIMEIRA) == 8) & (e == 0)):
                o[y, x] = max((int(v) for v in o[y - 1:y + 2, x - 1:x + 2].ravel() if v >= PRIMEIRA), key=list(o[y - 1:y + 2, x - 1:x + 2].ravel()).count)
        if cell == 32 and self.reto and self.nome_saia and self.perna:      # a saia curta de 32 px esconde a bota erguida: sem a ponta dela, falta uma perna
            pe = {T: (o == (code(self.perna[0][0], T == R.ESCURO) or T)) & (np.mgrid[:cell, :cell][0] > low) for T in (R.CLARO, R.ESCURO)}
            for T, U in ((R.CLARO, R.ESCURO), (R.ESCURO, R.CLARO)):
                x = np.nonzero(pe[U].any(0))[0]
                if not pe[T].any() and len(x) > 1:
                    for c in (x[-1] + 2, x[-1] + 3) if x.mean() < b.mid else (x[0] - 2, x[0] - 3):
                        if o[low, c] > 0:
                            o[low + 2, c] = code(self.perna[0][0], T == R.ESCURO) or T
        if self.reto and cell == 64:                    # a ponta do pé do boneco acaba em bico, e o Gemini desenhava a bota em ponta: ela fica redonda
            for m, _ in b.legs.values():
                pe = m & (o > 0) & (o != R.LINHA)
                ys = np.nonzero(pe.any(1))[0]
                if len(ys) < 6:
                    continue
                y = int(ys[-1])
                larg = max((np.nonzero(pe[k])[0] for k in range(y - 5, y)), key=len)
                if pe[y].sum() < len(larg) - 2:
                    for k, xs in ((y - 1, larg), (y, larg[1:-1])):
                        for x in xs:
                            if o[k, x] in (R.VAZIO, R.LINHA) and o[k - 1, x] not in (R.VAZIO, R.LINHA):
                                o[k, x] = o[k - 1, x]
        # o contorno de fora, fechado de novo
        fill = (o > 0) & (o != R.LINHA)
        o[(o == R.LINHA) & ~R.cresce8(fill) & (e == 0)] = R.VAZIO
        o[R.cresce(fill) & (o == R.VAZIO)] = R.LINHA
        return o

    def cores(self):
        """As cores dos códigos novos, para regua.pinta."""
        out = {BRANCO: (250, 250, 250)}
        if self.iris:
            out[IRIS] = self.iris
        for i, c in self.tints.items():
            if c:
                out[PRIMEIRA + 2 * i] = c
                out[PRIMEIRA + 2 * i + 1] = tuple(int(v * ESCURECE) for v in c)
        return out


def pec_tip(pec, x, side):
    """A linha da ponta da mão de fora, nas colunas do braço: a última com a peça da luva."""
    p = pec.p
    cs = [x + side * k for k in range(2, 6)]
    col = pec.raw[:, cs]
    start = pec.neck + int((p.sole - pec.neck) * 0.25)
    glove = [v for v in col[start:start + pec.cell // 12].ravel() if v >= 0 or v == PELE]
    if not glove:
        return start
    k = max(set(glove), key=glove.count)
    rows = np.nonzero((col[:start + pec.cell // 5] == k).any(1))[0]
    return int(rows[-1])


def medidas_da_frente(pec, idle):
    """O que se mede melhor de frente, com braços e pernas à vista: a luva (peça, altura) e as peças da perna [(peça, altura)], e a peça
    que cobre o tronco. Alturas em blocos, da ponta para cima."""
    p, cell = pec.p, pec.cell
    b = Boneco(idle, cell)
    dy, dx = R._encaixe(p, idle)
    neck, hip = b.neck - dy, b.hip - dy
    ys, xs = np.nonzero(p.m)
    # as pernas: as colunas do meio de cada uma, na altura da canela
    foot = p.m.copy()
    foot[:int(p.sole - (p.sole - hip) * 0.45)] = False
    foot[p.sole - 1:] = False
    inner = R.CB_erode(foot)
    cols = np.nonzero(inner.any(0))[0]
    least = max(2, cell // 24)
    runs = _corta(_alturas(pec.lab, cols, p.sole - 1, p.sole - hip + 2), least)
    # saia, avental ou casaco: a peça que, onde começa, cobre também o vão entre as pernas
    mid = int(round((cols[0] + cols[-1]) / 2)) if len(cols) else 0
    perna, saia = [], None
    for k, (v, h) in enumerate(runs):
        if k and v is not None and v >= 0:
            y = p.sole - 1 - runs[k - 1][1]
            split = _riscos(p)[0][y - 2:y + 1, mid - 2:mid + 3].any(1).mean()       # o risco entre as pernas de uma calça
            if (pec.lab[y - 2:y + 1, mid - 1:mid + 2] == v).mean() >= 0.5 and split < 0.9:
                saia = v
                break
        perna.append((v, h + 1))
    cloth = [saia] if saia is not None else []
    # as mãos: a coluna de fora de cada braço, da ponta para cima
    hits = []
    for side in (1, -1):
        rows = range(neck + int((hip - neck) * 0.35), min(p.sole, hip + int((p.sole - hip) * 0.35)))
        edge = [(np.nonzero(p.m[y])[0][0 if side > 0 else -1]) for y in rows if p.m[y].any()]
        if not edge:
            continue
        out = min(edge) if side > 0 else max(edge)
        cs = [out + side * k for k in range(1, max(3, cell // 14))]
        ok = [y for y in rows if (pec.lab[y, cs] != NADA).mean() > 0.6]
        if ok:
            hits.append(_corta(_alturas(pec.lab, cs, max(ok), max(ok) - neck), least))
    # até o ombro: dali para cima é a roupa do tronco
    seen, braco = max(hits, key=len, default=[]), None
    if cell >= 128 and hits:                            # em 128 a manga aparece em faixas entre as placas, finas demais para a mancha lisa
        out = np.nonzero(p.m[neck + 2:hip].any(0))[0]
        bands = []
        for side, x in ((1, out[0]), (-1, out[-1])):
            cs, end = [x + side * k for k in range(2, 8)], pec_tip(pec, x, side)
            some = (pec.raw[neck:end, cs] != NADA).sum(1) >= 2           # a ombreira acaba na primeira linha escura inteira
            stop = next((k for k in range(4, len(some)) if not some[k] and some[k - 4:k].all()), None)
            if stop is None or not seen:
                continue
            cut = _corta(_alturas(pec.raw, cs, end, end - neck - stop), 2)
            if cut and len(cut) > 1 and cut[0][0] == next((v for v, _ in seen if v not in cloth), None):
                bands.append((cut, end - neck - stop))
        if bands:
            (seen, braco), cloth = max(bands, key=lambda t: len(t[0])), []
    faixa = None
    if cell == 48:                                      # em 48 px a manga aparece em 2 linhas entre a ombreira e a luva, finas demais para a mancha lisa
        out = np.nonzero(p.m[neck + 2:hip].any(0))[0]
        for side, x in ((1, out[0]), (-1, out[-1])):
            cs, end = [x + side * k for k in range(1, 4)], pec_tip(pec, x, side)
            cut = _corta(_alturas(pec.raw, cs, end, end - neck), 2)
            if len(cut) == 3 and cut[0][0] == cut[2][0] != cut[1][0] and cut[1][0] >= 0 and cut[1][0] not in pec.hair:
                faixa = cut[:2]
                break
    if cell == 32:                                      # em 32 px a mão tem 1 ou 2 blocos, e a mancha lisa a engole: conta a pele na beirada
        out = np.nonzero(p.m[neck + 2:hip].any(0))[0]
        hands = [(pec.raw[neck + 3:hip + 4, sorted(x + side * k for k in range(3))] == PELE).any(1).sum() for side, x in ((1, out[0]), (-1, out[-1]))]
        if min(hands) >= 1:
            faixa = [(PELE, max(1, int(min(hands)) - 1))]
        leg = next((i for i, n in enumerate(pec.names) if re.search(r"legging|pants|trouser|stocking|breeches|tights", n)), None)
        if len(perna) == 1 and leg is not None and perna[0][0] not in (None, leg):      # a calça entre a bota e a barra tem 1 linha
            perna = [(perna[0][0], perna[0][1]), (leg, perna[0][1] + 2)]
    manga = [(v, h) for v, h in seen if v not in cloth]
    manga = [t for i, t in enumerate(manga) if i == 0 or manga[i - 1][1] <= (hip - neck) * 0.75]
    if len(manga) > 1 or manga and manga[-1][1] > (hip - neck) * 0.75:
        manga[-1] = (manga[-1][0], min(manga[-1][1], int((hip - neck) * 0.75)))
    manga = faixa or manga
    chest = pec.lab[neck + 1:hip][:, p.m.any(0)]
    chest = chest[(chest >= 0) & ~np.isin(chest, pec.hair)]
    fundo = int(np.bincount(chest).argmax()) if len(chest) else None
    return {"manga": manga, "perna": perna, "fundo": fundo, "saia": saia, "braco": braco}


def prepara(arch, view, low, sheet, d):
    """A Roupa do personagem na direção d, a partir da folha no pixel dela (low), ou None quando não dá para separar as peças."""
    cell = F.fmt(arch)["cell"]
    poses = {e: R.PoseDaFolha(low, e, sheet, cell) for e in F.POSE_ORDER}
    parts = pecas_da_folha(list(poses.values()), sheet)
    if poses["S"].skin_hex is None or len(parts) < 2:
        return None
    pecs, idles = {}, {}
    for e, p in poses.items():
        idles[e] = F.atlas_frames(arch, F.card_view(view, e) if view != "topdown4" else F.card_view("topdown8", e), "idle", e)[0]
        dy, _ = R._encaixe(p, idles[e])
        pecs[e] = Pecas(p, sheet, parts, Boneco(idles[e], cell).neck - dy)
    junta = sombras(list(pecs.values()))
    if junta:
        pecs = {e: Pecas(q.p, sheet, parts, q.neck, junta) for e, q in pecs.items()}
    tints = cores_da_folha(list(pecs.values()))
    med = medidas_da_frente(pecs["S"], idles["S"])
    e = F.POSE_FOR[d]
    idle = idles[e] if d == e else F.atlas_frames(arch, F.card_view(view, d), "idle", d)[0]
    out = Roupa(pecs[e], idle, tints, med)
    out.med, out.pecs = med, pecs
    if d == "E" and F.card_view(view, d) == "topdown4":
        out.juntas = juntas_do_lado(arch, view)
    return out


def _curto(name):
    """O nome da peça sem os enfeites: "tall brown leather boots" continua, "" vira None."""
    return name.strip() or None


def lista(roupa, d):
    """O que o manequim já veste, em inglês, com a medida: [(nome, medida)]. Vai no texto do pedido."""
    pec, med = roupa.pec, roupa.med
    names = pec.names
    cell, out, seen = pec.cell, [], set()
    head = roupa.cabeca
    size = lambda m: (int(np.ptp(np.nonzero(m)[1])) + 1, int(np.ptp(np.nonzero(m)[0])) + 1)
    order = sorted((v for v in np.unique(head) if v >= 0 and names[v]), key=lambda v: -(head == v).sum())
    for v in order:
        m = head == v
        if m.sum() < max(4, cell // 5):
            continue
        w, h = size(R._maior(m) if v not in pec.hair else m)          # um pedaço solto da mesma cor no pescoço não aumenta o capacete
        long = v in pec.hair and roupa.queda >= 2
        out.append((names[v], f"falling to {roupa.queda} blocks below the chin" if long else f"{w} wide and {h} tall"))
        seen.add(v)
    chest = roupa.peito
    for v in sorted((v for v in np.unique(chest) if v >= 0 and names[v]), key=lambda v: -(chest == v).sum()):
        if v == med["saia"] or v in pec.hair or (chest == v).sum() < cell // 3:
            continue
        if v in seen:                                   # o capacete e a couraça são do mesmo aço
            out.append(("top of the clothes, chest and shoulders", "from the neck to the belt, the same outline in every frame"))
        else:
            out.append((names[v], "on the chest and shoulders"))
            seen.add(v)
    if med["manga"] and med["manga"][0][0] >= 0:
        out.append(("gloves", f"covering the last {med['manga'][0][1]} blocks of each arm"))
    if cell == 32 and med["manga"] and med["manga"][0][0] == PELE:
        out.append(("bare hands", "the small plain grey end of each arm, in the skin color of Image 1. ZERO gloves"))
    if roupa.ombreira is not None:                      # em 128, as peças do braço que o manequim já mostra
        w, h = size(roupa.ombreira[0])
        out.append(("shoulder piece of the near arm", f"the rounded area with its own outline, {w} wide and {h} tall, the same in every frame"))
        band = [v for v, _ in med["manga"][1:-1] if v >= 0 and names[v]]
        if band:
            out.append(("sleeve", f"the narrow band in the color of the {names[band[0]]}, between the glove and the shoulder piece, on both arms in every frame"))
    if roupa.nome_saia:
        k = med["saia"]
        up = roupa.b.low - roupa.barra
        out.append((f"{roupa.nome_saia}" + (f" ({names[k]})" if names[k] and roupa.nome_saia not in names[k] else ""), f"its hem {up} blocks above the ground line when standing"))
    if med["perna"] and med["perna"][0][0] >= 0:
        out.append(("boots" if "boot" in names[med["perna"][0][0]] else "shoes", f"{med['perna'][0][1]} blocks tall"))
    if pec.white.any():
        out.append(("white of the eyes", "the white blocks next to each " + ("iris" if roupa.iris else "dark pupil")))
    if roupa.iris:
        out.append(("iris", "the colored blocks of each eye, in the color of the iris of Image 1"
                    + ("; the black blocks above them are the lashes" if (roupa.eye == R.LINHA).any() else "")))
    return out


def _pele(p):
    return np.median(p.rgb[p.skin], 0) if p.skin.any() else np.array([230, 180, 150])


def _colorido(rgb, skin, claro=185):
    """Que blocos do olho são da íris: nem o branco, nem o cílio, nem a pele ou a sombra dela."""
    rgb = rgb.astype(float)
    light, sat = _lum(rgb), rgb.max(-1) - rgb.min(-1)
    warm = np.abs(rgb / np.maximum(1, rgb.sum(-1, keepdims=True)) - skin / skin.sum()).sum(-1) < 0.13
    return (light > 34) & (light < claro) & (sat > 34) & (np.abs(rgb - skin).sum(-1) > 150) & ~warm


def _tom_do_olho(rgb, skin, both=False):
    """A parte colorida do olho: sem o branco, sem o cílio e sem a pele em volta, nem a sombra dela, que é a mesma cor mais escura."""
    rgb = rgb.astype(float)
    px = rgb[_colorido(rgb, skin, 185 if both else 150)]
    if both and len(px) >= 3:                       # o tom escuro e o claro da íris
        px = px[np.argsort(px.min(-1) - px.max(-1), kind="stable")][:max(2, (len(px) + 1) // 2)]     # os blocos mais coloridos
        px = px[np.argsort(_lum(px), kind="stable")]
        return px[len(px) // 4], px[-1 - len(px) // 4]
    return np.median(px, 0) if len(px) >= 2 and not both else None


def _do_cabelo(px, roupa):
    """Em 48 px a caixa do olho pega a sobrancelha, que tem a cor do cabelo e não a da íris."""
    if roupa.cell > 48 or not roupa.pec.hair:
        return np.zeros(px.shape[:-1], bool)
    px = px.astype(float)
    tom = px / np.maximum(1.0, px.sum(-1, keepdims=True))
    return np.any([np.abs(tom - np.asarray(roupa.pec.cols[i], float) / np.sum(roupa.pec.cols[i])).sum(-1) < 0.2 for i in roupa.pec.hair], 0)


def _blocos_dos_olhos(roupa):
    """Os blocos de cada olho, sem os da sobrancelha quando sobra íris bastante."""
    out = []
    for a, b, c, e in roupa.pec.eyes or ():
        px = roupa.pec.p.rgb[a:b, c:e].reshape(-1, 3)
        fio = _do_cabelo(px, roupa)
        out.append(px[~fio] if (_colorido(px, _pele(roupa.pec.p)) & ~fio).any() else px)
    return out


def tons_da_iris(arch, view, sheet, folha, d):
    """(tom escuro, tom claro) da íris na folha aprovada, para o pedido dizer a cor; None quando não dá para medir."""
    roupa = prepara(arch, view, R.nativa(folha, F.folha_grid(arch)), sheet, d)
    eyes = _blocos_dos_olhos(roupa) if roupa is not None else None
    return _tom_do_olho(np.concatenate(eyes), _pele(roupa.pec.p), True) if eyes else None


def cores_do_rosto(arch, view, sheet, folha, d="SE"):
    """As cores pequenas que decidem o rosto e que a paleta, feita das áreas grandes, deixa de fora: os dois tons da íris e o tom da boca e do
    nariz. Sem elas, na tira a boca vira a cor do cabelo e a íris vira cinza."""
    roupa = prepara(arch, view, R.nativa(folha, F.folha_grid(arch)), sheet, d)
    if roupa is None or not roupa.pec.eyes:
        return []
    p, skin = roupa.pec.p, _pele(roupa.pec.p)
    out = [c for c in _tom_do_olho(np.concatenate(_blocos_dos_olhos(roupa)), skin, True) or ()]
    low = max(e for _, e, _, _ in roupa.pec.eyes)
    inside = np.maximum.accumulate(p.skin, 1) & np.maximum.accumulate(p.skin[:, ::-1], 1)[:, ::-1]      # com pele dos dois lados
    inside[:low] = inside[roupa.pec.neck - 1:] = False
    rgb = p.rgb.astype(float)
    drop = _lum(np.asarray(skin, float)) - _lum(rgb)
    warm = np.abs(rgb / np.maximum(1, rgb.sum(-1, keepdims=True)) - skin / skin.sum()).sum(-1) < 0.2
    px = rgb[inside & warm & (drop > 25) & (drop < 90)]
    if len(px) >= 2:
        out.append(np.median(px, 0))
    return out


def confere(arch, view, cycle, d, half, sheet, folha, image, palette=None):
    """O que o Gemini mudou na geração, medido no lugar que o manequim vestido diz: ({quadro (0 a 7): (cor da íris, certa ou não)},
    cor da íris na folha, (tom escuro, tom claro) dela). Vazio onde não dá para medir. palette: as cores do personagem, em
    RGB; a íris só está errada quando, na paleta, vira outra cor."""
    grid = F.fmt(arch)["grid"]
    roupa = prepara(arch, view, R.nativa(folha, F.folha_grid(arch)), sheet, d)
    if roupa is None:
        return {}, None, None
    p = roupa.pec.p
    tone = lambda rgb, both=False: _tom_do_olho(rgb, _pele(p), both)
    hue = lambda c: np.degrees(np.arctan2(1.732 * (c[1] - c[2]), 2 * c[0] - c[1] - c[2]))
    pal = np.asarray(palette, float) if palette is not None and len(palette) else None
    near = lambda c: pal[((pal - c) ** 2).sum(1).argmin()]

    def same(c):
        if abs((hue(c) - hue(base) + 180) % 360 - 180) <= IRIS_GRAUS:
            return True
        return pal is not None and np.abs(near(c) - near(base)).sum() < IRIS_COR

    def vivo(px):
        """O bloco claro da íris, o que se vê no tamanho real, tem a cor da folha? O escuro sempre puxa um pouco para o contorno."""
        px = px.astype(float)
        px = px[_colorido(px, skin) & (_lum(px) > 80)]
        if not len(px) or lights is None:
            return False
        c, sat = px[(px.max(-1) - px.min(-1)).argmax()], lambda x: x.max() - x.min()
        return abs((hue(c) - hue(lights[1]) + 180) % 360 - 180) <= IRIS_GRAUS + 4 and sat(c) >= 0.85 * sat(lights[1])

    eyes = _blocos_dos_olhos(roupa)
    skin = _pele(p)
    lights = tone(np.concatenate(eyes), True) if eyes else None
    base = tone(np.concatenate(eyes)) if eyes else None
    v = F.card_view(view, d)
    frames = F.walk2_frames(arch, v, d) if cycle == "walk" and arch in F.LAYOUT else F.atlas_frames(arch, v, cycle, d)
    ks = range(4, 8) if half == "h1" else range(4) if half == "h0" else range(8)
    img, iris = R.nativa(image, grid), {}
    for k in ks:
        dy, dx = F.place(arch, k)

        def there(m):
            ys, xs = np.nonzero(m)
            ys, xs = ys + dy, xs + dx
            ok = (ys >= 0) & (ys < img.shape[0]) & (xs >= 0) & (xs < img.shape[1])
            return img[ys[ok], xs[ok]]

        if base is not None:
            b = Boneco(frames[k], roupa.cell)
            px = (there(_move(roupa.eye, b.top - roupa.b.top, int(np.floor(b.mid - roupa.b.mid + 0.5)), 0) > 0)[:, :3])
            fio = _do_cabelo(px, roupa)
            c = tone(px[~fio] if (~fio).sum() >= 4 else px)
            if c is not None:
                iris[k] = c, same(c) or vivo(px)
    return iris, base, lights
