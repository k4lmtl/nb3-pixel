"""A pintura no movimento do manequim. O manequim do quadro mais cheio foi a guia: cada pixel da pintura sabe a que parte pertence e
em que lugar da forma está. Em cada quadro a forma do manequim diz onde esse lugar foi parar, e o pixel vai junto; a grade de pixels
não muda de tamanho. Por cima, a luz corre no sentido da matéria, e no que toca uma vez a cor esfria no fim."""

import math

import numpy as np

import anima as N
import camadas as K
import energia as EN
import manequim as M
import pintura as Z


def _soltas(p):
    return all(f["forma"] == "pedacos" for f in p["formas"])


def encaixa(q, m):
    """(escala, x0, y0): pixel da pintura = bloco da guia (a partir do centro) * escala + origem. O corpo é medido sem os pedacinhos."""
    lab, _, _ = M.desenha(m, m["cheio"])
    gy, gx = np.nonzero(lab >= 0)
    mapa = Z.pedacos(q)
    c = mapa > 0 if (mapa > 0).any() else q[..., 3] > 0
    qy, qx = np.nonzero(c)
    corta = lambda v: np.percentile(v, [1, 99])                       # uma ponta mais comprida não estica o resto
    (ax, bx), (ay, by) = corta(gx), corta(gy)
    (cx, dx), (cy, dy) = corta(qx), corta(qy)
    s = math.sqrt(max(dx - cx, 1) / max(bx - ax, 1) * max(dy - cy, 1) / max(by - ay, 1))
    w, h = M.GRADE
    x0, y0 = (cx + dx + 1) / 2 - ((ax + bx + 1) / 2 - w / 2) * s, (cy + dy + 1) / 2 - ((ay + by + 1) / 2 - h / 2) * s
    # acerto fino: a escala e o lugar em que guia e pintura mais se cobrem
    Y, X = np.mgrid[:q.shape[0], :q.shape[1]] + 0.5
    g = lab >= 0

    def nota(s, x0, y0):
        i, j = np.floor((Y - y0) / s + h / 2).astype(int), np.floor((X - x0) / s + w / 2).astype(int)
        ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
        v = ok & g[i.clip(0, h - 1), j.clip(0, w - 1)]
        return (v & c).sum() / max(1, (v | c).sum())
    melhor = (nota(s, x0, y0), s, x0, y0)
    passo = max(1.0, 0.04 * max(dx - cx, dy - cy))
    while passo >= 0.5:
        _, s1, a1, b1 = melhor
        for ks in (0.96, 0.98, 1, 1.02, 1.04):
            for ex in (-passo, 0, passo):
                for ey in (-passo, 0, passo):
                    n = nota(s1 * ks, a1 + ex, b1 + ey)
                    if n > melhor[0]:
                        melhor = (n, s1 * ks, a1 + ex, b1 + ey)
        passo /= 2
    return tuple(float(v) for v in melhor[1:])


def rotula(q, m, enc):
    """A parte de cada pixel (índice), -1 fora. Os pedacinhos soltos vão para a parte de pedacinhos do manequim."""
    s, x0, y0 = enc
    h, w = q.shape[:2]
    Y, X = np.mgrid[:h, :w] + 0.5
    X, Y = (X - x0) / s, (Y - y0) / s
    out = np.full((h, w), -1)
    perto = np.full((h, w), 1e9)
    op = q[..., 3] > 0
    for i, ch, o, _ in M.formas_de(m, m["cheio"]):
        a, b, _, _ = o.uv(X, Y)
        cc = M.corta(m, i, ch[0], Y)
        out[a & cc] = i
        perto[a & cc] = 0
    # o que passou da borda da guia vai com o vizinho mais perto
    falta = op & (out < 0)
    ref = np.where(op, out, -1)
    for _ in range(max(h, w)):
        if not falta.any():
            break
        novo = ref.copy()
        for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            v = np.roll(ref, (a, b), (0, 1))
            k = falta & (novo < 0) & (v >= 0)
            novo[k] = v[k]
        if (novo == ref).all():
            break
        ref = novo
        falta = op & (ref < 0)
    out = np.where(op, ref, -1)
    vista = {i for i, *_ in M.pedacos_de(m, m["cheio"])}               # só as que o site viu na guia
    sol = [i for i, p in enumerate(m["partes"]) if _soltas(p) and i in vista]
    if sol:
        out[Z.pedacos(q) == -1] = sol[-1]
    out[op & (out < 0)] = sol[-1] if sol else 0
    return out


