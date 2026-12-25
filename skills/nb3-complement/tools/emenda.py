"""A emenda entre as imagens de uma ação dividida em metades: mede e aponta, sem mudar nenhum pixel.

Cada metade sai de uma imagem do site, e a segunda pode trazer a roupa ou o objeto um pouco diferentes: a animação pisca
quando passa de uma para a outra. O manequim diz, quadro a quadro, que partes do corpo ficam no mesmo lugar e na mesma
pose (as pernas de quem está sentado, o tronco, a xícara). Nessas partes o desenho tem de ser o mesmo, então dá para
medir a diferença entre as metades e dizer que parte de que quadro destoa. Quem corrige é o Gemini, com o pedido que
prompts.part_fix escreve: nenhuma parte passa de um quadro para outro por código.
"""

import numpy as np

import manequim as M

HEAD, CHEST, WAIST, RARM, LARM, RLEG, LLEG = 1, 2, 3, 4, 5, 6, 7
NAMES = {HEAD: "cabeça", CHEST: "tronco", WAIST: "cintura", RARM: "braço direito", LARM: "braço esquerdo",
         RLEG: "perna direita", LLEG: "perna esquerda", 20: "objeto da mão direita", 21: "objeto da mão esquerda"}
RIGID = 1.0          # em blocos do manequim: quanto uma parte pode mudar de forma entre dois quadros e ainda ser a mesma
TURN = 0.2           # o mesmo para o objeto da mão, em relação ao tamanho dele: uma xícara inclinada já é outro desenho
REACH = 11           # em blocos: até onde a roupa, o cabelo ou a mochila passam do corpo do manequim
CLOTH = 2.0          # em blocos: a folga em volta de uma parte que se move (manga, mão), que não se toca
IGUAL = 40           # distância em RGB até a qual dois tons são a mesma cor, em duas imagens do site
DIFF = 60            # soma das diferenças de cor (0 a 765) a partir da qual um pixel mudou
VISIBLE = 30.0       # % de uma parte do corpo a partir da qual a diferença entre as imagens se vê no GIF
VISIBLE_OBJECT = 17.0    # o mesmo para o objeto da mão, que é pequeno. As duas medidas vêm do brinde com chá: três versões do site,
                         # uma aceita (corpo até 28%, xícara até 15%) e duas com a xícara ou a saia diferentes
NOISE = 8.0          # % de uma parte parada que o site já muda sozinho de um quadro para outro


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
        self.vestido = None                 # os manequins vestidos dos mesmos quadros: o que muda neles tem de mudar no desenho
        if v.plan.get("vestido"):
            self.vestido = []
            for k in range(v.n):
                m = np.zeros_like(self.fr[k])
                x = np.asarray(v.man(d, k))
                m[:min(self.h, x.shape[0]), :min(self.w, x.shape[1])] = x[:self.h, :self.w] if self.size == 1 else 0
                self.vestido.append(m)
            if self.size != 1:
                self.vestido = None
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
                dif = changed(src, self.fr[t]) & area
                if self.vestido:            # onde o manequim vestido também muda (o tronco que gira, a manga que cruza), a diferença é da pose
                    dif &= ~grow(changed(shift(self.vestido[s], dx, dy), self.vestido[t]) & (np.minimum(shift(self.vestido[s], dx, dy)[..., 3], self.vestido[t][..., 3]) >= 0), 1)
                p = 100.0 * dif.sum() / area.sum()
                if best is None or p < best[0] - 0.5:
                    best = (p, dx, dy)
        return best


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


# ---------------------------------------------------------------- medir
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
    c, n = np.unique(S.fr[t][m][:, :3].astype(int), axis=0, return_counts=True)
    return {tuple(x): k / max(n.sum(), 1) for x, k in zip(c.tolist(), n)}


def alike(S, p, s, t):
    """De 0 a 1, quanto as cores da parte p nos quadros s e t batem, qualquer que seja a pose. Tons a menos de IGUAL são a mesma cor: cada imagem do
    site tem os tons dela."""
    a, b = colors(S, p, s), colors(S, p, t)
    pares = sorted((sum((x - y) ** 2 for x, y in zip(i, j)), i, j) for i in a for j in b)
    soma = 0.0
    for d, i, j in pares:
        if d > IGUAL ** 2:
            break
        q = min(a[i], b[j])
        soma, a[i], b[j] = soma + q, a[i] - q, b[j] - q
    return soma


def differs(S, base=0):
    """O que destoa da metade base: {quadro: [(parte, % diferente, quadro da base com a mesma pose, "desenho" ou "cor")]}.
    "desenho": a parte está parada, na mesma pose, e o desenho mudou. "cor": ela se move e mudou de cor."""
    ref = S.halves[base]
    out = {}
    big = {p: [t for t in range(S.n) if (S.lab[t] == p).sum() > 4 * S.u ** 2] for p in NAMES}
    for i, half in enumerate(S.halves):
        if i == base:
            continue
        for t in half:
            for p in NAMES:
                if not (S.lab[t] == p).any():
                    continue
                same = options(S, p, t, ref)
                if blinks(same, options(S, p, t, half)):
                    out.setdefault(t, []).append((p, same[0][0], same[0][1], "desenho"))
                elif not same and t in big[p]:
                    far = max(((alike(S, p, s, t), -s) for s in ref if s in big[p]), default=None)
                    own = max([alike(S, p, s, t) for s in half if s in big[p] and s != t], default=1)
                    if far is not None and far[0] < 0.6 and own > far[0] + 0.25:
                        out.setdefault(t, []).append((p, 100 * (1 - far[0]), -far[1], "cor"))
    return out


def seen(p, pct, kind):
    """A diferença aparece na animação, ou é uma diferença pequena, como o sombreado que o site refaz em cada imagem?"""
    return kind == "cor" or pct >= (VISIBLE_OBJECT if p >= 20 else VISIBLE)


def steps(S, head=True):
    """step de cada quadro para o seguinte, na volta toda."""
    return [step(S, t, (t + 1) % S.n, head) for t in range(S.n)]


def seams(S):
    """Os quadros em que uma imagem do site acaba e a outra começa: índices de steps."""
    return [h[-1] for h in S.halves]
