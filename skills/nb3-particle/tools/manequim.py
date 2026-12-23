"""O manequim de um efeito: volumes grandes e lisos em poucos cinzas, um cinza por parte, animados por poses-chave.

Serve a três coisas: julgar forma e movimento em cinza, dar o desenho (o quadro mais cheio vira traço e cor) e dizer que pixel dele é
de que parte e como ela se mexe. As medidas são em blocos de uma grade de 192x108, a partir do centro: x para a direita, y para baixo. Ângulos em graus, 0 para a direita e 90 para baixo.

Todo número pode ser fixo ou uma tabela de poses, {"0": 10, "3": 24, "7": 4}, com o quadro (de 0 a 7) e o valor; entre duas poses ele
anda em linha reta. No que repete, a pose 8 é a 0 de novo, a menos que "8" esteja escrita (uma fase que anda de 0 a 1).
"""

import json
import math
import os

import numpy as np

import camadas as K

TAU = 2 * math.pi
GRADE = (192, 108)
# do mais escuro ao mais claro; o cinza diz a parte, não a cor nem a luz
CINZAS = [(30, 30, 34), (78, 78, 84), (118, 118, 124), (158, 158, 164), (202, 202, 206), (244, 244, 244)]
FORMAS = {
    "bola": "c r ang lobos onda",
    "gota": "c r comp dir curva balanco fase perfil ombro",
    "arco": "c r esp a0 a1 ang ponta entra dentro",
    "estrela": "c r0 r1 n ang fina",
    "raio": "pts largo mostra",
    "poligono": "pts c escala ang",
    "pedacos": "c n modo r tam dir abre peso achatado voltas semente",
}
COMUM = "forma tom de ate volta so fios"
MODOS = ("fora", "dentro", "sobe", "cai", "rastro", "orbita")


# ---------------------------------------------------------------- tempo
def valor(v, t, repete):
    """O valor de um campo na hora t (0 a 8 no que repete, 0 a 7 no que toca uma vez)."""
    if isinstance(v, dict):
        ks = sorted((float(k), np.asarray(x, float)) for k, x in v.items())
        if repete and ks[-1][0] < 8:
            ks.append((ks[0][0] + 8, ks[0][1]))
        if t <= ks[0][0]:
            r = ks[0][1]
        else:
            r = ks[-1][1]
            for (a, x), (b, y) in zip(ks, ks[1:]):
                if a <= t <= b:
                    r = x + (y - x) * ((t - a) / max(b - a, 1e-6))
                    break
        return r.tolist()
    return v


def horas(m, n):
    """A hora de cada quadro. No que toca uma vez e em 4 quadros, os que contam a história (quadros_4)."""
    if m["repete"]:
        return [i * 8 / n for i in range(n)]
    if n == 4 and m.get("quadros_4"):
        return [float(x) for x in m["quadros_4"]]
    return [i * 7 / (n - 1) for i in range(n)]


def le(p):
    m = json.load(open(p, encoding="utf-8"))
    ruim = [f"falta {k}" for k in ("nome", "titulo", "repete", "cheio", "partes") if k not in m]
    for q in m.get("partes", []):
        if not q.get("nome") or not q.get("formas") or "tom" not in q:
            ruim.append(f"parte {q.get('nome')}: precisa de nome, tom (0 a 5) e formas")
            continue
        for f in q["formas"]:
            if f.get("forma") not in FORMAS:
                ruim.append(f"parte {q['nome']}: forma '{f.get('forma')}' não existe: {', '.join(FORMAS)}")
                continue
            x = set(f) - set((FORMAS[f["forma"]] + " " + COMUM).split())
            if x:
                ruim.append(f"parte {q['nome']}, {f['forma']}: campo que ela não lê: {', '.join(sorted(x))}")
    if ruim:
        raise SystemExit(f"o manequim {p} tem problemas:\n  " + "\n  ".join(ruim))
    m["_path"] = os.path.abspath(p)
    return m


# ---------------------------------------------------------------- formas: cada uma leva (x, y) a (u, v) e volta
def _gira(x, y, g):
    c, s = math.cos(g), math.sin(g)
    return x * c + y * s, -x * s + y * c


