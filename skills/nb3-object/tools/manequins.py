"""Manequins cinza das animações de objeto, por código: baú, fogo, porta, moeda, brilho e alavanca, 8 quadros cada.

Cada parte tem um tom próprio (a tampa, o corpo, o avesso da tampa...), para o site saber o que se mexe. Um quadro é um
mapa de partes (altura x largura, 0 = vazio), com 1 posição por pixel do desenho; draw_card, em layout.py, põe os quadros
na grade da imagem. Daqui só saem manequins: quem desenha os quadros do objeto é sempre o site.
"""

import math

import numpy as np

VAZIO, FIXO, MOVE, DENTRO, FUNDO, CLARO, TRACO, LUZ, ARO, SULCO = range(10)
TOM = {FIXO: (214, 218, 224), MOVE: (150, 153, 160), DENTRO: (98, 102, 112), FUNDO: (48, 50, 60),
       CLARO: (246, 246, 242), TRACO: (18, 18, 22), LUZ: (246, 246, 242),
       ARO: (196, 200, 208), SULCO: (74, 77, 86)}
XADREZ = (FIXO, MOVE, CLARO, LUZ, ARO)      # a régua só vai nas partes claras: numa parte pequena e escura o site copiou o xadrez
QUADROS = 8


def contorno(a, junta=()):
    """Contorno de 1 bloco por dentro da silhueta, e uma linha onde uma parte da lista encosta em outra."""
    p = np.pad(a, 1)
    o, borda = a.copy(), np.zeros(a.shape, bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        v = np.roll(p, (dy, dx), (0, 1))[1:-1, 1:-1]
        borda |= (a > 0) & (v == 0)
        for q in junta:
            borda |= (a == q) & (v != q) & (v > 0)
    o[borda] = TRACO
    return o


def impar(v, menor):
    v = max(menor, int(round(v)))
    return v if v % 2 else v + 1


def largura_fecho(w, fecho=True):
    return impar(w * 7 / 43, 3) if fecho is True else max(3, int(fecho))


# ---------------------------------------------------------------- baú: a tampa gira na dobradiça de trás
ABERTURA = (0, 9, 24, 42, 62, 83, 106, 98)       # graus
QUINA = (5, 4, 3, 2, 2, 1, 1, 1, 1, 0)           # recuo da quina da tampa em cada linha, de cima para baixo (tampa de 18)
MIRA = 25                                        # a câmera olha de frente e um pouco de cima


def bau(k, w, h, corpo=None, fecho=True, onde=None, quinas=True, placa=None, **_):
    """Corte de lado (altura y, fundo z) visto de frente: cada linha da tela mostra a parte mais perto da câmera.
    w, h: o baú fechado; corpo: a altura da frente do corpo (o resto é a tampa); fecho: False num baú sem fecho, ou a largura
    dele em blocos, com o contorno. quinas: False quando a silhueta vem da folha, e não daqui. placa: (linhas acima, linhas abaixo da junta) de um fecho preso
    na boca da tampa; onde["placa"] recebe, para cada linha da tela, a linha dele que aparece ali. onde: um dicionário que recebe a parte de cada bloco, sem o contorno, e a linha dele no baú fechado."""
    corpo = corpo or int(round(h / 2))
    tampa_h = h - corpo
    prof = tampa_h * 16 / 18
    e = 1.6 * tampa_h / 18
    H = int(math.ceil(h * 1.35)) + 2
    al = math.radians(ABERTURA[k])
    c, s = math.cos(math.radians(MIRA)), math.sin(math.radians(MIRA))
    hb, meio = corpo / c, prof / 2 * s
    hl = math.sqrt((tampa_h - meio) ** 2 - meio ** 2) / c
    lado = max(2, round(w * 3 / 43))

    def na_tampa(u, v):              # u: da dobradiça (0) à boca (prof); v: a altura do arco
        return hb + u * math.sin(al) + v * math.cos(al), prof - u * math.cos(al) + v * math.sin(al)

    def tela(y, z):
        return y * c + z * s, z * c - y * s

    fs = np.linspace(0, math.pi, 4000)
    topo = (hb + hl * np.sin(fs)) * c + (prof / 2 - prof / 2 * np.cos(fs)) * s
    k0 = int(topo.argmax())
    hs, desce = hl * np.sin(fs[:k0 + 1]), (topo[k0] - topo[:k0 + 1]) * 18 / tampa_h

    def quina(v, f):
        if not quinas:
            return 0
        i = 0 if f > fs[k0] else min(len(QUINA) - 1, int(np.interp(v, hs, desce)))
        return round(QUINA[i] * w / 43)

    n = 1500
    pontos = []                      # (linha, profundidade, parte, recuo)
    for t in np.linspace(0, 1, n):
        pontos += [(*tela(hb * t, 0), "corpo", 0), (*tela(hb, e * t), "corpo", 0), (*tela(hb - .05, prof * t), "parede", 0),
                   (*tela(hb * t, prof - 1.2), "fundo", 0), (*tela(0, prof * t), "fundo", 0)]
    for f in np.linspace(0, math.pi, n):
        u, v = prof / 2 * (1 + math.cos(f)), hl * math.sin(f)
        pontos.append((*tela(*na_tampa(u, v)), "tampa", quina(v, f), f))
        if ABERTURA[k] > MIRA:
            pontos.append((*tela(*na_tampa((prof / 2 - e) * math.cos(f) + prof / 2, (hl - e) * math.sin(f))), "forro", 0))
    for t in np.linspace(0, 1, 400):
        pontos += [(*tela(*na_tampa(prof - e * t, 0)), "tampa", 0), (*tela(*na_tampa(e * t, 0)), "tampa", 0)]
    if ABERTURA[k] > MIRA:           # a boca da tampa: as beiradas esquerda e direita
        pontos += [(*tela(*na_tampa(prof * t, 0)), "beira", 0) for t in np.linspace(0, 1, n)]

    fechada = [int(math.floor(v)) for v in np.interp(np.linspace(0, math.pi, n), fs, np.where(np.arange(4000) <= k0, topo, topo[k0]) - 1e-6)]
    fila_ = np.zeros((H, w), int)
    a, perto = np.zeros((H, w), int), np.full((H, w), 1e9)
    x = np.arange(w)
    i = np.minimum(x, w - 1 - x)
    for y, d, parte, rec, *f in pontos:
        r = H - 1 - int(math.floor(y - 1e-6))
        if not 0 <= r < H:
            continue
        m, v = {"corpo": (i >= 0, FIXO), "parede": (i < lado, FIXO), "fundo": (i >= lado, FUNDO), "forro": (i >= lado, DENTRO),
                "tampa": (i >= rec, MOVE), "beira": (i < lado, MOVE)}[parte]
        m = m & (d < perto[r] - 1e-6)
        a[r][m], perto[r][m] = v, d
        fila_[r][m] = fechada[min(n - 1, int(round(f[0] / math.pi * (n - 1))))] if f else corpo
    if onde is not None:
        onde.update(parte=a.copy(), fila=fila_)
        if placa:                    # a chapa gira com a tampa: vista de frente, inteira; com a tampa em pé, só a espessura
            acima, abaixo = placa
            linhas = {}
            for p in np.linspace(-abaixo + .01, acima - .01, 40 * (acima + abaixo)):
                y, d = tela(*na_tampa(prof + .9, p / c))
                r = H - 1 - int(math.floor(y - 1e-6))
                if 0 <= r < H and d <= perto[r][w // 2] + 1.2:
                    linhas.setdefault(r, []).append(int(math.floor(acima - p)))
            onde["placa"] = {r: max(set(v), key=v.count) for r, v in linhas.items()}
    a = contorno(a, (MOVE, FUNDO))
    if fecho:                        # o fecho vai com a tampa; a chapa do cadeado fica no corpo
        z = h / 36
        lf = largura_fecho(w, fecho)
        m0 = (w - lf) // 2
        fe = np.zeros((H, w), int)
        for v in np.linspace(-3.6 * z, 3.9 * z, 300):
            y, d = tela(*na_tampa(prof + .9, v))
            r = H - 1 - int(math.floor(y - 1e-6))
            if 0 <= r < H and d <= perto[r][w // 2] + 1.2:
                fe[r, m0:m0 + lf] = CLARO
        t0, lh = H - corpo + max(1, round(2 * z)), max(3, round(6 * z))
        a[t0:t0 + lh, m0:m0 + lf] = TRACO
        a[t0 + 1:t0 + lh - 1, m0 + 1:m0 + lf - 1] = CLARO
        if lh >= 6 and lf >= 5:
            a[t0 + 2:t0 + 4, w // 2] = TRACO
        f = fe > 0
        a[f] = contorno(fe)[f] if f.any(1).sum() > 2 else CLARO
    return a


# ---------------------------------------------------------------- fogo: o suporte não muda, a chama ondula e volta ao começo
def tocha(w, h, chama):
    a, m = np.zeros((h, w), int), w // 2
    a[chama + 6:, m - 1:m + 2] = FIXO
    for i in range(6):
        for lado in (-1, 1):
            x = np.arange(i, i + 3) + 1
            x = m + lado * x
            a[h - 6 + i, x[(x >= 0) & (x < w)]] = FIXO if i < 5 else VAZIO
    for i, r in enumerate((7, 7, 7, 6, 6, 5, 4, 3, 2)):
        r = min(m, round(r * w / 15))
        a[chama - 2 + i, m - r:m + r + 1] = FIXO
    return a


def maior_parte(m):
    """O maior pedaço ligado de uma máscara (vizinhança de 4)."""
    from grade import components
    lab, n = components(m)
    return lab == int(np.argmax(n)) if len(n) > 1 else m


def separa_chama(px, chama=None):
    """O desenho de um objeto aceso (RGBA), dividido pela cor: (desenho sem as faíscas soltas, máscara da chama), ou o mesmo
    desenho e None se a chama não for de cor quente. chama: quantas linhas, de cima, podem ser dela."""
    x = px[..., :3].astype(int)
    limpo = np.where(maior_parte(px[..., 3] > 0)[..., None], px, 0).astype(np.uint8)
    quente = (limpo[..., 3] > 0) & (x[..., 0] >= 200) & (x[..., 0] - x[..., 2] >= 80)
    if chama:
        quente[chama:] = False
    y0 = int(np.flatnonzero((limpo[..., 3] > 0).any(1))[0])
    fogo_ = maior_parte(quente)
    y = np.flatnonzero(fogo_.any(1))
    if not len(y) or y[0] > y0 + 2 or fogo_.sum() < .05 * (limpo[..., 3] > 0).sum() or y[-1] - y[0] < 3:
        return px, None
    ys, xs = np.flatnonzero((limpo[..., 3] > 0).any(1)), np.flatnonzero((limpo[..., 3] > 0).any(0))
    corte = (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1))
    return limpo[corte], fogo_[corte]


def fogo_da_folha(k, forma, fogo_):
    """A chama nasce atrás da borda do suporte, que fica inteiro (as garras ao lado da chama também), e ondula."""
    t, y, x = 2 * math.pi * k / QUADROS, np.flatnonzero(fogo_.any(1)), np.flatnonzero(fogo_.any(0))
    base, m, larg = int(y[-1]) + 1, (x[0] + x[-1]) / 2, (x[-1] - x[0] + 1) / 2
    sobra = 4                         # a chama mais alta passa um pouco da que está na folha
    a = np.pad(contorno(np.where(maior_parte(forma & ~fogo_), FIXO, VAZIO)), ((sobra, 0), (2, 2)))
    base, m, total = base + sobra, m + 2, base - int(y[0])
    b, alto = np.zeros_like(a), total * (.95 + .2 * math.sin(t))
    for parte, l, q0 in ((MOVE, larg, 1.0), (CLARO, larg * .5, .55)):
        for r in range(int(round(alto * q0))):
            q, linha = r / (alto * q0), base - 1 - r
            meia = l * (1 - q) ** .8 * (.8 + .3 * math.sin(math.pi * min(1, q * 1.4 + .25)))
            cx = m + larg * .5 * q ** 1.2 * math.sin(t - 2.4 * q)
            if linha >= 0:
                b[linha, max(0, math.ceil(cx - meia - .3)):min(a.shape[1], math.floor(cx + meia + .3) + 1)] = parte
    return np.where(a > 0, a, b)      # sem contorno escuro: a chama da folha não tem


def fogo(k, w, h, forma=None, chama=None, fogo_da=None, **_):
    """forma: a silhueta do objeto da folha; dela vem o suporte. fogo_da: a máscara da chama nela. chama: quantas linhas, de
    cima, são da chama, quando ela não se separa pela cor."""
    if forma is not None and fogo_da is not None:
        return fogo_da_folha(k, forma, fogo_da)
    chama = chama or max(4, int(round(h * .38)))
    t = 2 * math.pi * k / QUADROS
    if forma is not None:
        a = np.where(forma, FIXO, VAZIO)
        a[:chama] = VAZIO
        xs = np.flatnonzero(forma[:chama].any(0))
        m, larg = (xs[0] + xs[-1]) / 2, (xs[-1] - xs[0] + 1) / 2 * .8
        a = np.pad(a, ((1, 0), (0, 0)))
        chama += 1
    else:
        a, m, larg = tocha(w, h, chama), w // 2, w * .37
    h, w = a.shape
    b = np.zeros_like(a)
    alto = chama * (.89 + .1 * math.sin(t))
    for parte, l, q0 in ((MOVE, larg, 1.0), (CLARO, larg * .54, .58)):
        for r in range(int(alto * q0) + 1):
            q, y = r / (alto * q0), chama - 1 - r
            if y < 0:
                continue
            meia = l * (1 - q) ** .75 * (.82 + .35 * math.sin(math.pi * min(1, q * 1.5 + .22)))
            cx = m + larg * .375 * q ** 1.1 * math.sin(t - 2.6 * q)
            b[y, max(0, math.ceil(cx - meia - .35)):min(w, math.floor(cx + meia + .35) + 1)] = parte
    c, d = contorno(a), contorno(b)
    c[d > 0] = d[d > 0]
    return c


# ---------------------------------------------------------------- porta: o batente não muda, a folha gira na dobradiça da esquerda
FOLHA = (0, 12, 26, 41, 55, 67, 77, 84)


def porta(k, w, h, **_):
    al, b = math.radians(FOLHA[k]), max(2, round(w * 4 / 26))
    lw = w - 2 * b
    larg, sobe = max(3, round(lw * math.cos(al))), lw * math.sin(al) * .3
    f = np.zeros((h, w), int)
    for x in range(larg):
        f[b:h - round(sobe * (x + 1) / larg), b + x] = MOVE
    y = h // 2 + 1 - round(sobe * .8)
    mx = b + max(1, round(larg * .8) - 1)
    f = contorno(f)
    if larg >= 6:
        f[y:y + 3, mx - 1:mx + 1] = CLARO
    o = contorno(np.full((h, w), FIXO))
    o[b:h, b:w - b] = FUNDO
    o[b - 1, b - 1:w - b + 1] = TRACO
    o[b - 1:h, b - 1] = TRACO
    o[b - 1:h, w - b] = TRACO
    o[f > 0] = f[f > 0]
    return o


# ---------------------------------------------------------------- moeda: meia volta em 8 quadros; frente e verso iguais
def estrela(u, v, R=.56, r=.27):
    """Dentro de uma estrela de 5 pontas em pé? u, v: o ponto na face, de -1 a 1, com v para cima."""
    t = np.degrees(np.arctan2(u, v)) % 72
    t, q = np.radians(np.minimum(t, 72 - t)), np.hypot(u, v)
    bx, by = r * math.sin(math.radians(36)), r * math.cos(math.radians(36))
    return bx * (q * np.cos(t) - R) - (by - R) * q * np.sin(t) <= 0


def moeda(k, w, h, marca="", **_):
    """marca: o desenho da face, "estrela" ou um círculo. De 20 px para cima a face tem aro e sulco."""
    al, rx, ry = math.pi * k / QUADROS, w / 2, h / 2
    cc, e, lado = abs(math.cos(al)), max(w, h) * 3 / 17 * abs(math.sin(al)), 1 if k <= 4 else -1
    y, x = np.mgrid[0:h, 0:w] + .5
    X, Y = x - rx, y - ry
    a = np.zeros((h, w), int)
    if k == 4:                       # de lado: a espessura, com o contorno de cada lado e sempre alguma cor no meio
        a[np.abs(X) <= max(e / 2 + .6, 1.5)] = DENTRO
        return contorno(a)
    q = np.sqrt(np.clip(1 - (Y / ry) ** 2, 0, 1)) * rx
    a[np.abs(X) <= np.maximum(q * cc + e / 2, .5 * (q > 1))] = DENTRO
    a[(np.abs(X + lado * e / 2) <= q * cc) & (a > 0)] = MOVE
    o = contorno(a, (MOVE,) if k else ())
    face, meio = o == MOVE, round((rx - lado * e / 2) * 2) / 2
    u, v = (x - meio) / (rx * cc), -Y / ry
    raio, ang, grande = np.hypot((X + lado * e / 2) / (rx * cc), v), np.degrees(np.arctan2(v, u)), min(w, h) >= 20
    if grande:
        o[face & (raio >= .66)] = SULCO
        o[face & (raio >= .76)] = ARO
    o[face & (raio >= (.76 if grande else .72)) & (ang >= 100) & (ang <= 170)] = LUZ      # a luz não gira: sempre no alto à esquerda
    n = np.zeros((h, w))
    for dy in np.linspace(-.4, .4, 5):
        for dx in np.linspace(-.4, .4, 5):
            p, t = u + dx / (rx * cc), v - dy / ry
            n += estrela(p, t + .02) if marca == "estrela" else np.hypot(p, t) <= .5
    o[(o == MOVE) & (n >= 11)] = CLARO
    return o


# ---------------------------------------------------------------- brilho: o objeto não muda, a estrela cresce e some
ESTRELA = (0, 1, 2, 3, 4, 3, 1, 0)


def brilho(k, w, h, forma=None, **_):
    if forma is None:
        y, x = np.mgrid[0:h, 0:w] + .5
        q = y / h
        meia = np.where(q < .25, w * (.22 + q * 1.1), w / 2 * (1 - (q - .25) / .75) + .5)
        forma = np.abs(x - w / 2) <= meia
    a = np.pad(contorno(np.where(forma, FIXO, VAZIO)), ((3, 0), (0, 3)))
    H, W = a.shape
    cy = 3 + max(1, round(h * .12))
    xs = np.flatnonzero(a[cy])
    cx = min(W - 4, int(xs[-1]) if len(xs) else W - 4)
    n = min(ESTRELA[k], 4 if min(w, h) >= 14 else 3)
    for i in range(-(n - 1), n):
        if 0 <= cy + i < H:
            a[cy + i, cx] = CLARO
        if 0 <= cx + i < W:
            a[cy, cx + i] = CLARO
    if n >= 3:
        a[cy - 1:cy + 2, cx - 1:cx + 2] = CLARO
    return a


# ---------------------------------------------------------------- alavanca: a base não muda, o cabo vai da esquerda para a direita
CABO = (-52, -47, -34, -13, 13, 34, 47, 52)


def alavanca(k, w, h, **_):
    z = min(w / 27, h / 22)
    H, W = int(math.ceil(24 * z)), w if w % 2 else w + 1
    px, py, al, L = W / 2, H - 6 * z, math.radians(CABO[k]), 12.2 * z
    y, x = np.mgrid[0:H, 0:W] + .5
    X, Y = x - px, py - y
    t, n = X * math.sin(al) + Y * math.cos(al), np.abs(X * math.cos(al) - Y * math.sin(al))
    cabo, bola, base = (np.zeros((H, W), int) for _ in range(3))
    cabo[(t > -1) & (t < L) & (n <= max(1.1, 1.55 * z))] = MOVE
    bola[(X - (L + .6) * math.sin(al)) ** 2 + (Y - (L + .6) * math.cos(al)) ** 2 <= max(1.6, 3.05 * z) ** 2] = CLARO
    base[H - round(5 * z):, round(5 * z):W - round(5 * z)] = FIXO
    base[(X ** 2 + Y ** 2 <= (5.2 * z) ** 2) & (y < H - 4 * z)] = FIXO
    base[H - round(3 * z):, round(3 * z):W - round(3 * z)] = FIXO
    o = contorno(cabo)
    for p in (contorno(bola), contorno(base)):
        o[p > 0] = p[p > 0]
    return o


FAZ = {"bau": bau, "fogo": fogo, "porta": porta, "moeda": moeda, "brilho": brilho, "alavanca": alavanca}
MENOR = {"bau": (16, 14), "fogo": (7, 12), "porta": (14, 18), "moeda": (7, 7), "brilho": (7, 7), "alavanca": (15, 13)}
VISTAS = {"bau": ("topdown4",), "porta": ("topdown4", "side2")}      # nas outras vistas, só os modelos que servem a todas


def serve(modelo, view, w=None, h=None):
    """O modelo tem manequim nesta vista, neste tamanho?"""
    if modelo not in FAZ or (view and view not in VISTAS.get(modelo, (view,))):
        return False
    return w is None or (w >= MENOR[modelo][0] and h >= MENOR[modelo][1])


def quadros(modelo, w, h, **op):
    """Os 8 quadros, todos cortados na mesma caixa (a menor em que cabem os 8). w, h: o objeto parado, em pixels do desenho.
    op: corpo e fecho (baú), chama (fogo), forma (fogo e brilho: a silhueta do objeto da folha),
    marca (moeda)."""
    fs = [FAZ[modelo](k, w, h, **op) for k in range(QUADROS)]
    m = np.stack(fs).max(0) > 0
    y, x = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return [f[y[0]:y[-1] + 1, x[0]:x[-1] + 1] for f in fs]


def cor(a, X, Y):
    """O quadro em cores, com o xadrez de 1 bloco nas partes claras. X, Y: a coluna e a linha de cada bloco na imagem."""
    o = np.zeros((*a.shape, 3), int)
    for v, t in TOM.items():
        o[a == v] = t
    s = np.where((X + Y) % 2 == 0, 9, -9)
    m = np.isin(a, XADREZ)
    o[m] = np.clip(o[m] + s[m][:, None], 0, 250)
    return o.astype(np.uint8)