def mascaras(q, m, enc):
    lab = rotula(q, m, enc)
    return {p["nome"]: lab == i for i, p in enumerate(m["partes"])}


def _perto_de(m):
    """Para cada pixel, (y, x) do pixel mais perto que está na máscara."""
    h, w = m.shape
    ty, tx = np.mgrid[:h, :w]
    ty, tx, tem = np.where(m, ty, 0), np.where(m, tx, 0), m.copy()
    Y, X = np.mgrid[:h, :w]
    d = np.where(m, 0.0, 1e9)
    passo = 1
    while passo < max(h, w):
        passo *= 2
    while passo >= 1:                                                 # inundação aos saltos: rápida e quase exata
        for a in (-passo, 0, passo):
            for b in (-passo, 0, passo):
                y2, x2 = np.clip(Y + a, 0, h - 1), np.clip(X + b, 0, w - 1)
                ny, nx, nt = ty[y2, x2], tx[y2, x2], tem[y2, x2]
                nd = np.where(nt, (Y - ny) ** 2 + (X - nx) ** 2, 1e9)
                k = nd < d
                ty, tx, d, tem = np.where(k, ny, ty), np.where(k, nx, tx), np.where(k, nd, d), tem | k
        passo //= 2
    return ty, tx


def folga(m, enc):
    """Quantos pixels faltam em volta para caber o movimento inteiro (o mais que qualquer quadro sai do quadro cheio)."""
    s = enc[0]
    c = [M.desenha(m, t)[1] >= 0 for t in M.horas(m, 8)]
    f = M.desenha(m, m["cheio"])[1] >= 0
    lim = lambda a: (np.nonzero(a.any(0))[0][[0, -1]], np.nonzero(a.any(1))[0][[0, -1]])
    (fx, fy), (tx, ty) = lim(f), lim(np.any(c, 0))
    return int(math.ceil(max(fx[0] - tx[0], tx[1] - fx[1], fy[0] - ty[0], ty[1] - fy[1], 0) * s)) + 3