class Bola:
    def __init__(self, f):
        r = f["r"]
        self.r = [max(1e-3, a) for a in (r if isinstance(r, list) else [r, r])]
        self.c, self.g, self.n, self.o = f.get("c", [0, 0]), math.radians(f.get("ang", 0)), f.get("lobos", 0), f.get("onda", 0.16)

    def uv(self, X, Y):
        x, y = _gira(X - self.c[0], Y - self.c[1], self.g)
        u, v = x / self.r[0], y / self.r[1]
        p = np.hypot(u, v)
        lim = 1.0 if not self.n else 1 - self.o + self.o * np.abs(np.sin(np.arctan2(v, u) * self.n / 2 + 0.6)) ** 0.7
        return p <= lim, p <= lim + 0.4, u, v

    def xy(self, u, v):
        x, y = _gira(u * self.r[0], v * self.r[1], -self.g)
        return x + self.c[0], y + self.c[1]


class Gota:
    """Uma cabeça e um corpo que afina: chama, cauda, vapor, cristal, folha."""

    def __init__(self, f):
        self.c, self.r, self.L = f.get("c", [0, 0]), max(1e-3, f["r"]), max(1e-3, f["comp"])
        self.g, self.k, self.b, self.f = math.radians(f.get("dir", -90)), f.get("curva", 0), f.get("balanco", 0), f.get("fase", 0)
        self.p, self.o = f.get("perfil", "chama"), f.get("ombro", 0.74)

    def w(self, s):
        s = np.clip(s, 0, 1)
        if self.p == "cristal":
            return self.r * np.where(s < 0.45, 0.62 + 0.38 * s / 0.45, (1 - s) / 0.55)
        if self.p == "prisma":                                             # lados quase paralelos e uma ponta reta: um cristal, não uma folha
            return self.r * np.where(s < self.o, 0.84 + 0.16 * s / self.o, (1 - s) / (1 - self.o))
        if self.p == "folha":
            return self.r * np.sin(math.pi * np.clip(s, 0.02, 1)) ** 0.8
        if self.p == "cauda":
            return self.r * (1 - s) ** 0.75
        return self.r * (1 - s) ** 0.8 * (1 + 0.55 * np.sin(math.pi * s))

    def yc(self, s):
        s = np.clip(s, 0, 1.2)
        return self.L * (self.k * s * s + self.b * s * np.sin(TAU * (s * 0.9 - self.f)))

    def uv(self, X, Y):
        x, y = _gira(X - self.c[0], Y - self.c[1], self.g)
        s = x / self.L
        w = np.maximum(self.w(s), 0.12 * self.r)
        v = (y - self.yc(s)) / w
        corpo = (s >= 0) & (s <= 1) & (np.abs(y - self.yc(s)) <= np.maximum(self.w(s), 0.45))
        if self.p in ("cristal", "folha", "prisma"):
            return corpo, (s > -0.1) & (s < 1.12) & (np.abs(v) < 1.35), s, v
        cab = np.hypot(x, y) <= self.w(0.0)
        return corpo | cab, ((s >= 0) & (s < 1.18) & (np.abs(v) < 1.5)) | (np.hypot(x, y) <= 1.4 * self.w(0.0)), s, v

    def xy(self, u, v):
        w = np.maximum(self.w(u), 0.12 * self.r)
        x, y = _gira(u * self.L, self.yc(u) + v * w, -self.g)
        return x + self.c[0], y + self.c[1]


class Arco:
    """Um pedaço de anel: golpe, disco, onda de choque, aro. entra > 0 puxa a ponta final para o centro (braço de portal)."""

    def __init__(self, f):
        r = f["r"]
        self.r = [max(1e-3, a) for a in (r if isinstance(r, list) else [r, r])]
        self.c, self.e, self.g = f.get("c", [0, 0]), max(1e-3, f["esp"]), math.radians(f.get("ang", 0))
        self.a0, self.a1, self.p, self.i = f.get("a0", 0), f.get("a1", 360), f.get("ponta", 0), f.get("entra", 0)
        self.d = 1 if f.get("dentro") else 0                               # a beira de fora é a curva exata, e só a de dentro engrossa: uma lua fina

    def _t(self, u):
        t = np.sin(math.pi * np.clip(u, 0, 1)) ** self.p if self.p else np.ones_like(u)
        return self.e / 2 * np.maximum(t, 0.02)

    def uv(self, X, Y):
        x, y = _gira(X - self.c[0], Y - self.c[1], self.g)
        m = max(self.r)
        x, y = x / self.r[0] * m, y / self.r[1] * m
        a = np.degrees(np.arctan2(y, x))
        d = self.a1 - self.a0
        if abs(d) < 1e-3:
            z = np.zeros(X.shape, bool)
            return z, z, np.zeros(X.shape), np.zeros(X.shape)
        u = ((a - self.a0) % 360 if d > 0 else (self.a0 - a) % 360) / abs(d)
        cheio = abs(d) >= 359.9
        rm = m * (1 - self.i * np.clip(u, 0, 1))
        v = (np.hypot(x, y) - rm) / self._t(u) + self.d
        ok = np.ones(X.shape, bool) if cheio else u <= 1
        return ok & (np.abs(v) <= 1), ok & (np.abs(v) <= 1.45) & (v <= (1 if self.d else 1.45)), u, v

    def xy(self, u, v):
        m = max(self.r)
        d = self.a1 - self.a0
        a = np.radians(self.a0 + u * d)
        p = m * (1 - self.i * np.clip(u, 0, 1)) + (v - self.d) * self._t(u)
        x, y = _gira(p * np.cos(a) * self.r[0] / m, p * np.sin(a) * self.r[1] / m, -self.g)
        return x + self.c[0], y + self.c[1]


