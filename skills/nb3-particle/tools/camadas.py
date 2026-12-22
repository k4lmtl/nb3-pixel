"""As camadas de um efeito, desenhadas por código no pixel do jogo.

Cada camada recebe o tempo do quadro e pinta por cima das anteriores: um campo de valor (0 a 1) vira um dos seis tons da
rampa, sem borda suave e sem pontilhado. O que se repete fecha a volta exata: o ruído é periódico no ângulo e no tempo, e
as partículas nascem e morrem em horas espalhadas pela volta. A mesma camada, com a mesma semente, sai sempre igual.
"""

import math

import numpy as np

import cores as C

TAU = 2 * math.pi


# ---------------------------------------------------------------- ruído
def _sorte(*ks):
    """Um número de 0 a 1 para cada combinação de inteiros, sempre o mesmo."""
    h = np.uint64(1469598103934665603)
    with np.errstate(over="ignore"):
        for k in ks:
            h = (np.asarray(k).astype(np.int64).astype(np.uint64) ^ h) * np.uint64(1099511628211)
            h ^= h >> np.uint64(29)
        h *= np.uint64(0x9E3779B97F4A7C15)
        h ^= h >> np.uint64(32)
    return (h & np.uint64(0xFFFFFF)).astype(float) / 0xFFFFFF


def ruido(eixos, periodos, semente):
    """Ruído de valor em 1 a 4 dimensões. periodos: a cada quantas casas cada eixo se repete (0 = não se repete)."""
    base = [np.floor(e).astype(np.int64) for e in eixos]
    fr = [e - b for e, b in zip(eixos, base)]
    fr = [f * f * (3 - 2 * f) for f in fr]
    tot = 0.0
    for m in range(1 << len(eixos)):
        ks, w = [semente], 1.0
        for d in range(len(eixos)):
            bit = (m >> d) & 1
            k = base[d] + bit
            ks.append(k % periodos[d] if periodos[d] else k)
            w = w * (fr[d] if bit else 1 - fr[d])
        tot = tot + w * _sorte(*np.broadcast_arrays(*ks))
    return tot


def nuvens(eixos, periodos, semente, oitavas=2):
    """Duas ou três oitavas de ruído somadas, de volta a 0..1."""
    tot, amp, s = 0.0, 1.0, 0.0
    for o in range(oitavas):
        k = 1 << o
        tot = tot + amp * ruido([e * k for e in eixos], [p * k for p in periodos], semente + 101 * o)
        s += amp
        amp *= 0.5
    return tot / s