def anima(q, m, enc, masc, n, cores=None):
    """Os n quadros. cores: as rampas do efeito, no visual 'energia' (energia.py). No que toca uma vez, o quadro mais cheio é a pintura sem mudar nada."""
    s, x0, y0 = enc
    h, w = q.shape[:2]
    T = N.Tinta(q, not m["repete"])
    Yp, Xp = np.mgrid[:h, :w] + 0.5
    X, Y = (Xp - x0) / s, (Yp - y0) / s
    F = m["cheio"]
    base = {(i, ch): o for i, ch, o, _ in M.formas_de(m, F)}
    area = {k: int(o.uv(X, Y)[0].sum()) for k, o in base.items()}
    partes = [masc.get(p["nome"], np.zeros((h, w), bool)) for p in m["partes"]]
    perto = [_perto_de(p) if p.any() else None for p in partes]
    op = q[..., 3] > 0
    ys, xs = np.nonzero(op)
    custo = np.zeros((h, w, len(T.pal)), np.float32)
    custo[ys, xs] = T.daqui(ys, xs, max(6, round(0.06 * max(np.ptp(ys), np.ptp(xs)))))
    # os pedacinhos pintados, para os do manequim vestirem
    trapos = {}
    for i, p in enumerate(m["partes"]):
        lab, tam = Z.comp8(partes[i]) if _soltas(p) and partes[i].any() else (None, [0])
        ps = []
        for k in range(1, len(tam)):
            a, b = np.nonzero(lab == k)
            if len(a) <= 60:
                o = np.argsort((a - a.mean()) ** 2 + (b - b.mean()) ** 2)
                ps.append((a[o], b[o], a.mean(), b.mean()))
        trapos[i] = sorted(ps, key=lambda e: -len(e[0]))
    out = []
    corpo = Corpo(m, q, partes, X, Y, s) if m["repete"] and any(p.get("corpo") for p in m["partes"]) else None
    deriva = [i for i, p in enumerate(m["partes"]) if m["repete"] and _soltas(p) and all(f.get("modo") in ("rastro", "sobe", "cai") for f in p["formas"])]
    en = EN.Energia(q, cores, corpo, s, x0, y0) if cores and corpo else None
    hs = M.horas(m, n)
    for t in hs:
        if not m["repete"] and abs(t - F) < 1e-6:
            out.append(q.copy())
            continue
        frio = 0.0 if m["repete"] else 0.75 * max(0.0, (t - F) / (7 - F)) ** 1.3
        Q = np.zeros((h, w, 4), np.uint8)
        fs, pd = M.formas_de(m, t), M.pedacos_de(m, t)
        for i, _ in enumerate(m["partes"]):
            if corpo and i in corpo.i:
                if i == corpo.i[0]:
                    _poe_corpo(Q, T, q, custo, corpo, t, s, x0, y0, en if en and en.serve else None)
                continue
            if i in deriva:
                _deriva(Q, q, m["partes"][i], trapos.get(i) or [], t, s)
                continue
            if perto[i] is None:
                continue
            for ii, ch, o, _ in fs:
                if ii != i:
                    continue
                den, ext, u, v = o.uv(X, Y)
                cc = M.corta(m, i, ch[0], Y)
                den, ext = den & cc, ext & cc
                if not ext.any():
                    continue
                yy, xx = np.nonzero(ext)
                b = base.get((i, ch))
                if b is None or area[(i, ch)] < 0.3 * den.sum():      # não estava na guia, ou estava pequena demais: veste a maior irmã
                    irmas = [k for k in base if k[0] == i and type(base[k]) is type(o) and area[k] >= 0.3 * den.sum()]
                    if irmas:
                        b = base[max(irmas, key=lambda k: area[k])]
                if b is not None:
                    sx, sy = b.xy(u[yy, xx], v[yy, xx])
                else:                                                 # uma forma que a guia não tinha: um retalho da mesma parte
                    c0 = np.array(o.c if hasattr(o, "c") else [0, 0], float)
                    a, bb = np.clip(int(c0[1] * s * 0.8 + y0), 0, h - 1), np.clip(int(c0[0] * s * 0.8 + x0), 0, w - 1)
                    sx = X[yy, xx] - c0[0] + (perto[i][1][a, bb] + 0.5 - x0) / s
                    sy = Y[yy, xx] - c0[1] + (perto[i][0][a, bb] + 0.5 - y0) / s
                px, py = np.floor(sx * s + x0 + 1e-6).astype(int), np.floor(sy * s + y0 + 1e-6).astype(int)
                ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
                px, py = px.clip(0, w - 1), py.clip(0, h - 1)
                minha = ok & partes[i][py, px]
                usa = minha | den[yy, xx]                             # dentro da forma nunca falta matéria
                if b is None:
                    usa = den[yy, xx]
                fy, fx = perto[i][0][py, px], perto[i][1][py, px]
                py, px = np.where(minha, py, fy)[usa], np.where(minha, px, fx)[usa]
                yy, xx = yy[usa], xx[usa]
                lab = T.lab[py, px].copy()
                luz = _luz(o, u[yy, xx], v[yy, xx], t / 8 if m["repete"] else t / 7 * 1.5, i, ch)
                lab[:, 0] = np.clip(lab[:, 0] + luz * (0.35 + 0.65 * np.clip(lab[:, 0] / 0.75, 0, 1)), 0, 1)
                if frio > 0:
                    cor = T.acha(N._esfria(lab, np.full(len(lab), frio), None, T.escura))
                else:
                    from cores import de_lab
                    cor = np.round(de_lab(T.acha_ali(lab, custo[py, px]))).clip(0, 255)
                Q[yy, xx, :3] = cor
                Q[yy, xx, 3] = 255
            ps = trapos.get(i) or []
            if ps:
                for ii, (j, k), x, y, tam, _ in pd:
                    if ii != i:
                        continue
                    a, b, ay, bx = ps[(j * 7 + k) % len(ps)]
                    c = max(1, min(len(a), round((tam * s) ** 2 * 0.7)))
                    yy, xx = np.round(a[:c] - ay + y * s + y0).astype(int), np.round(b[:c] - bx + x * s + x0).astype(int)
                    ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
                    Q[yy[ok], xx[ok]] = q[a[:c][ok], b[:c][ok]]
        # furinhos e pixels soltos do redesenho
        a = K.limpa(Q[..., 3] > 0, 1)
        fura = a & (Q[..., 3] == 0)
        if fura.any():
            ty, tx = _perto_de(Q[..., 3] > 0)
            Q[fura] = Q[ty[fura], tx[fura]]
        out.append(Q)
    return out