class Estrela:
    def __init__(self, f):
        self.c, self.r0, self.r1, self.n = f.get("c", [0, 0]), max(1e-3, f["r0"]), max(1e-3, f["r1"]), int(f.get("n", 8))
        self.g, self.k = math.radians(f.get("ang", 0)), f.get("fina", 1.7)

    def lim(self, a):
        fr = (a / TAU * self.n) % 1.0
        d = np.abs(np.where(fr > 0.5, fr - 1, fr)) * 2
        i = np.round(a / TAU * self.n).astype(int) % self.n
        alt = np.where(i % 2 == 0, 1.0, 0.72) if self.n >= 6 else 1.0
        return self.r0 + (self.r1 * alt - self.r0) * (1 - d) ** self.k

    def uv(self, X, Y):
        x, y = _gira(X - self.c[0], Y - self.c[1], self.g)
        a = np.arctan2(y, x)
        v = np.hypot(x, y) / self.lim(a)
        return v <= 1, v <= 1.4, a, v

    def xy(self, u, v):
        p = self.lim(u) * v
        x, y = _gira(p * np.cos(u), p * np.sin(u), -self.g)
        return x + self.c[0], y + self.c[1]


class Raio:
    def __init__(self, f):
        self.p = np.array(f["pts"], float)
        d = np.hypot(*np.diff(self.p, axis=0).T)
        self.l = np.r_[0, np.cumsum(d)] / d.sum()
        g = f["largo"]
        self.g0, self.g1 = (g if isinstance(g, list) else [g, g])
        self.m = f.get("mostra", [0, 1])

    def _w(self, u):
        return np.maximum(0.6, self.g0 + (self.g1 - self.g0) * u) / 2

    def uv(self, X, Y):
        best, U, V = np.full(X.shape, 1e9), np.zeros(X.shape), np.zeros(X.shape)
        for a, b, la, lb in zip(self.p, self.p[1:], self.l, self.l[1:]):
            t = b - a
            n = math.hypot(*t)
            t = t / n
            s = np.clip((X - a[0]) * t[0] + (Y - a[1]) * t[1], 0, n)
            dx, dy = X - a[0] - s * t[0], Y - a[1] - s * t[1]
            d = np.hypot(dx, dy)
            k = d < best
            best = np.where(k, d, best)
            U = np.where(k, la + (lb - la) * s / n, U)
            V = np.where(k, np.where(-dx * t[1] + dy * t[0] < 0, -1, 1) * d, V)
        v = V / self._w(U)
        ok = (U >= self.m[0]) & (U <= self.m[1]) & (self.m[1] > self.m[0])
        return ok & (np.abs(v) <= 1), ok & (np.abs(v) <= 1.7), U, v

    def xy(self, u, v):
        i = np.clip(np.searchsorted(self.l, u, side="right") - 1, 0, len(self.p) - 2)
        a, b = self.p[i], self.p[i + 1]
        t = b - a
        n = np.maximum(np.hypot(t[..., 0], t[..., 1]), 1e-6)
        s = (u - self.l[i]) / np.maximum(self.l[i + 1] - self.l[i], 1e-6)
        w = v * self._w(u)
        return a[..., 0] + t[..., 0] * s - t[..., 1] / n * w, a[..., 1] + t[..., 1] * s + t[..., 0] / n * w


