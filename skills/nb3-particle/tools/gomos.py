"""O fim 'gomos': fogo e fumaça pintados em bolotas. Cada gomo da pintura anda inteiro para fora, sem girar e sem esticar (o pixel
continua do mesmo tamanho), esfria pela rampa da própria pintura, vira uma bolota de fumaça e some roído por dentro."""

import heapq
import math

import numpy as np

import camadas as K
import cores as C
import pintura as Z

VIZ = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def _media(a, r):
    s = np.pad(np.pad(a, r, mode="edge"), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    k = 2 * r + 1
    return (s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]) / k ** 2


def separa(L, m, passo):
    """Os gomos: um em volta de cada ponto claro, com a divisa nos sulcos escuros entre eles."""
    S = np.where(m, _media(np.where(m, L, L[m].min()), max(1, round(passo / 5))), -1)
    dentro = Z._abre(m, 2)                                       # um gomo não nasce numa lasca da borda nem numa ponta fina
    ys, xs = np.nonzero(dentro if dentro.any() else m)
    semen = []
    for i in np.argsort(-S[ys, xs], kind="stable"):
        y, x = ys[i], xs[i]
        if all((y - a) ** 2 + (x - b) ** 2 >= passo ** 2 for a, b in semen):
            jan = S[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
            if S[y, x] >= jan.max() - 1e-9:
                semen.append((y, x))
    # onde a pintura é clara e lisa não há sulco: completa com pontos no meio do que ficou longe de todos
    while semen:
        d = np.min([(ys - a) ** 2 + (xs - b) ** 2 for a, b in semen], 0)
        i = int(d.argmax())
        if d[i] < (1.35 * passo) ** 2:
            break
        semen.append((ys[i], xs[i]))
    lab = np.zeros(m.shape, int)
    fila = []
    for k, (y, x) in enumerate(semen, 1):
        lab[y, x] = k
        heapq.heappush(fila, (-S[y, x], k, y, x))
    while fila:
        _, k, y, x = heapq.heappop(fila)
        for a, b in VIZ:
            yy, xx = y + a, x + b
            if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not lab[yy, xx]:
                lab[yy, xx] = k
                heapq.heappush(fila, (-S[yy, xx] + 0.02 * math.hypot(yy - semen[k - 1][0], xx - semen[k - 1][1]), k, yy, xx))
    return lab


class Gomos:
    def __init__(self, T, m, cx, cy, raio, p, semente):
        import anima as N
        self.T, self.m, self.cx, self.cy, self.R, self.p, self.s = T, m, cx, cy, raio, p, semente
        cor, conta = np.unique(T.q[..., :3][m], axis=0, return_counts=True)
        l = C.para_lab(cor.astype(float))
        cr = np.hypot(l[:, 1], l[:, 2])
        fumo = (cr < 0.115) & (l[:, 0] < 0.6)
        fogo = ~fumo
        self.cf = cor[fogo][np.argsort(l[fogo, 0])].astype(float)
        self.lf = np.sort(l[fogo, 0])
        self.l0, self.l1 = float(self.lf[0]), float(self.lf[-1])
        if fumo.sum() >= 2:                                     # a fumaça que a própria pintura tem na borda
            a, b = cor[fumo][l[fumo, 0].argmin()].astype(float), cor[fumo][l[fumo, 0].argmax()].astype(float)
        else:
            a = C.de_lab(np.array([[0.32, 0.045 * T.escura[0], 0.045 * T.escura[1]]]))[0]
            b = C.de_lab(np.array([[0.54, 0.075 * T.escura[0], 0.075 * T.escura[1]]]))[0]
        self.cs = np.round(np.stack([a + (b - a) * k for k in (0, 0.3, 0.55, 0.78, 1.0)]))
        L = T.lab[..., 0]
        chave = (T.q[..., :3].astype(int) * [65536, 256, 1]).sum(-1)
        ef = np.isin(chave, (cor[fumo].astype(int) * [65536, 256, 1]).sum(-1))
        branco = np.clip((0.13 - np.hypot(T.lab[..., 1], T.lab[..., 2])) / 0.1, 0, 1) * (L > 0.9)      # o miolo branco apaga por último
        self.h = np.where(ef, -0.06, (L - self.l0) / (self.l1 - self.l0) + 0.10 * branco)              # calor: 0 vinho, 1 branco
        self.fino = m & ~Z._abre(m, 1)
        lab = separa(L, m, p.get("tamanho", 0.26) * raio)
        self.g = []
        for k in range(1, lab.max() + 1):
            r = lab == k
            ys, xs = np.nonzero(r)
            if len(ys) < 4:
                continue
            px, py = xs.mean() + 0.5, ys.mean() + 0.5
            z = [float(K._sorte(semente, k, j)) for j in range(3)]
            # inteiro e redondo: onde a divisa cortou reto, o gomo leva junto a pintura do vizinho
            Y, X = np.mgrid[:m.shape[0], :m.shape[1]] + 0.5
            r = r | (m & (np.hypot(X - px, Y - py) < 0.98 * math.sqrt(len(ys) / math.pi)))
            self.g.append(dict(m=r, px=px, py=py, d=math.hypot(px - cx, py - cy), a=math.atan2(py - cy, px - cx), z=z,
                               r=math.sqrt(len(ys) / math.pi), media=float(self.h[r].mean())))
        self.g.sort(key=lambda g: -g["d"])
        self.N = N

    def _cor(self, h):
        """A cor de fogo da pintura com esse calor."""
        return self.cf[np.abs(self.lf[None] - (self.l0 + h * (self.l1 - self.l0))[:, None]).argmin(1)]

    def cresce(self, f, quente):
        """Antes do pico: os gomos ainda juntos, os de dentro na frente dos de fora."""
        Q = np.zeros(self.m.shape + (4,), np.uint8)
        for g in self.g:
            ys, xs = np.nonzero(g["m"])
            self._poe(Q, ys + (g["py"] - self.cy) * (f - 1), xs + (g["px"] - self.cx) * (f - 1), self._cor(np.clip(np.where(self.h[ys, xs] < 0, 0.16 + 1.1 * (self.T.lab[ys, xs, 0] - 0.36), self.h[ys, xs] - 0.04) + quente, 0, 1)))
        return Q

    def _poe(self, Q, y, x, cor):
        y, x = np.round(y).astype(int), np.round(x).astype(int)
        ok = (y >= 0) & (y < Q.shape[0]) & (x >= 0) & (x < Q.shape[1])
        Q[y[ok], x[ok], :3] = cor[ok]
        Q[y[ok], x[ok], 3] = 255

    def depois(self, Q, w):
        """w de 0 (o pico) a 1 (o fim)."""
        h, wd = self.m.shape
        R, p = self.R, self.p
        frio = 1.25 * w ** 1.35 * p.get("esfria", 1.0)
        abre = p.get("abre", 0.62) * R * w
        empurra = p.get("alcance", 0.30) * R * K.freia(min(1, w * 1.1))
        sobe = p.get("sobe", 0.10) * R * w * w
        # o fundo entre os gomos: a pintura mais aberta e mais fria, com um buraco que cresce do meio
        Y, X = np.mgrid[:h, :wd] + 0.5
        X, Y = X - self.cx, Y - self.cy
        d, a = np.hypot(X, Y), np.arctan2(Y, X)
        f = 1 + 0.75 * empurra / R
        xi, yi = np.floor(self.cx + X / f).astype(int).clip(0, wd - 1), np.floor(self.cy + Y / f).astype(int).clip(0, h - 1)
        ru = K.nuvens([a / (2 * math.pi) * 9 + 0.4, d / (0.3 * R)], [9, 0], self.s + 4)
        furo = R * 1.25 * np.clip((w - 0.22) / 0.42, 0, 2) * (0.6 + 0.8 * ru)
        b = self.m[yi, xi] & ~self.fino[yi, xi] & (d > furo)
        if b.any() and w < 0.66:
            ys, xs = np.nonzero(b)
            self._pinta(Q, ys, xs, self.h[yi[b], xi[b]] - frio - 0.16 - (0.3 * np.clip(1 - (d[b] - furo[b]) / 3.5, 0, 1) if w > 0.24 else 0), 0.05 + 0.45 * ru[b] + 0.55 * np.clip(self.h[yi[b], xi[b]], 0, 0.7))
        for g in self.g:
            z = g["z"]
            perto = g["d"] / R
            v = w * (0.94 + 0.16 * z[0]) + 0.16 * (perto - 0.6)
            nd = math.hypot(g["d"], abre * (0.75 + 0.5 * z[1])) + empurra * (0.70 + 0.45 * z[2] + 0.2 * min(1, perto)) * (0.6 if g["media"] < 0.05 else 1)
            k = nd / max(g["d"], 1e-3)
            ang = g["a"] if g["d"] > 0.05 * R else 2 * math.pi * z[1]
            dx, dy = math.cos(ang) * nd - (g["px"] - self.cx), math.sin(ang) * nd - (g["py"] - self.cy) - sobe * (0.6 + 0.8 * z[0])
            m, ty, tx = self._incha(g, 1 if 0.1 < w else 0)
            fino = self.fino[ty, tx]
            fund = self.N._fundura(m & ~(fino & (w > 0.3)))
            fm = max(1, fund.max())
            ys, xs = np.nonzero(m)
            ux, uy = (xs + 0.5 - g["px"]) / max(g["r"], 1), (ys + 0.5 - g["py"]) / max(g["r"], 1)
            # some roído pelo lado do centro, e encolhe
            q = max(0.0, (v - 0.50) / 0.50)
            lado = ux * math.cos(ang) + uy * math.sin(ang)
            fica = np.hypot(ux + 0.75 * math.cos(ang), uy + 0.75 * math.sin(ang)) > (1.25 + 0.6 * z[2]) * q ** 0.9
            # solto dos vizinhos, o gomo arredonda: a divisa reta com o do lado não pode aparecer
            onda = K.nuvens([np.arctan2(uy, ux) / (2 * math.pi) * 5 + 9 * z[0], np.full(ux.shape, 7 * z[1])], [5, 0], self.s + 8)
            fica &= np.hypot(ux, uy) < 1.75 - 0.98 * min(1, w / 0.4) + 0.5 * onda
            fica &= fund[ys, xs] > (fm + 0.5) * max(0.0, v - 0.62) * 1.5
            calor = self.h[ty[ys, xs], tx[ys, xs]] - frio * (0.92 + 0.2 * z[1])
            # cada gomo fica com volume próprio: a beira esfria antes do miolo, e o miolo liso ganha manchas
            manchas = K.nuvens([(tx[ys, xs] + 60) / 3.2, (ty[ys, xs] + 60) / 3.2], [0, 0], self.s + 12)
            calor = calor - min(1, 2.6 * w) * (0.30 * (1 - np.minimum(1, fund[ys, xs] / (0.75 * fm))) + 0.34 * (manchas - 0.42) * np.clip(self.h[ty[ys, xs], tx[ys, xs]], 0, 1))
            calor = np.where(fino[ys, xs] & (w <= 0.3) & (self.h[ty[ys, xs], tx[ys, xs]] >= 0.1), np.maximum(calor, 0.02), calor)
            if w > 0.3:                                                # as pontas finas somem quando apagam: fumaça não tem espinho
                fica &= ~(fino[ys, xs] & (calor < 0.16))
            rel = self.h[ty[ys, xs], tx[ys, xs]] - g["media"]
            tom = 0.30 + 0.45 * (fund[ys, xs] / fm) + 0.5 * rel - 0.22 * uy + 0.10 * lado - 0.35 * max(0, w - 0.5)
            if fica.any():
                self._pinta(Q, (ys + dy)[fica], (xs + dx)[fica], calor[fica], tom[fica])

        # furinhos de um a três pixels são defeito, não buraco
        lab, tam = Z.G.components(Q[..., 3] == 0)
        for i in range(1, len(tam)):
            if tam[i] <= 3:
                for y, x in zip(*np.nonzero(lab == i)):
                    for a, b in VIZ:
                        if 0 <= y + a < h and 0 <= x + b < wd and Q[y + a, x + b, 3]:
                            Q[y, x] = Q[y + a, x + b]
                            break

    def _incha(self, g, n):
        """A bolota com n pixels a mais em volta; cada pixel novo copia o vizinho de dentro."""
        m = g["m"].copy()
        ty, tx = np.mgrid[:m.shape[0], :m.shape[1]]
        ty, tx = ty.copy(), tx.copy()
        for _ in range(n):
            novo = np.zeros_like(m)
            for a, b in VIZ:
                s = np.roll(m & ~self.fino, (a, b), (0, 1)) & ~m & ~novo
                ty[s], tx[s] = np.roll(ty, (a, b), (0, 1))[s], np.roll(tx, (a, b), (0, 1))[s]
                novo |= s
            m |= novo
        return m, ty, tx

    def _pinta(self, Q, y, x, calor, tom):
        cor = self._cor(np.clip(calor, 0, 1))
        s = calor < 0
        cor[s] = self.cs[np.clip(np.floor(tom[s] * 5), 0, 4).astype(int)]
        self._poe(Q, y, x, cor)
