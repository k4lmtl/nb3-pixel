"""Animar uma imagem única: cada parte tem um movimento, e a cor continua a da imagem.

Numa que se repete, a cor e a sombra de cada lugar ficam (é a imagem borrada na direção do movimento) e os fios, que são a
diferença entre a imagem e esse borrão, andam. Assim o lado dourado continua dourado enquanto a matéria passa por ele. O desenho
dos fios se repete k vezes no caminho e anda um passo por volta: o último quadro emenda no primeiro.

Numa que toca uma vez, a imagem é o pico: o código faz o clarão, o crescer e, depois, os pedaços que se soltam, voam, esfriam e somem.
"""

import math

import numpy as np

import camadas as K
import cores as C
import grade as G
import imagem as Z

TAU = 2 * math.pi
# o que cada movimento lê, além de nome, papel, en, onde, vez, move
MOVES = {
    "parado": "",
    "pulsa": "forca voltas",
    "gira": "elipse vezes sentido fio forca frente_de rasgo",
    "flui": "trilhos circulos sentido fios riscos forca semente reto",
    "corre": "direcao vezes fio forca ondula ondas rasgo",
    "ondula": "direcao ondula ondas voltas",
    "orbita": "elipse arco cai sentido atras esconde",
    "sobe": "altura balanca direcao",
    "pisca": "voltas",
}
FINS = {
    "abre": "alcance sobe torce vaza grao",         # matéria mole: fogo, energia, fumaça
    "gomos": "tamanho alcance abre sobe esfria",    # fogo e fumaça em bolotas: cada gomo anda inteiro, sem girar
    "voa": "pedacos alcance peso",                  # matéria dura: gelo, pedra, cacos
    "some": "",
}
FIM_COMUM = "fim demora"


# ---------------------------------------------------------------- cor
class Tinta:
    """A imagem em OKLab e a paleta dela, para voltar toda conta a uma cor que ela tem (ou um tom mais escuro dela)."""

    def __init__(self, q, escuros=False, fumaca=None, exata=False):
        self.q, self.op = q, q[..., 3] > 0
        self.lab = C.para_lab(q[..., :3].astype(float))
        l = self.lab[self.op]
        vivo = np.hypot(l[:, 1], l[:, 2]) > 0.04
        l = l[vivo] if vivo.any() else l
        e = l[l[:, 0] <= np.percentile(l[:, 0], 30)][:, 1:].mean(0)
        self.escura = e / max(1e-6, float(np.hypot(*e)))         # a direção da cor dos escuros
        p = np.unique(q[..., :3][self.op].astype(int), axis=0).astype(float)
        if escuros:
            l = C.para_lab(p)
            cr = np.hypot(l[:, 1], l[:, 2])[:, None]
            gira = lambda f, g, z: np.concatenate([l[:, :1] * f, (l[:, 1:] * (1 - z) + self.escura * cr * z) * g], 1)
            p = np.concatenate([p] + [C.de_lab(gira(*x)) for x in ((0.72, 0.95, 0.5), (0.5, 0.8, 0.8), (0.32, 0.6, 0.95))])
            if fumaca is not None:
                p = np.concatenate([p, fumaca])
            d = np.round(p / 4) * 4
            if exata:                                                # as cores da imagem ficam como são: arredondadas, daqui() não as acha
                d[:len(l)] = p[:len(l)]
            p = np.unique(d, axis=0).clip(0, 255)
        self.pal, self.plab = p, C.para_lab(p)

    def daqui(self, ys, xs, raio=12):
        """Quanto cada cor da paleta é usada em volta de cada pixel, como custo: 0 na cor comum ali, alto na que não aparece."""
        ch = (self.q[..., :3].astype(int) * [65536, 256, 1]).sum(-1)
        pc = (np.round(self.pal).astype(int) * [65536, 256, 1]).sum(-1)
        def soma(a):
            s = np.pad(np.pad(a.astype(float), raio), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
            k = 2 * raio + 1
            return (s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k])[ys, xs]
        tudo = np.maximum(1, soma(self.op))
        sujas = np.array([(ch[self.op] == c).mean() < 0.003 for c in pc])        # sujeira de borda não vira tom de fio...
        dela = ch[ys, xs][:, None] == pc                                         # ...a não ser no pixel em que ela foi pintada
        parte = np.stack([soma(self.op & (ch == c)) / tudo for c in pc], 1)
        return -np.log(np.maximum(0.0, parte) + 0.002) + 40.0 * ((sujas | (parte < 0.008)) & ~dela)

    def acha_ali(self, lab, custo, peso=0.0026, matiz=1.0):
        """Como acha(), mas entre as cores que a imagem usa naquela região: o ouro clareia para ouro, nunca para o rosa do outro lado."""
        d = ((lab[:, None] - self.plab) ** 2 * [1.6, matiz, matiz]).sum(-1) + peso * custo
        return self.plab[d.argmin(1)]

    def acha(self, lab):
        s = lab.reshape(-1, 3)
        out = np.zeros((len(s), 3), np.uint8)
        for i in range(0, len(s), 4096):
            d = ((s[i:i + 4096, None] - self.plab) ** 2 * [1.6, 1, 1]).sum(-1)
            out[i:i + 4096] = self.pal[d.argmin(1)]
        return out.reshape(lab.shape)


def _nucleo1(sig):
    r = int(3 * sig) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    return k / k.sum(), r


def _borra(a, s0, s1, volta1=True):
    """Borra uma tabela (linhas x colunas); as colunas dão a volta."""
    if s0 > 0:
        k, r = _nucleo1(s0)
        p = np.pad(a, ((r, r), (0, 0)), mode="edge")
        a = sum(k[i] * p[i:i + a.shape[0]] for i in range(len(k)))
    if s1 > 0:
        k, r = _nucleo1(s1)
        p = np.pad(a, ((0, 0), (r, r)), mode="wrap" if volta1 else "edge")
        a = sum(k[i] * p[:, i:i + a.shape[1]] for i in range(len(k)))
    return a