class Poligono:
    def __init__(self, f):
        self.p = np.array(f["pts"], float)
        self.c, self.s, self.g = f.get("c", [0, 0]), max(1e-3, f.get("escala", 1)), math.radians(f.get("ang", 0))

    def _in(self, x, y):
        d = np.zeros(x.shape, bool)
        for (xa, ya), (xb, yb) in zip(self.p, np.roll(self.p, -1, 0)):
            if ya != yb:
                d ^= ((ya > y) != (yb > y)) & (x < (xb - xa) * (y - ya) / (yb - ya) + xa)
        return d

    def uv(self, X, Y):
        x, y = _gira(X - self.c[0], Y - self.c[1], self.g)
        u, v = x / self.s, y / self.s
        return self._in(u, v), self._in(u / 1.2, v / 1.2) | self._in(u, v), u, v

    def xy(self, u, v):
        x, y = _gira(u * self.s, v * self.s, -self.g)
        return x + self.c[0], y + self.c[1]


CLASSE = {"bola": Bola, "gota": Gota, "arco": Arco, "estrela": Estrela, "raio": Raio, "poligono": Poligono}


# ---------------------------------------------------------------- o quadro
def _hora_da(f, t, repete):
    a, b = f.get("de"), f.get("ate")
    return (a is None or t >= a - 1e-6) and (b is None or t <= b + 1e-6)


def formas_de(m, t):
    """[(índice da parte, chave da forma, objeto, tom)] na ordem de pintar. A chave é a mesma em todos os quadros."""
    out = []
    for i, p in enumerate(m["partes"]):
        for j, f in enumerate(p["formas"]):
            if f["forma"] == "pedacos" or not _hora_da(f, t, m["repete"]):
                continue
            g = {k: valor(v, t, m["repete"]) if k not in ("volta", "forma", "perfil", "so", "fios") else v for k, v in f.items()}
            vt = f.get("volta")
            if not vt:
                out.append((i, (j, 0), CLASSE[f["forma"]](g), int(f.get("tom", p["tom"]))))
                continue
            # cópias em volta de um ponto, cada uma apontando para fora
            n, r = int(vt["n"]), valor(vt["r"], t, m["repete"])
            for k in range(n):
                z = float(K._sorte(7, k, j)) - 0.5
                a = math.radians(valor(vt.get("ang", 0), t, m["repete"]) + 360 * k / n + z * vt.get("solto", 0) * 360 / n)
                h = dict(g)
                rr = r * (1 + z * 0.5 * vt.get("solto", 0))
                c = g.get("c", [0, 0])
                h["c"] = [c[0] + rr * math.cos(a), c[1] + rr * math.sin(a) * vt.get("achatado", 1)]
                if f["forma"] == "gota":
                    h["dir"] = g.get("dir", 0) + math.degrees(a)
                elif f["forma"] == "bola" and vt.get("solto"):
                    q = 1 + 0.5 * z
                    h["r"] = [x * q for x in g["r"]] if isinstance(g["r"], list) else g["r"] * q
                if vt.get("pisca") and f["forma"] == "estrela" and t > m["cheio"]:    # umas crescem enquanto as vizinhas encolhem
                    w = t - m["cheio"]
                    q = 1 - vt["pisca"] * min(1.0, w) * (0.5 - 0.5 * math.cos(math.pi * (w + k % 2)))
                    h["r0"], h["r1"] = h["r0"] * q, h["r1"] * q
                out.append((i, (j, k), CLASSE[f["forma"]](h), int(f.get("tom", p["tom"]))))
    return out


def corta(m, i, j, Y):
    """O campo 'so': a forma só aparece acima ('cima') ou abaixo ('baixo') do centro. Assim um disco passa atrás e na frente."""
    so = m["partes"][i]["formas"][j].get("so")
    return np.ones(Y.shape, bool) if not so else (Y < 0 if so == "cima" else Y >= 0)


