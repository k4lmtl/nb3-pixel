"""O manequim de cada quadro vestido com a criatura que o usuário aprovou na folha de 4 poses.

O site muda o que o manequim não mostra: a forma da orelha, o focinho, a coleira, a cauda, o tamanho do olho. Aqui cada quadro da animação sai com
essas partes no lugar: a cabeça, o corpo e a cauda com a forma que têm na folha, na direção daquele quadro, levados para onde o esqueleto está; as
pernas, as asas e os braços com a forma e a pose do esqueleto e as cores da folha.

Só sai manequim: cada parte é uma mancha de uma cor só, em xadrez de 1 bloco (a régua do site). Sombra, brilho, pelo e textura não passam para cá; só
o contorno do rosto (olhos, nariz, boca, beira da orelha) fica, em preto liso, e o branco dos olhos, em branco.

Serve para todos os corpos e tamanhos, porque trabalha com as partes do motor (quad3d), e não com um bicho em especial.
"""

import math

import numpy as np

import quad3d as Q
import rig as R

VAZIO, LINHA, BRANCO = 0, 1, 2
PRIMEIRA = 10                       # as cores da folha: 10, 12, 14... e o tom escuro do lado de lá em 11, 13, 15...
COR_LINHA, COR_BRANCO = (18, 18, 22), (246, 246, 246)
XADREZ = 10
LISO = 0.09                         # uma área menor que esta parte da figura vai lisa: numa pata ou num focinho o site copiou o xadrez
CLARO_MINIMO = 58                   # abaixo disto o xadrez de uma cor escura não aparece
ESCURO = 27                         # L* de um traço preto do desenho

CABECA, TRONCO, CAUDA, FD, FE, TD, TE = range(7)
GRUPO = {Q.PID_HEAD: CABECA, Q.PID_MUZZLE: CABECA, Q.PID_R_EAR: CABECA, Q.PID_L_EAR: CABECA, Q.PID_NECK: TRONCO, Q.PID_CHEST: TRONCO,
         Q.PID_WAIST: TRONCO, Q.PID_RUMP: TRONCO, Q.PID_TAIL: CAUDA, Q.PID_RF_LEG: FD, Q.PID_LF_LEG: FE, Q.PID_RR_LEG: TD, Q.PID_LR_LEG: TE}
PERNA_1 = 7                         # num bicho de muitas patas, cada perna é um grupo: 7 a 10 as de cá, 11 a 14 as de lá
GRUPOS = 15
MEMBROS = (FD, FE, TD, TE) + tuple(range(PERNA_1, GRUPOS))
PAR = {FD: FE, FE: FD, TD: TE, TE: TD, **{g: g + 4 if g < PERNA_1 + 4 else g - 4 for g in range(PERNA_1, GRUPOS)}}
DE_LA = (FE, TE) + tuple(range(PERNA_1 + 4, GRUPOS))


# ------------------------------------------------------------------------------------------------ o esqueleto, parte por parte
class Tela(Q.QuadPixelZCanvas):
    """A tela do motor que também guarda, por grupo, o desenho sozinho (sem o que passa na frente) e onde cada peça está."""
    ultima = None
    muitas = False                  # um bicho de muitas patas: duas cápsulas por perna, uma perna depois da outra

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        n = (self.h, self.w)
        self.pecas = []             # (grupo, ponta a, ponta b, meia largura, meia altura) na tela
        self.gz = {g: np.full(n, -1e9, np.float32) for g in range(GRUPOS)}
        self.gi = {g: np.full(n, -1, np.int32) for g in range(GRUPOS)}
        self.dentro = False
        Tela.ultima = self

    def _na_tela(self, c, yaw):
        k = self.k
        x, y, _ = self.project(*Q.local_to_world(c[0] * k, c[1] * k, c[2] * k, yaw))
        return x - 0.5, y - 0.5

    def draw_ellipsoid(self, c, rx, ry, rz, yaw, pid, col, z_bias=0.0):
        g = self.pecas[-1][0] if self.dentro else GRUPO[pid]
        if not self.dentro:
            s, co, k = math.sin(yaw), math.cos(yaw), self.k
            hw = math.sqrt((rx * co) ** 2 + (rz * s) ** 2) * k
            hh = math.sqrt((ry * self.pcos) ** 2 + ((rz * co) ** 2 + (rx * s) ** 2) * self.psin ** 2) * k
            p = self._na_tela(c, yaw)
            self.pecas.append((g, p, p, hw, hh))
        real = self.zbuf, self.pbuf, self.cbuf
        before = self.gz[g].copy()
        self.zbuf, self.pbuf, self.cbuf = self.gz[g], np.zeros_like(real[1]), np.zeros_like(real[2])
        super().draw_ellipsoid(c, rx, ry, rz, yaw, pid, col, z_bias=z_bias)
        self.gi[g][self.gz[g] != before] = len(self.pecas) - 1
        self.zbuf, self.pbuf, self.cbuf = real
        super().draw_ellipsoid(c, rx, ry, rz, yaw, pid, col, z_bias=z_bias)

    def draw_capsule(self, a, b, ra, rb, yaw, pid, col, z_bias=0.0, steps=12):
        r = (ra + rb) / 2 * self.k
        g = GRUPO[pid]
        if Tela.muitas and g in (FD, FE, TD, TE):
            g = PERNA_1 + sum(p[0] >= PERNA_1 for p in self.pecas) // 2
        self.pecas.append((g, self._na_tela(a, yaw), self._na_tela(b, yaw), r, r))
        self.dentro = True
        super().draw_capsule(a, b, ra, rb, yaw, pid, col, z_bias=z_bias, steps=steps)
        self.dentro = False