def _le(M, i, j, volta=True):
    """M[i, j] com i e j quebrados; as colunas dão a volta."""
    n = M.shape[1]
    i0 = np.clip(np.floor(i).astype(int), 0, M.shape[0] - 2)
    fi = np.clip(i - i0, 0, 1)
    j0 = np.floor(j).astype(int)
    fj = j - j0
    if volta:
        a, b = j0 % n, (j0 + 1) % n
    else:
        a, b = np.clip(j0, 0, n - 1), np.clip(j0 + 1, 0, n - 1)
    if M.ndim == 3:
        fi, fj = fi[..., None], fj[..., None]
    return (M[i0, a] * (1 - fj) + M[i0, b] * fj) * (1 - fi) + (M[i0 + 1, a] * (1 - fj) + M[i0 + 1, b] * fj) * fi


class Fios:
    """Uma parte desdobrada numa tabela (atravessado x ao longo do caminho): a base parada e os fios que andam."""

    def __init__(self, T, m, xs, ys, passo, k, fio, forca, volta, longo):
        h, w = m.shape
        xi, yi = np.floor(xs).astype(int), np.floor(ys).astype(int)
        ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        xi, yi = xi.clip(0, w - 1), yi.clip(0, h - 1)
        V = (ok & m[yi, xi]).astype(float)
        lab = T.lab[yi, xi]
        n = V.shape[1]
        self.k, self.n, self.volta = k, n, volta
        s0 = 1.0 / passo
        den = _borra(V, s0, longo, volta)
        self.base = np.stack([_borra(lab[..., c] * V, s0, longo, volta) for c in range(3)], -1) / np.maximum(den, 1e-3)[..., None]
        # onde a parte estava escondida (atrás do núcleo), a base vem de mais longe
        den2 = _borra(V, s0 * 2, longo * 3, volta)
        longe = np.stack([_borra(lab[..., c] * V, s0 * 2, longo * 3, volta) for c in range(3)], -1) / np.maximum(den2, 1e-4)[..., None]
        self.base = np.where((den > 0.02)[..., None], self.base, longe)
        self.cobre = den / np.maximum(_borra(np.ones_like(V), s0, longo, volta), 1e-6)
        det, alf = (lab[..., 0] - self.base[..., 0]) * V, V - self.cobre
        # os fios se repetem k vezes: cada trecho soma os k da imagem, com peso onde ela é visível
        p = n / k
        som = peso = pes2 = sal = 0.0
        for i in range(k):
            d = int(round(i * p))
            vv = np.roll(V, -d, 1) + 0.02
            jan = np.roll(0.35 + 0.65 * np.sin(np.arange(n) / n * math.pi + 0.35) ** 2, -d)
            som, pes2 = som + np.roll(det, -d, 1) * vv * jan, pes2 + (vv * jan) ** 2
            sal = sal + np.roll(alf, -d, 1)
        det = som / np.maximum(np.sqrt(pes2), 1e-3)
        d2 = _borra(det, 0.45 / passo, fio, True)
        visto = V > 0
        alvo = float(np.std(((lab[..., 0] - self.base[..., 0]))[visto])) if visto.any() else 0.05
        tem = float(np.std(d2[visto])) if visto.any() else 1.0
        self.det = d2 * forca * min(4.0, alvo / max(tem, 1e-4))                 # os fios saem com o contraste que a imagem tinha
        self.alf = _borra(sal / math.sqrt(k), 0.6 / passo, fio * 1.4, True)

    def le(self, i, j, t, sentido=1):
        """(lab, cobertura, rasgo) no lugar (i, j) na hora t."""
        ja = j - sentido * t * self.n / self.k
        lab = _le(self.base, i, j, self.volta).copy()
        lab[..., 0] += _le(self.det, i, ja)
        return lab, _le(self.cobre, i, j, self.volta), _le(self.alf, i, ja)


# ---------------------------------------------------------------- partes que se repetem
def _grade_px(shape):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return xx + 0.5, yy + 0.5


class Gira:
    def __init__(self, T, p, m):
        cx, cy, rx, ry, inc = p["elipse"]
        self.cx, self.cy, self.a = cx, cy, math.radians(inc)
        self.ach = max(0.05, ry / rx)
        self.sent, self.rasgo = p.get("sentido", 1), p.get("rasgo", 0.9)
        X, Y = _grade_px(m.shape)
        X, Y = X - cx, Y - cy
        u = X * math.cos(self.a) + Y * math.sin(self.a)
        self.v = -X * math.sin(self.a) + Y * math.cos(self.a)
        self.r, self.g = np.hypot(u, self.v / self.ach), np.arctan2(self.v / self.ach, u) / TAU % 1
        n = max(180, int(rx * 5))
        self.passo = 0.5
        fr = np.arange(int((self.r[m].max() if m.any() else rx) / self.passo) + 6)[:, None] * self.passo
        fa = np.arange(n)[None] / n * TAU
        x, y = fr * np.cos(fa), fr * np.sin(fa) * self.ach
        xs = x * math.cos(self.a) - y * math.sin(self.a) + cx
        ys = x * math.sin(self.a) + y * math.cos(self.a) + cy
        k = p.get("vezes", 3)
        self.f = Fios(T, m, xs, ys, self.passo, k, p.get("fio", 0.033) * n, p.get("forca", 1.0), True, 0.07 * n)
        self.n, self.casca = n, K._engorda(m)

    def pinta(self, t):
        lab, c, al = self.f.le(self.r / self.passo, self.g * self.n, t, self.sent)
        return self.casca & K.limpa(self.casca & (c + al * self.rasgo > 0.42), 2), lab


