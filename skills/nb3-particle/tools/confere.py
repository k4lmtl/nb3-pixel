"""A conferência de um efeito novo: as correções que os 15 aprovados receberam, medidas nos quadros.

Cada medida foi calibrada nos aprovados, que passam, e nas versões recusadas deles, que são apontadas. O que não dá para medir (o que a
silhueta parece, se a cor combina) fica na lista de olhar de DESENHO.md."""

import json
import os

import numpy as np
from PIL import Image

import cores as C
from imagem import comp8

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUADROS = os.path.join(SKILL, "quadros")


def _viz(m):
    p = np.pad(m, 1).astype(int)
    return p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]


def _cresce(m, n=1):
    for _ in range(n):
        m = m | (_viz(m) > 0)
    return m


def tons_de(quadros):
    """Tons de 0 a 5 (-1 no vazio) de quadros RGBA, pela claridade das cores que aparecem neles."""
    q = np.stack(quadros)
    o = q[..., 3] > 0
    T = np.full(o.shape, -1)
    cs, inv = np.unique(q[o][:, :3], axis=0, return_inverse=True)
    lum = cs @ [0.299, 0.587, 0.114]
    lim = np.quantile(lum, [0, 1])
    T[o] = np.clip(np.round(0.6 + 4.4 * (lum - lim[0]) / max(1.0, lim[1] - lim[0])), 0, 5).astype(int)[inv.ravel()]
    T[o & (q[..., :3].max(-1) < 34)] = 0
    return T


def corpo_de(o):
    """(largura, altura) em que cabem 97% dos pixels: os pedacinhos soltos não contam."""
    y, x = np.nonzero(o)
    f = lambda v: float(np.percentile(v, 98.5) - np.percentile(v, 1.5) + 1)
    return f(x), f(y)


# ---------------------------------------------------------------- as medidas
def parados(T, livre):
    """Grupos de pixels que não mudam em nenhum quadro, fora do que foi declarado parado: [(pixels, x, y)]."""
    s = (T == T[:1]).all(0) & (T[0] >= 0) & ~livre
    lab, n = comp8(s)
    return [(n[k], float(np.nonzero(lab == k)[1].mean()), float(np.nonzero(lab == k)[0].mean())) for k in range(1, len(n)) if n[k] >= 6]


def longe(o, folga=10):
    """Pedacinhos de até 4 pixels a mais de 'folga' pixels de qualquer outra coisa maior que eles: (quantos, onde está o pior)."""
    lab, n = comp8(o)
    n = np.array(n)
    if len(n) < 3:
        return 0, None
    grande = np.isin(lab, np.nonzero(n > 4)[0]) & o
    if not grande.any():
        return 0, None
    gy, gx = np.nonzero(grande)
    r = []
    for k in np.nonzero(n[1:] <= 4)[0] + 1:
        y, x = np.nonzero(lab == k)
        d = np.sqrt(((gy - y[0]) ** 2 + (gx - x[0]) ** 2).min())
        if d > folga:
            r.append((float(d), int(x[0]), int(y[0])))
    return len(r), max(r) if r else None


def mancha_lisa(T):
    """O lado do maior quadrado de um tom só (o quase branco e o núcleo declarado não contam)."""
    melhor = (0, 0, 0)
    for c in (1, 2, 3, 4):
        m = np.pad(T == c, 1)
        L = np.zeros(m.shape, int)
        for y in range(1, m.shape[0]):
            for x in np.nonzero(m[y])[0]:
                L[y, x] = 1 + min(L[y - 1, x], L[y, x - 1], L[y - 1, x - 1])
        k = int(L.max())
        if k > melhor[0]:
            y, x = np.unravel_index(L.argmax(), L.shape)
            melhor = (k, int(x - k / 2), int(y - k / 2))
    return melhor


def recorte(o):
    """O maior trecho reto, deitado ou em pé, da borda de fora: (comprimento, x, y)."""
    melhor = (0, 0, 0)
    p = np.pad(o, 1)
    for eixo, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        b = p & ~np.roll(p, d, eixo)
        b = b if eixo == 0 else b.T
        for y in np.nonzero(b.any(1))[0]:
            l = np.flatnonzero(np.diff(np.r_[0, b[y].astype(int), 0]))
            for i, f in zip(l[::2], l[1::2]):
                if f - i > melhor[0]:
                    melhor = (int(f - i), int((i + f) / 2) - 1, int(y) - 1) if eixo == 0 else (int(f - i), int(y) - 1, int((i + f) / 2) - 1)
    return melhor