def _poe_corpo(Q, T, q, custo, corpo, t, s, x0, y0, en=None):
    from cores import de_lab
    sx, sy, _ = corpo.quadro(T, q, custo, t)
    h, w = sx.shape
    px, py = np.floor(sx * s + x0).astype(int), np.floor(sy * s + y0).astype(int)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    px, py = px.clip(0, w - 1), py.clip(0, h - 1)
    d = ok & corpo.mask[py, px]
    yy, xx = np.nonzero(d)
    py, px = py[d], px[d]
    lab = T.lab[py, px].copy()
    luz = np.zeros(d.shape)
    if en and corpo.m.get("desfaz"):
        R = en.desfaz(q, t, corpo.m["desfaz"])
        d = R[..., 3] > 0
        Q[d] = R[d]
        return
    if en:                                                            # poucas cores: a luz anda em degraus, por cima
        R = np.zeros_like(Q)
        R[yy, xx] = q[py, px]
        R = _penteado(R, corpo._longe(sx, sy) > 0.3, True)
        en.quadro(R, t, _riscos(corpo.F[corpo.maior], sx, sy, t, corpo._longe(sx, sy)))
        d = R[..., 3] > 0
        Q[d] = R[d]
        return
    if corpo.maior:
        luz += _riscos(corpo.F[corpo.maior], sx, sy, t, corpo._longe(sx, sy))
    if corpo.bolas:                                                   # o coração pulsa, mais forte no meio e nada na borda da rocha
        b = min(corpo.bolas, key=lambda b: max(b.r))
        g = max(corpo.bolas, key=lambda b: max(b.r))
        rho = np.hypot(sx - b.c[0], sy - b.c[1]) / max(g.r)
        luz += 0.075 * math.sin(2 * math.pi * t / 8) * np.clip(1 - rho, 0, 1)
    l = luz[d]
    lab[:, 0] = np.clip(lab[:, 0] + l * (0.35 + 0.65 * np.clip(lab[:, 0] / 0.75, 0, 1)), 0, 1)
    R = np.zeros_like(Q)
    R[yy, xx, :3] = np.round(de_lab(T.acha_ali(lab, custo[py, px]))).clip(0, 255)
    R[yy, xx, 3] = 255
    R = _penteado(R, corpo._longe(sx, sy) > 0.3)
    d = R[..., 3] > 0
    Q[d] = R[d]


def _penteado(R, onde, pente=False):
    """Entortar um desenho em grade deixa dentes de um pixel: colunas (ou linhas) que se alternam. Um pixel que os dois vizinhos de
    um lado e do outro cercam com a mesma cor, e que não continua no outro sentido, vira a cor deles."""
    for eixo in (1, 0):
        c = R[..., 0].astype(int) * 65536 + R[..., 1].astype(int) * 256 + R[..., 2]
        c[R[..., 3] == 0] = -1
        p = np.pad(c, 1, constant_values=-1)
        lr, tb = (p[1:-1, :-2], p[1:-1, 2:]), (p[:-2, 1:-1], p[2:, 1:-1])
        (x, y), (z, k) = (lr, tb) if eixo else (tb, lr)
        so = onde & (x == y) & (x != c)
        o = np.pad(p != -1, 1)                                         # largo: os três pixels do outro lado estão cheios, então não é ponta de língua
        o = [np.roll(o, (a * e, b * e), (0, 1)) for e in (1, -1) for a, b in [(1, 0) if eixo else (0, 1)]]
        largo = [(g & np.roll(g, 1, 1 if eixo else 0) & np.roll(g, -1, 1 if eixo else 0))[2:-2, 2:-2] for g in o]
        borda = (x == -1) & ((largo[0] & (k == -1)) | (largo[1] & (z == -1)))    # dente para fora: some
        furo = (c == -1) & ((z != -1) ^ (k != -1))                     # dente para dentro: fecha
        diag = ((p[:-2, :-2] == c) & (p[2:, 2:] == c)) | ((p[:-2, 2:] == c) & (p[2:, :-2] == c))   # um fio fino na diagonal não é dente
        dentro = (c != -1) & (x != -1) & (z != c) & (k != c) & ~diag    # cor sozinha no meio de um fio: o fio continua
        if pente:                                                       # dentes em fila na divisa de dois fios: a divisa fica reta
            p2 = np.pad(c, 2, constant_values=-1)
            e2, d2 = (p2[2:-2, :-4], p2[2:-2, 4:]) if eixo else (p2[:-4, 2:-2], p2[4:, 2:-2])
            dentro |= (c != -1) & (x != -1) & ((z == c) ^ (k == c)) & ((e2 == c) | (d2 == c))
        so &= borda | furo | dentro
        yy, xx = np.nonzero(so)
        yy, xx = yy[(m := (yy > 0) & (xx > 0))], xx[m]
        R[yy, xx] = R[yy, xx - 1] if eixo else R[yy - 1, xx]
    return R