class Corre:
    """Matéria que corre numa direção e balança: chama, cauda, vapor. A base (de onde ela sai) fica presa."""

    def __init__(self, T, p, m):
        d = math.radians(p.get("direcao", -90))
        self.ex, self.ey = (math.cos(d), math.sin(d)), (-math.sin(d), math.cos(d))
        X, Y = _grade_px(m.shape)
        s, q = X * self.ex[0] + Y * self.ex[1], X * self.ey[0] + Y * self.ey[1]
        self.s0, self.q0 = s[m].min(), q[m].min() - 3
        self.L, self.Q = s[m].max() - self.s0 + 1, q[m].max() - q[m].min() + 7
        self.s, self.q = s - self.s0, q - self.q0
        self.p = p
        n = max(16, int(self.L * 2))
        fs, fq = np.arange(n)[None] / n * self.L, np.arange(int(self.Q * 2))[:, None] / 2.0
        xs = (fs + self.s0) * self.ex[0] + (fq + self.q0) * self.ey[0]
        ys = (fs + self.s0) * self.ex[1] + (fq + self.q0) * self.ey[1]
        k = p.get("vezes", 2)
        self.f = Fios(T, m, xs, ys, 0.5, k, p.get("fio", 0.05) * n, p.get("forca", 1.0), False, 0.12 * n)
        self.n = n
        self.m = m

    def pinta(self, t):
        pr = np.clip(self.s / self.L, 0, 1)
        onda = self.p.get("ondula", 0.05) * self.L * pr ** 1.4 * np.sin(TAU * (self.p.get("ondas", 1.0) * pr - t))
        i, j = (self.q - onda) * 2, self.s / self.L * self.n
        lab, c, al = self.f.le(i, j, t)
        # perto da base o contorno é o da imagem; para a ponta ele se rasga e corre
        X = np.clip(np.floor((self.s + self.s0) * self.ex[0] + (self.q - onda + self.q0) * self.ey[0]).astype(int), 0, self.m.shape[1] - 1)
        Y = np.clip(np.floor((self.s + self.s0) * self.ex[1] + (self.q - onda + self.q0) * self.ey[1]).astype(int), 0, self.m.shape[0] - 1)
        fixo = self.m[Y, X].astype(float)
        solto = c + al * self.p.get("rasgo", 0.9)
        g = np.clip((pr - 0.25) / 0.5, 0, 1)
        dentro = (self.s >= 0) & (self.s <= self.L) & (fixo * (1 - g) + solto * g > 0.45)
        return K.limpa(dentro, 2), lab


# ---------------------------------------------------------------- matéria que segue a forma da imagem
N_VOLTA = 480        # colunas de uma volta


def _borra_volta(v, s):
    """Borra a última dimensão, que dá a volta."""
    k, r = _nucleo1(s)
    p = np.concatenate([v[..., -r:], v, v[..., :r]], -1)
    return np.apply_along_axis(lambda x: np.convolve(x, k, "valid"), -1, p)


class Trilhos:
    """As linhas por onde a matéria corre: uma volta fechada entre a curva de dentro e a de fora. 'trilhos' são degraus dessa
    escada, [x dentro, y dentro, x fora, y fora], na ordem em que a matéria anda. Depois as linhas são ajustadas à imagem: a borda
    de fora vai até onde há desenho, e as do meio se dobram até acompanhar os fios pintados."""

    def __init__(self, T, m, trilhos, ajusta=True):
        t = np.array(trilhos, float)
        n = N_VOLTA
        fecha = np.concatenate([t, t[:1]])
        # os degraus ficam espaçados pelo caminho médio entre dentro e fora
        meio = (fecha[:, :2] + fecha[:, 2:]) / 2
        d = np.r_[0, np.cumsum(np.maximum(np.hypot(*np.diff(meio, axis=0).T), 1e-3))]
        u = np.linspace(0, d[-1], n, endpoint=False)
        c = np.stack([np.interp(u, d, fecha[:, i]) for i in range(4)])
        c = _borra_volta(c, max(2.0, 0.35 * n / len(t)))
        self.a, self.b, self.c = c[:2].T, c[2:].T, np.zeros((2, n))
        self.m, self.h, self.w = m, *m.shape
        if ajusta:
            self._borda()
            self._fios(T)
        self._inverte()

    def ponto(self, r, j):
        """(x, y) na linha r (0 dentro, 1 fora) e na coluna j, quebrada."""
        n = N_VOLTA
        j0 = np.floor(j).astype(int)
        f = j - j0
        a, b = j0 % n, (j0 + 1) % n
        mix = lambda v: v[a] * (1 - f) + v[b] * f
        q = np.clip(r, 0, 1)
        w = r + mix(self.c[0]) * np.sin(np.pi * q) + mix(self.c[1]) * np.sin(2 * np.pi * q)
        return (mix(self.a[:, 0]) * (1 - w) + mix(self.b[:, 0]) * w, mix(self.a[:, 1]) * (1 - w) + mix(self.b[:, 1]) * w)

    def _tabela(self, r):
        x, y = self.ponto(np.repeat(r[:, None], N_VOLTA, 1), np.repeat(np.arange(N_VOLTA, dtype=float)[None], len(r), 0))
        return x, y

    def _borda(self):
        for _ in range(3):
            r = np.linspace(-0.2, 1.25, 291)
            x, y = self._tabela(r)
            xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
            ok = (xi >= 0) & (xi < self.w) & (yi >= 0) & (yi < self.h)
            o = ok & self.m[yi.clip(0, self.h - 1), xi.clip(0, self.w - 1)]
            i0 = int(np.searchsorted(r, 0.45))
            fora, dentro = np.ones(N_VOLTA), np.zeros(N_VOLTA)
            for j in range(N_VOLTA):
                if not o[i0, j]:
                    continue
                k = i0
                while k + 1 < len(r) and (o[k + 1, j] or (k + 4 < len(r) and o[k + 2:k + 5, j].any())):
                    k += 1
                fora[j] = r[k]
                k = i0
                while k > 0 and (o[k - 1, j] or (k > 3 and o[k - 4:k - 1, j].any())):
                    k -= 1
                dentro[j] = r[k]
            fora, dentro = _borra_volta(np.clip(fora, 0.55, 1.15), 12), _borra_volta(np.clip(dentro, -0.12, 0.3), 12)
            a, b = self.a, self.b
            self.a, self.b = a * (1 - dentro)[:, None] + b * dentro[:, None], a * (1 - fora)[:, None] + b * fora[:, None]

    def _fios(self, T):
        """Dobra as linhas do meio até a imagem desdobrada ter os fios deitados: procura, coluna a coluna, a dobra que mais
        parece com as vizinhas, primeiro com vizinhança larga e depois estreita."""
        n = N_VOLTA
        R = np.linspace(0, 1, 61)
        x, y = self._tabela(R)
        L = np.where(self.m, T.lab[..., 0], np.nan)
        L = np.where(np.isnan(L), np.nanmean(L), L)
        x, y = x - 0.5, y - 0.5
        x0, y0 = np.floor(x).astype(int).clip(0, self.w - 2), np.floor(y).astype(int).clip(0, self.h - 2)
        fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
        P = (L[y0, x0] * (1 - fx) + L[y0, x0 + 1] * fx) * (1 - fy) + (L[y0 + 1, x0] * (1 - fx) + L[y0 + 1, x0 + 1] * fx) * fy
        C1, C2 = [v.ravel() for v in np.meshgrid(np.linspace(-0.4, 0.4, 29), np.linspace(-0.16, 0.16, 9))]
        W = np.clip(R + C1[:, None] * np.sin(np.pi * R) + C2[:, None] * np.sin(2 * np.pi * R), 0, 1)
        ok = (np.diff(W, axis=1) > 0.1 * R[1]).all(1)
        C1, C2, W = C1[ok], C2[ok], W[ok]
        i0 = np.minimum((W * 60).astype(int), 59)
        f = (W * 60 - i0)[..., None]
        t = P[i0] * (1 - f) + P[i0 + 1] * f                                  # (dobra, linha, coluna)

        def norma(v, ax):
            v = v - v.mean(ax, keepdims=True)
            return v / np.maximum(np.sqrt((v * v).sum(ax, keepdims=True)), 1e-6)
        tn = norma(t, 1)
        D = 40 * ((C1[:, None] - C1) ** 2 + (C2[:, None] - C2) ** 2)
        c = np.zeros((2, n))
        for s in (100, 85, 70, 55, 40, 30, 25):
            idx = np.argmin((C1[:, None] - c[0]) ** 2 + (C2[:, None] - c[1]) ** 2, 0)
            ref = norma(_borra_volta(norma(t[idx, :, np.arange(n)].T, 0), s), 0)
            E = -np.einsum("crj,rj->cj", tn, ref) + 0.25 * (C1 ** 2 + C2 ** 2)[:, None]
            custo, volta = E[:, 0].copy(), []
            for j in range(1, n):
                q = custo[:, None] + D
                k = q.argmin(0)
                volta.append(k)
                custo = q[k, np.arange(len(k))] + E[:, j]
            p = [int(custo.argmin())]
            for k in reversed(volta):
                p.append(int(k[p[-1]]))
            p = np.array(p[::-1])
            c = _borra_volta(np.stack([C1[p], C2[p]]), 6)
        self.c = c

    def _inverte(self):
        """Para cada pixel, a linha e a coluna que passam por ele."""
        larg = float(np.hypot(*(self.b - self.a).T).max())
        r = np.linspace(-0.08, 1.12, int(larg * 4) + 8)
        j = np.arange(0, N_VOLTA, 0.2)
        x, y = self.ponto(np.repeat(r[:, None], len(j), 1), np.repeat(j[None], len(r), 0))
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        ok = (xi >= 0) & (xi < self.w) & (yi >= 0) & (yi < self.h)
        i = (yi * self.w + xi)[ok]
        tot = self.w * self.h
        g = np.repeat(j[None], len(r), 0)[ok] / N_VOLTA * TAU
        rr = np.repeat(r[:, None], len(j), 1)[ok]
        n = np.bincount(i, minlength=tot)
        soma = lambda v: np.bincount(i, v, tot) / np.maximum(n, 1)
        self.vale = (n > 0).reshape(self.h, self.w)
        self.r = soma(rr).reshape(self.h, self.w)
        self.j = (np.arctan2(soma(np.sin(g)), soma(np.cos(g))) / TAU % 1).reshape(self.h, self.w) * N_VOLTA


