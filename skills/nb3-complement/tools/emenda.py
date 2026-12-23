"""A emenda entre as imagens de uma ação dividida em metades.

Cada metade sai de uma imagem do site, e a segunda pode trazer a roupa ou o objeto um pouco diferentes: a animação pisca
quando passa de uma para a outra. O manequim diz, quadro a quadro, que partes do corpo ficam no mesmo lugar e na mesma
pose (as pernas de quem está sentado, o tronco, a xícara). Nessas partes o desenho tem de ser o mesmo, então dá para
medir a diferença entre as metades e trazer a parte da primeira para a segunda. O que se move não é tocado.
"""

import math

import numpy as np

import manequim as M

HEAD, CHEST, WAIST, RARM, LARM, RLEG, LLEG = 1, 2, 3, 4, 5, 6, 7
NAMES = {HEAD: "cabeça", CHEST: "tronco", WAIST: "cintura", RARM: "braço direito", LARM: "braço esquerdo",
         RLEG: "perna direita", LLEG: "perna esquerda", 20: "objeto da mão direita", 21: "objeto da mão esquerda"}
RIGID = 1.0          # em blocos do manequim: quanto uma parte pode mudar de forma entre dois quadros e ainda ser a mesma
TURN = 0.2           # o mesmo para o objeto da mão, em relação ao tamanho dele: uma xícara inclinada já é outro desenho
REACH = 11           # em blocos: até onde a roupa, o cabelo ou a mochila passam do corpo do manequim
CLOTH = 2.0          # em blocos: a folga em volta de uma parte que se move (manga, mão), que não se toca
EDGE = 6.0           # em blocos: até onde a divisa pode ir além da parte, para pegar a mochila ou a barra da saia inteira
DIFF = 60            # soma das diferenças de cor (0 a 765) a partir da qual um pixel mudou
NOISE = 8.0          # % de uma parte parada que o site já muda sozinho de um quadro para outro
SEEN = 130           # discordância a partir da qual um pixel da divisa aparece
CUT = 7.0            # em blocos: quanto da divisa de uma parte do corpo pode aparecer
CLEAN = 45.0         # discordância média (0 a 400) até a qual a divisa de um pedaço copiado não aparece


def points(pose, Y, cv):
    """Os pontos de cada parte projetados na tela: {parte: Nx2}. Dois quadros com a mesma forma diferem só no lugar."""
    out = {}

    def add(pid, p):
        x, y, _ = cv.project(Y @ np.asarray(p, float))
        out.setdefault(pid, []).append((x, y))

    def walk(q):
        if q[0] == "e":
            _, c, r, B, pid = q[:5]
            add(pid, c)
            for i in range(3):
                add(pid, c + np.asarray(B)[:, i] * r[i])
        elif q[0] == "c":
            add(q[5], q[1])
            add(q[5], q[2])
        else:
            for x in q[4]:
                walk(x[1])
    for q in pose.parts:
        walk(q)
    return {k: np.array(v) for k, v in out.items()}


def spread(lab, reach):
    """A parte mais perto de cada lugar da tela, até reach pixels do manequim (0 = longe demais)."""
    lab = lab.astype(int).copy()
    for _ in range(reach):
        new = lab.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            r = np.roll(np.roll(lab, dy, 0), dx, 1)
            new = np.where((new == 0) & (r > 0), r, new)
        lab = new
    return lab


def shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def changed(a, b):
    """Onde dois quadros são diferentes: cor bem diferente, ou um tem pixel e o outro não."""
    fa, fb = a[..., 3] > 0, b[..., 3] > 0
    return (fa != fb) | (fa & fb & (np.abs(a[..., :3].astype(int) - b[..., :3].astype(int)).sum(-1) > DIFF))