class Esqueleto:
    """Um quadro do boneco na caixa W x H: por grupo, a máscara sozinha, a profundidade e as peças."""

    def __init__(self, body, d, W, H, params, apoio):
        name = R.set_name(body, apoio)
        dd = "E" if d == "R" else d
        key = R._set_key(params, dd)
        s, gx, gy = R.set_fit(name, W, H, apoio)[dd]
        real = Q.QuadPixelZCanvas
        Q.QuadPixelZCanvas = Tela
        R._LIVE_CACHE.pop((name, key, round(s, 6)), None)
        try:
            Tela.ultima, Tela.muitas = None, body == "patas"
            if R.live_frame(name, key, s) is None or Tela.ultima is None:
                raise SystemExit(f"sem boneco por código para {name} {key}")
            t = Tela.ultima
        finally:
            Q.QuadPixelZCanvas = real
            R._LIVE_CACHE.pop((name, key, round(s, 6)), None)
        self.k = s
        ox, oy = int(round(gx)) - R.LIVE_PAD, int(round(gy)) - R.LIVE_PAD
        self.W, self.H = W, H

        def corta(a, vazio):
            out = np.full((H, W), vazio, a.dtype)
            y0, x0, y1, x1 = max(0, oy), max(0, ox), min(H, oy + a.shape[0]), min(W, ox + a.shape[1])
            out[y0:y1, x0:x1] = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            return out

        self.z = {g: corta(a, -1e9) for g, a in t.gz.items()}
        self.i = {g: corta(a, -1) for g, a in t.gi.items()}
        self.m = {g: self.i[g] >= 0 for g in self.i}
        self.pecas = [(g, (a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), hw, hh) for g, a, b, hw, hh in t.pecas]
        tudo = np.stack([self.z[g] for g in range(GRUPOS)])
        self.dono = np.where(tudo.max(0) > -1e8, tudo.argmax(0), -1)

    def do_grupo(self, g):
        return [i for i, p in enumerate(self.pecas) if p[0] == g]

    def ossos(self, g):
        """Se o membro é uma asa (muitas peças em leque), e não uma perna."""
        return len(self.do_grupo(g)) > 4


def _local(p, y, x):
    """(ao longo, para o lado) do ponto na peça: de 0 a 1 entre as pontas, e em blocos para o lado; numa peça redonda, em meias larguras."""
    _, a, b, hw, hh = p
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1.6:
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        return None, (x - cx) / max(hw, 0.5), (y - cy) / max(hh, 0.5)
    ux, uy = dx / n, dy / n
    return n, ((x - a[0]) * ux + (y - a[1]) * uy) / n, (x - a[0]) * -uy + (y - a[1]) * ux


def _volta(p, q, y, x):
    """Onde o ponto (y, x) da peça p cai na mesma peça q de outro quadro."""
    n, u, v = _local(p, y, x)
    _, a, b, hw, hh = q
    dx, dy = b[0] - a[0], b[1] - a[1]
    m = math.hypot(dx, dy)
    if n is None or m < 1.6:                                # vista de ponta num dos dois quadros: só acompanha o meio
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if n is None:
            return cy + v * hh, cx + u * hw
        pa, pb = p[1], p[2]
        return y - (pa[1] + pb[1]) / 2 + cy, x - (pa[0] + pb[0]) / 2 + cx
    ux, uy = dx / m, dy / m
    # além das pontas a peça não estica: o que passa conta em blocos
    t = np.where(u < 0, u * n, np.where(u > 1, m + (u - 1) * n, u * m))
    return a[1] + t * uy + v * ux, a[0] + t * ux - v * uy


# ------------------------------------------------------------------------------------------------ contas de máscara
def _viz(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def _beira(m):
    """Os blocos da máscara que encostam no vazio."""
    p = np.pad(~m, 1, constant_values=True)
    return m & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])


def _perto(onde, fontes):
    """Para cada ponto de onde (lista de y, x), o índice da fonte mais perto."""
    fy, fx = fontes
    y, x = onde
    out = np.zeros(len(y), int)
    for a in range(0, len(y), 4000):
        out[a:a + 4000] = ((y[a:a + 4000, None] - fy[None]) ** 2 + (x[a:a + 4000, None] - fx[None]) ** 2).argmin(1)
    return out


def _enche(lab, falta, tem):
    """Os pontos de falta ganham o rótulo do ponto de tem mais perto."""
    if not falta.any() or not tem.any():
        return
    fy, fx = np.nonzero(tem)
    y, x = np.nonzero(falta)
    i = _perto((y, x), (fy, fx))
    lab[y, x] = lab[fy[i], fx[i]]


def _manchas(lab):
    """As manchas de um mapa de rótulos (4 vizinhos), sem o vazio: [(rótulo, ys, xs)]."""
    seen = np.zeros(lab.shape, bool)
    H, W = lab.shape
    out = []
    for y0, x0 in zip(*np.nonzero(lab)):
        if seen[y0, x0]:
            continue
        v, todo, ps = lab[y0, x0], [(y0, x0)], []
        seen[y0, x0] = True
        while todo:
            y, x = todo.pop()
            ps.append((y, x))
            for a, b in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
                if 0 <= a < H and 0 <= b < W and not seen[a, b] and lab[a, b] == v:
                    seen[a, b] = True
                    todo.append((a, b))
        out.append((v, np.array([p[0] for p in ps]), np.array([p[1] for p in ps])))
    return out


def _sem_ciscos(lab, menor, livres=(), onde=None):
    """Tira as manchinhas: cada uma vira a cor vizinha mais comum. livres: rótulos que ficam mesmo pequenos."""
    H, W = lab.shape
    for v, ys, xs in sorted(_manchas(lab), key=lambda c: len(c[1])):
        if len(ys) > menor or v in livres or (onde is not None and not onde[ys, xs].all()):
            continue
        viz = {}
        for y, x in zip(ys, xs):
            for a, b in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
                if 0 <= a < H and 0 <= b < W and lab[a, b] not in (v, VAZIO, LINHA):
                    viz[int(lab[a, b])] = viz.get(int(lab[a, b]), 0) + 1
        if viz:
            lab[ys, xs] = max(viz, key=viz.get)