class Flui:
    """A imagem fica intacta, com todos os fios dela, e a luz corre por eles: cada fio leva riscos claros, de cabeça viva e cauda
    longa, seguidos de um trecho mais escuro. Os de dentro andam mais depressa. Cada risco anda até o lugar do seguinte numa volta da
    animação, e por isso o fim emenda no começo."""

    def __init__(self, T, p, m, tr):
        self.T, self.m = T, m
        self.sent, self.forca = p.get("sentido", 1), p.get("forca", 1.0)
        self.ys, self.xs = np.nonzero(m)
        self.custo = T.daqui(self.ys, self.xs)
        r, self.g = np.clip(tr.r[self.ys, self.xs], 0, 0.9999), tr.j[self.ys, self.xs] / N_VOLTA
        s, fios = p.get("semente", 7), p.get("fios", 16)
        lento, rapido = p.get("riscos", [9, 5])                          # riscos por volta, do fio de fora ao de dentro
        self.fam = []
        for f, (mult, peso) in enumerate(((1.0, 1.0), (0.62, 0.7))):
            v = r * fios * mult + 0.37 * f
            b = np.floor(v).astype(int)
            k = v - b
            k = k * k * (3 - 2 * k)                                           # de um risco ao vizinho de lado a luz passa macia
            for bb, w in ((b, 1 - k), (b + 1, k)):
                z = [K._sorte(np.full(bb.shape, s + 13 * f), bb, np.full(bb.shape, e)) for e in range(3)]
                rb = np.clip((bb - 0.37 * f) / (fios * mult), 0, 1)
                n = np.maximum(1, np.round(rapido + (lento - rapido) * rb + (z[0] - 0.5) * 2.4)).astype(int)
                self.fam.append((n, z[1], (0.55 + 0.45 * z[2]) * w, peso))

    def pinta(self, t):
        luz = np.zeros(len(self.ys))
        for n, ini, amp, peso in self.fam:
            x = (n * self.g * self.sent - t + ini) % 1.0                  # 0 na cauda, 1 na cabeça
            luz += peso * amp * (1.25 * x ** 2.2 - 0.42 - 0.35 * np.exp(-((x - 0.12) / 0.13) ** 2))
        lab = np.zeros(self.m.shape + (3,))
        l = self.T.lab[self.ys, self.xs].copy()
        vivo = 0.35 + 0.65 * np.clip(l[:, 0] / 0.75, 0, 1)                 # no escuro a luz mexe menos: a imagem não acende
        l[:, 0] = np.clip(l[:, 0] + 0.13 * self.forca * luz * vivo, 0, 1)
        lab[self.ys, self.xs] = self.T.acha_ali(l, self.custo)
        return self.m, lab