class Seam:
    """Uma tira de uma direção com o que o manequim diz de cada quadro. halves = os quadros de cada imagem do site."""

    def __init__(self, v, d, strip, view, halves=None):
        self.n = v.n
        self.halves = halves
        self.memo = {}
        self.h = strip.shape[0]
        self.w = strip.shape[1] // v.n
        self.size = self.h / v.cell[1]
        self.u = self.size * v.body.get("folga", 1.0)       # as medidas "em blocos" de cima são as do studio_64
        self.fr = [strip[:, k * self.w:(k + 1) * self.w].copy() for k in range(v.n)]
        self.eyes = [p.p.get("olhos", "abertos") for p in v.poses]
        self.pts, self.lab, self.near = [], [], []
        w, h = v.cell
        yi = np.minimum((np.arange(self.h) / self.size).astype(int), h - 1)
        xi = np.minimum((np.arange(self.w) / self.size).astype(int), w - 1)
        for p in v.poses:
            cv, _, yaw = M.draw_parts(v.body, p, d, view, w, h, dy=v.foot - (v.body["foot_y"] + h - v.body["cell"]))
            self.pts.append(points(p, M.ry(yaw), cv))
            lab = cv.pbuf[yi][:, xi]
            lab = np.where(lab == M.P_NECK, CHEST, lab)     # o pescoço anda com o tronco
            self.lab.append(lab)
            self.near.append(spread(lab, int(round(REACH * self.u))))

    def move(self, part, s, t):
        """Quanto a parte anda do quadro s para o t, em pixels da tira, ou None se ela muda de forma."""
        a, b = self.pts[s].get(part), self.pts[t].get(part)
        if a is None or b is None or a.shape != b.shape or (part == HEAD and self.eyes[s] != self.eyes[t]):
            return None
        d = b - a
        m = d.mean(0)
        far = np.sqrt(((d - m) ** 2).sum(1)).max()
        if far > RIGID * self.u / self.size or part >= 20 and far > TURN * np.sqrt(((a - a.mean(0)) ** 2).sum(1)).max():
            return None
        return m * self.size

    def others(self, mv, s, t):
        """Onde estão, em t e em s levado por mv, as partes que não andam junto: ali o desenho tem mesmo de mudar."""
        out = np.zeros((self.h, self.w), bool)
        dx, dy = int(round(mv[0])), int(round(mv[1]))
        for p in NAMES:
            m = self.move(p, s, t)
            if m is None or np.abs(m - mv).max() > 1.2 * self.u:
                out |= (self.lab[t] == p) | (shift(self.lab[s], dx, dy) == p)
        return grow(out, int(round(CLOTH * self.u)))

    def compare(self, part, s, t):
        """(% da parte que muda do quadro s para o t, dx, dy), com a parte de s levada para o lugar dela em t."""
        if (part, s, t) not in self.memo:
            self.memo[part, s, t] = self._compare(part, s, t)
        return self.memo[part, s, t]

    def _compare(self, part, s, t):
        mv = self.move(part, s, t)
        if mv is None:
            return None
        zone = (self.near[t] == part) & ~self.others(mv, s, t)
        best = None
        for ey in (0, 1, -1):
            for ex in (0, 1, -1):
                dx, dy = int(round(mv[0])) + ex, int(round(mv[1])) + ey
                src = shift(self.fr[s], dx, dy)
                area = zone & ((src[..., 3] > 0) | (self.fr[t][..., 3] > 0))
                if area.sum() < 12:
                    return None
                p = 100.0 * (changed(src, self.fr[t]) & area).sum() / area.sum()
                if best is None or p < best[0] - 0.5:
                    best = (p, dx, dy)
        return best


def pieces(f):
    """Quantos pedaços soltos (de 3 pixels ou mais) tem o desenho."""
    left = f[..., 3] > 0
    n = 0
    while left.any():
        y, x = np.argwhere(left)[0]
        q = [(int(y), int(x))]
        left[y, x] = False
        for y, x in q:
            for j in range(max(0, y - 1), min(left.shape[0], y + 2)):
                for i in range(max(0, x - 1), min(left.shape[1], x + 2)):
                    if left[j, i]:
                        left[j, i] = False
                        q.append((j, i))
        n += len(q) >= 3
    return n


def grow(m, r):
    """A máscara m aumentada em r pixels para todos os lados."""
    m = m.copy()
    for _ in range(int(r)):
        o = m.copy()
        o[1:] |= m[:-1]
        o[:-1] |= m[1:]
        o[:, 1:] |= m[:, :-1]
        o[:, :-1] |= m[:, 1:]
        m = o
    return m


def pixel_cost(a, b):
    """O quanto dois quadros discordam em cada pixel (0 = iguais)."""
    fa, fb = a[..., 3] > 0, b[..., 3] > 0
    d = np.abs(a[..., :3].astype(int) - b[..., :3].astype(int)).sum(-1)
    return np.where(fa & fb, np.minimum(d, 400), np.where(fa != fb, 400, 0))


