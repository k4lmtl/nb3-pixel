"""O desenho quadro a quadro: cada forma do manequim tem um traço próprio e é redesenhada em toda hora, nos seis tons da rampa.

A bolha continua redonda em qualquer tamanho, o risco afina na ponta, a nuvem se
desfaz sem esticar. Nada treme de um quadro para o outro, porque o ruído anda com a matéria ou dá a volta junto com o tempo.
Vale nos manequins com "quadro_a_quadro": true; cada forma diz o traço em fios.traco. Medidas em pixels do desenho."""

import math

import numpy as np

import camadas as K
import manequim as M

TAU = 2 * math.pi
S = K._sorte
R = K.ruido
TRACOS = {
    "bolha": "bola: miolo escuro, aro claro, um brilho no alto; com 'estoura', a volta em que ela some vira um anel de gotas",
    "poca": "bola achatada: líquido grosso, com fio de luz na beira da frente, manchas que respiram e sombra embaixo",
    "luz": "bola: núcleo quente em degraus que fervem",
    "nuvem": "bola: topo claro e barriga escura; 'esvai' (tabela de 0 a 1) a rói até sumir",
    "risco": "gota: a base é a ponta acesa e a cauda afina e escurece",
    "anel": "arco que gira: a frente é clara e o rastro escurece",
    "vortice": "bola: braços de luz que giram para dentro",
    "vazio": "bola: um miolo chapado, no tom da parte",
    "aro": "arco inteiro: anel de energia de grossura desigual, com línguas que correm em volta",
}


def _grade(T, k):
    h, w = T.shape
    Y, X = np.mgrid[:h, :w] + 0.5
    return X - w / 2, Y - h / 2                                            # em pixels, a partir do centro


def _meio(v):
    return round(2 * v) / 2


def bolha(T, o, k, tom, X, Y, t, f, sem):
    r = _meio(max(o.r) * k)
    if r < 1:
        return
    m = 0.5 if (2 * r) % 2 else 0.0                                       # centro no pixel ou na divisa, conforme o tamanho: sai sempre simétrica
    cx, cy = round(o.c[0] * k - m) + m, round(o.c[1] * k - m) + m
    x, y = X - cx, Y - cy
    d = np.hypot(x, y)
    den = d <= r + 0.12
    if r < 2:
        T[den] = tom + 1
        return
    aro = den & (d > r - 1.05)
    l = 0.6 * x + 0.8 * y                                                 # positivo: longe da luz
    T[den] = max(1, tom - 1)
    T[den & ~aro & (l > 0.28 * r)] = tom
    T[aro] = tom + 1
    T[aro & (l > 0.45 * r)] = max(1, tom - 1)
    if r >= 3:
        a = max(1, round(0.3 * r))
        bx, by = x + 0.42 * r, y + 0.45 * r
        T[den & (np.abs(bx) <= a / 2) & (np.abs(by) <= a / 2 + 0.01)] = 5
        T[den & ~aro & (np.abs(x - 0.38 * r) <= 0.6) & (np.abs(y - 0.42 * r) <= 0.6)] = tom + 1    # o reflexo do outro lado
    else:
        T[den & (np.abs(x + 0.5) <= 0.5) & (np.abs(y + 0.5) <= 0.5)] = 5


def estouro(T, c, r, k, tom, idade, sem, poca=None):
    """A bolha que acabou de estourar: um anel partido que abre, em gotas, e na poça uma onda baixa."""
    h, w = T.shape
    cx, cy, rr = c[0] * k + w / 2, c[1] * k + h / 2, r * k
    n = max(5, int(round(rr * 1.6)))
    for j in range(n):
        a = TAU * (j + 0.5 * float(S(sem, j))) / n
        d = rr * (1.0 + 0.55 * idade) + 0.4
        x, y = cx + d * math.cos(a), cy + d * math.sin(a) + 1.2 * idade * idade
        if poca is not None and y > poca * k + h / 2:
            continue
        comp = 2 if idade < 0.6 and rr > 3.4 else 1
        for z in range(comp):
            b = a + z / max(1.0, d)
            i, q = int(math.floor(cy + d * math.sin(b) + 1.2 * idade * idade)), int(math.floor(cx + d * math.cos(b)))
            if 0 <= i < h and 0 <= q < w:
                T[i, q] = min(5, tom + 2 - (idade > 0.6))
    if poca is not None:
        Y, X = np.mgrid[:h, :w] + 0.5
        e = np.hypot((X - cx) / (rr * (0.9 + 0.5 * idade)), (Y - poca * k - h / 2) / (rr * 0.3 * (0.9 + 0.5 * idade)))
        T[(np.abs(e - 1) < 0.9 / max(1.5, rr * 0.45)) & (T >= 0)] = 4 if idade < 0.6 else 3