class Ondula:
    def __init__(self, T, p, m):
        d = math.radians(p.get("direcao", -90))
        self.ex, self.ey = (math.cos(d), math.sin(d)), (-math.sin(d), math.cos(d))
        X, Y = _grade_px(m.shape)
        s = X * self.ex[0] + Y * self.ex[1]
        self.s = (s - s[m].min()) / max(1.0, s[m].max() - s[m].min())
        self.L, self.X, self.Y, self.m, self.p, self.T = s[m].max() - s[m].min() + 1, X, Y, m, p, T

    def pinta(self, t):
        pr = np.clip(self.s, 0, 1)
        o = self.p.get("ondula", 0.06) * self.L * pr ** 1.2 * np.sin(TAU * (self.p.get("ondas", 0.8) * pr - t * self.p.get("voltas", 1)))
        x = np.floor(self.X - o * self.ey[0]).astype(int)
        y = np.floor(self.Y - o * self.ey[1]).astype(int)
        ok = (x >= 0) & (x < self.m.shape[1]) & (y >= 0) & (y < self.m.shape[0])
        x, y = x.clip(0, self.m.shape[1] - 1), y.clip(0, self.m.shape[0] - 1)
        return ok & self.m[y, x], self.T.lab[y, x]


class Pulsa:
    """Respira: um tom mais claro e um mais escuro, sem sair do lugar."""

    def __init__(self, T, p, m):
        self.T, self.p, self.m = T, p, m

    def pinta(self, t):
        lab = self.T.lab.copy()
        f = self.p.get("forca", 0.06) * math.sin(TAU * t * self.p.get("voltas", 1))
        lab[..., 0] += f * (lab[..., 0] > 0.25)
        return self.m, lab


class Soltas:
    """Os pedacinhos da imagem, cada um com a vida dele: nasce encolhido, anda um trecho e some. Há sempre duas cópias de cada um em
    horas opostas, em volta do lugar em que ele foi pintado: a imagem nunca fica sem os pedaços dela."""

    def __init__(self, T, p, m, base=None):
        self.T, self.p = T, p
        lab, tam = Z.comp8(m)
        self.h, self.w = m.shape
        self.pec = []
        for i in range(1, len(tam)):
            r = lab == i
            ys, xs = np.nonzero(r)
            fino = tam[i] >= 5 and not Z._abre(r, 1).any()               # um fio: curva junto com a órbita em vez de andar duro
            fund = _fundura(r)[ys, xs]
            o = np.lexsort((-T.lab[ys, xs, 0], -fund))                      # os que ficam por último ao encolher: o miolo, os claros
            self.pec.append((ys[o], xs[o], xs.mean() + 0.5, ys.mean() + 0.5, fino))

    def pinta(self, t):
        """[(profundidade, y, x, lab)]"""
        out, p, jeito = [], self.p, self.p["move"]
        lado = max(self.h, self.w)
        for j, (ys, xs, px, py, fino) in enumerate(self.pec):
            if jeito == "pisca":
                self._poe(out, 1, ys, xs, ys, xs, 0.5 + 0.5 * math.sin(TAU * (t * p.get("voltas", 1) + j * 0.381)))
                continue
            for z in range(2):
                vida = (t + j * 0.381 + z / 2) % 1.0
                env = math.sin(math.pi * vida)
                if env < 0.3:
                    continue
                if jeito == "orbita":
                    cx, cy, rx, ry, inc = p["elipse"]
                    a, ach = math.radians(inc), ry / rx
                    giro = (vida - 0.5) * TAU * p.get("arco", 0.09) * p.get("sentido", 1)
                    cai = 1 + p.get("cai", 0.05) * (0.5 - vida)

                    def leva(x, y):
                        X, Y = x - cx, y - cy
                        u, v = X * math.cos(a) + Y * math.sin(a), (-X * math.sin(a) + Y * math.cos(a)) / ach
                        r, g = np.hypot(u, v) * cai, np.arctan2(v, u) + giro
                        u, v = r * np.cos(g), r * np.sin(g) * ach
                        return u * math.cos(a) - v * math.sin(a) + cx, u * math.sin(a) + v * math.cos(a) + cy, v
                    nx, ny, v = leva(px, py)
                    fundo = 1 if v > 0 and not p.get("atras") else -1
                    if fino:
                        X, Y, _ = leva(xs + 0.5, ys + 0.5)
                        self._poe(out, fundo, ys, xs, np.floor(Y), np.floor(X), env)
                    else:
                        self._poe(out, fundo, ys, xs, np.round(ys + ny - py), np.round(xs + nx - px), env)
                else:
                    d = math.radians(p.get("direcao", -90))
                    s = (vida - 0.5) * p.get("altura", 0.5) * lado
                    b = p.get("balanca", 0.03) * lado * math.sin(TAU * (vida * 1.3 + j * 0.27))
                    x, y = math.cos(d) * s - math.sin(d) * b, math.sin(d) * s + math.cos(d) * b
                    if z:
                        x += (((j * 0.618 + 0.31) % 1) - 0.5) * 0.12 * self.w
                    self._poe(out, 1, ys, xs, np.round(ys + y), np.round(xs + x), env)
        return out

    def _poe(self, out, fundo, ys, xs, ny, nx, env):
        n = max(1, round(len(ys) * min(1.0, env * 1.25)))
        e = self.p.get("esconde")                                   # [cx, cy, rx, ry]: ali dentro o pedaço passa por trás e não se vê
        for y, x, yy, xx in zip(ys[:n], xs[:n], ny[:n], nx[:n]):
            if e and ((xx + 0.5 - e[0]) / e[2]) ** 2 + ((yy + 0.5 - e[1]) / e[3]) ** 2 < 1:
                continue
            if 0 <= yy < self.h and 0 <= xx < self.w:
                l = self.T.lab[y, x].copy()
                l[0] *= 0.75 + 0.25 * min(1.0, env * 1.25)
                out.append((fundo, int(yy), int(xx), l))