def best_cut(cost, take, keep):
    """Que pixels vêm do outro quadro. take = tem de vir, keep = tem de ficar; no meio, a divisa passa por onde os dois
    quadros concordam (corte mínimo), para não aparecer. Devolve (máscara, discordância média ao longo da divisa, quantos
    pixels dela aparecem)."""
    h, w = cost.shape
    take = take & ~keep
    free = ~take & ~keep
    ids = -np.ones((h, w), int)
    ids[free] = np.arange(free.sum()) + 2
    ids[take], ids[keep] = 0, 1
    n = int(free.sum()) + 2
    caps = {}
    for dy, dx in ((0, 1), (1, 0)):
        a, b = ids[:h - dy, :w - dx].ravel(), ids[dy:, dx:].ravel()
        c = (cost[:h - dy, :w - dx] + cost[dy:, dx:]).ravel() + 1
        for i, j, k in zip(a.tolist(), b.tolist(), c.tolist()):
            if i != j:
                key = (i, j) if i < j else (j, i)
                caps[key] = caps.get(key, 0) + k
    base = caps.pop((0, 1), 0)
    adj = [[] for _ in range(n)]
    to, cap = [], []
    for (i, j), k in caps.items():
        adj[i].append(len(to))
        to.append(j)
        cap.append(k)
        adj[j].append(len(to))
        to.append(i)
        cap.append(k)
    while True:                                        # Dinic
        level = [-1] * n
        level[0] = 0
        q = [0]
        for u in q:
            for e in adj[u]:
                if cap[e] > 0 and level[to[e]] < 0:
                    level[to[e]] = level[u] + 1
                    q.append(to[e])
        if level[1] < 0:
            break
        it = [0] * n
        path, u = [], 0
        while True:
            if u == 1:
                f = min(cap[e] for e in path)
                for e in path:
                    cap[e] -= f
                    cap[e ^ 1] += f
                path, u = [], 0
                continue
            while it[u] < len(adj[u]):
                e = adj[u][it[u]]
                if cap[e] > 0 and level[to[e]] == level[u] + 1:
                    break
                it[u] += 1
            else:
                if u == 0:
                    break
                e = path.pop()
                u = to[e ^ 1]
                it[u] += 1
                continue
            path.append(e)
            u = to[e]
    side = np.array([x >= 0 for x in level])
    m = side[ids]
    tot = cnt = seen = 0
    for dy, dx in ((0, 1), (1, 0)):
        x = m[:h - dy, :w - dx] != m[dy:, dx:]
        c = (cost[:h - dy, :w - dx] + cost[dy:, dx:]) / 2
        tot += c[x].sum()
        cnt += x.sum()
        seen += (c[x] > SEEN).sum()
    return m, float(tot / max(cnt, 1)), int(seen)


# ---------------------------------------------------------------- medir e igualar
def options(S, part, t, frames):
    """Os quadros de uma metade em que a parte está como no quadro t: [(% diferente, quadro, dx, dy)], o melhor primeiro."""
    out = []
    for s in frames:
        r = S.compare(part, s, t) if s != t else None
        if r:
            out.append((r[0], s, r[1], r[2]))
    return sorted(out)


def blinks(out, own):
    """A parte difere da outra metade mais do que os quadros da mesma metade diferem entre si?"""
    return bool(out) and out[0][0] >= NOISE and out[0][0] > (own[0][0] if own else 0) + 2


def step(S, s, t, head=False):
    """% do que está parado que muda do quadro s para o seguinte. É o que se vê piscar. None se nada fica parado."""
    tot = bad = 0
    for p in (CHEST, WAIST, RARM, LARM, RLEG, LLEG) + ((HEAD,) if head else ()):
        r = S.compare(p, s, t)
        if r:
            area = ((S.near[t] == p) & (S.fr[t][..., 3] > 0)).sum()
            tot += area
            bad += area * r[0] / 100.0
    return 100.0 * bad / tot if tot else None


