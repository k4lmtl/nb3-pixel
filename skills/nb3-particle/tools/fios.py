"""A guia rasgada: o manequim em fios, no lugar de volumes lisos. É ela que vai ao site no visual 'energia'.

O site copia o que a guia tem de solto. Uma forma lisa volta comportada; fios de um pixel, claros contra escuros, com a borda
partida e lascas em volta, voltam vivos. Aqui cada forma do manequim diz para onde a matéria corre, um ruído é arrastado ao longo
dessa direção (cada pixel é a média do ruído no caminho dele) e vira fios contínuos; outro ruído, mais longo, parte as pontas.

O buraco negro tem um campo próprio, a Orbita: um disco inclinado visto quase de lado, com a parte de trás subindo por cima do
núcleo. O mesmo campo que desenha a guia depois leva a luz pela pintura, porque a pintura volta no lugar da guia."""

import math

import numpy as np

import camadas as K
import cores as C
import manequim as M

TAU = 2 * math.pi
S = K._sorte
CINZAS = [(8, 8, 10), (58, 58, 64), (98, 98, 104), (146, 146, 152), (196, 196, 202), (246, 246, 250)]
# lascas soltas: nenhuma igual à outra na mesma guia, porque o site copia a forma delas
LASCAS = [[(0, 0)], [(0, 0), (1, 0)], [(0, 0), (1, 1)], [(0, 0), (1, 0), (0, 1), (1, 1)], [(0, 0), (1, 0), (2, -1)], [(0, 0), (0, 1), (1, 1)],
          [(0, 0), (1, 0), (1, -1), (2, -1), (3, -2)], [(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 0), (1, 0), (2, 0), (1, 1), (2, 1)],
          [(0, 0), (0, 1), (1, 1), (1, 2)], [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1)], [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1)]]

# retalhos: pedaços maiores que se soltaram, para as guias de pixel grosso
RETALHOS = ["##.\n.##\n..#", "####\n.###", "..##\n.##.\n##..", ".#\n##\n#.\n#.", "###..\n..###\n...#.", ".##\n###\n#..", "#...\n##..\n.###", "..#\n.##\n##.\n#.."]
RETALHOS = [[(x, y) for y, l in enumerate(r.split("\n")) for x, c in enumerate(l) if c == "#"] for r in RETALHOS]


def _px(v, lim):
    return np.floor(v).astype(int).clip(0, lim - 1)


def _viz8(b):
    p = np.pad(b, 1).astype(int)
    return sum(np.roll(p, (a, c), (0, 1)) for a in (-1, 0, 1) for c in (-1, 0, 1) if a or c)[1:-1, 1:-1]


def limpa(T, sem=91):
    """Tira a poeira de um pixel em volta, e o tom sozinho no meio de um fio segue o vizinho."""
    h, w = T.shape
    y, x = np.arange(h)[:, None], np.arange(w)[None]
    T = T.copy()
    c = T >= 0
    T[c & (_viz8(c) <= 1) & (S(y, x, sem) < 0.75)] = -1
    for _ in range(2):
        p = np.pad(T, 1, constant_values=-9)
        ig = sum((np.roll(p, (a, b), (0, 1)) == p) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)[1:-1, 1:-1]
        lado = np.where(S(y, x, 12) < 0.5, p[1:-1, :-2], p[1:-1, 2:])
        m = (ig == 0) & (T > 0) & (lado > 0)
        T[m] = lado[m]
    return T