def repete(q, partes, masc, n):
    """Os quadros de uma imagem que se repete. partes: de trás para a frente."""
    T = Tinta(q)
    h, w = T.op.shape
    vivos, giro = [], None
    for p in partes:
        m = masc[p["nome"]]
        mv = p.get("move", "parado")
        if not m.any():
            continue
        if mv == "gira":
            g = Gira(T, p, m)
            giro = giro or (g if p.get("papel") == "disco" else None)
            vivos.append((p, m, g))
        elif mv == "flui":
            tri = p.get("trilhos")
            if p.get("circulos"):
                x, y, ra, rb = p["circulos"]
                tri = [[x + ra * math.sin(a), y - ra * math.cos(a), x + rb * math.sin(a), y - rb * math.cos(a)] for a in -np.arange(24) / 24 * TAU]
            if not tri:
                raise SystemExit(f"parte {p['nome']}: flui precisa de 'trilhos' ou 'circulos'")
            vivos.append((p, m, Flui(T, p, m, Trilhos(T, m, tri, not (p.get("circulos") or p.get("reto"))))))
        elif mv in ("corre", "ondula", "pulsa"):
            vivos.append((p, m, {"corre": Corre, "ondula": Ondula, "pulsa": Pulsa}[mv](T, p, m)))
        else:
            vivos.append((p, m, None))
    for i, (p, m, _) in enumerate(vivos):
        if p.get("move") in ("orbita", "sobe", "pisca"):
            vivos[i] = (p, m, Soltas(T, p, m, giro))
    ordem = [p["nome"] for p, _, _ in vivos]
    out = []
    for i in range(n):
        t = i / n
        Q = np.zeros((h, w, 4), np.uint8)
        pilha = []                                              # (altura, máscara, lab) — um gira se divide em volta do núcleo
        pontos = []
        for z, (p, m, viv) in enumerate(vivos):
            if isinstance(viv, Soltas):
                pontos += [(-1 if f < 0 else 99, y, x, l) for f, y, x, l in viv.pinta(t)]
            elif viv is None:
                c = p.get("circulo")
                if c:                                           # o núcleo: completa o que o disco escondia
                    X, Y = _grade_px((h, w))
                    d = np.hypot(X - c[0], Y - c[1])
                    dentro = d <= c[2] - 0.3
                    lab = np.broadcast_to(np.median(T.lab[m], 0), (h, w, 3))
                    pilha.append((z, dentro & ~m, lab))
                pilha.append((z, m, T.lab))
            else:
                mm, lab = viv.pinta(t)
                f = p.get("frente_de")
                if p.get("move") == "gira" and f in ordem:
                    zf = ordem.index(f)
                    pilha.append((zf - 0.5, mm & (viv.v < 0), lab))
                    pilha.append((max(z, zf) + 0.4, mm & (viv.v >= 0), lab))
                else:
                    pilha.append((z, mm, lab))

        def solta(cond):
            for a, y, x, l in pontos:
                if cond(a):
                    Q[y, x, :3] = T.acha(l[None])[0]
                    Q[y, x, 3] = 255
        solta(lambda a: a < 0)
        for _, mm, lab in sorted(pilha, key=lambda x: x[0]):
            if mm.any():
                Q[mm, :3] = T.acha(lab[mm])
                Q[mm, 3] = 255
        solta(lambda a: a >= 0)
        out.append(Q)
    return out


def completa(partes):
    """Leva às partes o que se tira da separação: a órbita do disco serve às soltas, e o círculo do núcleo ao arco."""
    disco = next((p.get("elipse") for p in partes if p.get("papel") == "disco" and p.get("elipse")), None)
    circ = next((p.get("circulo") for p in partes if p.get("circulo")), None)
    for p in partes:
        if p.get("move") == "orbita" and disco:
            p["elipse"] = disco
        if p.get("papel") == "arco" and p.get("move") == "gira" and circ:
            p["elipse"] = circ[:2] + [round(circ[2] * 1.5, 1)] * 2 + [0]
    return partes


# ---------------------------------------------------------------- imagem no pico
def horas(n):
    """O que cada quadro é: o clarão, os que crescem, o pico (a imagem) e os de depois."""
    pico = {4: 1, 8: 2, 12: 3, 16: 4}.get(n, max(1, round(n * 0.26)))
    return pico


def _escala(q, f, cx, cy):
    """A imagem encolhida em volta do centro, sem cor nova."""
    h, w = q.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    out = np.zeros_like(q)
    best = np.zeros((h, w))
    # três amostras por pixel, fica a que tem desenho mais claro: os traços finos não somem ao encolher
    L = q[..., :3] @ Z.PESO
    for d in (-0.3, 0, 0.3):
        x = np.floor((xx + 0.5 + d - cx) / f + cx).astype(int)
        y = np.floor((yy + 0.5 + d - cy) / f + cy).astype(int)
        ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        x, y = x.clip(0, w - 1), y.clip(0, h - 1)
        v = np.where(ok & (q[y, x, 3] > 0), L[y, x] + 1, 0)
        troca = v > best if d else (v > 0) & (best == 0)
        out[troca] = q[y, x][troca]
        best = np.where(troca, v, best)
    return out