def suave(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def freia(x):
    """Sai rápido e para devagar: o jeito de tudo que explode."""
    return 1 - (1 - np.clip(x, 0, 1)) ** 3


# ---------------------------------------------------------------- quadro
class Quadro:
    def __init__(self, w, h):
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.a = np.zeros((h, w), bool)
        self.luz = np.zeros((h, w))
        self.halo = np.zeros((h, w, 3))         # a cor que cada pixel joga no brilho: o tom cheio da rampa, não o branco


class Tempo:
    """O quadro i de n. p: a hora na animação, 0 a 1. Na que se repete, o 1 é o quadro 0 de novo; na que toca uma vez, p é
    o meio do quadro, para o primeiro já ter desenho e o último ainda não estar vazio."""

    def __init__(self, i, n, repete, clarao=None):
        self.i, self.n, self.repete = i, n, repete
        self.p = i / n if repete else (i + 0.5) / n
        self.clarao = None if clarao is None else min(n - 1, int(clarao * n))     # o quadro do clarão, um só

    def janela(self, c):
        """Onde o quadro está entre ini e fim da camada (0 a 1), ou None fora dela. Com 'depois', a camada começa no quadro
        seguinte ao do clarão, em qualquer número de quadros."""
        a, b = c.get("ini", 0.0), c.get("fim", 1.0)
        if c.get("depois") and self.clarao is not None:
            a = max(a, (self.clarao + 1) / self.n)
        if self.p < a - 1e-6 or self.p > b + 1e-6:
            return None
        return (self.p - a) / max(1e-6, b - a)


class Tela:
    """O espaço do efeito: X e Y em pixels a partir do centro, e R, a régua (as medidas das camadas são frações dela)."""

    def __init__(self, w, h, cx, cy, raio, rampas):
        self.w, self.h, self.R, self.cx, self.cy = w, h, raio, cx, cy
        yy, xx = np.mgrid[0:h, 0:w]
        self.X, self.Y = xx + 0.5 - cx, yy + 0.5 - cy
        self.rampas = rampas
        self._mix = {}

    def cor(self, c):
        """(PASSOS ou 1, TONS, 3) da camada."""
        a, b = c.get("cor", "principal"), c.get("cor2")
        key = (str(a), str(b))
        if key not in self._mix:
            ra = self.rampas[a] if isinstance(a, str) and a in self.rampas else C.rampa(a)
            if b is None:
                self._mix[key] = np.round(ra)[None]
            else:
                rb = self.rampas[b] if isinstance(b, str) and b in self.rampas else C.rampa(b)
                self._mix[key] = C.mistura(ra, rb)
        return self._mix[key]

    def pinta(self, q, c, mask, valor, m=None, luz=1.0):
        """valor 0..1 vira tom; m 0..1 anda da cor para a cor2."""
        lo, hi = c.get("tons", [0, 5])
        t = np.clip(lo + np.floor(np.clip(valor, 0, 0.9999) * (hi - lo + 1)), 0, 5).astype(int)
        mix = self.cor(c)
        k = np.zeros(t.shape, int) if m is None or len(mix) == 1 else np.clip((m * len(mix)).astype(int), 0, len(mix) - 1)
        col = mix[k, t]
        q.rgb[mask] = col[mask].astype(np.uint8)
        q.a |= mask
        forca = luz * c.get("luz", 1.0) * (np.maximum(t - 1, 0) / 4.0)
        q.luz[mask] = forca[mask]
        q.halo[mask] = mix[k, 3][mask]


def limpa(mask, minimo=2):
    """Tira do campo os pixels soltos que o ruído deixa e tapa furos de um pixel."""
    viz = np.zeros(mask.shape, int)
    p = np.pad(mask, 1).astype(int)
    viz = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    diag = p[:-2, :-2] + p[2:, 2:] + p[2:, :-2] + p[:-2, 2:]
    return (mask & (viz + diag >= minimo)) | (~mask & (viz == 4))


def _lugar(T, c):
    return T.X - c.get("x", 0) * T.R, T.Y - c.get("y", 0) * T.R


def _elipse(X, Y, c):
    """Coordenadas num círculo deitado: 'achatado' encolhe a altura, 'inclina' gira (graus)."""
    a = math.radians(c.get("inclina", 0))
    u = X * math.cos(a) + Y * math.sin(a)
    v = (-X * math.sin(a) + Y * math.cos(a)) / c.get("achatado", 1.0)
    return u, v


def _mistura(T, c, u, v, r, vida=None):
    """Para que lado a cor2 vai: 'lado' (da direita para a esquerda), 'raio' (do centro à borda), 'altura' ou 'vida'."""
    if not c.get("cor2"):
        return None
    e = c.get("mistura", "lado")
    if e == "raio":
        m = r
    elif e == "altura":
        m = 0.5 + 0.5 * v
    elif e == "vida" and vida is not None:
        m = np.full(T.X.shape, vida) if np.isscalar(vida) else vida
    else:
        m = 0.5 + 0.5 * u
    return np.clip((m - 0.5) * c.get("contraste", 1.3) + 0.5, 0, 0.999)


# ---------------------------------------------------------------- camadas
def nucleo(T, q, c, t):
    """Uma bola: escura com um aro de luz (buraco negro, orbe de sombra) ou clara, com o miolo quente."""
    w = t.janela(c)
    if w is None:
        return
    X, Y = _lugar(T, c)
    r0 = c.get("r", 0.35)
    if "r2" in c:
        r0 = r0 + (c["r2"] - r0) * freia(w)
    pulso = c.get("pulso", 0) * math.sin(TAU * t.p * c.get("voltas", 1))
    R = r0 * T.R * (1 + pulso)
    if R < 0.7:
        return
    d = np.hypot(X, Y / c.get("achatado", 1.0))
    mask = d <= R
    if c.get("cheio", "escuro") == "claro":
        n = nuvens([(X / T.R + 9) * 3, (Y / T.R + 9) * 3, np.full(X.shape, t.p * 2)], [0, 0, 2], c.get("semente", 1))
        v = 1.02 - (d / R) ** 2 * 0.62 + (n - 0.5) * 0.35
        T.pinta(q, c, mask, v)
        return
    v = np.zeros(X.shape)
    aro = c.get("aro", 1.2)
    dentro = R - d
    ang = np.arctan2(Y, X)
    lado = math.radians(c.get("lado", -35))
    frente = 0.5 + 0.5 * np.cos(ang - lado)
    v = np.where(dentro < aro, 0.5 + 0.5 * frente ** 1.5, v)
    if c.get("reflexo", 0):
        # a lua de luz dentro da bola, do lado iluminado
        k = c["reflexo"]
        d2 = np.hypot(X + math.cos(lado) * R * 0.62, Y + math.sin(lado) * R * 0.62)
        lua = (dentro >= aro + 1) & (d2 > R * 0.93) & (frente > 0.45)
        v = np.where(lua, 0.5 + k * (d2 / R - 0.93) * 1.1, v)
        borda = (dentro >= aro) & ~lua & (dentro < aro + 1.0)
        v = np.where(borda, 0.18, v)
    T.pinta(q, c, mask, v, luz=0.8)
    preto = mask & (v <= 0.02)
    q.rgb[preto] = np.round(T.cor(c)[0, 0] * 0.4).astype(np.uint8)


def disco(T, q, c, t):
    """Um disco de matéria girando em volta de um núcleo: fios de ruído em espiral, mais claros perto do centro, rasgados na
    borda. 'parte': 'tras' ou 'frente' do núcleo (duas camadas com a mesma semente fazem o disco inteiro)."""
    w = t.janela(c)
    if w is None:
        return
    X, Y = _lugar(T, c)
    u, v = _elipse(X, Y, c)
    r = np.hypot(u, v) / T.R
    ang = np.arctan2(v, u)
    r0, r1 = c.get("r", [0.4, 1.0])
    k = c.get("simetria", 3)
    volta = t.p * c.get("voltas", 1) * c.get("sentido", 1)
    casas = c.get("fios", 5)
    torce = c.get("torce", 2.2)
    s = c.get("semente", 1)
    a = ang / TAU * k + torce * np.log(np.maximum(r, 0.02) / r0) - volta      # em voltas do desenho, que tem k partes iguais
    rr = (r - r0) / (r1 - r0)
    n1 = ruido([a * casas, r * T.R / c.get("fio", 1.7)], [casas, 0], s)
    n2 = ruido([a * casas * 2 + 0.3, r * T.R / (c.get("fio", 1.7) * 2.1) + 7], [casas * 2, 0], s + 5)
    n = 0.6 * n1 + 0.4 * n2
    n = np.clip((n - 0.5) * 1.75 + 0.5, 0, 1)
    lado = 0.5 + 0.5 * np.cos(ang - math.radians(c.get("lado", 180)))
    val = n * 0.72 + (1 - np.clip(rr, 0, 1)) * 0.42 + (lado - 0.5) * c.get("doppler", 0.25) - 0.08
    corte = c.get("rasgo", 0.62) * np.clip((rr - 0.35) / 0.65, 0, 1) ** 1.3
    mask = (rr >= 0) & (rr <= 1) & (n >= corte)
    parte = c.get("parte")
    if parte == "tras":
        mask &= v <= 0
    elif parte == "frente":
        mask &= v > 0
    mask = limpa(mask) & (rr <= 1.02)
    T.pinta(q, c, mask, val, _mistura(T, c, u / T.R / r1, v / T.R / r1, np.clip(rr, 0, 1)))


def espiral(T, q, c, t):
    """Braços em espiral que giram para dentro: portal, redemoinho."""
    w = t.janela(c)
    if w is None:
        return
    X, Y = _lugar(T, c)
    u, v = _elipse(X, Y, c)
    r = np.hypot(u, v) / T.R
    ang = np.arctan2(v, u)
    r0, r1 = c.get("r", [0.05, 1.0])
    cresce = freia(w / c["abre"]) if c.get("abre") else 1.0
    r1 = r1 * cresce
    k = c.get("bracos", 3)
    s = c.get("semente", 1)
    fase = k * ang + c.get("torce", 3.0) * k * np.log(np.maximum(r, 0.03)) + TAU * t.p * c.get("voltas", 1) * c.get("sentido", 1)
    n = nuvens([ang / TAU * k * 2 + t.p * 2, r * T.R / 3.2], [k * 2, 0], s)
    onda = 0.5 + 0.5 * np.cos(fase + (n - 0.5) * 2.4)
    rr = np.clip((r - r0) / max(1e-6, r1 - r0), 0, 1.2)
    val = onda * 0.62 + (n - 0.5) * 0.4 + c.get("claro", 0.3) * (rr - 0.6) + 0.06
    borda = ruido([ang / TAU * 9 + 0.5, np.full(r.shape, t.p * 3)], [9, 3], s + 3)
    mask = (r >= r0) & (r <= r1 * (0.90 + 0.12 * borda)) & (onda > c.get("vao", 0.0) * rr)
    T.pinta(q, c, limpa(mask), val, _mistura(T, c, u / T.R / max(r1, .01), v / T.R / max(r1, .01), np.clip(rr, 0, 1)))


def anel(T, q, c, t):
    """Uma onda que abre: grossa e clara no começo, fina, escura e quebrada no fim. Numa que se repete, um aro vivo."""
    w = t.janela(c)
    if w is None:
        return
    X, Y = _lugar(T, c)
    u, v = _elipse(X, Y, c)
    r = np.hypot(u, v)
    ang = np.arctan2(v, u)
    s = c.get("semente", 1)
    r0, r1 = c.get("r", [0.2, 1.0])
    casas = c.get("casas", 12)
    parado = c.get("parado", False)
    if parado:
        raio, gasto = r1 * T.R, c.get("rasgo", 0.25)
        n = nuvens([ang / TAU * casas - t.p * c.get("voltas", 1) * casas / c.get("simetria", 3), np.full(r.shape, 3.0)],
                   [max(1, casas // c.get("simetria", 3)), 0], s)
        g = c.get("grosso", 0.1) * T.R
    else:
        e = freia(w) if c.get("freia", True) else w
        raio = (r0 + (r1 - r0) * e) * T.R
        gasto = c.get("rasgo", 0.8) * suave((w - 0.25) / 0.75)
        n = nuvens([ang / TAU * casas, np.full(r.shape, 2.0)], [casas, 0], s)
        g = max(0.8, c.get("grosso", 0.22) * T.R * (1 - 0.85 * e))
    raio = raio * (1 + (n - 0.5) * c.get("tremor", 0.12))
    f = (raio - r) / np.maximum(g, 0.01)                   # 0 na borda de fora, 1 na de dentro
    esp = np.where(parado, 1.0, 1.0) * (0.5 + n)
    mask = (f >= 0) & (f <= esp) & (n > gasto * 0.75)
    val = (1 - np.clip(f / np.maximum(esp, .01), 0, 1)) * 0.75 + 0.35 - (0 if parado else 0.55 * w)
    if c.get("parte") == "tras":
        mask &= v <= 0
    elif c.get("parte") == "frente":
        mask &= v > 0
    T.pinta(q, c, limpa(mask, 1), val, _mistura(T, c, u / T.R / r1, v / T.R / r1, np.full(r.shape, float(w)), w))


def clarao(T, q, c, t):
    """O clarão do impacto: branco e com pontas, num quadro só, qualquer que seja o número de quadros."""
    if t.i != t.clarao:
        return
    X, Y = _lugar(T, c)
    ang = np.arctan2(Y, X)
    d = np.hypot(X, Y)
    s = c.get("semente", 1)
    k = c.get("pontas", 9)
    f = (ang / TAU * k) % 1.0
    qual = np.floor(ang / TAU * k).astype(int) % k
    alt = 0.45 + 0.55 * _sorte(np.full(X.shape, s), qual)
    agulha = np.clip(1 - np.abs(f - 0.5) * 2 * 1.15, 0, 1) ** 2.4
    R = c.get("r", 0.7) * T.R
    raio = R * (c.get("miolo", 0.52) + (1 - c.get("miolo", 0.52)) * agulha * alt)
    mask = d <= raio
    T.pinta(q, dict(c, tons=[3, 5]), mask, np.where(raio - d < 1.3, 0.4, 1.0), luz=1.5)


def corte(T, q, c, t):
    """O golpe: uma meia-lua que varre de um ângulo ao outro, clara na lâmina de fora, e se desfaz em fios."""
    w = t.janela(c)
    if w is None:
        return
    X, Y = _lugar(T, c)
    s = c.get("semente", 1)
    g0, g1 = c.get("angulo", [-150, 30])
    e = freia(w / c.get("varre", 0.45))
    fim = suave((w - c.get("varre", 0.45) * 0.55) / (1 - c.get("varre", 0.45) * 0.55))
    cab = g0 + (g1 - g0) * e
    rabo = g0 + (g1 - g0) * fim * 0.86
    ang = np.degrees(np.arctan2(Y, X))
    if g1 >= g0:
        rel = (ang - g0) % 360
        a, b = rabo - g0, cab - g0
    else:
        rel = (g0 - ang) % 360
        a, b = g0 - rabo, g0 - cab
    arco = (rel - a) / max(1.0, b - a)
    R = c.get("r", 0.92) * T.R
    d = np.hypot(X, Y)
    cheio = np.sin(np.clip(arco, 0, 1) ** 1.5 * math.pi) ** 0.8
    g = c.get("grosso", 0.42) * T.R * cheio * (1 - 0.5 * fim)
    f = (R - d) / np.maximum(g, 0.01)
    fios = ruido([rel / 26.0, (R - d) / 1.35], [0, 0], s)
    mask = (arco >= 0) & (arco <= 1) & (f >= 0) & (f <= 1) & (fios > fim * 0.85 * (0.35 + 0.65 * np.clip(f, 0, 1)) + 0.02)
    val = 1.05 - np.clip(f, 0, 1) * 0.95 + (fios - 0.5) * 0.3 - fim * 0.35 + (np.clip(arco, 0, 1) - 0.6) * 0.35
    T.pinta(q, c, limpa(mask, 1), val, np.clip(f, 0, 0.999) if c.get("cor2") else None)


def _engorda(m):
    p = np.pad(m, 1)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


FORMAS = ("ponto", "faisca", "mais", "losango", "estrela", "bolha", "caco")


def _forma(nome, k, dirx=1.0, diry=0.0):
    """Os pixels de uma partícula: [(dx, dy, clareza)], para o tamanho k (1 a 5)."""
    k = max(1, int(round(k)))
    if k == 1:
        return [(0, 0, 0)]
    if nome == "ponto":
        a = (k - 1) // 2
        cant = k >= 4
        return [(x - a, y - a, 0.15 if x + y < k - 1 else -0.1) for x in range(k) for y in range(k)
                if not (cant and x in (0, k - 1) and y in (0, k - 1))]
    if nome == "faisca":
        n = k * 2 - 1
        return [(round(-dirx * i), round(-diry * i), 0.2 - 0.55 * i / n) for i in range(n)]
    if nome in ("mais", "estrela"):
        a = k - 1
        out = [(0, 0, 0.3)]
        for i in range(1, a + 1):
            out += [(i, 0, -0.18 * i), (-i, 0, -0.18 * i), (0, i, -0.18 * i), (0, -i, -0.18 * i)]
        if nome == "estrela" and a >= 3:
            out += [(1, 1, -0.3), (-1, 1, -0.3), (1, -1, -0.3), (-1, -1, -0.3)]
        if nome == "mais" and a >= 2:
            out += [(x + (dx or 0), y + (dy or 0), v) for x, y, v in list(out) for dx, dy in ((1, 0), (0, 1), (1, 1))]
        return out
    if nome == "losango":
        a = k - 1
        return [(x, y, 0.25 if x + y < 0 else -0.15) for x in range(-a, a + 1) for y in range(-a, a + 1) if abs(x) + abs(y) <= a]
    if nome == "bolha":
        a = k - 0.4
        out = []
        for x in range(-k, k + 1):
            for y in range(-k, k + 1):
                d = math.hypot(x, y)
                if d <= a and d > a - 1.25:
                    out.append((x, y, 0.2 if x + y < 0 else -0.1))
        if k >= 3:
            out.append((-1, -1, 0.45))
        return out
    # caco: um triângulo torto que aponta para onde vai
    out = []
    for x in range(-k, k + 1):
        for y in range(-k, k + 1):
            ao, la = x * dirx + y * diry, -x * diry + y * dirx
            if -k * 0.5 <= ao <= k and abs(la) <= (k - ao) * 0.42:
                out.append((x, y, 0.25 if la < 0 else -0.2))
    return out or [(0, 0, 0)]


def carimba(T, q, c, x, y, forma, k, tom, m=None, dirx=1.0, diry=0.0):
    mix = T.cor(c)
    row = 0 if m is None else min(len(mix) - 1, int(m * len(mix)))
    for dx, dy, cl in _forma(forma, k, dirx, diry):
        px, py = int(math.floor(x)) + dx, int(math.floor(y)) + dy
        if 0 <= px < T.w and 0 <= py < T.h:
            tt = int(np.clip(round(tom + cl * 4), 0, 5))
            q.rgb[py, px] = mix[row, tt].astype(np.uint8)
            q.a[py, px] = True
            q.luz[py, px] = c.get("luz", 1.0) * max(0, tt - 1) / 4.0
            q.halo[py, px] = mix[row, 3]


def particulas(T, q, c, t):
    """Partículas soltas. 'move': 'orbita' (gira numa elipse e pode cair para dentro), 'radial' (sai do centro), 'junta' (vai para
    o centro), 'sobe', 'cai' e 'pisca' (parada, acende e apaga)."""
    n, s = c.get("n", 12), c.get("semente", 1)
    move = c.get("move", "radial")
    vive = c.get("vida", 1.0 if move == "orbita" else 0.7)
    t0, t1 = c.get("tam", [3, 1])
    tons = c.get("tons", [5, 1])
    r0, r1 = c.get("r", [0.2, 1.0])
    a0, a1 = c.get("angulo", [0, 360])
    formas = c.get("forma", "ponto")
    formas = [formas] if isinstance(formas, str) else formas
    X0, Y0 = T.cx + c.get("x", 0) * T.R, T.cy + c.get("y", 0) * T.R
    inc, ach = math.radians(c.get("inclina", 0)), c.get("achatado", 1.0)
    w = t.janela(c)
    if w is None:
        return
    lista = []
    for j in range(n):
        z = [float(_sorte(s, j, e)) for e in range(8)]
        if t.repete:
            vida = ((j + 0.7 * z[0]) / n + t.p * c.get("voltas", 1)) % 1.0
            if vida > vive:
                continue
            vida /= vive
        else:
            nasce = z[0] * c.get("espalha", 0.12)
            dura = (1 - nasce) * (0.6 + 0.4 * z[5])
            vida = (w - nasce) / dura
            if vida < 0 or vida >= 1:
                continue
        # a ordem dos ângulos pula, para quem nasce junto não sair do mesmo lado
        lugar = (j * 0.618034 + 0.35 * z[1] / n) % 1.0
        ang = math.radians(a0 + (a1 - a0) * lugar)
        rr = r0 + (r1 - r0) * z[2]
        frente = True
        if move == "orbita":
            g = ang + TAU * c.get("gira", 0.3) * vida * (rr ** -0.5) * c.get("sentido", 1)
            rr2 = rr * (1 - c.get("cai", 0.25) * vida)
            u, v = math.cos(g) * rr2, math.sin(g) * rr2 * ach
            frente = v >= 0
            x, y = u * math.cos(inc) - v * math.sin(inc), u * math.sin(inc) + v * math.cos(inc)
            y += (z[3] - 0.5) * c.get("grosso", 0.12)
            dirx, diry = -math.sin(g), math.cos(g) * ach
        elif move in ("radial", "junta"):
            alcance = (r1 - r0) * (0.45 + 0.55 * z[2])
            e = freia(vida) if move == "radial" else 1 - vida ** 1.7
            d = r0 + alcance * e
            x, y = math.cos(ang) * d, math.sin(ang) * d * ach + c.get("peso", 0) * vida ** 2
            sg = 1 if move == "radial" else -1
            dirx, diry = math.cos(ang) * sg, math.sin(ang) * sg
        elif move in ("sobe", "cai"):
            sg = -1 if move == "sobe" else 1
            x = math.cos(ang) * rr + c.get("balanca", 0.06) * math.sin(TAU * (vida * 1.3 + z[3]))
            y = math.sin(ang) * rr * ach + sg * c.get("altura", 1.2) * vida * (0.65 + 0.35 * z[4])
            dirx, diry = 0.0, float(sg)
        else:
            x, y = math.cos(ang) * rr, math.sin(ang) * rr * ach
            dirx, diry = 1.0, 0.0
        parte = c.get("parte")
        if parte and (parte == "frente") != frente:
            continue
        if move in ("pisca", "orbita"):
            env = math.sin(math.pi * vida) ** 0.7
            tam, tom = 1 + (max(t0, t1) - 1) * env * (0.5 + 0.5 * z[6]), tons[1] + (tons[0] - tons[1]) * env
        else:
            entra = min(1, 0.45 + vida * 5) if move in ("sobe", "cai", "junta") else 1
            tam = (t0 + (t1 - t0) * vida) * (0.6 + 0.4 * z[6]) * entra
            tom = tons[0] + (tons[1] - tons[0]) * vida
        lista.append((X0 + x * T.R, Y0 + y * T.R, formas[j % len(formas)], tam, tom, vida, dirx, diry, x))
    for x, y, forma, tam, tom, vida, dirx, diry, lado in lista:
        m = None
        if c.get("cor2"):
            m = vida if c.get("mistura", "vida") == "vida" else min(0.999, max(0, 0.5 + 0.5 * lado * c.get("contraste", 1.3)))
        nrm = math.hypot(dirx, diry) or 1.0
        carimba(T, q, c, x, y, forma, tam, tom, m, dirx / nrm, diry / nrm)


TIPOS = {f.__name__: f for f in (nucleo, disco, espiral, anel, clarao, corte, particulas)}


# ---------------------------------------------------------------- acabamento
def contorna(q, cor):
    """Um contorno escuro de 1 px por fora, para o efeito não sumir num chão claro."""
    fora = _engorda(q.a) & ~q.a
    q.rgb[fora] = cor
    q.a |= fora


def _borra(a, sig):
    r = max(1, int(sig * 2.6))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    k /= k.sum()
    p = np.pad(a, r)
    p = np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 0, p)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 1, p)


DEGRAUS = 5     # o halo em faixas, como o resto do desenho


def brilho(q, raio, forca, degraus=None):
    """O halo do efeito, em separado: a cor da luz espalhada em volta, em degraus de transparência, para somar no jogo."""
    h, w = q.a.shape
    out = np.zeros((h, w, 4), np.uint8)
    if forca <= 0 or not q.luz.any():
        return out
    cor = np.stack([_borra(q.halo[..., k] * q.luz, raio) for k in range(3)], -1)
    peso = _borra(q.luz, raio)
    a = np.clip(peso * 1.25, 0, 1)
    dg = degraus or DEGRAUS
    a = np.floor(a * dg + 0.45) / dg
    c = cor / np.maximum(peso, 1e-4)[..., None]
    c = np.round(c / (6 if degraus else 16)) * (6 if degraus else 16)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = np.round(np.minimum(255, np.clip(a, 0, 1) * forca * 150))
    out[out[..., 3] == 0] = 0
    return out
