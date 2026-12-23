"""O movimento da luz nos efeitos em corpo inteiro (projétil, cometa, fogo): poucas cores chapadas, então a luz anda de degrau em degrau, e não por mistura.

Depois que o corpo se deformou (segue.Corpo), quatro coisas acontecem por cima, todas com volta exata em 8 tempos:
- corre: um trecho aceso desce por cada fio claro, da base para a ponta;
- pulsa: o clarão ganha e perde um pixel de borda, e o risco aceso dentro do núcleo escuro pisca;
- rasga: dentes correm pela borda da cauda e partem as pontas;
- solta: lascas nascem na borda da cauda, voam para trás, encolhem, escurecem e somem.
Nenhuma cria cor: cada pixel sobe ou desce na rampa a que já pertence."""

import math

import numpy as np

import camadas as K
import cores as C


def _cod(a):
    return a[..., 0].astype(int) * 65536 + a[..., 1].astype(int) * 256 + a[..., 2]


def _viz(b):
    """Quantos dos quatro vizinhos são verdadeiros."""
    p = np.pad(b, 1).astype(int)
    return p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]


class Energia:
    def __init__(self, q, cores, corpo, s, x0, y0):
        self.corpo, self.s, self.x0, self.y0 = corpo, s, x0, y0
        fam = [np.round(C.rampa(v)).astype(int) for v in cores.values()]
        self.fam = fam
        self.de = {}
        for f, r in enumerate(fam):
            for k, c in enumerate(_cod(r)):
                self.de.setdefault(int(c), (f, k))
        self.serve = bool(corpo and corpo.maior) and all(int(c) in self.de for c in np.unique(_cod(q[q[..., 3] > 0])))
        if not self.serve:
            return
        # de onde as lascas saem: a borda pintada da cauda, bem espalhada da base para a ponta
        F = corpo.F[corpo.maior]
        _, _, u, v = F.uv(corpo.X, corpo.Y)
        b = corpo.mask & (_viz(corpo.mask) < 4) & (u > 0.22) & (u < 1.12)
        ys, xs = np.nonzero(b)
        tam = np.ptp(np.nonzero(corpo.mask)[1])
        self.n = int(np.clip(round(tam / 4.5), 8, 26)) if len(ys) else 0
        self.passo = tam / 40.0                                      # quanto uma lasca anda por quadro
        self.lascas = []
        for j in range(self.n):
            alvo = 0.25 + 0.85 * ((j * 0.618) % 1.0)
            c = np.abs(u[ys, xs] - alvo) + 0.12 * K._sorte(np.arange(len(ys)), 5, j) + 0.3 * ((v[ys, xs] > 0) == (j % 2 == 0))
            i = int(c.argmin())
            f, k = self.de[int(_cod(q[ys[i], xs[i]]))]
            self.lascas.append((u[ys[i], xs[i]], v[ys[i], xs[i]], f, k, (j * 0.382 + 0.1) % 1.0))

    def _tons(self, Q):
        o = Q[..., 3] > 0
        T = np.full(o.shape, -1)
        f = np.zeros(o.shape, int)
        cd = _cod(Q)
        for c, (a, k) in self.de.items():
            m = o & (cd == c)
            T[m], f[m] = k, a
        return T, f

    def quadro(self, Q, t, riscos):
        """Muda Q no lugar. riscos: a luz que corre, na mesma grade (segue._riscos)."""
        corpo, s = self.corpo, self.s
        T, f = self._tons(Q)
        X, Y = corpo.X, corpo.Y
        ag = {(i, ch): o for i, ch, o, _ in corpo.formas(t)}
        G = ag.get(corpo.maior, corpo.F[corpo.maior])
        _, _, u, v = G.uv(X, Y)
        cauda = corpo._longe(X, Y) > 0.5
        T0 = T.copy()
        # corre: os fios claros acendem um degrau, só em trechos de dois pixels ou mais
        ac = cauda & (T0 >= 2) & (T0 <= 3) & (riscos > 0.045)
        lado = np.pad(ac & (T0 == 3), 1)
        ac &= (T0 == 3) & (lado[1:-1, :-2] | lado[1:-1, 2:])
        T[ac] = 4
        # pulsa
        if corpo.bolas:
            g = max(corpo.bolas, key=lambda b: max(b.r))
            rho = np.hypot(X - g.c[0], Y - g.c[1]) / max(g.r)
            p = math.sin(2 * math.pi * t / 8)
            perto = rho < 1.25
            if p > 0.5:                                              # enche os vãos entre os raios brancos, sem virar uma bola
                T[perto & (T0 == 4) & (_viz(T0 == 5) >= 3)] = 5
            elif p < -0.5:                                           # as pontas dos raios brancos apagam
                T[perto & (T0 == 5) & (_viz(T0 == 5) <= 1)] = 4
            esc = np.pad(((T0 >= 0) & (T0 <= 1)).astype(float), 2)
            viz = sum(np.roll(esc, (a, b), (0, 1)) for a in range(-2, 3) for b in range(-2, 3))[2:-2, 2:-2]
            raio = (rho < 0.8) & (T0 >= 2) & (T0 <= 3) & (viz >= 13)
            mexe = (1, 1, 0, 0, -1, 0, 1, 0)[int(round(t)) % 8]
            T[raio] = np.clip(T0[raio] + mexe, 1, 5)
        # rasga: dentes que correm pela borda, mais fundos perto da ponta
        cheio = T >= 0
        b1 = cheio & (_viz(cheio) < 4)
        dentro = cheio & ~b1
        borda = b1 | (dentro & (_viz(dentro) < 4))
        px, py = X * s, Y * s
        if not corpo.bolas:                                          # chama: não há núcleo parado, e o calor sobe pelos fios em línguas de um tom mais claro
            ex = px * math.cos(G.g) + py * math.sin(G.g)
            al = -px * math.sin(G.g) + py * math.cos(G.g)
            l = K.ruido([(ex + 3.0 * K.ruido([al / 2.1, al * 0], [0, 0], 23) - 2.0 * t) / 4.0, al / 2.0], [4, 0], 37)
            T1 = T.copy()
            T[(T1 == 4) & (_viz(T1 == 5) >= 1) & (l > 0.60)] = 5
            T[(T1 == 3) & (_viz(T1 >= 4) >= 1) & (l > 0.66)] = 4
            T[(T1 == 2) & (_viz(T1 >= 3) >= 2) & (l > 0.72)] = 3
            T[(T1 == 5) & (l < 0.40)] = 4
            T[(T1 == 4) & (_viz(T1 <= 3) >= 1) & (l < 0.32)] = 3
        eixo = px * math.cos(G.g) + py * math.sin(G.g)               # cresce da base para a ponta
        alto = -px * math.sin(G.g) + py * math.cos(G.g)
        torto = 3.0 * K.ruido([alto / 2.1, alto * 0], [0, 0], 23)      # cada fio parte num lugar, não numa linha reta
        r = K.ruido([(eixo + torto - 2.0 * t) / 4.0, alto / 1.6], [4, 0], 61)
        rasga = borda & cauda & (r > 1.04 - 0.62 * np.clip((u - 0.35) / 0.65, 0, 1))
        T[rasga] = -1
        so = (T >= 0) & cauda & (_viz(T >= 0) == 0)                  # o que ficou sozinho escurece um degrau
        T[so] = np.maximum(T[so] - 1, 1)
        # solta
        h, w = T.shape
        for j, (uu, vv, ff, k, fase) in enumerate(self.lascas):
            vida = (t / 8 + fase) % 1.0
            if vida > 0.9:
                continue
            nasce = (t - 8 * vida) % 8
            o = {(i, ch): o for i, ch, o, _ in corpo.formas(nasce)}.get(corpo.maior, G)
            x, y = o.xy(np.array(uu), np.array(vv))
            anda = 8 * vida * self.passo * (0.75 + 0.6 * float(K._sorte(j, 7)))
            abre = np.sign(vv) * 2.2 * self.passo * vida * float(K._sorte(j, 8)) + 0.5 * math.sin(6.28 * vida + j)
            cx = float(x) * s + self.x0 + anda * math.cos(o.g) - abre * math.sin(o.g)
            cy = float(y) * s + self.y0 + anda * math.sin(o.g) + abre * math.cos(o.g)
            viva = max(k, 3 if j % 3 else 2)
            tom = min(viva + 1, 4) if vida < 0.2 else viva if vida < 0.6 else 2 if vida < 0.8 else 1
            comp = (3 if j % 3 else 2) if vida < 0.3 else 2 if vida < 0.6 else 1
            a, b = int(math.floor(cy)), int(math.floor(cx))
            deitado = abs(math.cos(o.g)) >= abs(math.sin(o.g))
            for z in range(comp):
                yy, xx = (a, b + z) if deitado else (a + z, b)
                if j % 4 == 0 and z == 0 and comp > 1:                # umas em degrau, outras retas
                    yy, xx = (yy + 1, xx) if deitado else (yy, xx + 1)
                if 0 <= yy < h and 0 <= xx < w and T[yy, xx] < 0:
                    T[yy, xx], f[yy, xx] = tom, ff
        o = T >= 0
        Q[...] = 0
        for a, r in enumerate(self.fam):
            m = o & (f == a)
            Q[m, :3] = r[T[m]]
        Q[o, 3] = 255

    def desfaz(self, q, t, d, solta=True, cabeca=True):
        """A cauda não balança: ela corre para trás e se parte. d: {"anda": pixels numa volta (múltiplo de 8), "rasga": 0 a 1}.
        A figura desliza da cabeça para a ponta; a de agora some aos pedaços enquanto a que vem atrás ocupa o lugar dela, e no fim
        da volta a que chegou é a própria figura. Buracos correm junto, maiores perto da ponta, e soltam blocos. A cabeça fica."""
        corpo, s = self.corpo, self.s
        h, w = q.shape[:2]
        anda, forte, p = d.get("anda", 16), d.get("rasga", 0.6), (t / 8) % 1.0
        g = max(corpo.bolas, key=lambda b: max(b.r))
        F = corpo.F[corpo.maior]
        X, Y = corpo.X, corpo.Y
        raio = max([max(b.r) for b in corpo.bolas] + [max(o.r) + o.e / 2 for o in corpo.F.values() if hasattr(o, "e") and max(o.r) + o.e / 2 < 1.9 * max(g.r)])
        ex, ey = math.cos(math.radians(d.get("dir", 180))), math.sin(math.radians(d.get("dir", 180)))
        dx, dy = X - g.c[0], Y - g.c[1]
        eixo, alto = (dx * ex + dy * ey) * s, (-dx * ey + dy * ex) * s
        R = raio * s
        longe = lambda e, a: np.clip((np.hypot(e, a) - R - 0.5) / (0.9 * R), 0, 1) * (e > -0.3 * R)
        T, f = self._tons(np.where(corpo.mask[..., None], q, 0))
        cab = np.hypot(eixo, alto) <= R + 0.5
        yy, xx = np.mgrid[:h, :w]
        comp = eixo[corpo.mask].max() - R
        ponta = np.clip((eixo - R * 0.8) / max(1, comp), 0, 1)

        def pega(quanto):
            """O tom da figura deslocada para trás; perto da cabeça ela quase não anda, então nunca descola."""
            k = quanto * longe(eixo, alto)
            a, b = np.round(yy - k * ey).astype(int), np.round(xx - k * ex).astype(int)
            ok = (a >= 0) & (a < h) & (b >= 0) & (b < w)
            a, b = a.clip(0, h - 1), b.clip(0, w - 1)
            v = np.where(ok & ~cab[a, b], T[a, b], -1)
            return v, f[a, b]
        A, fa = pega(p * anda)
        B, fb = pega((p - 1) * anda)
        torto = 1.6 * np.sin(alto / 2.3 + 0.7)
        n = K.ruido([(eixo + torto - anda * p) / 4.0, alto / 2.6], [anda // 4, 0], 47)      # manchas que andam com a matéria
        n = np.clip((n - 0.5) * 1.5 + 0.5, 0.02, 0.98)
        fica = n > p
        U, ff = np.where(fica, A, B), np.where(fica, fa, fb)
        # os rasgos: buracos que correm para trás e crescem
        r = K.ruido([(eixo + 1.5 * torto - anda * p) / 4.0, alto / 2.2], [anda // 4, 0], 83)
        r += 0.35 * (K.ruido([(eixo - anda * p) / 2.0, alto / 1.3], [anda // 2, 0], 29) - 0.5)
        U[(r > 1.12 - 0.72 * forte * (0.25 + ponta) / 0.75) & ~cab] = -1
        # a luz corre para trás em blocos, um degrau de cada vez, e o fim da cauda esfria
        l = K.ruido([(eixo + torto - 2 * anda * p) / 8.0, alto / 3.5], [anda // 4, 0], 11)
        brasa = bool(T[(np.hypot(eixo, alto) < max(g.r) * s - 0.7) & (T >= 0)].mean() > 2.2)       # a cabeça é clara, não um núcleo escuro
        U[(U == 3) & (l > 0.68) & (ponta < 0.7) & (not brasa or _viz(U == 4) < 2)] = 4
        U[(U == 4) & (l < 0.36)] = 3
        U[(U >= 3) & (ponta > 0.72) & (l < 0.6)] -= 1
        # a cabeça: fica no lugar; manchas de luz correm pelo anel e a meia-lua respira
        T1 = T.copy()
        an = np.arctan2(dy, dx) / (2 * math.pi)
        rho = np.hypot(eixo, alto)
        la = K.ruido([(an * 9 - 3 * p) % 9, rho / 3.0], [9, 0], 7)
        anel = cab & (T >= 2) & (rho > 0.93 * max(g.r) * s)
        T1[anel & (T == 3) & (la > 0.62)] = 4
        T1[anel & (T == 4) & (la < 0.4)] = 3
        T1[anel & (T == 2) & (la > 0.7)] = 3
        lua = math.sin(2 * math.pi * p)
        dentro = rho < max(g.r) * s - 0.7
        if lua > 0.5:
            T1[dentro & (T <= 1) & (T >= 0) & (_viz(T == 5) >= 1) & (dx > 0) & (np.abs(alto) < 0.62 * max(g.r) * s) & (np.pad(T, 1)[1:-1, 2:] == 5)] = 5
        elif lua < -0.5:
            T1[dentro & (T == 5) & (_viz(T == 5) <= 2)] = 4
        if brasa:                            # cabeça em brasa: o calor corre por ela para trás, e o contorno escuro se abre em trechos
            bl = K.ruido([(eixo + torto - 8 * p) / 4.0, alto / 2.4], [2, 0], 53)
            T1 = T.copy()
            T1[cab & (T == 4) & (_viz(T == 5) >= 1) & (bl > 0.60)] = 5
            T1[cab & (T == 3) & (_viz(T >= 4) >= 1) & (bl > 0.62)] = 4
            T1[cab & (T == 2) & (_viz(T >= 3) >= 1) & (bl > 0.60)] = 3
            T1[cab & (T == 5) & (_viz(T == 5) <= 3) & (bl < 0.38)] = 4
            T1[cab & (T == 4) & (_viz(T <= 3) >= 1) & (bl < 0.36)] = 3
            T1[cab & (T == 1) & (la > 0.40)] = 2
            U[(eixo < -0.35 * R) & (rho > R + 1.6 + 0.9 * np.sin(5 * np.arctan2(alto, eixo)))] = -1      # nada vai na frente da cabeça
        U = np.where(cab, T1 if cabeca else T, U)
        ff = np.where(cab, f, ff)
        # um pixel sozinho não é bloco: some, a não ser um ou outro
        o = U >= 0
        cheio = np.pad(o, 1).astype(int)
        v8 = sum(np.roll(cheio, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)[1:-1, 1:-1]
        U[o & ~cab & (v8 == 0)] = -1
        fura = (U < 0) & (v8 >= 7)                                       # nem furinho de um pixel no meio
        cima = np.pad(U, 1, constant_values=-1)
        for z in (cima[1:-1, :-2], cima[1:-1, 2:], cima[:-2, 1:-1]):
            U = np.where(fura & (U < 0), z, U)
        for _ in range(2):                                              # a cor sozinha no meio de uma mancha segue a mancha
            c = np.pad(U, 1, constant_values=-9)
            igual = sum((np.roll(c, (a, b), (0, 1)) == c) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)[1:-1, 1:-1]
            e1, d1 = c[1:-1, :-2], c[1:-1, 2:]
            so = (igual <= 1) & (U >= 0) & ~cab & (e1 >= 0) & (d1 >= 0)
            U = np.where(so & (e1 == d1), e1, np.where(so & (igual == 0), d1, U))
        # blocos que se soltam da ponta: nascem de 2x2 a 3x2, voam mais depressa que a cauda, encolhem e somem
        for j, (uu, vv, fam, k, fase) in enumerate(self.lascas if solta else []):
            vida = (p + fase) % 1.0
            if vida > 0.88:
                continue
            x, y = F.xy(np.array(uu), np.array(vv))
            e = ((float(x) - g.c[0]) * ex + (float(y) - g.c[1]) * ey) * s + vida * anda * (1.1 + 0.7 * float(K._sorte(j, 7)))
            a = (-(float(x) - g.c[0]) * ey + (float(y) - g.c[1]) * ex) * s + np.sign(vv) * 3 * vida * float(K._sorte(j, 8))
            cx, cy = e * ex - a * ey + g.c[0] * s + self.x0, e * ey + a * ex + g.c[1] * s + self.y0
            tam = [(3, 2), (2, 2), (4, 1), (2, 3), (3, 1)][j % 5]
            c, l1 = (tam if vida < 0.35 else (max(1, tam[0] - 1), max(1, tam[1] - 1)) if vida < 0.65 else (1, 1))
            tom = max(1, min(4, max(k, 3 if j % 3 else 2) + (vida < 0.2)) - (vida > 0.55) - (vida > 0.75))
            for i in range(l1):
                for m in range(c):
                    if (i, m) == (0, c - 1) and c * l1 >= 4 and j % 2:       # um canto a menos: nenhum é tijolo
                        continue
                    yy1, xx1 = int(math.floor(cy)) + i, int(math.floor(cx)) + m
                    if 0 <= yy1 < h and 0 <= xx1 < w and U[yy1, xx1] < 0 and not cab[yy1, xx1]:
                        U[yy1, xx1], ff[yy1, xx1] = tom, fam
        out = np.zeros_like(q)
        for a, rr in enumerate(self.fam):
            m = (U >= 0) & (ff == a)
            out[m, :3] = rr[U[m]]
        out[U >= 0, 3] = 255
        return out