def _retalhos(T, m, n, cx, cy, semente=1):
    """Divide uma máscara em n pedaços que seguem a cor e o lugar (k-médias em x, y e OKLab)."""
    ys, xs = np.nonzero(m)
    n = max(1, min(n, len(ys) // 6))
    esc = math.sqrt(len(ys) / n)
    f = np.concatenate([np.stack([xs, ys], 1) / esc, T.lab[ys, xs] * [3.2, 5, 5]], 1)
    rng = np.random.default_rng(semente)
    c = [f[np.hypot(xs - cx, ys - cy).argmin()]]
    d = np.full(len(f), np.inf)
    for _ in range(n - 1):
        d = np.minimum(d, ((f - c[-1]) ** 2).sum(1))
        c.append(f[rng.choice(len(f), p=d / d.sum())])
    c = np.array(c)
    for _ in range(12):
        q = ((f[:, None] - c) ** 2).sum(-1).argmin(1)
        for i in range(n):
            if (q == i).any():
                c[i] = f[q == i].mean(0)
    out = []
    for i in range(n):
        mm = np.zeros(m.shape, bool)
        mm[ys[q == i], xs[q == i]] = True
        lab, tam = Z.comp8(mm)
        out += [lab == k for k in range(1, len(tam))]
    return out


def _fundura(m):
    """A distância de cada pixel até a borda da máscara, em camadas."""
    d = np.zeros(m.shape, int)
    e = m.copy()
    while e.any():
        d += e
        e &= ~Z._viz(~np.pad(e, 1))[1:-1, 1:-1]
    return d


def pico(q, partes, masc, n, centro, clarao=True, fumaca=None, semente=3):
    """(quadros, índice do clarão ou None) de uma imagem que é o auge de um efeito que toca uma vez."""
    ramp = C.rampa(fumaca) if fumaca else None
    T = Tinta(q, True, ramp)
    h, w = T.op.shape
    cx, cy = centro
    kp = horas(n)
    X, Y = _grade_px((h, w))
    alcance_px = max(8.0, float(np.percentile(np.hypot(X - cx, Y - cy)[T.op], 97)))
    pecas, moles, bolas = [], [], []
    for p in partes:
        m = masc[p["nome"]]
        if not m.any():
            continue
        fim = p.get("fim", "voa" if p.get("papel") == "soltas" else "abre")
        if fim == "gomos":
            import gomos as GO
            bolas.append(GO.Gomos(T, m, cx, cy, float(np.percentile(np.hypot(X - cx, Y - cy)[m], 90)), p, semente))
            continue
        if fim == "abre":
            moles.append((p, m))
            continue
        ped = p.get("pedacos", 16) if fim == "voa" and p.get("papel") != "soltas" else 1
        if p.get("papel") == "soltas":
            lab, tam = Z.comp8(m)
            rs = [lab == i for i in range(1, len(tam))]
        else:
            rs = _retalhos(T, m, ped, cx, cy, semente) if ped > 1 else [m]
        for r in rs:
            ys, xs = np.nonzero(r)
            pecas.append((p, r, xs.mean() + 0.5, ys.mean() + 0.5, _fundura(r), len(ys)))
    # as de fora atrás: as de dentro, mais claras, passam por cima quando se cruzam
    pecas.sort(key=lambda a: -math.hypot(a[2] - cx, a[3] - cy))
    ruga = K.nuvens([(X + 40) / 3.0, (Y + 40) / 3.0], [0, 0], semente + 9)
    lsm = C.para_lab(ramp) if ramp is not None else None
    out = []
    cl = 0 if clarao and kp > 0 else None
    for i in range(n):
        if i == cl:
            pontas = [(math.atan2(a[3] - cy, a[2] - cx), math.hypot(a[2] - cx, a[3] - cy)) for a in pecas if a[0].get("papel") == "soltas" and a[5] >= 3]
            out.append(_clarao(T, cx, cy, alcance_px, semente, pontas if bolas else ()))
            continue
        if i < kp:
            f = 0.62 if kp == 2 else 0.42 + 0.58 * (i / kp) ** 0.85
            if bolas:
                Q = np.zeros((h, w, 4), np.uint8)
                for p, r, px, py, _, _ in pecas:                         # as fagulhas ainda perto
                    ys, xs = np.nonzero(r)
                    yy, xx = np.round(ys + (py - cy) * (f - 1) * 1.1).astype(int), np.round(xs + (px - cx) * (f - 1) * 1.1).astype(int)
                    Q[yy, xx] = q[ys, xs]
                for b in bolas:
                    s = b.cresce(f, 0.12 * (1 - f))
                    Q = np.where(s[..., 3:] > 0, s, Q)
                out.append(Q)
                continue
            out.append(_escala(q, f, cx, cy))
            continue
        if i == kp:
            out.append(q.copy())
            continue
        w0 = (i - kp) / (n - kp)                                 # 0 no pico, perto de 1 no último quadro
        Q = np.zeros((h, w, 4), np.uint8)
        for b in bolas:
            b.depois(Q, (i - kp) / (n - kp))
        for p, m in moles:
            _abre_se(T, Q, p, m, w0, cx, cy, alcance_px, lsm, semente)
        for j, (p, r, px, py, fund, area) in enumerate(pecas):
            fim = p.get("fim", "voa")
            z = float(K._sorte(semente, j, 5))
            dist = math.hypot(px - cx, py - cy) / alcance_px
            solta = p.get("papel") == "soltas"
            demora = p.get("demora", 0.0)
            v = np.clip((w0 - demora) / (1 - demora), 0, 1)
            # o meio esvazia primeiro
            v = float(np.clip(v * (1.25 - 0.35 * min(1, dist) + 0.25 * (z - 0.5)), 0, 1))
            if v >= 0.985:
                continue
            anda = K.freia(v) * alcance_px * p.get("alcance", 0.38) * (0.5 + 0.7 * dist + 0.25 * z) if fim == "voa" else 0.0
            if solta:
                anda *= 1.3
            g = math.atan2(py - cy, px - cx) if dist > 0.03 else TAU * z
            dx, dy = math.cos(g) * anda, math.sin(g) * anda + p.get("peso", 0.0) * alcance_px * v * v
            fm = fund.max()
            m = r & (fund > (fm + 0.6) * max(0.0, v - 0.12) ** 1.15)                   # encolhe pela borda
            if not solta:
                m &= ruga > max(0.0, v - 0.3) * 0.72                                    # e se rasga por dentro
            if not m.any():
                continue
            ys, xs = np.nonzero(m)
            lab = _esfria(T.lab[ys, xs], np.full(len(ys), float(np.clip(v * 1.05, 0, 1))), None if solta else lsm, T.escura)
            yy, xx = np.round(ys + dy).astype(int), np.round(xs + dx).astype(int)
            ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
            if ok.any():
                Q[yy[ok], xx[ok], :3] = T.acha(lab[ok])
                Q[yy[ok], xx[ok], 3] = 255
        a = K.limpa(Q[..., 3] > 0, 1)
        Q[..., 3] = np.where(a & (Q[..., 3] > 0), 255, 0)
        Q[Q[..., 3] == 0] = 0
        out.append(Q)
    return out, cl


def _esfria(lab, v, lsm, escura):
    """v de 0 a 1 por pixel: a cor escurece andando para a matiz que a própria imagem usa nos escuros (o amarelo vira vermelho,
    não oliva) e, com fumaça, perde a cor até virar cinza."""
    v = np.asarray(v, float)[..., None]
    lab = lab.copy()
    cr = np.hypot(lab[..., 1], lab[..., 2])[..., None]
    alvo = escura[None] * np.minimum(cr, 0.9 * np.maximum(cr, 0.02))
    lab[..., 1:] = lab[..., 1:] * (1 - 0.85 * v) + alvo * 0.85 * v
    if lsm is None:
        lab[..., :1] *= 1 - 0.55 * v ** 1.4
        return lab
    k = np.clip((v - 0.38) / 0.3, 0, 1)
    tom = np.clip(lab[..., 0] * (1.12 - 0.62 * v[..., 0]), 0, 1)
    alvo = lsm[np.abs(lsm[:, 0] - tom[..., None]).argmin(-1)]
    quente = lab * np.concatenate([1 - 0.42 * v, np.ones_like(v), np.ones_like(v)], -1)
    return quente * (1 - k) + alvo * k


def _abre_se(T, Q, p, m, w0, cx, cy, raio, lsm, semente):
    """A matéria mole depois do pico: cresce mais um pouco, esvazia do meio para fora, enrola e se rasga em línguas, sem rachar.
    A imagem é esticada para fora; quem decide onde ela some é um ruído que corre junto com ela."""
    h, w = m.shape
    v = float(np.clip((w0 - p.get("demora", 0.0)) / (1 - p.get("demora", 0.0)), 0, 1))
    X, Y = _grade_px((h, w))
    X, Y = X - cx, Y - cy + p.get("sobe", 0.12) * raio * v
    d, ang = np.hypot(X, Y), np.arctan2(Y, X)
    n = 7
    bojo = K.nuvens([ang / TAU * n + 0.5, np.full(X.shape, 1.0 + v * 0.8)], [n, 0], semente + 2)            # uns lados crescem mais
    f = 1 + p.get("alcance", 0.38) * K.freia(v) * (0.55 + 0.9 * bojo)
    g = ang - p.get("torce", 0.35) * v * (1 - np.clip(d / (raio * 1.4), 0, 1)) - 0.25 * v * (bojo - 0.5)
    sx, sy = cx + np.cos(g) * d / f, cy + np.sin(g) * d / f
    xi, yi = np.floor(sx).astype(int), np.floor(sy).astype(int)
    ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    xi, yi = xi.clip(0, w - 1), yi.clip(0, h - 1)
    vivo = ok & m[yi, xi]
    if not vivo.any():
        return
    rs = np.hypot(sx - cx, sy - cy) / raio
    # ruído preso à imagem, comprido na direção em que a matéria sai
    e = p.get("grao", 1.0) * raio / 26.0
    q1 = K.nuvens([ang / TAU * 14 + 0.3, rs * raio / (9 * e) - v * 0.7], [14, 0], semente + 5)
    q2 = K.nuvens([(sx + 50) / (5.5 * e), (sy + 50) / (5.5 * e)], [0, 0], semente + 6)
    ru = np.clip((0.55 * q1 + 0.45 * q2 - 0.5) * 1.9 + 0.5, 0, 1)
    vaza = p.get("vaza", 0.8)
    furo = vaza * 1.05 * K.suave((v - 0.05) / 1.05)                      # o vão do meio
    dentro = rs > furo * (0.55 + 0.75 * ru)
    gasto = K.suave((v - 0.2) / 1.0) * 1.0
    vivo &= dentro & (ru >= gasto * (0.8 + 0.25 * np.clip(rs, 0, 1)))
    vivo = K.limpa(vivo, 3)
    idade = np.clip(v * 1.3 + (0.5 - ru) * 0.55 + (0.5 - rs) * 0.15, 0, 1)      # umas línguas esfriam antes das outras
    lab = _esfria(T.lab[yi, xi], idade, lsm, T.escura)
    vivo &= ok
    if vivo.any():
        Q[vivo, :3] = T.acha(lab[vivo])
        Q[vivo, 3] = 255


def _clarao(T, cx, cy, raio, semente, pontas=()):
    """O quadro branco, com pontas, nos tons mais claros da imagem."""
    h, w = T.op.shape
    X, Y = _grade_px((h, w))
    X, Y = X - cx, Y - cy
    ang, d = np.arctan2(Y, X), np.hypot(X, Y)
    k = 9
    f = (ang / TAU * k) % 1.0
    qual = np.floor(ang / TAU * k).astype(int) % k
    alt = 0.45 + 0.55 * K._sorte(np.full(X.shape, semente), qual)
    r = raio * 0.92 * (0.38 + 0.62 * np.clip(1 - np.abs(f - 0.5) * 2.3, 0, 1) ** 2.2 * alt)
    if len(pontas) >= 6:                                         # as pontas do clarão saem para onde as fagulhas vão
        dirs = []
        for a, dd in sorted(pontas, key=lambda p: -p[1]):
            if all(abs((a - b + math.pi) % TAU - math.pi) > 0.32 for b, _ in dirs):
                dirs.append((a, 1.0))
        dirs.sort()
        for (a, _), (b, _) in list(zip(dirs, dirs[1:] + [(dirs[0][0] + TAU, 0)])):          # e uma curta em cada falha grande
            if b - a > 0.75:
                dirs.append(((a + b) / 2, 0.62))
        r = np.full(X.shape, raio * 0.40)
        for j, (a, c) in enumerate(dirs):
            dif = np.abs((ang - a + math.pi) % TAU - math.pi)
            c *= 0.78 + 0.22 * float(K._sorte(semente, j, 2))
            r = np.maximum(r, raio * (0.40 + 0.62 * c * np.clip(1 - dif / 0.27, 0, 1) ** 1.5) * (dif < 0.27))
    m = d <= r
    vis = T.q[..., :3][T.op].astype(float)
    L = vis @ Z.PESO
    claro = np.median(vis[L >= np.percentile(L, 95)], 0)
    branco = claro * 0.25 + 255 * 0.75
    Q = np.zeros((h, w, 4), np.uint8)
    Q[m, :3] = np.where((r - d < 1.5)[m][:, None], claro, branco)
    Q[m, 3] = 255
    return Q