def _deriva(Q, q, parte, ps, t, s):
    """Os pedacinhos pintados, cada um em volta do lugar dele: nasce pequeno, anda no rumo do manequim, encolhe e some. Há duas
    cópias em meias-vidas opostas, então nenhum salta quando a volta recomeça."""
    f = parte["formas"][0]
    g = math.radians({"sobe": -90, "cai": 90}.get(f.get("modo"), f.get("dir", 180)))
    anda = 0.42 * f.get("r", [10, 40])[1] * s
    h, w = Q.shape[:2]
    for j, (a, b, ay, bx) in enumerate(ps):
        for z in (0, 0.5):
            vida = (t / 8 + j * 0.381 + z) % 1.0
            env = math.sin(math.pi * vida)
            if env < 0.3:
                continue
            c = max(1, round(len(a) * min(1.0, env * 1.2)))
            d = (vida - 0.5) * anda * (0.8 + 0.4 * float(K._sorte(3, j, 1)))
            y = 1.5 * math.sin(2 * math.pi * (vida + 0.3 * j))
            yy = np.floor(a[:c] + math.floor(math.sin(g) * d + math.cos(g) * y + 0.5) + 0.5).astype(int)
            xx = np.floor(b[:c] + math.floor(math.cos(g) * d - math.sin(g) * y + 0.5) + 0.5).astype(int)
            ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
            Q[yy[ok], xx[ok]] = q[a[:c][ok], b[:c][ok]]


def _borra(a, sig):
    k, r = N._nucleo1(sig)
    for eixo in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[eixo] = (r, r)
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), eixo, np.pad(a, pad, mode="edge"))
    return a