def colors(S, p, t):
    """As cores do desenho em cima da parte p do manequim, no quadro t: {cor: fração}."""
    m = grow(S.lab[t] == p, round(S.u)) & (S.near[t] == p) & (S.fr[t][..., 3] > 0)
    c, n = np.unique(S.fr[t][m][:, :3] // 40, axis=0, return_counts=True)
    return {tuple(x): k / max(n.sum(), 1) for x, k in zip(c.tolist(), n)}


def alike(S, p, s, t):
    """De 0 a 1, quanto as cores da parte p nos quadros s e t batem, qualquer que seja a pose."""
    a, b = colors(S, p, s), colors(S, p, t)
    return sum(min(v, b.get(k, 0)) for k, v in a.items())


def object_colors(S, p):
    """As cores que são do objeto da mão: comuns em cima dele e raras no resto do desenho."""
    on, off = {}, {}
    for t in range(S.n):
        core = S.lab[t] == p
        if not core.any():
            continue
        ink = S.fr[t][..., 3] > 0
        for m, d in ((core & ink, on), (ink & ~grow(core, round(5 * S.u)), off)):
            for c, k in zip(*[x.tolist() for x in np.unique(S.fr[t][m][:, :3] // 40, axis=0, return_counts=True)]):
                d[tuple(c)] = d.get(tuple(c), 0) + k
    a, b = max(sum(on.values()), 1), max(sum(off.values()), 1)
    return {c for c, k in on.items() if k / a >= 0.04 and k / a > 4 * off.get(c, 0) / b}


def left_over(S, p, f, m, cols):
    """Quanto do objeto do quadro f fica de fora do pedaço m, em relação ao que m cobre: um segundo objeto, se passar."""
    near = grow(m, round(5 * S.u)) & (f[..., 3] > 0)
    is_obj = np.zeros(f.shape[:2], bool)
    for c in cols:
        is_obj |= (f[..., :3] // 40 == np.array(c)).all(-1)
    return float((near & is_obj & ~m).sum() / max((near & is_obj).sum(), 1))


def object_fit(S, part, t, frames, cur):
    """O objeto da mão do quadro t visto na outra metade: [(discordância da divisa, % diferente, quadro, máscara, desenho)]."""
    out = []
    k = S.u
    for s in frames:
        mv = S.move(part, s, t)
        if mv is None or not (S.lab[s] == part).any() or not (S.lab[t] == part).any():
            continue
        tries = []
        reach = int(round(3 * k))
        for ey in range(-reach, reach + 1):
            for ex in range(-reach, reach + 1):
                dx, dy = int(round(mv[0])) + ex, int(round(mv[1])) + ey
                src = shift(S.fr[s], dx, dy)
                core = (shift(S.lab[s], dx, dy) == part) | (S.lab[t] == part)
                zone = grow(core, round(3 * k))
                tries.append((pixel_cost(src, cur)[zone].mean(), abs(ex) + abs(ey), dx, dy))
        for _, _, dx, dy in sorted(tries)[:6]:
            src = shift(S.fr[s], dx, dy)
            core = (shift(S.lab[s], dx, dy) == part) | (S.lab[t] == part)
            m, q, _ = best_cut(pixel_cost(src, cur), grow(core, 1), ~grow(core, round(5 * k)))
            ink = m & ((src[..., 3] > 0) | (cur[..., 3] > 0))
            pct = 100.0 * (changed(src, cur) & ink).sum() / max(ink.sum(), 1)
            out.append((q, pct, s, m, src))
    return sorted(out, key=lambda x: x[0])


def join(S, base=0, head=True):
    """Iguala as metades à metade base. Muda S.fr só nas partes que estão paradas e piscam. Devolve o que foi feito:
    {igualado | ficou (não deu sem aparecer) | mexe (não há quadro com a mesma pose) | cor (mudou de cor): {parte: [quadros]}}.
    A parte que mudou de cor e só se copia em alguns quadros fica como veio em todos: senão pisca no meio da metade."""
    orig = [f.copy() for f in S.fr]
    skip = set()
    while True:
        rep = _join(S, base, head, skip)
        more = {p for p in rep["cor"] if p in rep["igualado"]}
        if rep["voltou"] and not more:                  # não melhorou: tenta sem as partes que só mudaram em alguns quadros
            some = {p: len(q) for p, q in rep["voltou"].items() if p in rep["mexe"] or p in rep["falta"]}
            more = set(some) or set(rep["voltou"]) & {HEAD}
        if not more - skip:
            break
        skip |= more
        S.fr, S.memo = [f.copy() for f in orig], {}
    for p, q in rep["voltou"].items():
        rep["ficou"][p] = sorted(set(rep["ficou"].get(p, []) + q))
    return rep


def _join(S, base, head, skip):
    """O trabalho de join, sem as partes de skip."""
    ref = S.halves[base]
    orig = [f.copy() for f in S.fr]
    rep = {"igualado": {}, "ficou": {}, "mexe": {}, "voltou": {}, "falta": set()}
    note = lambda kind, p, t: rep[kind].setdefault(p, []).append(t + 1)
    todo = [t for i, h in enumerate(S.halves) if i != base for t in h]
    cols = {p: object_colors(S, p) for p in (20, 21)}
    found = {}
    for t in todo:
        half = next(h for h in S.halves if t in h)
        for p in (RLEG, LLEG, WAIST, CHEST, RARM, LARM, HEAD):
            if p in skip or p == HEAD and not head or not (S.lab[t] == p).any():
                continue
            out = options(S, p, t, ref)
            if not out:
                note("mexe", p, t)
            elif blinks(out, options(S, p, t, half)):
                found[t, p] = [o for o in out if o[0] <= out[0][0] + 3]

    def key(t, p, o):                                   # de que quadro vem, e quanto foge do lugar que o manequim diz
        mv = S.move(p, o[1], t)
        return o[1], o[2] - int(round(mv[0])), o[3] - int(round(mv[1]))
    votes = {}
    for (t, p), out in found.items():
        for o in out:
            votes[key(t, p, o)] = votes.get(key(t, p, o), 0) + 1
    new = {}
    for t in todo:
        half = next(h for h in S.halves if t in h)
        cur = S.fr[t].copy()
        n0 = pieces(cur)
        groups = {}                                     # partes que servem do mesmo quadro vão juntas, sem divisa entre elas
        for p in (RLEG, LLEG, WAIST, CHEST, RARM, LARM, HEAD):
            if (t, p) in found:
                groups.setdefault(max(found[t, p], key=lambda o: (votes[key(t, p, o)], -o[0]))[1:], []).append(p)
        r = int(round(2 * S.u))
        jobs = [(g, ps) for g, ps in groups.items()]
        for (s, dx, dy), ps in jobs:
            src, ns = shift(orig[s], dx, dy), shift(S.near[s], dx, dy)
            zone = np.isin(S.near[t], ps) & (np.isin(ns, ps) | (ns == 0))
            keep = S.others(np.array([dx, dy]), s, t) | ~grow(zone, int(round(EDGE * S.u)))
            m, q, seen = best_cut(pixel_cost(src, cur), ~grow(~zone, r) & ~keep, keep)
            out = np.where(m[..., None], src, cur)
            if q <= CLEAN and seen <= CUT * S.u and pieces(out) <= n0:
                cur = out
                for p in ps:
                    note("igualado", p, t)
            elif len(ps) > 1:                           # juntas não deu: uma de cada vez
                jobs += [((s, dx, dy), [p]) for p in ps]
            else:
                note("ficou", ps[0], t)
        for p in (20, 21):
            if p in skip or not (S.lab[t] == p).any():
                continue
            out = object_fit(S, p, t, ref, cur)
            if not out:
                note("mexe", p, t)
                continue
            own = object_fit(S, p, t, [x for x in half if x != t], S.fr[t])
            q, pct, s, m, src = out[0]
            if pct < NOISE or own and pct <= min(o[1] for o in own) + 2:
                continue
            res = np.where(m[..., None], src, cur)
            ok = q <= CLEAN and pieces(res) <= n0 and left_over(S, p, S.fr[t], m, cols[p]) <= 0.15
            if ok:
                cur = res
            note("igualado" if ok else "ficou", p, t)
        new[t] = cur
    pairs = [(t, (t + 1) % S.n) for t in range(S.n) if t in new or (t + 1) % S.n in new]
    before = [step(S, a, b, head) for a, b in pairs]
    for t, f in new.items():
        S.fr[t] = f
    S.memo = {}
    if rep["igualado"]:                                 # só vale se a animação inteira muda menos do que mudava
        after = [step(S, a, b, head) for a, b in pairs]
        if sum(x or 0 for x in after) >= sum(x or 0 for x in before):
            for t in new:
                S.fr[t] = orig[t]
            S.memo = {}
            rep["falta"] = {p for p in rep["igualado"] if p in rep["ficou"]}
            rep["voltou"], rep["igualado"] = rep["igualado"], {}
    rep["cor"] = {}
    for p in NAMES:                                     # o que se move não se copia, mas dá para ver se mudou de cor
        big = [t for t in range(S.n) if (S.lab[t] == p).sum() > 4 * S.u ** 2]
        for t in new:
            if t not in big or t + 1 in rep["igualado"].get(p, []):
                continue
            half = next(h for h in S.halves if t in h)
            far = max([alike(S, p, s, t) for s in ref if s in big], default=None)
            own = max([alike(S, p, s, t) for s in half if s in big and s != t], default=1)
            if far is not None and far < 0.6 and own > far + 0.25:
                rep["cor"].setdefault(p, []).append(t + 1)
    return rep


def steps(S, head=True):
    """step de cada quadro para o seguinte, na volta toda."""
    return [step(S, t, (t + 1) % S.n, head) for t in range(S.n)]


def seams(S):
    """Os quadros em que uma imagem do site acaba e a outra começa: índices de steps."""
    return [h[-1] for h in S.halves]