# ------------------------------------------------------------------------------------------------ as cores da folha
def lab_de(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def longe(a, b):
    """Quanto duas cores são de peças diferentes: a sombra da mesma cor muda a luz e perde um pouco da cor, mas o tom fica."""
    dl = 0.36 * (a[0] - b[0])
    ca, cb = math.hypot(a[1], a[2]), math.hypot(b[1], b[2])
    pouco, muito = (a, b) if a[0] < b[0] else (b, a)            # na sombra a cor cai junto com a luz: o que foge disso é outra cor (o dourado e o creme)
    cp, cm = math.hypot(pouco[1], pouco[2]), math.hypot(muito[1], muito[2])
    dc = max(0.42 * abs(ca - cb), 0.8 * abs(cp - cm * max(0.0, pouco[0]) / max(1.0, muito[0])) - 6)
    dh2 = max(0.0, (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 - (ca - cb) ** 2)
    return math.sqrt(dl * dl + dc * dc + dh2)


def junta_cores(px, tom=7.5, familia=16.0):
    """As cores lisas da folha, em dois níveis: os tons (tom) e as famílias, que juntam a luz e a sombra da mesma cor. px: n x 3.
    Devolve (cor de cada tom, família de cada tom, tom de cada px, com -1 no que não é cor de nenhum: a mistura do contorno; os
    tons de poucos blocos, que são um detalhe do desenho)."""
    from PIL import Image
    im = Image.fromarray(px[None].astype(np.uint8)).quantize(colors=40, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    idx = np.asarray(im)[0]
    grupos = []
    for v in np.unique(idx):
        m = idx == v
        grupos.append((lab_de(np.median(px[m], 0)), int(m.sum()), [len(grupos)]))

    def junta(gs, limite):
        gs = list(gs)
        while len(gs) > 1:
            d, i, j = min((longe(a[0], b[0]), i, j) for i, a in enumerate(gs) for j, b in enumerate(gs) if i < j)
            if d > limite:
                break
            a, b = gs[i], gs[j]
            n = a[1] + b[1]
            gs[i] = ((a[0] * a[1] + b[0] * b[1]) / n, n, a[2] + b[2])
            del gs[j]
        return sorted(gs, key=lambda g: -g[1])

    tons = junta(grupos, tom)
    fam = np.zeros(len(tons), int)
    for k, g in enumerate(junta([(t[0], t[1], [i]) for i, t in enumerate(tons)], familia)):
        fam[g[2]] = k
    lp = lab_de(px)
    dist = np.stack([[longe(p, t[0]) for t in tons] for p in lp])
    rot = dist.argmin(1)
    perto = dist.min(1)
    rot[(perto > 13) & (lp[:, 0] < 48)] = -1
    sobra = np.nonzero((perto > 13) & (lp[:, 0] >= 40) & (rot >= 0))[0]    # poucos blocos de uma cor só deles: a medalha da coleira, a cor do olho
    livres = []
    while len(sobra) >= 3:
        d = np.array([longe(lp[i], lp[j]) for i in sobra for j in sobra]).reshape(len(sobra), -1)
        i = int((d < 9).sum(1).argmax())
        turma = sobra[d[i] < 9]
        if len(turma) < 3:
            break
        rot[turma] = len(tons)
        fam = np.append(fam, fam.max() + 1)
        livres.append(len(tons))
        tons.append((lp[turma].mean(0), len(turma), []))
        sobra = np.array([j for j in sobra if j not in set(turma)], int)
    cores = []
    for k in range(len(tons)):
        m = rot == k
        if not m.any():
            cores.append(np.zeros(3))
            continue
        light = lp[m][:, 0]
        cores.append(np.median(px[m][light >= np.median(light)], 0))       # a cor na luz, e não na sombra
    return cores, fam, rot, livres


def f_lab(f, y, x):
    return lab_de(f[y, x, :3])


def de_la(c):
    """A cor do lado de lá: a mesma, na sombra. Só escurecer deixava o creme cinza, e o site copiou; na sombra o tom fica mais quente."""
    return np.clip(0.87 * 255 * (np.asarray(c, float) / 255) ** 1.35, 0, 255)


def para_xadrez(c):
    """A cor da peça, clareada se for escura demais para o xadrez aparecer."""
    c = np.asarray(c, float)
    m = float(c @ (0.299, 0.587, 0.114))
    if m < CLARO_MINIMO:
        c = c + (CLARO_MINIMO - m)
    return np.clip(c, 0, 238)


# ------------------------------------------------------------------------------------------------ a criatura aprovada
class Pele:
    """figuras: {direção: RGBA da figura aprovada na caixa dela (com o pé na linha do boneco)}; W, H: a caixa dos quadros da animação."""

    def __init__(self, body, apoio, figuras, W, H):
        self.body, self.apoio, self.W, self.H = body, apoio, W, H
        self.fig, self.base = {}, {}
        for d, f in figuras.items():
            if f.shape[:2] != (H, W):                                   # a folha saiu numa caixa menor que a da animação
                yy = ((np.arange(H) + 0.5) * f.shape[0] / H).astype(int)
                xx = ((np.arange(W) + 0.5) * f.shape[1] / W).astype(int)
                f = f[yy][:, xx]
            self.fig[d] = f
            self.base[d] = Esqueleto(body, d, W, H, {"_cyc": "pose", "_k": 0}, apoio)
        self._cores()
        v, n = np.unique(np.concatenate([a[a > 0] for a in self.mapa.values()]), return_counts=True)
        self.geral = int(v[n.argmax()])                                 # a cor que a criatura mais tem
        self._dono_de, self.sob = {}, {}
        ordem = sorted(self.fig, key=lambda d: d in ("N", "S"))         # de lado primeiro: é onde a cauda se vê inteira
        self.camadas = {d: self._separa(d) for d in ordem}

    # ---- cada bloco da folha vira a cor lisa da peça dele
    def _cores(self):
        dirs = list(self.fig)
        lisos, pontos = [], {}
        borda = lab_de(np.median(np.concatenate([self.fig[d][..., :3][_beira(self.fig[d][..., 3] > 0)] for d in dirs]), 0))
        for d in dirs:
            f = self.fig[d]
            m = f[..., 3] > 0
            lab3 = np.zeros(m.shape + (3,))
            lab3[m] = lab_de(f[..., :3][m])
            L = lab3[..., 0]
            miolo = m & ~_beira(m)
            cor = np.hypot(lab3[..., 1], lab3[..., 2])
            escuro = m & (L < np.where(cor > 13, ESCURO - 6, ESCURO))   # um marrom escuro é cor de orelha, e não traço
            for y, x in zip(*np.nonzero(m & ~escuro & (L < 36))):       # a cor do contorno, às vezes puxada para o vinho
                escuro[y, x] = longe(lab3[y, x], borda) < 10
            grande = np.zeros_like(m)                                   # preto de verdade (meia da raposa, corpo do corvo), e não traço
            dentro = escuro & miolo
            q = dentro[:-1, :-1] & dentro[1:, :-1] & dentro[:-1, 1:] & dentro[1:, 1:]
            cheio = np.zeros_like(m)
            for a in (0, 1):
                for b in (0, 1):
                    cheio[a:m.shape[0] - 1 + a, b:m.shape[1] - 1 + b] |= q
            for _, ys, xs in _manchas(cheio.astype(int)):
                if len(ys) >= 9:
                    grande[ys, xs] = True
            quase = miolo & ~escuro & (L < 31)                          # o miolo de um focinho preto, um pouco mais claro que a beira dele
            for _, ys, xs in _manchas(quase.astype(int)):
                p = np.pad(escuro | (m & _beira(m) & (L < 31)), 1)
                perto = [int(p[y, x + 1]) + int(p[y + 2, x + 1]) + int(p[y + 1, x]) + int(p[y + 1, x + 2]) for y, x in zip(ys, xs)]
                if max(np.ptp(ys), np.ptp(xs)) <= 1 and min(perto) >= 1 and sum(perto) >= 2 * len(ys):
                    escuro[ys, xs] = True
            traco = escuro & ~grande
            liso = (miolo | (m & (L > max(48, borda[0] + 22)))) & ~traco  # uma medalha na beira não tem contorno por fora
            pontos[d] = (m, liso, traco)
            lisos.append(f[..., :3][liso])
        px = np.concatenate(lisos)
        cores, self.familia, rot, livres = junta_cores(px)
        self.livres = [PRIMEIRA + 2 * k + lado for k in livres for lado in (0, 1)]
        self.cores = [para_xadrez(c) for c in cores]
        self.origem = [np.asarray(c) for c in cores]
        self.mapa, self.traco = {}, {}
        at = 0
        for d in dirs:
            m, liso, traco = pontos[d]
            lab = np.zeros(m.shape, int)
            n = int(liso.sum())
            r = rot[at:at + n]
            at += n
            lab[liso] = np.where(r < 0, 0, PRIMEIRA + 2 * r)
            for v in livres:                                            # o detalhe pequeno inteiro: a sombra e o brilho da medalha vão com ela
                alvo = lab_de(np.asarray(cores[v]))
                for _ in range(2):
                    dele = lab == PRIMEIRA + 2 * v
                    viz = _viz(dele) & liso & ~dele & (lab > 0)
                    for y, x in zip(*np.nonzero(viz)):
                        dela = lab_de(np.asarray(cores[(lab[y, x] - PRIMEIRA) // 2]))
                        ate = longe(f_lab(f, y, x), alvo)
                        if ate < 15 and ate < longe(f_lab(f, y, x), dela) + 3 and dele.sum() < 14:
                            lab[y, x] = PRIMEIRA + 2 * v
            traco = traco | (liso & (lab == 0))
            _enche(lab, m & (lab == 0), lab > 0)
            self._sombra(lab)
            self.mapa[d], self.traco[d] = lab, traco

    def _sombra(self, lab):
        """A sombra e o brilho de uma cor viram a cor; uma mancha cheia de outro tom (a orelha mais escura, a ponta da cauda) fica."""
        soma = {}
        for v, n in zip(*np.unique(lab[lab > 0], return_counts=True)):
            f = self.familia[(v - PRIMEIRA) // 2]
            soma.setdefault(f, []).append((n, int(v)))
        geral = {f: max(ns)[1] for f, ns in soma.items()}
        for v, ys, xs in _manchas(lab):
            f = self.familia[(v - PRIMEIRA) // 2]
            if v == geral[f]:
                continue
            m = np.zeros(lab.shape, bool)
            m[ys, xs] = True
            miolo = int((m & ~_beira(m)).sum())
            if miolo < 2 or miolo < 0.12 * len(ys):
                lab[m] = geral[f]

    # ---- cada bloco da folha vai para a parte do corpo dele
    def _separa(self, d):
        b, lab, tr = self.base[d], self.mapa[d], self.traco[d]
        m = lab > 0
        ys, xs = np.nonzero(b.dono >= 0)
        y, x = np.nonzero(m)
        i = _perto((y, x), (ys, xs))
        dono = np.full(m.shape, -1)
        dono[y, x] = b.dono[ys[i], xs[i]]
        fora = np.zeros_like(m)
        fora[y, x] = (y - ys[i]) ** 2 + (x - xs[i]) ** 2 >= 4
        braco = np.isin(b.dono, MEMBROS)
        for _, py, px in _manchas((fora & ((dono == TRONCO) | ((dono == CAUDA) & (self.body == "flutuante")))).astype(int)):
            if len(py) >= 4 and braco.any():                             # uma manga larga, uma pena: o que sobra colado num membro é dele
                by, bx = np.nonzero(braco)
                j = _perto((py, px), (by, bx))
                if ((py - by[j]) ** 2 + (px - bx[j]) ** 2).min() <= 9:
                    dono[py, px] = b.dono[by[j], bx[j]]
        area = int(m.sum())
        for _ in range(8):                                               # de frente, o pé da cauda atrás da cabeça é da cauda
            acima = np.zeros_like(m)
            acima[1:] = (dono == CAUDA)[:-1]
            pe = (dono == CABECA) & (b.dono < 0) & acima
            if d != "S" or not pe.any():
                break
            dono[pe] = CAUDA
        for v, py, px in _manchas(lab):                                  # uma peça inteira (o lenço, a ponta da cauda) é de uma parte só
            if len(py) < 0.16 * area:
                q, n = np.unique(dono[py, px], return_counts=True)
                if n.max() >= 0.5 * len(py):
                    dono[py, px] = q[n.argmax()]
            if self.body == "quadrupede" and int(self._fam(v)) != int(self._fam(self.geral)):
                q, n = np.unique(dono[py, px], return_counts=True)
                g = int(q[n.argmax()])                                   # a mancha do peito e a medalha, na altura do ombro, são do corpo
                if g in MEMBROS and len(py) < 0.16 * area:
                    ly = np.nonzero(b.m[g])[0]
                    if py.mean() < ly.min() + 0.5 * np.ptp(ly):
                        dono[py, px] = TRONCO
        lado = next((x for x in ("E", "R") if x in self._dono_de), None)
        if d == "N" and lado and self.body == "quadrupede" and (dono == CAUDA).any():
            v, n = np.unique(self._fam(self.mapa[lado][self._dono_de[lado] == CAUDA]), return_counts=True)
            da_cauda = set(v[n >= 0.08 * n.sum()]) - {int(self._fam(self.geral))}
            for v, py, px in _manchas(np.where(dono == TRONCO, lab, 0)):  # de costas: a ponta da cauda, de outra cor, vai com ela
                if int(self._fam(v)) in da_cauda and len(py) < 0.08 * area:
                    cy, cx = np.nonzero(dono == CAUDA)
                    j = _perto((py, px), (cy, cx))
                    if ((py - cy[j]) ** 2 + (px - cx[j]) ** 2).min() <= 9:
                        dono[py, px] = CAUDA
        self._dono_de[d] = dono
        branco = np.zeros_like(m)
        q = lab_de(self.fig[d][..., :3][m])                              # o brilho do olho: claro e quase sem cor, mesmo um pouco cinza ou azulado
        branco[m] = (q[:, 0] > 70) & (np.hypot(q[:, 1], q[:, 2]) < 14)
        out = {}
        for g in range(GRUPOS):
            vis = m & (dono == g)
            sob = b.m[g] & (b.dono != g)                                 # o que outra parte cobre na folha
            c = lab.copy()
            c[~vis] = 0
            if g == CABECA:
                olho = tr & vis & ~_beira(m)
                claro = branco & vis & _viz(_viz(tr & vis) | (tr & vis))
                _sem_ciscos(c, 1, self.livres)
                c[claro & self._pequeno(claro)] = BRANCO
                c[olho] = LINHA                                          # o contorno de fora é refeito no quadro
                _enche(c, tr & vis & ~olho, (c >= PRIMEIRA))
            else:
                _sem_ciscos(c, 1)
                _sem_ciscos(c, 2, self.livres)
            self.sob[d, g] = sob & ~vis
            if g == TRONCO and self.body == "quadrupede" and vis.any():
                sob = sob | (self._barriga(vis, dono, b.m[g]) & ~vis)
                self.sob[d, g] = sob & ~vis
            if g in (TRONCO, CAUDA) and vis.any():
                _enche(c, sob & ~vis, vis)
                if g == TRONCO and (dono == CABECA).any():               # atrás da cabeça vai a cor do corpo, e não a da coleira
                    meio = np.nonzero(dono == CABECA)[0].mean()
                    acima = sob & ~vis & (dono == CABECA) & (np.arange(m.shape[0])[:, None] < meio)
                    c[acima] = self.geral
            out[g] = c
        return out

    @staticmethod
    def _barriga(vis, dono, corpo):
        """O que falta do corpo atrás das pernas: a linha da barriga da folha segue reta de uma perna à outra, sem degrau quando elas saem da frente."""
        H, W = vis.shape
        perna = np.isin(dono, MEMBROS)
        baixo = {}
        for x in np.nonzero(corpo.any(0))[0]:
            ys = np.nonzero(vis[:, x])[0]
            if len(ys) and (ys[-1] + 1 >= H or not perna[ys[-1] + 1:, x].any()):
                baixo[int(x)] = int(ys[-1])
        out = np.zeros((H, W), bool)
        if len(baixo) < 2:
            return out
        xs = sorted(baixo)
        for x in range(xs[0], xs[-1] + 1):
            fim = int(round(np.interp(x, xs, [baixo[i] for i in xs])))
            ys = np.nonzero(corpo[:, x])[0]
            if len(ys):
                out[ys[0]:max(fim, ys[-1]) + 1, x] = True
        return out

    @staticmethod
    def _pequeno(m):
        """Só as manchas pequenas de branco (o branco do olho), e não uma cara branca."""
        out = np.zeros_like(m)
        for _, ys, xs in _manchas(m.astype(int)):
            if len(ys) <= 8:
                out[ys, xs] = True
        return out

    # ---- um quadro
    def quadro(self, d, params):
        """O quadro da animação em códigos: a forma e as cores da folha na pose do esqueleto."""
        dd = "E" if d == "R" else d
        src = d if d in self.fig else dd
        e, b = Esqueleto(self.body, d, self.W, self.H, params, self.apoio), self.base[src]
        H, W = self.H, self.W
        out, z = np.zeros((H, W), int), np.full((H, W), -1e9)
        peito = out, z
        quem = np.full((H, W), -1)
        for g in range(GRUPOS):
            if not e.m[g].any():
                continue
            c = self._membro(g, e, b, src) if g in MEMBROS else self._massa(g, e, b, src)
            m = c > 0
            if not m.any():
                continue
            ys, xs = np.nonzero(e.m[g])
            y, x = np.nonzero(m)
            i = _perto((y, x), (ys, xs))
            zz = np.full((H, W), -1e9)
            zz[y, x] = e.z[g][ys[i], xs[i]]
            up = zz > z
            out[up], z[up], quem[up] = c[up], zz[up], g
            if g == TRONCO:                                             # a medalha fica por cima da perna em qualquer lado; de frente, o peito de outra cor e a coleira também
                frente = (self._fam(c) != self._fam(self.geral)) if dd == "S" else np.isin(c, self.livres)
                peito = c, np.where(m & frente, zz + (4 if dd == "S" else 9) * e.k, -1e9)
        if e.m[TRONCO].any():
            up = np.isin(quem, MEMBROS) & (peito[1] > z)
            out[up], z[up], quem[up] = peito[0][up], peito[1][up], TRONCO
        for _, ys, xs in _manchas(((quem == CAUDA) & (quem >= 0)).astype(int)):     # só um fiapo da cauda aparece atrás da cabeça: volta desenhado
            if len(ys) < 12:
                out[ys, xs], quem[ys, xs] = 0, -1
        if e.m[TRONCO].any() and dd != "N":                             # a cabeça recua e abre uma fresta em cima do peito: fecha com o corpo
            for x in range(W):
                topo = np.nonzero(quem[:, x] == CABECA)[0]
                if len(topo) and topo[-1] + 1 < H and out[topo[-1] + 1, x] == 0:
                    y0 = topo[-1] + 1
                    y1 = y0
                    while y1 < H and out[y1, x] == 0:
                        y1 += 1
                    if y1 < H and y1 - y0 <= 4 and quem[y1, x] == TRONCO:
                        out[y0:y1, x], quem[y0:y1, x], z[y0:y1, x] = out[y1, x], TRONCO, z[y1, x]
        for g in DE_LA:                                                 # uma lasca da perna de lá atrás da de cá volta desenhada como um caroço
            for _, ys, xs in _manchas((quem == g).astype(int)):
                if len(ys) < max(5, 0.12 * e.m[g].sum()) and self.body == "quadrupede":
                    out[ys, xs], quem[ys, xs] = 0, -1
        for _ in range(2):                                              # um bloco sozinho para fora das costas também
            p = np.pad(out > 0, 1).astype(int)
            so = (quem == TRONCO) & (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] <= 1) & ~np.isin(out, self.livres)
            out[so], quem[so] = 0, -1
        return self._contorno(out, z, quem, e.k)

    def _fam(self, c):
        """A família de cor de cada código (os tons da mesma cor são uma só); -1 no contorno e no vazio."""
        t = np.append(self.familia, -1)
        c = np.asarray(c)
        return t[np.where(c >= PRIMEIRA, (c - PRIMEIRA) // 2, len(self.familia))]

    def _massa(self, g, e, b, src):
        """Cabeça, tronco e cauda: a forma da folha acompanha as peças do esqueleto."""
        fonte = self.camadas[src][g]
        H, W = fonte.shape
        if g == CAUDA and self.body != "flutuante":                     # quase escondida na folha (de frente): a do esqueleto, com as cores de outro lado
            a_vista = {d: (self._dono_de[d] == CAUDA).sum() / max(1, self.base[d].m[CAUDA].sum()) for d in self.fig}
            if src == "S" or a_vista[src] < 0.6:
                return self._cauda_do_boneco(e, max(a_vista, key=a_vista.get))
        P, B = e.do_grupo(g), b.do_grupo(g)
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        if g == CABECA:
            i, j = P[0], B[0]                                           # a peça da cabeça; o focinho e as orelhas vão com ela
            qy, qx = self._rigido(e.pecas[i], b.pecas[j], yy, xx)
        elif g == CAUDA and self.body != "flutuante":
            qy, qx = self._cauda([e.pecas[i] for i in P], [b.pecas[j] for j in B], yy, xx)
        else:
            sw = np.zeros((H, W))
            qy, qx = np.zeros((H, W)), np.zeros((H, W))
            for i, j in zip(P, B):
                ay, ax = _volta(e.pecas[i], b.pecas[j], yy, xx) if self.body == "flutuante" else self._rigido(e.pecas[i], b.pecas[j], yy, xx)
                w = 1.0 / (0.6 + self._fora(e.pecas[i], yy, xx)) ** 3
                sw += w
                qy, qx = qy + w * ay, qx + w * ax
            qy, qx = qy / sw, qx / sw
        iy, ix = np.round(qy).astype(int), np.round(qx).astype(int)
        ok = (iy >= 0) & (iy < H) & (ix >= 0) & (ix < W)
        c = np.zeros((H, W), int)
        c[ok] = fonte[iy[ok], ix[ok]]
        tapado = np.zeros((H, W), bool)
        tapado[ok] = self.sob[src, g][iy[ok], ix[ok]]
        if g == TRONCO and self.body == "quadrupede" and src not in ("S", "N"):
            tapado[ok] &= ~self.base[src].m[TRONCO][iy[ok], ix[ok]] & (iy[ok] < 0)
        c[tapado & (e.dono < 0)] = 0                                    # o que a folha não mostra não aparece onde o esqueleto está vazio
        return c

    @staticmethod
    def _rigido(p, q, yy, xx):
        """O ponto anda junto com o meio da peça; estica só se a peça mudou de tamanho (o slime, o fantasma que some)."""
        fx, fy = q[3] / max(p[3], 0.5), q[4] / max(p[4], 0.5)
        fx, fy = (1.0 if abs(f - 1) < 0.03 else f for f in (fx, fy))
        px, py = (p[1][0] + p[2][0]) / 2, (p[1][1] + p[2][1]) / 2
        qx, qy = (q[1][0] + q[2][0]) / 2, (q[1][1] + q[2][1]) / 2
        dx, dy = (qx - px, qy - py)
        if fx == 1.0:
            dx, px, qx = round(dx), 0.0, round(dx)
        if fy == 1.0:
            dy, py, qy = round(dy), 0.0, round(dy)
        return (yy - py) * fy + qy, (xx - px) * fx + qx

    @staticmethod
    def _fora(p, yy, xx):
        n, u, v = _local(p, yy, xx)
        if n is None:
            return np.maximum(0.0, (np.hypot(u, v) - 1) * min(p[3], p[4]))
        t = np.clip(u, 0, 1)
        return np.maximum(0.0, np.hypot((u - t) * n, v) - p[3])

    def _cauda_do_boneco(self, e, d):
        b = self.base[d]
        faixas = self._faixas(self.camadas[d][CAUDA], [b.pecas[j] for j in b.do_grupo(CAUDA)])
        return self._pinta_osso(e, CAUDA, faixas)

    def _cores_da_asa(self):
        """As famílias de cor das asas abertas, de frente e de costas: de lado, a barriga aparece no lugar da asa de cá."""
        d = [x for x in ("N", "S") if x in self.camadas] or list(self.camadas)
        px = np.concatenate([self._fam(self.camadas[x][g][self.camadas[x][g] > 0]) for x in d for g in (FD, FE)])
        v, n = np.unique(px, return_counts=True)
        return v[n >= 0.08 * n.sum()] if len(v) else v

    def _pinta_osso(self, e, g, faixas):
        """A forma do esqueleto, com o bloco do contorno, pintada com as faixas de cada peça."""
        c = np.zeros((self.H, self.W), int)
        ys, xs = np.nonzero(e.m[g])
        y, x = np.nonzero(_viz(e.m[g]) | e.m[g])
        it = e.i[g][ys, xs][_perto((y, x), (ys, xs))]
        P = e.do_grupo(g)
        for i in np.unique(it):
            s = it == i
            n, u, _ = _local(e.pecas[i], y[s].astype(float), x[s].astype(float))
            f = [self.geral if v is None else v for v in faixas[min(P.index(i), len(faixas) - 1)]]
            k = np.zeros(int(s.sum()), int) if n is None else np.clip((u * len(f)).astype(int), 0, len(f) - 1)
            c[y[s], x[s]] = np.array(f)[k]
        return c

    @staticmethod
    def _eixo(p, yy, xx):
        """A distância ao osso da peça."""
        n, u, v = _local(p, yy, xx)
        if n is None:
            return np.hypot(u * p[3], v * p[4])
        return np.hypot((u - np.clip(u, 0, 1)) * n, v)

    @staticmethod
    def _cauda(P, B, yy, xx):
        """A cauda inteira, sem deformar: gira e anda com a raiz e a ponta do esqueleto."""
        (ra, ta), (rb, tb) = ((c[0][1], c[-1][2]) for c in (P, B))
        va, vb = (ta[0] - ra[0], ta[1] - ra[1]), (tb[0] - rb[0], tb[1] - rb[1])
        ang = 0.0
        if min(math.hypot(*va), math.hypot(*vb)) > 6:
            ang = math.atan2(vb[1], vb[0]) - math.atan2(va[1], va[0])
            ang = math.atan2(math.sin(ang), math.cos(ang))
            if abs(ang) < math.radians(7):
                ang = 0.0
        if ang == 0.0:
            mx = round((rb[0] + tb[0] - ra[0] - ta[0]) / 2)
            my = round((rb[1] + tb[1] - ra[1] - ta[1]) / 2)
            return yy + my, xx + mx
        c, s = math.cos(ang), math.sin(ang)
        dx, dy = xx - ra[0], yy - ra[1]
        return rb[1] + dx * s + dy * c, rb[0] + dx * c - dy * s

    def _membro(self, g, e, b, src):
        """Perna, asa ou braço: a forma do esqueleto, com as cores que a folha tem naquele pedaço."""
        H, W = e.i[g].shape
        P = e.do_grupo(g)
        fonte, B, bm = self.camadas[src][g], b.do_grupo(g), b
        if (fonte > 0).sum() < 0.35 * b.m[g].sum() or not (fonte > 0).any():
            alt = self.camadas[src][PAR[g]]
            if (alt > 0).sum() > (fonte > 0).sum():                     # escondida na folha: a do outro lado
                fonte, B = alt, b.do_grupo(PAR[g])
        c = np.zeros((H, W), int)
        m = _viz(e.m[g]) | e.m[g]                                       # com o bloco do contorno
        ys, xs = np.nonzero(e.m[g])
        y, x = np.nonzero(m)
        it = e.i[g][ys, xs][_perto((y, x), (ys, xs))]
        if not (fonte > 0).any() or len(P) != len(B):
            c[m] = self.geral
            return c + (g in DE_LA) * (c >= PRIMEIRA)
        fy, fx = np.nonzero(fonte)
        if e.ossos(g):                                                  # asa: ponto a ponto
            for i in np.unique(it):
                s = it == i
                qy, qx = _volta(e.pecas[i], bm.pecas[B[P.index(i)]], y[s].astype(float), x[s].astype(float))
                n = _perto((qy, qx), (fy, fx))
                c[y[s], x[s]] = fonte[fy[n], fx[n]]
            boas = self._cores_da_asa()
            v, q = np.unique(fonte[fonte > 0], return_counts=True)
            certa = np.isin(self._fam(v), boas)
            if certa.any():
                c[(c > 0) & ~np.isin(self._fam(c), boas)] = v[certa][q[certa].argmax()]
            _sem_ciscos(c, 3)
        else:                                                           # perna: faixas ao longo do osso
            faixas = self._faixas(fonte, [bm.pecas[j] for j in B])
            irma = self.camadas[src][PAR[g]]
            if g in DE_LA and len(faixas) == 3 and (irma > 0).any():
                cor = self._faixas(irma, [b.pecas[j] for j in b.do_grupo(PAR[g])])[2][0]
                if self._fam(cor) != self._fam(faixas[0][0]) and self._pata_igual(g, src, cor):
                    faixas[2] = [cor] * len(faixas[2])
                    faixas[1][-1] = cor
            c = self._pinta_osso(e, g, faixas)
            _sem_ciscos(c, 3)
        return c + (g in DE_LA) * (c >= PRIMEIRA)

    def _pata_igual(self, g, src, cor):
        """A pata de lá é da cor da de cá? De lado ela fica quase escondida, então quem diz é a figura de frente (as da frente) ou a de costas (as de trás)."""
        fam = self._fam(cor)
        tem = lambda d: d in self.camadas and int(((self.camadas[d][g] > 0) & (self._fam(self.camadas[d][g]) == fam)).sum())
        if tem(src) >= 4:
            return True
        d = "S" if g == FE else "N"
        return tem(d) >= 4 if d in self.camadas and (self.camadas[d][g] > 0).sum() >= 12 else True

    @staticmethod
    def _faixas(fonte, pecas, n=6):
        """Por peça do membro, a cor que mais aparece em cada sexto do comprimento."""
        fy, fx = (v.astype(float) for v in np.nonzero(fonte))
        cor = fonte[fonte > 0]
        fora = np.stack([Pele._eixo(p, fy, fx) for p in pecas])
        dono = fora.argmin(0)
        out, ultima = [], None
        for i, p in enumerate(pecas):
            m, u, _ = _local(p, fy, fx)
            linha = []
            for k in range(n):
                s = (dono == i) & ((np.zeros(len(fy), int) if m is None else np.clip((u * n).astype(int), 0, n - 1)) == k)
                if s.sum() >= 2:
                    v, q = np.unique(cor[s], return_counts=True)
                    linha.append(int(v[q.argmax()]))
                else:
                    linha.append(None)
            out.append(linha)
        chato = [(i, k) for i in range(len(out)) for k in range(n)]
        for i, k in chato:                                              # o que não aparece na folha segue o pedaço anterior
            if out[i][k] is None:
                out[i][k] = ultima
            ultima = out[i][k]
        for i, k in reversed(chato):
            if out[i][k] is None:
                out[i][k] = ultima
            ultima = out[i][k]
        if len(pecas) == 3 and len(cor):                                # a pata: a cor do fim da perna na folha, inteira
            baixo = cor[fy >= fy.max() - 2]
            v, q = np.unique(baixo, return_counts=True)
            out[2] = [int(v[q.argmax()])] * n
            out[1][-1] = out[2][0]
        return out

    def _contorno(self, c, z, quem, k):
        """O contorno de 1 bloco por fora e entre as partes que passam uma na frente da outra; sem furos nem pedaços soltos."""
        H, W = c.shape
        m = c > 0
        sol = _manchas(m.astype(int))
        if sol:
            maior = max(len(s[1]) for s in sol)
            for _, ys, xs in sol:
                if len(ys) < max(6, 0.03 * maior):
                    c[ys, xs], quem[ys, xs] = 0, -1
        furo = _manchas((c == 0).astype(int))
        for _, ys, xs in furo:                                          # um furo pequeno entre duas partes volta desenhado
            if len(ys) <= 5 and ys.min() > 0 and xs.min() > 0 and ys.max() < H - 1 and xs.max() < W - 1:
                f = np.zeros_like(m)
                f[ys, xs] = True
                n = c > 0
                _enche(c, f, n)
                qy, qx = np.nonzero(n)
                i = _perto((ys, xs), (qy, qx))
                quem[ys, xs], z[ys, xs] = quem[qy[i], qx[i]], z[qy[i], qx[i]]
        m = c > 0
        _sem_ciscos(c, 2, self.livres, onde=(quem != CABECA))
        linha, pescoco = _beira(m), np.zeros_like(m)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            q = np.roll(np.roll(quem, dy, 0), dx, 1)
            zz = np.roll(np.roll(z, dy, 0), dx, 1)
            dif = m & (q >= 0) & (q != quem)
            cc = np.roll(np.roll(c, dy, 0), dx, 1)
            cabeca = (q == CABECA) | (quem == CABECA)                   # na beira da cabeça, a coleira e o que já tem outra cor não precisam de traço
            dif &= ~cabeca | ((cc != LINHA) & (self._fam(cc) == self._fam(c)))
            corte = np.where((q == CABECA) | (quem == CABECA), 1.4, 2.6) * k
            corta = dif & (zz > z + corte)
            pescoco |= corta & cabeca
            linha |= corta & ~cabeca
            perna = np.isin(q, MEMBROS) & np.isin(quem, MEMBROS)
            linha |= dif & perna & (zz > z)                             # duas pernas juntas nunca viram uma
        for _, ys, xs in _manchas((pescoco | linha).astype(int)):       # um traço picado embaixo da cabeça volta desenhado
            if len(ys) < 8:
                pescoco[ys, xs] = False
        for _, ys, xs in _manchas((pescoco & ~linha).astype(int)):
            if len(ys) < 3:
                pescoco[ys, xs] = False
        if self.body == "flutuante":
            pescoco[:] = False                                          # a cabeça e o corpo são uma coisa só
        medalha = np.isin(c, self.livres) & (quem != CABECA)            # um detalhe na beira do corpo fica com a cor dele
        c[(linha | pescoco) & ~medalha] = LINHA
        for _ in range(3):                                              # o contorno por fora tem 1 bloco: o que engrossa sai
            fora = (c == LINHA) & (quem != CABECA) & _beira(c > 0) & ~_viz((c > 0) & (c != LINHA))
            if not fora.any():
                break
            c[fora] = VAZIO
        for _, ys, xs in _manchas((c > 0).astype(int)):                 # um risco solto, sem nada dentro
            if len(ys) < 14 and (c[ys, xs] == LINHA).all():
                c[ys, xs] = VAZIO
        return c

    # ---- em cores
    def pinta(self, c, X, Y):
        rgb = np.zeros(c.shape + (3,), int)
        rgb[:] = (255, 0, 255)
        rgb[c == LINHA], rgb[c == BRANCO] = COR_LINHA, COR_BRANCO
        sign = np.where((X + Y) % 2 == 0, 1, -1)
        regua, areas = np.zeros(c.shape, int), _manchas(np.where(c >= PRIMEIRA, c, 0))
        for _, ys, xs in areas:
            if len(ys) >= LISO * (c > 0).sum() or len(ys) == max(len(t[1]) for t in areas):
                regua[ys, xs] = 1
        for k, cor in enumerate(self.cores):
            for lado in (0, 1):
                m = c == PRIMEIRA + 2 * k + lado
                rgb[m] = np.clip((de_la(cor) if lado else np.asarray(cor)) + (sign[m] * XADREZ * regua[m])[:, None], 0, 250)
        return rgb.astype(np.uint8)

    # ---- o que o texto do pedido conta
    def patas(self, d, params):
        """Onde está a ponta de cada perna do quadrúpede no quadro: [(nome em inglês, coluna, linha da sola)], da esquerda para a direita na imagem."""
        e = Esqueleto(self.body, d, self.W, self.H, params, self.apoio)
        lado = {"S": ("viewer's left", "viewer's right"), "N": ("viewer's right", "viewer's left")}.get(d, ("near, lighter", "far, darker"))
        out = []
        for g, par, qual in ((FD, "front", 0), (FE, "front", 1), (TD, "back", 0), (TE, "back", 1)):
            if not e.m[g].any():
                continue
            p = e.pecas[e.do_grupo(g)[-1]]
            ys = np.nonzero(e.i[g] == e.do_grupo(g)[-1])[0]
            out.append((f"{par} paw ({lado[qual]})", int(round((p[1][0] + p[2][0]) / 2)), int(ys.max()) + 1 if len(ys) else int(round(p[2][1]))))
        return sorted(out, key=lambda t: t[1])

    def fatos(self, d):
        """[(cor em inglês, hex da folha, onde)] das peças de cor que aparecem no lado d, da maior para a menor, e o tamanho da cabeça (largura, altura)."""
        d = d if d in self.camadas else "E"
        nomes = {CABECA: "head", TRONCO: "body", CAUDA: "hem" if self.body == "flutuante" else "tail"}
        membro = {"voador": "wings", "flutuante": "arms"}.get(self.body, "legs")
        c = self.camadas[d]
        cab = np.nonzero(c[CABECA] > 0)
        tudo, out = {}, []
        corpo = np.nonzero(c[TRONCO] > 0)
        total = sum(int((m >= PRIMEIRA).sum()) for m in c.values())
        for g, m in c.items():
            for v, n in zip(*np.unique(m[m >= PRIMEIRA], return_counts=True)):
                ys, xs = np.nonzero(m == v)
                nome = nomes.get(g, membro if g in (FD, FE) or self.body != "voador" else "feet")
                outro = cab if g == TRONCO else corpo if g == CABECA else None
                if outro is not None and len(outro[0]) and self.body == "quadrupede" and n < 0.12 * total:
                    j = _perto((ys, xs), outro)
                    if np.median(np.hypot(ys - outro[0][j], xs - outro[1][j])) < 3.6 and (g != CABECA or np.median(ys) > cab[0].mean()):
                        nome = "neck"
                tudo.setdefault(int(v), {})
                tudo[int(v)][nome] = tudo[int(v)].get(nome, 0) + int(n)
        juntas = {}                                                     # duas cores com o mesmo nome e tons quase iguais contam como uma
        for v, onde in tudo.items():
            f = int(self._fam(v)) if sum(onde.values()) < 10 else -v
            juntas.setdefault(f, []).append((v, onde))
        for grupo in juntas.values():
            v = max(grupo, key=lambda t: sum(t[1].values()))[0]
            onde = {}
            for _, o in grupo:
                for k, n in o.items():
                    onde[k] = onde.get(k, 0) + n
            n = sum(onde.values())
            if n < 3 or (n < 6 and v not in self.livres):
                continue
            lugar = [k for k in sorted(onde, key=onde.get, reverse=True) if onde[k] >= 0.12 * n]
            rgb = self.origem[(v - PRIMEIRA) // 2]
            out.append((n, nome_da_cor(rgb), "#%02X%02X%02X" % tuple(int(x) for x in rgb), lugar))
        out.sort(key=lambda t: -t[0])
        size = (int(np.ptp(cab[1])) + 1, int(np.ptp(cab[0])) + 1) if len(cab[0]) else None
        return [t[1:] for t in out], size


def nome_da_cor(rgb):
    """O nome em inglês de uma cor, para o texto do pedido."""
    L, a, b = lab_de(np.asarray(rgb, float))
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360
    if C < 9:
        return "white" if L > 90 else "light grey" if L > 72 else "grey" if L > 42 else "near-black"
    if 66 <= h < 98 and 55 < L < 84 and C > 44:
        return "gold"
    if 45 <= h < 100 and L > 78 and C < 38:
        return "cream"
    if 45 <= h < 90 and L > 64 and C < 48:
        return "tan"
    if 30 <= h < 85 and L < 62 and C < 52:
        return "dark brown" if L < 33 else "brown"
    for fim, nome in ((18, "pink" if L > 60 else "crimson"), (47, "red" if L < 62 and C > 42 else "salmon"), (75, "orange"), (100, "yellow"), (125, "yellow-green"), (165, "green"),
                      (215, "teal"), (262, "blue"), (300, "blue" if L > 30 else "navy"), (335, "purple"), (361, "pink" if L > 60 else "crimson")):
        if h < fim:
            return nome