class Corpo:
    """As partes encostadas de um manequim ("corpo": true) se deformam como uma coisa só. Um campo liso diz de onde vem cada pixel,
    então um fio que passa de uma parte para a outra continua inteiro. As bolas (rocha, núcleo) andam sem mudar de tamanho e só a luz
    delas pulsa; as gotas (cauda, chama) ondulam com o manequim, e uma onda curta corre da base para a ponta e mexe as línguas."""

    def __init__(self, m, q, partes, X, Y, s):
        self.m, self.s, self.X, self.Y = m, s, X, Y
        self.i = [i for i, p in enumerate(m["partes"]) if p.get("corpo")]
        self.mask = np.any([partes[i] for i in self.i], 0) if self.i else np.zeros(X.shape, bool)
        self.F = {(i, ch): o for i, ch, o, _ in M.formas_de(m, m["cheio"]) if i in self.i}
        gotas = [(k, o) for k, o in self.F.items() if isinstance(o, M.Gota)]
        self.maior = max(gotas, key=lambda g: g[1].r * g[1].L)[0] if gotas else None
        self.bolas = [o for o in self.F.values() if isinstance(o, M.Bola)]

    def formas(self, t):
        return [f for f in M.formas_de(self.m, t) if f[0] in self.i]

    def _longe(self, X, Y):
        """0 dentro das bolas, 1 a um terço de raio delas: a rocha não ondula."""
        a = np.ones(X.shape)
        for b in self.bolas:
            u = np.hypot(X - b.c[0], Y - b.c[1]) - max(b.r)
            a = np.minimum(a, np.clip(u / (0.35 * max(b.r)), 0, 1))
        return a * a * (3 - 2 * a)

    def quadro(self, T, q, custo, t):
        X, Y, s = self.X, self.Y, self.s
        h, w = X.shape
        DX, DY, P = np.zeros((h, w)), np.zeros((h, w)), np.full((h, w), 1e-4)
        ag = {(i, ch): o for i, ch, o, _ in M.formas_de(self.m, t) if i in self.i}
        for k, o in ag.items():
            b = self.F.get(k)
            if b is None:
                continue
            if isinstance(o, M.Bola):
                rho = np.hypot(X - o.c[0], Y - o.c[1]) / max(o.r)
                p = 6 * np.exp(-np.maximum(rho - 1, 0) ** 2 / 0.02)
                dx, dy = b.c[0] - o.c[0], b.c[1] - o.c[1]
            else:
                _, _, u, v = o.uv(X, Y)
                u, v = np.clip(u, -0.2, 1.3), np.clip(v, -40, 40)
                sx, sy = b.xy(u, v)
                tx, ty = o.xy(u, v)                                 # só a diferença entre as duas poses, no ponto preso: fora da forma nada se repete
                dx, dy = sx - tx, sy - ty
                p = (0.15 + (np.abs(v) < 1)) * np.exp(-np.maximum(np.abs(v) - 1, 0) * 0.5) * np.where(u < 0, 0.3, 1) * np.exp(-np.maximum(u - 1, 0) * 12)
                p = p * (1 if k == self.maior else 0.25)
            DX, DY, P = DX + p * dx, DY + p * dy, P + p
        DX, DY = _borra(DX, 3.0) / _borra(P, 3.0), _borra(DY, 3.0) / _borra(P, 3.0)
        fase = t / 8
        ux = np.zeros((h, w))
        if self.maior:
            o = ag.get(self.maior, self.F[self.maior])
            u = np.clip(o.uv(X, Y)[2], -0.5, 1.3)
            c, sn = math.cos(o.g), math.sin(o.g)
            solto = self._longe(X, Y) * (0.45 + 0.55 * np.clip(u, 0, 1))
            lado = -(X - o.c[0]) * sn + (Y - o.c[1]) * c                 # de que lado do eixo: as línguas de cima e de baixo não batem juntas
            on = 2 * math.pi * (2.2 * u - fase + 0.012 * lado)
            f = min(1.0, max(0.42, s / 1.3778))                         # num desenho pequeno, a mesma onda em pixels partiria os fios
            ao, tr = 2.6 * f / s * solto * np.sin(on), 1.3 * f / s * solto * np.sin(on * 1.0 + 1.9)
            # vem de onde estava: menos o quanto a onda empurrou
            DX, DY = DX - ao * c + tr * sn, DY - ao * sn - tr * c
            ux = u
        sx, sy = X + np.floor(DX * s + 0.5) / s, Y + np.floor(DY * s + 0.5) / s    # anda em pixels inteiros, senão o arredondamento penteia o desenho
        return sx, sy, ux


def _riscos(o, X, Y, t, longe):
    """A luz que corre da base para a ponta, em faixas compridas e largas, a mesma para o corpo inteiro."""
    _, _, u, v = o.uv(X, Y)
    tot = np.zeros(X.shape)
    y = (v * np.maximum(o.w(np.clip(u, 0, 1)), 0.12 * o.r)) / o.r * 5
    b = np.floor(y)
    k = y - b
    k = k * k * (3 - 2 * k)
    for bb, p in ((b, 1 - k), (b + 1, k)):
        z = [K._sorte(np.full(bb.shape, 41), bb.astype(int) + 90, np.full(bb.shape, e)) for e in range(2)]
        n = np.round(1.0 + 1.5 * z[0])
        x = (t / 8 - n * np.clip(u, -0.3, 1.2) + z[1]) % 1.0
        tot += p * (1.25 * (1 - x) ** 2.2 - 0.42)
    return 0.11 * tot * longe


def _luz(o, u, v, t, i, ch):
    """Riscos de luz que correm ao longo da forma: da base para a ponta numa gota, no sentido do giro num arco."""
    if not isinstance(o, (M.Gota, M.Arco, M.Raio)):
        return 0.05 * math.sin(2 * math.pi * (t + 0.3 * i)) * np.ones(len(u))
    fio = np.floor(v * 3.5 + 0.5).astype(int)
    z = [K._sorte(np.full(fio.shape, 31 + 7 * i + ch[0]), fio + 20, np.full(fio.shape, e)) for e in range(2)]
    n = np.round(1.6 + 1.4 * z[0])
    x = (t - n * u + z[1]) % 1.0 if not isinstance(o, M.Arco) else (t - n * u + z[1]) % 1.0
    return 0.12 * (1.25 * (1 - x) ** 2.2 - 0.42)