def pedacos_de(m, t):
    """[(índice da parte, chave, x, y, tamanho, tom)] dos pedacinhos vivos na hora t."""
    out = []
    for i, p in enumerate(m["partes"]):
        for j, f in enumerate(p["formas"]):
            if f["forma"] != "pedacos":
                continue
            a, b = f.get("de", 0), f.get("ate", 8 if m["repete"] else 7)
            if not m["repete"] and not (a <= t <= b):
                continue
            if f.get("modo", "fora") not in MODOS:
                raise SystemExit(f"parte {p['nome']}: modo '{f['modo']}' não existe: {', '.join(MODOS)}")
            r0, r1 = f.get("r", [10, 40])
            c, s0, ach = valor(f.get("c", [0, 0]), t, m["repete"]), f.get("semente", 1) * 100 + i * 17 + j, f.get("achatado", 1)
            ta = f.get("tam", [2, 3])
            n = int(f["n"])
            for k in range(n):
                z = [float(K._sorte(s0, k, q)) for q in range(5)]
                leque = f.get("abre", 360)
                g = math.radians(f.get("dir", 0) + (360 * (k + 0.7 * z[0]) / n if leque >= 360 else (z[0] - 0.5) * leque))
                modo = f.get("modo", "fora")
                if m["repete"]:
                    w = (t / 8 * f.get("voltas", 1) + (k + 0.5 * z[1]) / n) % 1.0
                else:
                    w = (t - a) / max(1e-6, b - a)
                env = min(1.0, 4 * min(w, 1 - w) + 0.25) if m["repete"] else 1 - 0.75 * max(0.0, w - 0.45) / 0.55
                if modo in ("fora", "dentro"):
                    ww = K.freia(w) if modo == "fora" else 1 - w ** 1.6
                    d = r0 + (r1 * (0.65 + 0.5 * z[2]) - r0) * float(ww)
                    x, y = math.cos(g) * d, math.sin(g) * d * ach + f.get("peso", 0) * w * w
                elif modo in ("sobe", "cai"):
                    x = (z[0] - 0.5) * 2 * r0 + 0.07 * r1 * math.sin(TAU * (w + z[3]))
                    y = (-1 if modo == "sobe" else 1) * r1 * (0.7 + 0.4 * z[2]) * w
                elif modo == "rastro":
                    gg = math.radians(f.get("dir", 180))
                    d, l = r1 * (0.25 + 0.85 * w), (z[2] - 0.5) * 2 * r0 * (0.6 + 0.6 * w)
                    x, y = math.cos(gg) * d - math.sin(gg) * l, math.sin(gg) * d + math.cos(gg) * l
                else:                                                   # orbita: um trecho da volta, duas gerações
                    g2 = math.radians(360 * (k + 0.6 * z[0]) / n) - (w - 0.5) * 1.0 * f.get("peso", 1)
                    q = 0.92 + 0.22 * z[2]
                    x, y = math.cos(g2) * r1 * q, math.sin(g2) * r1 * q * ach
                    env = math.sin(math.pi * w)
                    if env < 0.35:
                        continue
                tam = (ta[0] + (ta[1] - ta[0]) * z[4]) * env
                if tam < 0.8:
                    continue
                out.append((i, (j, k), c[0] + x, c[1] + y, tam, int(f.get("tom", p["tom"]))))
    return out


def desenha(m, t, grade=GRADE):
    """(rótulo de parte por pixel, -1 no vazio; rótulo com os pedacinhos por cima; tom por pixel)."""
    w, h = grade
    Y, X = np.mgrid[:h, :w] + 0.5
    X, Y = X - w / 2, Y - h / 2
    lab, tom = np.full((h, w), -1), np.full((h, w), -1)
    corpo = []
    for i, ch, o, c in formas_de(m, t):
        corpo.append((i, corta(m, i, ch[0], Y), o, c))
    fim = lab.copy()
    pd = pedacos_de(m, t)
    # pedacinhos entram na vez da parte deles
    for i in range(len(m["partes"])):
        for ii, cc, o, c in corpo:
            if ii == i:
                d = o.uv(X, Y)[0] & cc
                lab[d], fim[d], tom[d] = i, i, c
        for ii, _, x, y, s, c in pd:
            if ii == i:
                d = (np.abs(X - round(x * 2) / 2) + np.abs(Y - round(y * 2) / 2) <= s * 0.75) if s > 2.4 else (np.abs(X - x) <= max(0.5, s / 2)) & (np.abs(Y - y) <= max(0.5, s / 2))
                fim[d], tom[d] = i, c
    return lab, fim, tom


def imagem(m, t, fundo=None, grade=GRADE):
    """RGBA do quadro; com fundo, RGB sobre essa cor."""
    _, _, tom = desenha(m, t, grade)
    im = np.zeros(tom.shape + (4,), np.uint8)
    ok = tom >= 0
    im[ok, :3] = np.array(CINZAS)[tom[ok]]
    im[ok, 3] = 255
    if fundo is not None:
        r = np.empty(tom.shape + (3,), np.uint8)
        r[:] = fundo
        r[ok] = im[ok, :3]
        return r
    return im