def miolo_preto(T, livre):
    """Pixels do tom 0 dentro do desenho, fora do núcleo declarado."""
    return int(((T == 0) & ~livre).sum(1).sum(1).max())


def vaos(T, livre):
    """O maior vazio fechado dentro do corpo e encostado em luz (tom 4 ou 5): (pixels, quadro)."""
    pior = (0, 0)
    for k, a in enumerate(T):
        lab, n = comp8(a < 0)
        fora = set(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]].tolist())
        claro = _cresce(a >= 4)
        for j in range(1, len(n)):
            m = lab == j
            if j in fora or n[j] < 3 or (m & livre).any():
                continue
            if (claro & m).sum() >= 0.34 * m.sum():
                pior = max(pior, (n[j], k + 1))
    return pior


def comp8_4(m):
    """Componentes de vizinhança 4."""
    lab, tam = np.zeros(m.shape, int), [0]
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        st, c = [(y0, x0)], 0
        lab[y0, x0] = len(tam)
        while st:
            y, x = st.pop()
            c += 1
            for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= a < m.shape[0] and 0 <= b < m.shape[1] and m[a, b] and not lab[a, b]:
                    lab[a, b] = len(tam)
                    st.append((a, b))
        tam.append(c)
    return lab, tam


def _desloca(a, dx, dy, vazio=0.0):
    o, (h, w) = np.full(a.shape, vazio), a.shape
    if abs(dy) < h and abs(dx) < w:
        o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return o


def _casas(a, casa, passo):
    c = np.pad(np.cumsum(np.cumsum(a, 0), 1), ((1, 0), (1, 0)))
    return (c[casa:, casa:] - c[:-casa, casa:] - c[casa:, :-casa] + c[:-casa, :-casa])[::passo, ::passo]


def sentido(T, anda, casa=12, livre=None):
    """Em cada casa de 12x12 com desenho, se a matéria acompanha 'anda' (pixels por quadro). Volta (parte que acompanha, [(x, y, o que ela
    faz)] das que não acompanham). Para cada casa, o deslocamento que melhor leva um quadro ao seguinte, contando só o que muda."""
    n, h, w = T.shape
    V = np.where(T < 0, 0, T).astype(float)
    D, passo = V - V.mean(0), casa // 2
    cheio = np.mean([_casas((a >= 0).astype(float), casa, passo) for a in T], 0) / casa ** 2
    comp = max(1e-6, np.hypot(*anda))
    ux, uy = anda[0] / comp, anda[1] / comp
    pas = [(0, 0)] + [(round(ux * k), round(uy * k)) for k in (-4, -3, -2, -1, 1, 2, 3, 4)] + [(round(-uy * k), round(ux * k)) for k in (-2, 2)]
    pas = list(dict.fromkeys(pas))
    nota = []
    for dx, dy in pas:
        ab = aa = bb = 0.0
        for t in range(n):
            A, B = _desloca(D[t], dx, dy), D[(t + 1) % n]
            ab, aa, bb = ab + _casas(A * B, casa, passo), aa + _casas(A * A, casa, passo), bb + _casas(B * B, casa, passo)
        nota.append(ab / np.maximum(1e-6, np.sqrt(aa * bb)))
    nota = np.array(nota)
    m = nota.argmax(0)
    vale = cheio >= 0.55
    if livre is not None:
        vale &= _casas(livre.astype(float), casa, passo) / casa ** 2 <= 0.3
    certo = np.array([dx * ux + dy * uy > 0.5 for dx, dy in pas])[m]
    if not vale.any():
        return 1.0, []
    return float((cheio * certo)[vale].sum() / cheio[vale].sum()), [(int(x) * passo + passo, int(y) * passo + passo, pas[m[y, x]]) for y, x in zip(*np.nonzero(vale & ~certo))]