def lasca(T, x, y, t, j, giro=0, grande=False):
    """Uma lasca no vazio, com a forma da vez, virada e espelhada conforme o número dela."""
    h, w = T.shape
    f = RETALHOS[j // 2 % len(RETALHOS)] if grande else LASCAS[(j * 5 + 1 + j // len(LASCAS)) % len(LASCAS)]
    for a, b in f:
        a, b = (-a if j % 2 else a), (-b if (j // 2) % 2 else b)
        if giro:
            a, b = b, a
        i, k = int(math.floor(y)) + b, int(math.floor(x)) + a
        if 0 <= i < h and 0 <= k < w and T[i, k] < 0:
            T[i, k] = t


def imagem(T, fundo):
    out = np.empty(T.shape + (3,), np.uint8)
    out[:] = fundo
    for t, c in enumerate(CINZAS):
        out[T == t] = c
    return out


# ---------------------------------------------------------------- o buraco negro
class Orbita:
    def __init__(self, o, grade=M.GRADE, k=None, c=None):
        """grade: (largura, altura) da tela. k: quantos pixels dela valem um bloco do manequim. c: o centro."""
        self.w, self.h = grade
        self.k = k or grade[0] / M.GRADE[0]
        self.cx, self.cy = c or (self.w / 2, self.h / 2)
        self.rc, self.g, self.b = o.get("nucleo", 21) * self.k, math.radians(o.get("inclina", -13)), o.get("achata", 0.27)
        self.r0, self.r1 = o.get("dentro", 24) * self.k, o.get("fora", 70) * self.k
        self.sem = o.get("semente", 3)
        self._campo()

    def ponto(self, r, phi):
        """(x, y) na grade do ponto da órbita: phi 0 à direita, 90° na frente, 180° à esquerda, 270° atrás, por cima do núcleo."""
        x, s = r * np.cos(phi), np.sin(phi)
        rho = self.rc + 1.6 + (r - self.r0) * 0.17
        arco = rho * np.exp(-np.abs(x / (1.12 * rho)) ** 3.2)
        y = np.where(s >= 0, r * self.b * s, -np.sqrt((self.b * r * s) ** 2 + arco ** 2 * np.minimum(1, np.abs(s) * 3)))
        c, sn = math.cos(self.g), math.sin(self.g)
        return self.cx + x * c - y * sn, self.cy + x * sn + y * c

    def _campo(self):
        """Por pixel e por camada (0 atrás, 1 na frente): o raio e o ângulo da órbita que passa ali."""
        h, w = self.h, self.w
        self.R, self.P = np.full((2, h, w), np.nan), np.full((2, h, w), np.nan)
        for z in (0, 1):
            phi = np.linspace(0, math.pi, 3000) + (0 if z else math.pi)
            rs = np.arange(self.r0, self.r1 + 7 * self.k, 0.12)
            for r in (rs if z else rs[::-1]):
                X, Y = self.ponto(np.full(3000, r), phi)
                a, b = np.floor(Y).astype(int), np.floor(X).astype(int)
                ok = (a >= 0) & (a < h) & (b >= 0) & (b < w)
                self.R[z, a[ok], b[ok]], self.P[z, a[ok], b[ok]] = r, phi[ok]
        Y, X = np.mgrid[:h, :w] + 0.5
        self.dx, self.dy = X - self.cx, Y - self.cy
        self.rho, self.an = np.hypot(self.dx, self.dy), np.arctan2(self.dy, self.dx)

    def _arrasta(self, z, sem, comp, abre=0.0):
        R, P = self.R[z], self.P[z]
        o = ~np.isnan(R)
        r, p = np.where(o, R, self.r0), np.where(o, P, 0)
        ru = S(np.arange(self.h)[:, None], np.arange(self.w)[None], sem)
        (x0, y0), (x1, y1) = self.ponto(r, p), self.ponto(r, p + 0.01)
        v = np.maximum(np.hypot(x1 - x0, y1 - y0) / 0.01, 3)
        tot, pes = np.zeros(R.shape), 0
        for d in np.arange(-comp, comp + 0.1, 0.7):
            x, y = self.ponto(r * (1 + abre * d / 60), p + d / v)
            k = 1 - abs(d) / (comp + 1)
            tot, pes = tot + k * ru[_px(y, self.h), _px(x, self.w)], pes + k
        t = tot / pes
        t = (t - t[o].mean()) / t[o].std()
        t[~o] = np.nan
        return t

    def guia(self):
        """Os tons da guia, de 0 (núcleo) a 5, -1 no vazio."""
        h, w, k = self.h, self.w, self.k
        T = np.full((h, w), -1)

        def poe(X, Y, t):
            i, j = np.floor(Y).astype(int), np.floor(X).astype(int)
            ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
            T[i[ok], j[ok]] = np.broadcast_to(t, X.shape)[ok]

        def fios(z, sem):
            R, P = self.R[z], self.P[z]
            f = (R - self.r0) / (self.r1 - self.r0)
            a, b = np.clip(self._arrasta(z, sem, 17), -1.9, 1.9), self._arrasta(z, sem + 1, 22, 0.5)
            x = R * np.cos(P) / k
            luz = 3.35 - 2.5 * np.clip(f, 0, 1.2) ** 0.9 + 0.75 * np.exp(-((x - 35) / 12) ** 2)
            luz = luz + (1.35 * np.exp(-((x + 31) / 14) ** 2) if z else 0.3 * np.exp(-((x + 20) / 14) ** 2))
            borda = 0.60 + 0.045 * np.cos(P) + 0.0375 * np.cos(2 * P)                # cada ponta se abre num lugar
            vivo = ~np.isnan(R) & (b > -2.6 + 3.6 * np.clip((f - borda) / 0.55, 0, 1.4)) & (f < 1.12)
            T[vivo] = np.clip(np.round(luz + 0.95 * a), 1, 5)[vivo].astype(int)
        fios(0, self.sem)
        for n, r in enumerate(np.arange(self.rc + 1.5, self.rc + 7.5 * k, 0.5)):       # o arco de baixo
            ph = np.linspace(0.25, 2.75, 900)
            q = np.floor(ph * r / 7 + n * 2.3).astype(int)
            vivo = S(q, n, 72) > 0.12 + 0.6 * (r - self.rc - 1.5) / (6 * k)
            t = np.clip(np.floor(3.6 - (r - self.rc) * 0.45 / k + (S(q, n, 71) - 0.5) * 3), 1, 4).astype(int)
            poe((self.cx + r * np.cos(ph - 0.2))[vivo], (self.cy + r * np.sin(ph - 0.2))[vivo], t[vivo])
        aro = (self.rho >= self.rc - 0.2) & (self.rho < self.rc + 1.1) & (S(np.floor(self.an * 7).astype(int) + 40, 5) > 0.1)
        T[aro] = 5
        T[self.rho < self.rc - 0.2] = 0
        fios(1, self.sem + 14)
        for j, (r, p0, comp) in enumerate(((52, 2.45, 13), (60, 0.34, 10), (66, 0.24, 15), (61, 3.42, 8), (31, 5.0, 9), (63, 2.86, 6))):
            r = r * k                                                     # realces: riscos ao longo da órbita, cada um de um tamanho
            for d in np.arange(0, 0.8 if j < 3 else 0.5, 0.4):
                poe(*self.ponto(np.full(200, r + 1.6 * d), np.linspace(p0 + 0.02 * d, p0 + comp * k / r - 0.03 * d, 200)), 5)
        T[(T < 0) & (self.rho < self.rc + 6 * k) & (self.rho >= self.rc - 0.2)] = 1
        T = limpa(T)
        for j in range(40):
            ph = TAU * float(S(j, 1)) if j % 3 else (0.0 if j % 2 else math.pi) + 1.3 * (float(S(j, 2)) - 0.5)
            r = (70 + 13 * float(S(j, 3)) ** 1.5) * k
            x, y = r * math.cos(ph), r * (0.36 + 0.2 * float(S(j, 4))) * math.sin(ph)
            c, sn = math.cos(self.g), math.sin(self.g)
            lasca(T, self.cx + x * c - y * sn, self.cy + x * sn + y * c, (3, 2, 4, 2, 5, 3, 1)[j % 7], j)
        return T


# ---------------------------------------------------------------- qualquer outro manequim
PADRAO = {"grade": [112, 63], "fio": 2.0, "longo": 13, "rasga": 0.6, "furos": 0.0, "contraste": 1.15, "luz": 0.7, "soltas": 14, "radial": False, "retalhos": False, "vento": None, "partida": None}


def _corrente(o, X, Y):
    """(ao longo, ao través, 0 na base a 1 na ponta) de cada ponto, em blocos do manequim: a direção em que a matéria daquela forma corre."""
    _, _, u, v = o.uv(X, Y)
    n = type(o).__name__
    if n == "Gota":
        return u * o.L, v * np.maximum(o.w(u), 0.12 * o.r), u.clip(0, 1)
    if n == "Arco":
        a = np.radians(u * (o.a1 - o.a0))
        cheio = abs(o.a1 - o.a0) >= 359
        return a * max(o.r), v * o._t(u), np.zeros(u.shape) if cheio else np.abs(2 * u.clip(0, 1) - 1) ** 2
    if n == "Estrela":
        r = v * o.lim(u)
        return r, u * (0.45 * o.r1), v.clip(0, 1) ** 2
    if n == "Raio":
        d = np.hypot(*np.diff(o.p, axis=0).T).sum()
        return u * d, v * o._w(u), u.clip(0, 1)
    if n == "Bola":
        a, r = np.arctan2(v, u), np.hypot(u, v)
        return a * 0.75 * max(o.r), r * max(o.r), np.zeros(u.shape)
    return v * o.s, u * o.s, np.zeros(u.shape)                              # polígono: facetas que sobem


def _partida(m, T, k, t):
    """A guia já no meio do movimento: a cauda partida pelo mesmo rasgo que depois a anima (energia.desfaz), na hora t."""
    import energia as EN
    import segue as SG
    h, w = T.shape
    cz = [(8, 8, 10), (58, 60, 64), (98, 98, 104), (146, 146, 152), (196, 196, 202), (246, 246, 250)]
    q = np.zeros((h, w, 4), np.uint8)
    for i, c in enumerate(cz):
        q[T == i] = c + (255,)
    Y, X = np.mgrid[:h, :w] + 0.5
    X, Y = (X - w / 2) / k, (Y - h / 2) / k
    corpo = SG.Corpo(m, q, [T >= 0] * len(m["partes"]), X, Y, k)
    en = EN.Energia(q, {"guia": ["#%02X%02X%02X" % c for c in cz]}, corpo, k, w / 2, h / 2)
    r = en.desfaz(q, t, m["desfaz"], solta=False, cabeca=False)
    out = np.full((h, w), -1)
    for i, c in enumerate(cz):
        out[(r[..., 3] > 0) & (r[..., :3] == c).all(-1)] = i
    return out


def guia_de(m, grade=None):
    """Os tons (-1 no vazio) da guia rasgada de um manequim, no quadro mais cheio."""
    cf = {**PADRAO, **(m.get("fios") or {})}
    grade = tuple(grade or cf["grade"])
    if cf.get("tipo") == "orbita":
        return Orbita(cf, grade).guia()
    w, h = grade
    k = w / M.GRADE[0]
    Yp, Xp = np.mgrid[:h, :w] + 0.5
    X, Y = (Xp - w / 2) / k, (Yp - h / 2) / k
    T = np.full((h, w), -1)
    t = m["cheio"]
    for n, (i, ch, o, tom) in enumerate(M.formas_de(m, t)):
        f = {**cf, **(m["partes"][i]["formas"][ch[0]].get("fios") or {})}
        tom = f.get("tom", tom)                                            # a guia pode querer outro cinza que o do manequim liso
        den, ext, u, v = o.uv(X, Y)
        cc = M.corta(m, i, ch[0], Y)
        den, ext = den & cc, ext & cc
        if not den.any():
            continue
        s, c, ponta = _corrente(o, X, Y)
        if f["radial"] and type(o).__name__ == "Bola":                      # do meio para fora, em vez de em volta
            s, c, ponta = c, s * 1.3, np.clip(np.hypot(u, v), 0, 1) ** 2
        s, c, sem = s * k, c * k, 11 * n + 5 * i + 3
        lar, com = max(1.0, f["fio"]), f["longo"]
        torto = 0.9 * lar * np.sin(s / com * 2.1 + 1.7 * n)                 # os fios serpenteiam, não são réguas
        a = K.ruido([s / com, (c + torto) / lar], [0, 0], sem) + 0.45 * (K.ruido([s / com * 2.1, (c + torto) / lar * 1.9], [0, 0], sem + 1) - 0.5)
        ab = (a - a[den].mean()) / max(1e-6, a[den].std())
        # a silhueta: come pela beirada e pelas pontas, e deixa fios saírem dela
        b = K.ruido([s / com * 0.8, (c + torto) / lar], [0, 0], sem + 2)
        nv = np.abs(v) if type(o).__name__ != "Estrela" else np.abs(v)
        if type(o).__name__ == "Bola":
            nv = np.hypot(u, v)
        beira = np.clip((nv - 0.62) / 0.75, 0, 1)
        come = f["rasga"] * (0.95 * beira + 0.75 * ponta ** 1.5)
        vivo = ext & (b > come) & (den | (b > 0.55 + 0.25 * (1 - f["rasga"])))
        if f["furos"]:
            fu = K.ruido([s / 7.0, c / 4.0], [0, 0], sem + 3)
            vivo &= ~((fu < f["furos"] * (0.35 + 0.65 * ponta)) & (nv > 0.12))
        if tom == 0:                                                       # um núcleo escuro fica chapado e inteiro
            T[den] = 0
            continue
        # claro contra escuro: o tom da parte é o meio, e o vizinho de um fio aceso é quase sempre um escuro
        claro = (0, 1.3, 2.1, 2.75, 3.25, 4.1)[tom] + f["luz"] * (0.6 - 1.7 * ponta) * (tom >= 2)
        tt = np.clip(np.round(claro + f["contraste"] * 1.45 * np.tanh(1.1 * ab)), 1, 5 if tom >= 4 else 4).astype(int)
        T[vivo] = tt[vivo]
    T[:3] = T[-3:] = -1                                                    # nada encosta na beira da imagem
    T[:, :3] = T[:, -3:] = -1
    T = limpa(T)
    if m.get("desfaz") and cf["partida"] is not None:
        T = _partida(m, T, k, cf["partida"])
    # as lascas: as do manequim, com formas todas diferentes, e outras tantas que se soltam da beirada
    j = 0
    pd = M.pedacos_de(m, t)
    for _, _, x, y, tam, tom in pd:
        lasca(T, x * k + w / 2, y * k + h / 2, min(5, max(1, tom + (j % 3) - 1)), j, j % 4 == 1, cf["retalhos"] and j % 2 == 0)
        j += 1
    corpo = T >= 0
    ys, xs = np.nonzero(corpo & (_viz8(corpo) < 7))
    if len(ys):
        cy, cx = np.nonzero(corpo)[0].mean(), np.nonzero(corpo)[1].mean()
        for q in range(int(cf["soltas"])):
            z = int(S(q, 41) * len(ys)) % len(ys)
            dx, dy = xs[z] - cx, ys[z] - cy
            if cf["vento"] is not None:                                    # tudo se solta para o mesmo lado
                g = math.radians(cf["vento"])
                if dx * math.cos(g) + dy * math.sin(g) < 0:
                    continue
                dx, dy = 60 * math.cos(g) + 0.4 * dx, 60 * math.sin(g) + 0.4 * dy
            d = max(1.0, math.hypot(dx, dy))
            e = 2.5 + 6 * float(S(q, 42)) ** 2
            lasca(T, xs[z] + dx / d * e, ys[z] + dy / d * e, max(1, min(4, int(T[ys[z], xs[z]]) + (q % 3) - 1)), j, q % 3 == 1)
            j += 1
    return T



class _Campo:
    """O que o Flui precisa saber de cada pixel: que linha passa ali (r) e em que ponto dela ele está (j)."""

    def __init__(self, r, phi):
        import anima as N
        self.r, self.j = r, (phi / TAU % 1.0) * N.N_VOLTA


def anima_orbita(q, o, enc, n):
    """Os quadros do buraco negro pintado sobre a guia. Os fios ficam onde foram pintados e a luz corre por eles, na frente, por
    trás e no anel de baixo, sempre para o mesmo lado. Os riscos brancos do disco correm pela órbita, as pontas se desfazem em
    lascas e os pedaços soltos giram no mesmo sentido."""
    import anima as N
    import pintura as Z
    h, w = q.shape[:2]
    O = Orbita(o, (w, h), enc[0], (enc[1], enc[2]))
    q = q.copy()
    op = q[..., 3] > 0
    comp, tam = Z.comp8(op)
    grande = np.flatnonzero(np.array(tam) >= 0.03 * op.sum())
    corpo = np.isin(comp, [g for g in grande if g])
    lab = C.para_lab(q[..., :3].astype(float))
    f1, f0 = [(O.R[z] - O.r0) / (O.r1 - O.r0) for z in (1, 0)]
    # a camada de cada pixel: 0 núcleo, 1 aro, 2 frente, 3 trás, 4 anel de baixo
    cam = np.full((h, w), -1)
    cam[corpo & ~np.isnan(f0)] = 3
    baixo = corpo & (O.rho >= O.rc - 0.2) & (O.rho < O.rc + 9 * O.k) & (O.dy > 0)
    cam[baixo] = 4
    cam[corpo & (O.rho >= O.rc - 0.2) & (O.rho < O.rc + 1.1)] = 1
    cam[corpo & (O.rho < O.rc - 0.2)] = 0
    frente = corpo & ~np.isnan(f1) & ~((O.rho < O.rc) & (lab[..., 0] < 0.22))
    cam[frente] = 2
    falta = corpo & (cam < 0)
    if falta.any():
        import segue as SG
        ty, tx = SG._perto_de(corpo & ~falta)
        cam[falta] = cam[ty[falta], tx[falta]]
    R, P = np.where(cam == 2, O.R[1], O.R[0]), np.where(cam == 2, O.P[1], O.P[0])
    an = O.an % TAU
    circ = (cam == 4) | (cam == 1) | np.isnan(R)
    f = np.where(circ, (O.rho - O.rc) / (9 * O.k), (R - O.r0) / (O.r1 - O.r0)).clip(0, 1.1)
    P = np.where(circ, an, P)
    # os riscos brancos do disco saem da base: o lugar deles leva a cor dos vizinhos do mesmo fio
    claro = corpo & (lab[..., 0] > 0.93) & np.isin(cam, (2, 3)) & (f > 0.42)
    cc, tc = Z.comp8(claro)
    riscos = []
    for i in range(1, len(tc)):
        m = cc == i
        if not 3 <= tc[i] <= 40:
            continue
        rr, pp = R[m], P[m]
        p0 = float(np.angle(np.exp(1j * pp).mean()) % TAU)
        d = np.angle(np.exp(1j * (pp - p0)))
        riscos.append((float(rr.mean()), p0, float(np.ptp(d)) / 2 + 0.02, float(np.ptp(rr))))
        ys, xs = np.nonzero(m)
        fora = corpo & ~claro
        yy, xx = np.nonzero(fora & (np.abs(O.dx - O.dx[m].mean()) < 16 * O.k) & (np.abs(O.dy - O.dy[m].mean()) < 12 * O.k))
        for y, x in zip(ys, xs):
            z = np.abs(R[yy, xx] - R[y, x]) * 3 + np.hypot(yy - y, xx - x) + 40 * (cam[yy, xx] != cam[y, x])
            if len(z):
                k = z.argmin()
                q[y, x] = q[yy[k], xx[k]]
    # o disco e o aro têm cada um a sua tinta: o rosa do aro não pode acender um fio azul que passa ao lado
    m1, aro, fls = corpo & (cam > 1), cam == 1, []
    for m, pr in ((m1, {"forca": o.get("forca", 1.9), "fios": 17, "riscos": [9, 5]}), (aro, {"forca": 0.7, "fios": 1, "riscos": [3, 3]})):
        so = q.copy()
        so[~m] = 0
        if m.any():
            T = N.Tinta(so)
            fls.append((T, N.Flui(T, pr, m, _Campo(f, P))))
    tons = np.unique(q[corpo][:, :3], axis=0)
    # as pontas: quanto cada pixel está na beirada rasgada
    viz = _viz8(corpo)
    beira = m1 & (viz < 8) & (f > 0.55) & ~circ
    beira |= m1 & (_viz8(corpo & ~beira) < 8) & (f > 0.8) & ~circ
    # pedaços soltos: o tamanho e a cor de cada um, e a órbita em que ele está
    c, sn = math.cos(O.g), math.sin(O.g)
    sol = []
    for i in range(1, len(tam)):
        m = (comp == i) & ~corpo
        if m.any() and tam[i] <= 60:
            x, y = O.dx[m].mean(), O.dy[m].mean()
            u, v = x * c + y * sn, (-x * sn + y * c)
            ach = float(np.clip(np.abs(v) / max(1e-3, math.sqrt(max((78 * O.k) ** 2 - u * u, (0.3 * abs(v)) ** 2))), 0.3, 0.7))
            cor = q[..., :3][m]
            sol.append((math.hypot(u, v / ach), math.atan2(v / ach, u), ach, int(tam[i]), cor[C.para_lab(cor.astype(float))[:, 0].argmax()]))
    by, bx = np.nonzero(beira & (viz < 7) & (f > 0.7))
    out = []
    ordem = np.argsort(C.para_lab(tons.astype(float))[:, 0])
    tons = tons[ordem]
    ltons = C.para_lab(tons.astype(float))

    def escurece(cor, k):
        """k tons abaixo, na mesma família de cor."""
        l = C.para_lab(np.asarray(cor, float))
        for _ in range(k):
            abaixo = ltons[:, 0] < l[0] - 0.05
            if not abaixo.any():
                break
            d = ((ltons - [l[0] - 0.13, l[1], l[2]]) ** 2 * [2, 1, 1]).sum(1) + 9 * ~abaixo
            l = ltons[d.argmin()]
        return tons[((ltons - l) ** 2).sum(1).argmin()]
    for i in range(n):
        t = i / n
        Q = q.copy()
        Q[~corpo] = 0
        for T, fl in fls:
            mm, la = fl.pinta(t)
            Q[mm, :3] = T.acha(la[mm])
        # as pontas se desfazem: dentes que andam com a matéria
        ru = K.ruido([(P / TAU * 72 - t * 6) % 72, np.nan_to_num(R) / 1.7], [72, 0], 31)
        some = beira & (ru > 0.98 - 0.34 * np.clip((f - 0.55) / 0.45, 0, 1))
        Q[some] = 0

        def poe(x, y, cor, onde):
            a, b = int(math.floor(y)), int(math.floor(x))
            if 0 <= a < h and 0 <= b < w and onde(a, b):
                Q[a, b, :3], Q[a, b, 3] = cor, 255
        # os riscos brancos correm pela órbita: nascem, esticam, encolhem
        for j, (r, p0, meio, esp) in enumerate(riscos):
            for z in range(1):
                vida = (t + j * 0.381) % 1.0
                env = math.sin(math.pi * vida)
                if env < 0.25:
                    continue
                anda = 26 * O.k / r
                pc, half = p0 + (vida - 0.5) * anda, meio * (0.3 + 0.6 * env)
                cor = tons[-1] if env > 0.55 else escurece(tons[-1], 1)
                for d in np.linspace(-half, half, max(3, int(half * 2 * r * 2))):
                    grosso = esp * (1 - (d / half) ** 2) * env
                    for g in np.arange(0, max(0.6, grosso), 0.5):
                        x, y = O.ponto(np.array(r + g - grosso / 2), np.array(pc + d))
                        s = math.sin(pc + d) >= 0
                        poe(float(x), float(y), cor, lambda a, b: cam[a, b] == (2 if s else 3))
        # lascas das pontas: saem da beirada, seguem a órbita, abrem para fora, encurtam e escurecem
        nl = 26
        for j in range(nl if len(by) else 0):
            k = int(K._sorte(j, 3) * len(by)) % len(by)
            a, b = by[k], bx[k]
            vida = (t + j * 0.618) % 1.0
            if vida > 0.85:
                continue
            r, pc = R[a, b] + (2 + 9 * vida) * O.k * (0.5 + 0.7 * float(K._sorte(j, 5))), P[a, b] + (3 + 20 * vida) * O.k / R[a, b]
            comp_ = (4 if j % 4 == 0 else 3 if j % 2 else 2) * (1 - vida) + 0.6
            cor = escurece(q[a, b, :3], 0 if vida < 0.55 else 1)
            if j % 3 == 0:
                cor = tons[min(len(tons) - 1, ((ltons - C.para_lab(cor.astype(float)) - [0.2, 0, 0]) ** 2).sum(1).argmin())]
            for d in np.arange(0, comp_, 0.6):
                x, y = O.ponto(np.array(r), np.array(pc - d / r))
                poe(float(x), float(y), cor, lambda a, b: Q[a, b, 3] == 0)
        # os pedaços soltos giram no mesmo sentido, por trás do que está em cima e pela frente do que está embaixo
        for j, (r, p0, ach, tm, cor) in enumerate(sol):
            for z in range(2):
                vida = (t + j * 0.381 + z / 2) % 1.0
                env = math.sin(math.pi * vida)
                if env < 0.62:
                    continue
                pc = p0 + (vida - 0.5) * 24 * O.k / r * (1 + 0.5 * float(K._sorte(j, 9)))
                comp_ = max(1.0, min(tm, 5) * (1.9 * env - 0.85))
                cc_ = cor if env > 0.75 else escurece(cor, 1)
                for d in np.arange(0, comp_, 0.5):
                    for g in ((0, 1) if tm >= 4 and j % 3 == 0 and d < comp_ / 2 else (0,)):
                        p1 = pc - d / r
                        x, y = r * math.cos(p1), r * ach * math.sin(p1) + g
                        poe(O.cx + x * c - y * sn, O.cy + x * sn + y * c, cc_, lambda a, b: Q[a, b, 3] == 0)
        out.append(Q)
    return out


def cobre(q, m, grade, enc):
    """Quanto a pintura e a guia rasgada se sobrepõem (0 a 1), com a guia posta em enc."""
    g = guia_de(m, grade) >= 0
    return _nota(q[..., 3] > 0, g, enc)


def _nota(op, g, enc):
    s, x0, y0 = enc
    h, w = g.shape
    f = w / M.GRADE[0] / s                                                 # pixels da guia por pixel da pintura
    Y, X = np.mgrid[:op.shape[0], :op.shape[1]] + 0.5
    i, j = np.floor((Y - y0) * f + h / 2).astype(int), np.floor((X - x0) * f + w / 2).astype(int)
    ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
    v = ok & g[i.clip(0, h - 1), j.clip(0, w - 1)]
    return float((v & op).sum() / max(1, (v | op).sum()))


def registra(q, m, grade, enc):
    """O encaixe exato, com um acerto de até 3 pixels se o site deslocou o desenho. None quando ele não ficou sobre a guia."""
    op, g = q[..., 3] > 0, guia_de(m, grade) >= 0
    n, a, b = max((_nota(op, g, (enc[0], enc[1] + a, enc[2] + b)) - 0.004 * (abs(a) + abs(b)), a, b) for a in range(-3, 4) for b in range(-3, 4))
    return (enc[0], enc[1] + a, enc[2] + b) if n > 0.5 else None