def poca(T, o, k, tom, X, Y, t, f, sem):
    cx, cy = o.c[0] * k, round(o.c[1] * k)
    a, b = o.r[0] * k, o.r[1] * k
    u, v = (X - cx) / a, (Y - cy) / b
    an, rho = np.arctan2(v, u), np.hypot(u, v)
    res = math.sin(TAU * t / 8)
    lim = 0.95 + 0.035 * np.sin(3 * an + 0.7) + 0.030 * np.sin(5 * an + 2.1 + 0.5 * res) + 0.02 * np.sin(9 * an + 0.4)
    den = rho <= lim
    d = rho / lim
    borda = lambda q: den & ~(np.roll(den, -q, 0))
    T[den] = tom
    dentro = d < 0.80 + 0.06 * np.sin(4 * an + 1.0)
    T[den & dentro] = tom + 1
    # manchas claras, deitadas, que respiram cada uma na sua hora
    for j in range(int(f.get("manchas", 7))):
        z = [float(S(sem, j, e)) for e in range(4)]
        g = TAU * (j * 0.382 + 0.1 * z[0])
        px, py = 0.62 * math.sqrt((j + 0.6) / 7) * math.cos(g), 0.58 * math.sqrt((j + 0.6) / 7) * math.sin(g)
        inch = 0.75 + 0.35 * math.sin(TAU * (t / 8 + z[1]))
        q = np.hypot((u - px) / (0.13 + 0.12 * z[2]), (v - py) / 0.17)
        T[den & dentro & (q < inch)] = tom + 2
        T[den & dentro & (np.abs(Y - cy - math.floor(py * b) - 0.5) < 0.5) & (np.abs(u - px + 0.02) < 0.055 * inch) & (inch > 0.8)] = tom + 3
    # a beira da frente: um fio de luz logo acima dela, partido, e a sombra roxa no pé
    frente = den & (v > 0.1)
    pe = frente & borda(1)
    fio = frente & ~pe & np.roll(pe, -1, 0)
    falha = R([X / 4.0 + 50, X * 0], [0, 0], sem + 1)
    T[fio & (falha > 0.30)] = tom + 2
    T[fio & (falha > 0.74) & (np.abs(u) < 0.7)] = tom + 3
    T[pe] = 1
    tras = den & (v < 0) & ~np.roll(den, 1, 0)
    T[tras] = tom
    # respingos que caíram em volta, parados
    for j in range(int(f.get("respingos", 5))):
        z = [float(S(sem + 7, j, e)) for e in range(3)]
        lado = -1 if j % 2 else 1
        px, py, rr = lado * (1.05 + 0.17 * (j // 2 + z[0]) / 2) * a + cx, cy + (z[1] - 0.2) * b * 0.8, 2.6 - 0.45 * j
        q = np.hypot((X - round(px)) / rr, (Y - round(py)) / max(0.55, rr * 0.45)) <= 1
        T[q & ~den] = tom + 1
        T[q & ~den & (Y > round(py))] = tom


def luz(T, o, k, tom, X, Y, t, f, sem):
    x, y = X - o.c[0] * k, Y - o.c[1] * k
    r = max(o.r) * k
    rho, an = np.hypot(x, y) / r, np.arctan2(y, x) / TAU
    gira = an + 0.16 * rho
    n = R([gira % 1 * 7, rho * 2.4, np.full(rho.shape, t / 8 * 4)], [7, 0, 4], sem) - 0.5
    n2 = R([gira % 1 * 11, rho * 1.2, np.full(rho.shape, t / 8 * 4)], [11, 0, 4], sem + 5) - 0.5
    d = rho + 0.42 * n * np.clip(rho * 2, 0, 1)
    p = 0.05 * math.sin(TAU * t / 8)
    lim = 1.0 + 0.16 * n2
    cara = np.where(d < 0.38 + p, 5, np.where(d < 0.62 + p, 4, np.where(d < 0.84, 3, 2)))
    den = rho <= lim
    T[den] = cara[den]


def nuvem(T, o, k, tom, X, Y, t, f, sem, some=0.0):
    r = max(o.r) * k
    if r < 0.7:
        return
    x, y = X - round(2 * o.c[0] * k) / 2, Y - round(2 * o.c[1] * k) / 2
    rho, an = np.hypot(x, y) / r, np.arctan2(y, x)
    lob = 0.90 + 0.10 * np.abs(np.sin(an * (2 + sem % 2) + sem))
    den = rho <= lob
    n = R([x / max(1.6, 0.42 * r) + 20, y / max(1.6, 0.42 * r) + 20], [0, 0], sem) - 0.5
    l = -0.10 * x / r - 0.96 * y / r + 0.6 * n
    cara = np.where(l > 0.46, tom + 1, np.where(l > -0.10, tom, np.where(l > -0.56, tom - 1, tom - 2)))
    if some > 0:                                                          # some por baixo e por fora, como fumaça que se abre
        g = 0.2 + 2.2 * float(S(sem, 77))                                  # um buraco redondo entra por baixo, do lado de dentro, e deixa uma casca curva
        bx, by, br = -math.copysign(math.cos(g), o.c[0]) * r * (1.15 - 0.75 * some), math.sin(g) * r * (1.15 - 0.75 * some), 1.32 * some * r
        den &= np.hypot(x - bx, y - by) + 1.1 * (R([x / 1.8 + 40, y / 1.8 + 40], [0, 0], sem + 3) - 0.5) > br
        cara = np.where(np.hypot(x - bx, y - by) < br + 1.3, np.minimum(cara, tom - 1), cara) - (some > 0.54)
    T[den] = np.clip(cara, 1, 5).astype(int)[den]


def risco(T, o, k, tom, X, Y, t, f, sem):
    den, _, u, v = o.uv(X / k, Y / k)
    meia = np.maximum(o.w(u), 0.45) * k
    fino = np.abs(v) * np.maximum(o.w(u), 0.12 * o.r) * k <= np.maximum(meia, 0.55)
    d = den | (fino & (u >= 0) & (u <= 1))
    cara = tom + 1.9 - 3.6 * np.clip(u, 0, 1) ** 0.8 - 0.9 * np.clip(np.abs(v), 0, 1) * (meia > 1.0)
    T[d] = np.clip(np.round(cara), 1, 5).astype(int)[d]


def anel(T, o, k, tom, X, Y, t, f, sem):
    den, _, u, v = o.uv(X / k, Y / k)
    esp = o._t(u) * k
    d = den | ((np.abs(v) * esp <= 0.6) & (u >= 0) & (u <= 1))
    cara = tom - 2.0 + 3.4 * np.clip(u, 0, 1) ** 1.2 - 0.9 * np.clip(np.abs(v), 0, 1) * (esp > 1.0)
    T[d] = np.clip(np.round(cara), 1, 5).astype(int)[d]


def vortice(T, o, k, tom, X, Y, t, f, sem):
    x, y = (X / k - o.c[0]) / o.r[0], (Y / k - o.c[1]) / o.r[1]
    p, an = np.hypot(x, y), np.arctan2(y, x) / TAU
    n, torce = int(f.get("bracos", 3)), f.get("torce", 0.95)
    lp = np.log(np.clip(p, 0.08, 2))
    q = n * an - torce * lp - t / 8 + 0.10 * np.sin(TAU * n * an + 9 * p)
    fr = q % 1.0
    fio = R([fr * 7, lp * 2.2 + 30], [7, 0], sem) - 0.5                    # os fios andam com o braço
    vivo = np.clip(1.15 - 1.55 * fr, 0, 1) + 0.55 * fio
    cara = 1 + vivo * (0.9 + 2.9 * np.clip((p - 0.15) / 0.75, 0, 1))
    den = p <= 1
    T[den] = np.clip(np.round(cara), 1, 4).astype(int)[den]
    frente = den & (fr < 0.10 + 0.05 * p) & (p > 0.34)                     # o fio aceso na frente de cada braço
    T[frente] = np.where(p > 0.62, 5, 4)[frente]
    T[den & (fr > 0.90) & (p > 0.25)] = 1                                  # e um escuro logo antes dele


def aro(T, o, k, tom, X, Y, t, f, sem):
    m = max(o.r)
    x, y = (X / k - o.c[0]) / o.r[0] * m, (Y / k - o.c[1]) / o.r[1] * m
    d = (np.hypot(x, y) - m) * k
    an = (np.arctan2(y, x) / TAU) % 1
    volta = 4                                                              # quatro trechos por volta, e anda um deles: fecha sem salto
    a = R([an * 20 - 5 * t / 8, an * 0], [5, 0], sem) * 0.55 + 0.45 * R([an * 13, np.full(an.shape, t / 8 * volta)], [13, volta], sem + 1)
    b = R([an * 28 - 7 * t / 8, an * 0], [7, 0], sem + 2) * 0.6 + 0.4 * R([an * 17, np.full(an.shape, t / 8 * volta)], [17, volta], sem + 3)
    e = o.e * k / 2
    lingua = R([(an - 0.018 * np.clip(d, 0, 9)) * 32 - 8 * t / 8, np.full(an.shape, t / 8 * volta)], [8, volta], sem + 4)     # inclinadas para trás, como chama ao vento
    fora = e * (0.35 + 1.1 * a) + e * 3.4 * np.clip(lingua * (0.6 + 0.8 * a) - 0.46, 0, 1)
    den = e * (0.45 + 1.0 * b)
    ok = (d <= fora) & (d >= -den)
    z = np.where(d > 0, d / np.maximum(fora, 0.5), -d / np.maximum(den, 0.5))
    cara = np.where(z < 0.12 + 0.75 * b * a * 1.6, 5, np.where(z < 0.66, 4, 3))
    cara = np.where((d > 0) & (d > 0.45 * e), np.where(d > 1.05 * e, 2, 3), cara)
    T[ok] = cara[ok]


def vazio(T, o, k, tom, X, Y, t, f, sem):
    """Um miolo chapado, no tom da parte, com a beira um pouco comida."""
    x, y = (X / k - o.c[0]) / o.r[0], (Y / k - o.c[1]) / o.r[1]
    an = (np.arctan2(y, x) / TAU) % 1
    n = R([an * 12 - 4 * t / 8, an * 0], [4, 0], sem)
    T[np.hypot(x, y) <= 0.86 + 0.3 * n] = tom


FAZ = {"vazio": vazio, "bolha": bolha, "poca": poca, "luz": luz, "nuvem": nuvem, "risco": risco, "anel": anel, "vortice": vortice, "aro": aro}


def _solta(T, x, y, tam, tom, ang, comprido):
    """Um pedacinho: um ponto, dois ou quatro pixels; comprido, deitado no rumo em que voa."""
    h, w = T.shape
    n = 1 if tam < 1.25 else 2
    for i in range(n if comprido else 1):
        a, b = int(math.floor(y + i * math.sin(ang))), int(math.floor(x + i * math.cos(ang)))
        lado = 2 if (not comprido and tam >= 1.7) else 1
        for p in range(lado):
            for q in range(n if not comprido else 1):
                if 0 <= a + p < h and 0 <= b + q < w:
                    T[a + p, b + q] = tom


def quadro(m, t, grade=None, k=None):
    """Os tons (-1 no vazio) do efeito na hora t. k: pixels por bloco do manequim."""
    g = tuple(grade or (m.get("fios") or {}).get("grade") or (112, 63))
    k = k or g[0] / M.GRADE[0]
    T = np.full((g[1], g[0]), -1)
    X, Y = _grade(T, k)
    fs = M.formas_de(m, t)
    pd, antes = M.pedacos_de(m, t), {}
    fim = 8 if m["repete"] else 7
    por = {(i, ch, c): (x, y) for i, (ch, c), x, y, *_ in M.pedacos_de(m, (t - 0.25) % fim if m["repete"] else max(0, t - 0.25))}
    for i, p in enumerate(m["partes"]):
        for n, (ii, ch, o, tom) in enumerate(fs):
            if ii != i:
                continue
            forma = p["formas"][ch[0]]
            f = forma.get("fios") or {}
            nome, sem = f.get("traco"), 31 * i + 7 * ch[0] + ch[1] + 3
            if nome not in FAZ:
                raise SystemExit(f"parte {p['nome']}: o desenho quadro a quadro pede fios.traco em cada forma: {', '.join(FAZ)}")
            if nome == "nuvem":
                nuvem(T, o, k, tom, X, Y, t, f, sem, float(M.valor(f.get("esvai", m.get("esvai", 0)), t, m["repete"])))
            else:
                FAZ[nome](T, o, k, tom, X, Y, t, f, sem)
            if nome == "bolha" and f.get("estoura") is not None:
                e = f["estoura"]                                           # {"em": hora, "c": [x, y], "r": raio, "poca": y ou null}
                idade = (t - e["em"]) % 8
                if idade < 1.6:
                    estouro(T, e["c"], e["r"], k, tom, idade / 1.6, sem, e.get("poca"))
        for ii, (j, c), x, y, tam, tom in pd:
            if ii != i:
                continue
            x0, y0 = por.get((ii, j, c), (x, y))
            comprido = p["formas"][j].get("modo") in ("dentro", "rastro")
            fraco = not m["repete"] and t > m["cheio"] + 2
            _solta(T, x * k + g[0] / 2, y * k + g[1] / 2, tam * k, max(2, tom - fraco), math.atan2(y0 - y, x0 - x), comprido)
    return T


def limites(m, n, k, horas=None):
    """(tela em que cabem todos os quadros, os quadros), na mesma escala. horas: só essas."""
    g = (int(2 * math.ceil(170 * k)), int(2 * math.ceil(110 * k)))
    return g, [quadro(m, t, g, k) for t in horas or M.horas(m, n)]