def rotacao(T, gira, livre=None, alta=8):
    """Num efeito que gira em volta de um eixo em pé, faixa a faixa de 8 linhas: a parte da frente vai para o lado de 'gira' (1 direita, -1
    esquerda)? Cada linha é aberta em ângulo, porque numa volta o meio anda mais pixels que os lados. Volta (parte do desenho que acompanha,
    [(y, graus por quadro que ela anda)] das faixas que não)."""
    n, h, w = T.shape
    graus = np.arange(-66, 67, 6)
    G = np.full((n, h, len(graus)), np.nan)
    for t in range(n):
        lab, tam = comp8(T[t] >= 0)
        o = np.isin(lab, [k for k in range(1, len(tam)) if tam[k] >= 12])  # as lascas em volta não alargam a linha
        for y in np.nonzero(o.sum(1) >= 5)[0]:
            c = np.nonzero(o[y])[0]
            x = (c[0] + c[-1]) / 2 + (c[-1] - c[0]) / 2 * np.sin(np.radians(graus))
            G[t, y] = np.maximum(T[t, y, np.clip(np.round(x), 0, w - 1).astype(int)], 0)
    ys = np.nonzero(~np.isnan(G).all((0, 2)))[0]
    boca = ys.min() + 0.25 * np.ptp(ys) if len(ys) else 0                 # pela boca de cima vê-se o lado de trás, que vai ao contrário
    sim = tudo = 0.0
    nao = []
    for y0 in range(0, h - alta + 1, alta // 2):
        F = G[:, y0:y0 + alta]
        if y0 + alta // 2 < boca or np.isnan(F).mean() > 0.4 or (livre is not None and livre[y0:y0 + alta].any()):
            continue
        cheia = np.where(np.isnan(F).all((0, 2), keepdims=True), 0, F)     # linha sem nada em quadro nenhum
        D = np.nan_to_num(F - np.nanmean(cheia, (0, 2), keepdims=True))
        nota = {}
        for k in range(-7, 8):
            a, b = max(0, k), min(D.shape[2], D.shape[2] + k)
            P, Q = D[:, :, a - k:b - k], np.roll(D, -1, 0)[:, :, a:b]
            nota[k] = float((P * Q).sum() / max(1e-6, np.sqrt((P * P).sum() * (Q * Q).sum())))
        m, peso = max(nota, key=nota.get), float((T[:, y0:y0 + alta] >= 0).sum())
        tudo += peso
        if m * gira > 0:
            sim += peso
        else:
            nao.append((y0 + alta // 2, 6 * m, round(nota[m], 2)))
    return sim / max(tudo, 1e-6), nao


def assinatura(T):
    """O feitio do efeito para comparar com outro: a silhueta de cada quadro, sempre na mesma escala e centrada, numa grade de 24x24."""
    o = np.stack([a >= 0 for a in T])
    y, x = np.nonzero(o.any(0))
    lado = max(np.ptp(y), np.ptp(x)) + 1
    cy, cx = (y.min() + y.max()) / 2, (x.min() + x.max()) / 2
    A = np.zeros((len(o), 24, 24))
    for t in range(len(o)):
        yy, xx = np.nonzero(o[t])
        np.add.at(A[t], (np.clip(((yy - cy) / lado + 0.5) * 24, 0, 23).astype(int), np.clip(((xx - cx) / lado + 0.5) * 24, 0, 23).astype(int)), 1)
    A = np.minimum(1, A / max(1.0, (lado / 24) ** 2 * 0.8))
    return A


def parecido(A, B):
    """De 0 a 1: quanto duas assinaturas coincidem no espaço e no tempo."""
    return float(np.minimum(A, B).sum() / max(1e-6, np.maximum(A, B).sum()))


def _ret(m, a, l):
    """O que sobra de uma máscara onde cabe um retângulo de a por l pixels."""
    e = np.all([_desloca(m, -j, -i, False) for i in range(a) for j in range(l)], 0)
    return np.any([_desloca(e, j, i, False) for i in range(a) for j in range(l)], 0)


def bloco_escuro(a):
    """Pixels do tom mais escuro em bloco (3x4 ou mais) no meio do corpo: não têm feitio de língua, e destoam do que corre em volta."""
    m = (a == 1) & (_viz(a >= 0) == 4)
    return int((_ret(m, 3, 4) | _ret(m, 4, 3)).sum())


def soltos_parados(T, livre):
    """Pedaços soltos do corpo iguais nos oito quadros: [(pixels, x, y)]."""
    s, r = (T == T[:1]).all(0) & (T[0] >= 0) & ~livre, []
    lab, n = comp8((T >= 0).any(0))
    for k in range(1, len(n)):
        m = (lab == k) & s
        if 2 <= n[k] and m.sum() >= 0.5 * n[k] and n[k] < 0.2 * (T[0] >= 0).sum():
            y, x = np.nonzero(m)
            r.append((n[k], int(x.mean()), int(y.mean())))
    return r


def fim_duro(T):
    """No que toca uma vez: a parte do último quadro que é um pedaço só, se ele ainda é grande."""
    a = T[-1] >= 0
    lab, n = comp8(a)
    return (max(n) / max(1, a.sum()) if max(n) > 24 else 0.0), a.sum() / max(1, (T >= 0).sum((1, 2)).max())


# ---------------------------------------------------------------- tudo junto
def livre_de(elipses, forma):
    """Onde um efeito declarou que fica parado, ou que é escuro, de propósito: [(cx, cy, meia largura, meia altura)]."""
    Y, X = np.mgrid[:forma[0], :forma[1]] + 0.5
    m = np.zeros(forma, bool)
    for cx, cy, rx, ry in elipses:
        m |= ((X - cx) / (rx + 1.5)) ** 2 + ((Y - cy) / (ry + 1.5)) ** 2 <= 1
    return m


def assinaturas(fora=None):
    """{nome: assinatura} dos 15 prontos e dos outros efeitos da mesma pasta de efeitos."""
    out = {}
    for n in json.load(open(os.path.join(QUADROS, "quadros.json"), encoding="utf-8")):
        f = np.asarray(Image.open(os.path.join(QUADROS, n + ".png")).convert("RGBA"))[..., 3] > 0
        w = f.shape[1] // 8
        out[n] = assinatura([np.where(f[:, i * w:i * w + w], 1, -1) for i in range(8)])
    if fora:
        mae, eu = os.path.split(os.path.abspath(fora))
        for d in sorted(os.listdir(mae)):
            p = os.path.join(mae, d, "out", d)
            if d == eu or not os.path.exists(p + ".meta.json"):
                continue
            m = json.load(open(p + ".meta.json", encoding="utf-8"))
            f = np.asarray(Image.open(p + ".png").convert("RGBA"))[..., 3] > 0
            w = m["quadro"][0]
            if m["quadros"] == 8 and f.any():
                out[d + " (desta pasta)"] = assinatura([np.where(f[:, i * w:i * w + w], 1, -1) for i in range(8)])
    return out


def confere(quadros, repete, volta=None, anda=None, nucleo=(), parado=(), gira=None, cheio=0, pasta=None, aceita=(), base=None):
    """(refaça, olhe): listas de (NOME, o que está errado e o que fazer). quadros: os tons das horas 0 a 7; volta: os da hora 8, no que repete."""
    T = np.stack(quadros)
    o = T >= 0
    area = o.sum((1, 2))
    pico = max(1, int(area.max()))
    escuro, firme = livre_de(nucleo, T.shape[1:]), livre_de(tuple(nucleo) + tuple(parado), T.shape[1:])
    ruim, olhe = [], []
    if not o.any():
        return [("VAZIO", "nenhum quadro tem desenho")], []
    vaz = [i + 1 for i in range(len(T)) if not area[i]]
    if vaz:
        ruim.append(("QUADRO VAZIO", f"os quadros {vaz} não têm nada: encurte a pose ou deixe os últimos pedaços"))
    beira = o[:, 0].any(1) | o[:, -1].any(1) | o[:, :, 0].any(1) | o[:, :, -1].any(1)
    if beira.any():
        ruim.append(("CORTADO", f"o desenho encosta na beira da tela nos quadros {(np.nonzero(beira)[0] + 1).tolist()}: diminua, ou traga para o centro"))
    l, a = corpo_de(o[int(area.argmax())])
    if max(l, a) > 84 or max(l, a) < 28:
        ruim.append(("TAMANHO", f"o corpo tem {l:.0f}x{a:.0f}; os aprovados têm de 32 a 75 no lado maior, no mesmo pixel. Mude os raios e comprimentos, não use --size"))
    n = miolo_preto(T, escuro)
    if n > 24:
        ruim.append(("MIOLO PRETO", f"{n} pixels quase pretos dentro do desenho: destacam a bola do resto. Use os tons de 1 a 5; um núcleo escuro de propósito vai em NUCLEO"))
    lisa = max((mancha_lisa(np.where(np.where(escuro, -1, x) == 0, -1, np.where(escuro, -1, x))) for x in T), key=lambda q: q[0])
    lim = 8 if repete else 11
    if lisa[0] > lim:
        ruim.append(("MANCHA LISA", f"um quadrado de {lisa[0]} pixels de um tom só perto de x {lisa[1]}, y {lisa[2]}: ponha fio() ou tiras() no tom, no rumo do movimento"))
    r = max((recorte(x) for x in o), key=lambda q: q[0])
    y1 = np.nonzero(o.any(0).any(1))[0].max()
    if r[0] >= 26 and r[2] < y1 - 4:
        ruim.append(("RECORTE RETO", f"{r[0]} pixels de borda em linha reta perto de x {r[1]}, y {r[2]}: parece cortado. Some ruído à borda, ou desenhe a parte que falta"))
    if repete:
        if volta is not None:
            dif = int((np.asarray(volta) != T[0]).sum())
            if dif > 0.01 * pico:
                ruim.append(("NÃO FECHA", f"a hora 8 é diferente da hora 0 em {dif} pixels: todo movimento anda um número inteiro de voltas de t=0 a t=8"))
        sp = soltos_parados(T, firme)
        if sp:
            ruim.append(("SOLTO PARADO", f"pedacinhos iguais nos 8 quadros em {[(x, y) for _, x, y in sp[:4]]}: faça-os andar (fagulhas, gotas, orbita) ou tire"))
        fixo = int(((T == T[:1]).all(0) & o[0] & ~firme).sum()) / pico
        if anda is None and fixo > 0.32:
            ruim.append(("PARADO", f"{100 * fixo:.0f}% do desenho não muda em nenhum quadro: a luz tem de correr por ele; o que é parado de propósito vai em PARADO"))
        lg = max(((longe(x), i + 1) for i, x in enumerate(o)), key=lambda q: q[0][0])
        if lg[0][0] > 6:
            ruim.append(("SOLTOS LONGE", f"no quadro {lg[1]}, {lg[0][0]} pedacinhos a mais de 10 pixels do corpo (o pior em x {lg[0][1][1]}, y {lg[0][1][2]}): diminua o alcance ou a quantidade"))
    if repete and gira:
        s, nao = rotacao(T, gira, firme)
        if s < 0.93:
            onde = ", ".join(f"y {y} ({'parado' if g == 0 else 'ao contrário' if g * gira < 0 else 'certo'})" for y, g, _ in nao[:5])
            ruim.append(("GIRO", f"só {100 * s:.0f}% do desenho gira para o lado de GIRA; destoam as faixas perto de {onde}. O pé, a poeira e o que é carregado saem da mesma peça (giro), na mesma volta"))
    if repete and anda:
        if fixo > 0.07:
            ruim.append(("PARADO", f"{100 * fixo:.0f}% do desenho não muda em nenhum quadro, num efeito que anda: some o que andou (2 pixels por quadro) ao ruído dessa parte"))
        s, nao = sentido(T, anda, livre=firme)
        if s < 0.95:
            onde = ", ".join(f"x {x} y {y} ({'parado' if q == (0, 0) else 'para outro lado'})" for x, y, q in nao[:5])
            ruim.append(("SENTIDO", f"só {100 * s:.0f}% do corpo anda no rumo de ANDA; destoam: {onde}. Tudo corre junto, inclusive dentro e em volta da bola"))
        v = vaos(T, firme)
        if v[0] > 34:
            ruim.append(("VÃO", f"no quadro {v[1]}, um vazio de {v[0]} pixels encostado na luz, dentro do corpo: a luz nasce colada no núcleo, sem faixa escura entre os dois"))
        b = max((bloco_escuro(x), i + 1) for i, x in enumerate(T))
        if b[0] > 90:
            ruim.append(("BLOCO ESCURO", f"no quadro {b[1]}, {b[0]} pixels do tom 1 em blocos no meio do corpo: quebre em línguas com tiras()"))
    if not repete:
        um, resta = fim_duro(T)
        if resta > 0.35:
            ruim.append(("NÃO SOME", f"o último quadro ainda tem {100 * resta:.0f}% do maior: esfarela(), racha() ou uma pose que esvazie até uns 15%"))
        elif um > 0.5:
            ruim.append(("SOME INTEIRO", "o último quadro é um pedaço só, sem se dissipar: a beira se desfaz em pedacinhos antes de sumir (esfarela)"))
        p = int(area.argmax())
        if p > 5:
            ruim.append(("DEMORA", f"o maior quadro é o {p + 1}: o que toca uma vez cresce em 1 a 4 quadros e some devagar"))
    br = [(x == 5).sum() / max(1, (x >= 0).sum()) for x in T]
    if repete and max(br) > 0.30:
        olhe.append(("BRANCO DEMAIS", f"{100 * max(br):.0f}% de quase branco: nos aprovados que repetem é de 1 a 18%, junto num lugar só"))
    eu = assinatura(quadros)
    iguais = sorted(((parecido(eu, b), n) for n, b in assinaturas(pasta).items() if n != base), reverse=True)
    if iguais and iguais[0][0] > 0.62:
        olhe.append(("PARECIDO", f"a silhueta e o ritmo coincidem {100 * iguais[0][0]:.0f}% com {iguais[0][1]}: se não é uma variação dele, mude a forma ou o movimento"))
    return [x for x in ruim if x[0] not in aceita], [x for x in olhe if x[0] not in aceita]
