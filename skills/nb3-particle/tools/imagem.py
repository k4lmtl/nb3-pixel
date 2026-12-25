"""A imagem que a pessoa já tem: ler no pixel dela, tirar o fundo e separar em partes.

Nada aqui supõe a grade nem a cor de fundo: as duas são medidas na imagem. As partes que saem sozinhas são os pedaços
separados por fundo; o que veio colado se separa em 'onde', com elipses, faixas, luz e matiz (veja IMAGEM.md).
"""

import math
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import cores as C
import grade as G

TAU = 2 * math.pi
PESO = np.array([0.299, 0.587, 0.114])


# ---------------------------------------------------------------- leitura
def fundo_de(rgb):
    """(cor do fundo, % da borda que é dessa cor)."""
    b = np.concatenate([rgb[:6].reshape(-1, 3), rgb[-6:].reshape(-1, 3), rgb[:, :6].reshape(-1, 3), rgb[:, -6:].reshape(-1, 3)]).astype(int)
    k = np.median(b, 0)
    return k, float((np.abs(b - k).max(1) <= 34).mean() * 100)


def pixel_de(rgb, pedido):
    """(pixel do desenho em px da imagem, se há uma grade clara)."""
    p, claro = G.pixel_rhythm(rgb, 2.5, max(20.0, pedido * 2.2))
    if claro and p:
        return p, True
    # sem ritmo medido: se cada bloco da grade pedida já é liso por dentro, é ela mesma
    dentro = np.abs(_amostra(rgb, pedido) - _amostra(rgb, pedido, (0.2, 0.8, 0.2))).max(-1)
    fig = np.abs(_amostra(rgb, pedido) - fundo_de(rgb)[0]).max(-1) > 40
    return pedido, bool(fig.any() and (dentro[fig] < 24).mean() > 0.9)


def _amostra(rgb, per, onde=(0.3, 0.5, 0.7)):
    """A mediana do miolo de cada bloco, na fase medida."""
    H, W = rgb.shape[:2]
    px, py = G.native_phase(rgb, per)
    nx, ny = int(round(W / per)), int(round(H / per))
    pts = []
    for fy in onde:
        ys = np.clip(((np.arange(ny) + fy) * per + py).astype(int), 0, H - 1)
        for fx in onde:
            pts.append(rgb[ys][:, np.clip(((np.arange(nx) + fx) * per + px).astype(int), 0, W - 1)])
    return np.median(np.stack(pts), 0)


def reduz_para(q, lado):
    """Reduz para o lado maior pedido, em qualquer razão, sem inventar cor: cada pixel é a amostra mais parecida com a média dele."""
    h, w = q.shape[:2]
    f = max(h, w) / lado
    if f <= 1:
        return q
    nh, nw = max(1, round(h / f)), max(1, round(w / f))
    fr = (np.arange(5) + 0.5) / 5
    ys = np.minimum(((np.arange(nh)[:, None] + fr) * h / nh).astype(int), h - 1)
    xs = np.minimum(((np.arange(nw)[:, None] + fr) * w / nw).astype(int), w - 1)
    b = q[ys[:, None, :, None], xs[None, :, None, :]].reshape(nh, nw, 25, 4)
    op = b[..., 3] > 0
    med = (b[..., :3] * op[..., None]).sum(2) / np.maximum(op.sum(2), 1)[..., None]
    d = np.abs(b[..., :3].astype(float) - med[:, :, None]).sum(-1) + 1e4 * ~op
    out = np.take_along_axis(b, d.argmin(-1)[..., None, None], 2)[:, :, 0].copy()
    out[op.mean(2) < 0.45] = 0
    return out


def sem_ampliar(im):
    """(desenho no pixel dele, ampliação) de uma imagem recortada: se cada bloco de z x z é de uma cor só, ele vale um pixel."""
    q = im.copy()
    q[..., 3] = np.where(q[..., 3] >= 128, 255, 0)
    q[q[..., 3] == 0] = 0
    H, W = q.shape[:2]
    for z in range(min(H, W) // 8, 1, -1):
        if H % z == 0 and W % z == 0:
            b = q[::z, ::z]
            if (np.repeat(np.repeat(b, z, 0), z, 1) == q).all():
                return b.copy(), z
    return q, 1


def _dobra(q):
    """O dobro do tamanho sem serrilhar a diagonal (Scale2x), só com as cores que já existem."""
    c = q.astype(np.int64) @ np.array([1 << 24, 1 << 16, 1 << 8, 1])
    p = np.pad(c, 1, mode="edge")
    cima, baixo, esq, dire = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    ok = (cima != baixo) & (esq != dire)
    out = np.repeat(np.repeat(c, 2, 0), 2, 1)
    out[::2, ::2] = np.where(ok & (esq == cima), esq, c)
    out[::2, 1::2] = np.where(ok & (dire == cima), dire, c)
    out[1::2, ::2] = np.where(ok & (esq == baixo), esq, c)
    out[1::2, 1::2] = np.where(ok & (dire == baixo), dire, c)
    return np.stack([(out >> e) & 255 for e in (24, 16, 8, 0)], -1).astype(np.uint8)


def muda_tamanho(q, f):
    """(desenho f vezes maior ou menor, escala em y, escala em x). Aumenta aos dobros e reduz para o tamanho exato, sem inventar cor."""
    h, w = q.shape[:2]
    alvo = round(max(h, w) * f)
    if alvo == max(h, w):
        return q, 1.0, 1.0
    g = q
    while max(g.shape[:2]) < alvo:
        g = _dobra(g)
    g = reduz_para(g, alvo)
    return g, g.shape[0] / h, g.shape[1] / w


def _viz(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def tira_fundo(small, k):
    """RGBA sem o fundo k: por inundação a partir da borda, mais os vãos presos dentro do desenho. O pixel da borda que se
    misturou com o fundo volta à cor do desenho, ou some quando era quase só fundo."""
    d = np.sqrt(((small - k) ** 2).sum(-1))
    # um fundo sem cor viva (preto, branco, cinza) se confunde com o próprio desenho: só sai o que liga à borda da imagem
    escuro = float(np.max(k) - np.min(k)) < 110
    perto = d < (34 if escuro else 78)
    lab, _ = G.components(perto)
    bordas = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    bg = np.isin(lab, [v for v in bordas if v])
    if not escuro:
        bg |= d < 60
    op = ~bg
    out = np.zeros(op.shape + (4,), np.uint8)
    out[..., :3] = np.clip(np.round(small), 0, 255)
    out[..., 3] = np.where(op, 255, 0)
    if not escuro:
        out = limpa_borda(out, k)
    out[out[..., 3] == 0] = 0
    return out


def limpa_borda(q, k):
    """Dourado com ciano dá verde, rosa com ciano dá lilás: o pixel da borda que se explica bem melhor como 'cor do miolo mais um
    tanto de fundo' leva a cor do miolo. As cores do miolo são as do próprio desenho, longe da borda."""
    op = q[..., 3] > 0
    v = ~op
    v8 = _viz(v) | _viz(_viz(v) & ~v)
    borda = op & v8
    miolo = q[..., :3][op & ~borda]
    if len(miolo) < 40:
        return q
    u, n = np.unique(miolo // 10, axis=0, return_counts=True)
    cor = np.clip(u[np.argsort(-n)][:220].astype(float) * 10 + 5, 0, 255)
    kk = np.asarray(k, float)
    cor = cor[np.sqrt(((cor - kk) ** 2).sum(1)) > 120]                  # um miolo contaminado não serve de referência
    if not len(cor):
        return q
    ts = np.linspace(0, 0.8, 17)
    mist = (1 - ts)[:, None, None] * cor + ts[:, None, None] * kk
    ys, xs = np.nonzero(borda)
    px = q[ys, xs, :3].astype(float)
    for i in range(len(ys)):
        d = np.sqrt(((mist - px[i]) ** 2).sum(-1))
        t, c = np.unravel_index(d.argmin(), d.shape)
        if ts[t] >= 0.1 and d[0].min() - d[t, c] > 14:
            if ts[t] > 0.62:
                q[ys[i], xs[i]] = 0
            else:
                q[ys[i], xs[i], :3] = cor[c]
    # o que ainda ficou com a matiz do fundo leva a cor dos vizinhos limpos
    h, s, v = C.matiz(q[..., :3])
    hk = C.matiz(kk)[0]
    sujo = (q[..., 3] > 0) & (np.abs((h - hk + 180) % 360 - 180) < 32) & (s > np.where(_viz(q[..., 3] == 0) | v8, 0.18, 0.35)) & (v > 0.3)
    bom = (q[..., 3] > 0) & ~sujo
    for y, x in zip(*np.nonzero(sujo)):
        j = (slice(max(0, y - 1), y + 2), slice(max(0, x - 1), x + 2))
        if bom[j].any():
            viz = q[j][bom[j]][:, :3].astype(float)
            q[y, x, :3] = viz[np.abs(viz - viz.mean(0)).sum(1).argmin()]
    return q


def recorta(q, folga=3):
    ys, xs = np.nonzero(q[..., 3])
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return np.pad(q[y0:y1, x0:x1], ((folga, folga), (folga, folga), (0, 0)))


def cores_de(q, n=None, igual=8):
    """O desenho nas cores dele: só os tons que o olho não separa (até igual, em RGB) viram um, o mais usado dos dois. n: no máximo n cores, quando
    a pessoa pede (--colors)."""
    import snap as SN
    if n:
        return SN.quantize(q, SN.kmeans_palette(q, n))[0]
    m = q[..., 3] > 0
    tons, onde, vezes = np.unique(q[m][:, :3], axis=0, return_inverse=True, return_counts=True)
    if len(tons) <= 64:                                 # já é pixel art de poucas cores: fica como está
        return q
    ficam = []
    for i in np.argsort(-vezes, kind="stable"):
        if not ficam or ((tons[ficam].astype(int) - tons[i]) ** 2).sum(1).min() > igual * igual:
            ficam.append(i)
    c, out = tons[ficam], q.copy()
    out[m, :3] = c[SN.nearest(tons.astype(float), c.astype(float))][onde.ravel()]
    return out


def contraste(q):
    """O salto médio de claridade entre um pixel e o vizinho, dentro do desenho: alto em fios chapados, baixo num degradê."""
    import cores as C
    L, o = C.para_lab(q[..., :3].astype(float))[..., 0], q[..., 3] > 0
    a, b = np.abs(np.diff(L, axis=1))[o[:, 1:] & o[:, :-1]], np.abs(np.diff(L, axis=0))[o[1:] & o[:-1]]
    return float(np.concatenate([a, b]).mean()) if len(a) + len(b) else 0.0


# ---------------------------------------------------------------- pedaços
def comp8(m):
    """Componentes de vizinhança 8: (rótulos, tamanhos)."""
    lab = np.zeros(m.shape, int)
    tam = [0]
    h, w = m.shape
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n = len(tam)
        lab[y0, x0] = n
        st, c = [(y0, x0)], 0
        while st:
            y, x = st.pop()
            c += 1
            for a in range(max(0, y - 1), min(h, y + 2)):
                for b in range(max(0, x - 1), min(w, x + 2)):
                    if m[a, b] and not lab[a, b]:
                        lab[a, b] = n
                        st.append((a, b))
        tam.append(c)
    return lab, tam


def _abre(m, lado):
    """O que sobra de uma máscara depois de tirar o que é mais fino que 2*lado+1."""
    e = m.copy()
    for _ in range(lado):
        e &= ~_viz(~e)
    return e


def pedacos(q):
    """O mapa de pedaços: 0 vazio, -1 solto (pequeno), 1.. os grandes, do maior ao menor. Pedaços ligados só por uma ponte
    de um ou dois pixels saem separados."""
    op = q[..., 3] > 0
    total = op.sum()
    pequeno = max(9, round(0.006 * total))
    lab, tam = G.components(op)
    out = np.zeros(op.shape, int)
    grandes = []
    for i in range(1, len(tam)):
        m = lab == i
        if tam[i] <= pequeno:
            out[m] = -1
            continue
        sem = _abre(m, 1)
        ls, ts = G.components(sem)
        bons = [j for j in range(1, len(ts)) if ts[j] >= max(8, 0.02 * total)]
        if len(bons) < 2:
            grandes.append(m)
            continue
        # cresce cada semente de volta pelo pedaço, uma camada por vez
        r = np.zeros(op.shape, int)
        for n, j in enumerate(bons, 1):
            r[ls == j] = n
        while True:
            falta = m & (r == 0)
            if not falta.any():
                break
            novo = r.copy()
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                s = np.roll(r, (dy, dx), (0, 1))
                novo = np.where((novo == 0) & falta & (s > 0), s, novo)
            if (novo == r).all():
                break
            r = novo
        grandes += [r == n for n in range(1, len(bons) + 1)]
    for n, m in enumerate(sorted(grandes, key=lambda m: -m.sum()), 1):
        out[m] = n
    return out


def desenhos(q):
    """Quantos desenhos separados há: numa imagem só, as partes ficam umas dentro das outras; numa folha, lado a lado."""
    lab, tam = comp8(q[..., 3] > 0)
    grandes = [i for i in range(1, len(tam)) if tam[i] > 0.35 * max(tam)]
    cx = []
    for i in grandes:
        ys, xs = np.nonzero(lab == i)
        cx.append((xs.min(), ys.min(), xs.max(), ys.max()))
    soltos = 0
    for i, a in enumerate(cx):
        if all(j == i or a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1] for j, b in enumerate(cx)):
            soltos += 1
    return max(1, soltos)


# ---------------------------------------------------------------- achar as partes de um corpo com núcleo
def circulo(xs, ys):
    """Círculo de menor erro por pontos: (cx, cy, r)."""
    a = np.stack([xs, ys, np.ones(len(xs))], 1)
    s, *_ = np.linalg.lstsq(a, -(xs ** 2 + ys ** 2), rcond=None)
    cx, cy = -s[0] / 2, -s[1] / 2
    return float(cx), float(cy), float(math.sqrt(max(1.0, cx * cx + cy * cy - s[2])))


def acha_nucleo(q):
    """O núcleo escuro: (cx, cy, r, máscara), ou None. O disco costuma cobrir a parte de baixo, então o círculo sai da borda de cima."""
    op = q[..., 3] > 0
    L = q[..., :3] @ PESO
    m = _abre(op & (L < 42), 1)
    lab, tam = G.components(m)
    if len(tam) < 2 or max(tam) < 0.02 * op.sum():
        return None
    m = lab == int(np.argmax(tam))
    m = (m | (_viz(m) & op & (L < 42)))
    ys, xs = np.nonzero(m)
    w = xs.max() - xs.min() + 1
    if m.sum() < 0.3 * w * (ys.max() - ys.min() + 1):
        return None
    lado = m & _viz(~m)
    by, bx = np.nonzero(lado & (np.arange(m.shape[0])[:, None] <= ys.mean()))
    cx, cy, r = circulo(bx + 0.5, by + 0.5) if len(bx) >= 6 else (xs.mean() + 0.5, ys.mean() + 0.5, w / 2)
    if not 0.4 * w < r < 0.75 * w or abs(cx - xs.mean() - 0.5) > 0.2 * w:
        cx, cy, r = xs.mean() + 0.5, ys.mean() + 0.5, w / 2
    return cx, cy, r + 0.5, m


def acha_orbita(q, m, cx, cy):
    """A elipse de um disco em volta do centro: (rx, ry, inclinação em graus)."""
    ys, xs = np.nonzero(m)
    X, Y = xs + 0.5 - cx, ys + 0.5 - cy
    d = np.hypot(X, Y)
    longe = d > np.percentile(d, 55)                    # a inclinação vem das pontas
    c = np.cov(np.stack([X[longe], Y[longe]]))
    val, vec = np.linalg.eigh(c)
    a = math.degrees(math.atan2(vec[1, 1], vec[0, 1]))
    a = (a + 90) % 180 - 90
    r = math.radians(a)
    u, v = X * math.cos(r) + Y * math.sin(r), -X * math.sin(r) + Y * math.cos(r)
    rx = float(np.percentile(np.abs(u), 99.3))
    ry = float(np.percentile(v[v > 0], 97)) if (v > 0).any() else float(np.percentile(np.abs(v), 97))
    return rx, max(ry, 0.12 * rx), a


# ---------------------------------------------------------------- 'onde'
SELETORES = "ligado pedacos soltas elipse fora luz matiz acima abaixo esquerda direita poligono fora_poligono resto".split()


def _na_elipse(shape, e):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    cx, cy, rx, ry = e[:4]
    a = math.radians(e[4] if len(e) > 4 else 0)
    X, Y = xx + 0.5 - cx, yy + 0.5 - cy
    u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
    return (u / rx) ** 2 + (v / ry) ** 2 <= 1


def seleciona(q, mapa, onde, livre):
    """A máscara de uma parte: todas as condições de 'onde' juntas, sobre o que nenhuma parte anterior pegou."""
    m = livre.copy()
    L = q[..., :3] @ PESO
    H = C.matiz(q[..., :3])[0]
    yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]]
    for k, v in onde.items():
        if k == "ligado":
            continue
        if k not in SELETORES:
            raise SystemExit(f"onde: '{k}' não existe: {', '.join(SELETORES)}")
        if k == "pedacos":
            m &= np.isin(mapa, v)
        elif k == "soltas" and v:
            m &= mapa == -1
        elif k == "elipse":
            m &= _na_elipse(m.shape, v)
        elif k == "fora":
            m &= ~_na_elipse(m.shape, v)
        elif k == "luz":
            m &= (L >= v[0]) & (L <= v[1])
        elif k == "matiz":
            a, b = v[0] % 360, v[1] % 360
            m &= ((H >= a) & (H <= b)) if a <= b else ((H >= a) | (H <= b))
        elif k == "acima":
            m &= yy < v
        elif k == "abaixo":
            m &= yy >= v
        elif k == "esquerda":
            m &= xx < v
        elif k == "direita":
            m &= xx >= v
        elif k in ("poligono", "fora_poligono"):
            im = Image.new("1", (m.shape[1], m.shape[0]))
            ImageDraw.Draw(im).polygon([tuple(p) for p in v], fill=1, outline=1)
            m &= np.asarray(im) if k == "poligono" else ~np.asarray(im)
    if "ligado" in onde:
        x, y = onde["ligado"]
        lab, _ = G.components(m)
        i = lab[min(m.shape[0] - 1, int(y)), min(m.shape[1] - 1, int(x))]
        if not i:
            raise SystemExit(f"onde.ligado: {x},{y} não cai dentro do que as outras condições escolheram")
        m = lab == i
    return m


def separa(q, mapa, partes):
    """{nome: máscara}. Quem escolhe primeiro: 'vez' menor; empate, a ordem da lista. 'resto' fica por último."""
    livre = q[..., 3] > 0
    out = {}
    for p in sorted(partes, key=lambda p: (bool((p.get("onde") or {}).get("resto")), p.get("vez", 5))):
        m = seleciona(q, mapa, p["onde"], livre) if p.get("onde") else np.zeros(livre.shape, bool)
        out[p["nome"]] = m
        livre &= ~m
    return {p["nome"]: out[p["nome"]] for p in partes}, livre


def acha_trilhos(q, corpo, c, r, esp, rx, ry, inc, n=32):
    """A escada do 'flui' para o que gira em volta do núcleo, com arco e disco numa parte só, mesmo com tudo encostado. Olha raio a
    raio a partir do centro: por dentro começa depois do aro (ou onde o disco cobre o núcleo); por fora vai até o fim do desenho, e
    embaixo só até a borda da frente do disco, medida onde o núcleo reaparece. Devolve os degraus e o y dessa borda."""
    cx, cy = c
    op, L = q[..., 3] > 0, q[..., :3] @ PESO
    h, w = op.shape
    preto = op & (L <= 42)
    d = np.arange(0.0, float(np.hypot(h, w)), 0.5)

    def raio(t):
        x, y = (cx + d * math.cos(t)).astype(int), (cy + d * math.sin(t)).astype(int)
        ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        x, y = x.clip(0, w - 1), y.clip(0, h - 1)
        return ok & preto[y, x], ok & corpo[y, x]
    # a frente do disco: em cada coluna sob o centro, onde o preto do núcleo acaba e onde volta
    frentes = []
    for x in range(int(cx - 0.45 * r), int(cx + 0.45 * r) + 1):
        col = preto[int(cy):min(h, int(cy + 1.05 * r)), x] if 0 <= x < w else np.zeros(0, bool)
        k = np.nonzero(~col)[0]
        if len(k) and k[0] > 0:
            v = np.nonzero(col[k[0]:])[0]
            if len(v) and v[0] >= 3:
                frentes.append(k[0] + v[0])
    frente = float(np.median(frentes)) if len(frentes) >= 5 else ry
    a = math.radians(inc)
    esc = []
    for i in range(n):
        g = -math.pi / 2 - i / n * 2 * math.pi                    # do alto para a esquerda, por baixo e de volta
        t = math.atan2(0.62 * math.sin(g), math.cos(g))              # mais degraus nas pontas do disco
        pr, co = raio(t)
        k = int(np.argmin(pr)) if pr[0] else 0
        rb = d[k]
        coberto = math.sin(t) > 0 and rb < 0.95 * r
        di = rb if coberto else r + esp + 0.5
        dep = np.nonzero(co & (d >= di))[0]
        if not len(dep):
            continue
        di, do = d[dep[0]], d[dep[-1]] + 0.5
        # a elipse da frente, com a altura medida
        u, v = math.cos(t) * math.cos(a) + math.sin(t) * math.sin(a), -math.cos(t) * math.sin(a) + math.sin(t) * math.cos(a)
        if v > 0:
            do = min(do, 1 / math.hypot(u / (rx + 1.5), v / frente))
        do = max(do, di + 2)
        esc.append([cx + di * math.cos(t), cy + di * math.sin(t), cx + do * math.cos(t), cy + do * math.sin(t)])
    return esc, cy + frente


def propoe(q, mapa, partes):
    """Preenche 'onde' de cada parte pelo papel dela. Um núcleo escuro organiza o resto em volta; sem núcleo, os pedaços
    grandes vão para as partes na ordem, e as soltas para as soltas. Devolve o que ficou por conferir."""
    papeis = {p.get("papel"): p for p in partes}
    aviso = []
    op = q[..., 3] > 0
    L = q[..., :3] @ PESO
    if "nucleo" in papeis:
        n = acha_nucleo(q)
        if n is None:
            return ["não achei um núcleo escuro: escreva 'onde' à mão, olhando o mapa"]
        cx, cy, r, mn = n
        r = round(r, 1)
        c0 = [round(cx, 1), round(cy, 1)]
        yy, xx = np.mgrid[0:op.shape[0], 0:op.shape[1]]
        X, Y = xx + 0.5 - cx, yy + 0.5 - cy
        rc = np.hypot(X, Y)
        papeis["nucleo"]["onde"] = {"elipse": c0 + [round(r + 0.8, 1)] * 2, "luz": [0, 42], "ligado": c0}
        papeis["nucleo"]["vez"] = 1
        papeis["nucleo"]["circulo"] = c0 + [r]
        # a grossura do aro: até onde, no alto, a luz continua sem vão
        topo = (Y < -0.35 * r) & (rc > r - 0.5)
        esp = 0
        for e in np.arange(0.5, r * 0.5, 0.5):
            faixa = topo & (rc >= r + e - 0.5) & (rc < r + e + 0.5)
            if faixa.sum() and (op & faixa & (L > 120)).sum() / faixa.sum() < 0.45:
                break
            esp = e
        esp = min(max(esp, 1.0), 0.35 * r)
        if "aro" in papeis:
            papeis["aro"]["onde"] = {"elipse": c0 + [round(float(r + esp + 0.6), 1)] * 2, "acima": int(cy + 0.35 * r)}
            papeis["aro"]["vez"] = 2
        dentro = rc <= r + esp + 0.6
        corpo = op & (mapa > 0) & ~dentro
        # o disco: o que chega mais longe para os lados; o arco e o anel ficam perto do núcleo, em cima e embaixo
        longe = corpo & (np.abs(X) > 1.35 * r)
        if longe.sum() < 12:
            longe = corpo
        rx, ry, inc = acha_orbita(q, longe, cx, cy)
        a = math.radians(inc)
        v = -X * math.sin(a) + Y * math.cos(a)
        ry = min(ry, 0.62 * rx)
        el = c0 + [round(rx + 2, 1), round(ry + 1.5, 1), round(inc, 1)]
        na = _na_elipse(op.shape, el)
        maior = 1
        if "aro" in papeis:
            # o disco cobre a parte de baixo do aro, e a divisa tem a inclinação dele
            ux, uy, g = math.cos(a), math.sin(a), 3 * r
            q0 = (cx - uy * 0.22 * r, cy + ux * 0.22 * r)
            pol = [(q0[0] - ux * g, q0[1] - uy * g), (q0[0] + ux * g, q0[1] + uy * g), (q0[0] + ux * g + uy * g, q0[1] + uy * g - ux * g),
                   (q0[0] - ux * g + uy * g, q0[1] - uy * g - ux * g)]
            papeis["aro"]["onde"].pop("acima")
            papeis["aro"]["onde"]["poligono"] = [[round(float(x), 1), round(float(y), 1)] for x, y in pol]
        if "arco" in papeis:
            cima = corpo & (v < 0) & (mapa != maior) & (np.abs(X) < 2.4 * r)
            ids = [int(i) for i in np.unique(mapa[cima]) if i > 0 and (cima & (mapa == i)).sum() > 0.6 * (mapa == i).sum()]
            if ids:
                papeis["arco"]["onde"] = {"pedacos": ids}
            else:
                papeis["arco"]["onde"] = {"pedacos": [int(i) for i in np.unique(mapa[corpo]) if i > 0], "fora": c0 + [round(rx * 1.6, 1), round(max(0.62 * r, min(ry * 0.8, 0.8 * r)), 1), round(inc, 1)], "acima": int(cy),
                                          "elipse": c0 + [round(2.3 * r, 1)] * 2}
                aviso.append("o arco veio colado ao disco; confira a divisa no mapa")
        if "anel" in papeis:
            baixo = corpo & (v > 0) & (mapa != maior) & (np.abs(X) < 1.8 * r)
            ids = [int(i) for i in np.unique(mapa[baixo]) if i > 0 and (baixo & (mapa == i)).sum() > 0.6 * (mapa == i).sum()]
            if ids:
                papeis["anel"]["onde"] = {"pedacos": ids}
            else:
                papeis["anel"]["onde"] = {"elipse": c0 + [round(1.4 * r, 1)] * 2, "luz": [0, 42], "abaixo": int(cy + 0.3 * r)}
                aviso.append("o anel de baixo veio colado ao disco; ficou nele só o vão escuro")
        if "disco" in papeis and papeis["disco"].get("move") == "flui":
            tam = np.bincount(mapa.ravel().clip(0))
            ids = [i for i in range(1, len(tam)) if tam[i] >= 0.04 * op.sum()]
            esc, yf = acha_trilhos(q, np.isin(mapa, ids), (cx, cy), r, esp, rx, ry, inc)
            leva = lambda x, y, k: [round(cx + (x - cx) * (1 + k / max(1.0, math.hypot(x - cx, y - cy))), 1), round(cy + (y - cy) * (1 + k / max(1.0, math.hypot(x - cx, y - cy))), 1)]
            papeis["nucleo"]["onde"].pop("ligado")                    # o núcleo aparece de novo embaixo da frente do disco
            b = np.isin(mapa, ids) & (Y > yf - cy) & (np.abs(X) < 0.5 * r)
            ra = float(rc[b].max()) if b.any() else 1.3 * r
            # folga para fora, menos embaixo, onde a frente do disco encosta no anel
            fora = [[x, min(y, yf)] if y0 > cy and abs(x - cx) < ra + 1 else [x, y] for (_, _, x0, y0) in esc for x, y in [leva(x0, y0, 7)]]
            papeis["disco"].update(onde={"pedacos": ids, "poligono": fora, "fora_poligono": [leva(x, y, -1) for x, y, _, _ in esc]}, vez=2,
                                   trilhos=[[round(float(v), 1) for v in t] for t in esc])
            papeis["disco"].pop("elipse", None)
            if "aro" in papeis:
                papeis["aro"].update(onde={"elipse": c0 + [round(float(r + esp + 0.6), 1)] * 2}, vez=3)
                if papeis["aro"].get("move") == "flui":
                    papeis["aro"]["circulos"] = c0 + [r, round(float(r + esp + 0.6), 1)]
            if "anel" in papeis:
                papeis["anel"].update(onde={"resto": True}, circulos=c0 + [round(float(r + esp), 1), round(max(ra, r + esp + 1.5), 1)])
            aviso = ["arco e disco são uma parte só, com os trilhos achados na imagem; confira no mapa a divisa com o aro e o anel"]
        elif "disco" in papeis:
            papeis["disco"]["onde"] = {"resto": True}
            papeis["disco"]["elipse"] = c0 + [round(rx, 1), round(ry, 1), round(inc, 1)]
        if "soltas" in papeis:
            papeis["soltas"]["onde"] = {"soltas": True}
            if papeis["soltas"].get("move") == "orbita":
                papeis["soltas"]["elipse"] = c0 + [round(rx, 1), round(ry, 1), round(inc, 1)]
                if papeis.get("disco", {}).get("move") == "flui":
                    papeis["soltas"]["esconde"] = c0 + [round(ra, 1)] * 2
        return aviso
    if "soltas" in papeis:
        papeis["soltas"]["onde"] = {"soltas": True}
    outras = [p for p in partes if p.get("papel") != "soltas"]
    ids = [i for i in range(1, mapa.max() + 1)]
    for p in outras:
        p["onde"] = {"pedacos": [ids.pop(0)]} if ids and p is not outras[-1] else {"resto": True}
    if len(outras) > 1:
        aviso.append("sem núcleo, os pedaços foram para as partes por tamanho; confira cada uma no mapa")
    return aviso


# ---------------------------------------------------------------- figuras para olhar
CORES_MAPA = [(255, 150, 60), (70, 200, 240), (120, 230, 120), (250, 230, 120), (190, 130, 250), (240, 90, 110), (90, 150, 255), (200, 200, 200)]


def _simples(t):
    """Sem acento: a fonte que vem com o Pillow não tem todos."""
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))


def _fonte(t):
    from analise import fonte
    return fonte(t)


def mapa_figura(q, mapa, caminho):
    """A imagem e os pedaços numerados, com régua de coordenadas: é onde se lê um x,y para 'onde'."""
    h, w = mapa.shape
    z = max(3, min(14, 1500 // (2 * w)))
    a = np.where(q[..., 3:] > 0, q[..., :3], [20, 18, 30]).astype(np.uint8)
    b = np.zeros((h, w, 3), np.uint8) + np.array([20, 18, 30], np.uint8)
    for i in range(1, mapa.max() + 1):
        b[mapa == i] = CORES_MAPA[(i - 1) % len(CORES_MAPA)]
    b[mapa == -1] = (240, 80, 200)
    im = Image.new("RGB", (2 * w * z + 70, h * z + 30), (44, 42, 54))
    d = ImageDraw.Draw(im)
    f = _fonte(12)
    for k, fig in enumerate((a, b)):
        x0 = 28 + k * (w * z + 34)
        im.paste(Image.fromarray(fig).resize((w * z, h * z), Image.NEAREST), (x0, 22))
        for v in range(0, w, 10):
            d.line([(x0 + v * z, 22), (x0 + v * z, 22 + h * z)], fill=(74, 72, 88))
            d.text((x0 + v * z, 6), str(v), fill=(205, 200, 220), font=f)
        for v in range(0, h, 10):
            d.line([(x0, 22 + v * z), (x0 + w * z, 22 + v * z)], fill=(74, 72, 88))
            d.text((x0 - 24, 16 + v * z), str(v), fill=(205, 200, 220), font=f)
    x0 = 28 + w * z + 34
    for i in range(1, mapa.max() + 1):
        ys, xs = np.nonzero(mapa == i)
        j = np.hypot(xs - xs.mean(), ys - ys.mean()).argmin()
        d.text((x0 + xs[j] * z, 22 + ys[j] * z), str(i), fill=(10, 10, 14), font=_fonte(20), anchor="mm")
    im.save(caminho)


def partes_figura(q, masc, sobra, caminho):
    """Uma célula por parte, com o resto apagado."""
    h, w = sobra.shape
    z = max(2, min(8, 480 // w))
    cel = [("a imagem", q[..., 3] > 0)] + list(masc.items()) + ([("SEM PARTE", sobra)] if sobra.any() else [])
    col = min(3, len(cel))
    li = -(-len(cel) // col)
    im = Image.new("RGB", (col * (w * z + 8) + 8, li * (h * z + 30) + 6), (44, 42, 54))
    d = ImageDraw.Draw(im)
    op = q[..., 3:] > 0
    for k, (nome, m) in enumerate(cel):
        a = np.where(m[..., None], q[..., :3], np.where(op, [36, 33, 48], [20, 18, 30])).astype(np.uint8)
        a[m & (q[..., :3] @ PESO < 40)] = (74, 66, 104)             # o escuro precisa aparecer
        x, y = 8 + (k % col) * (w * z + 8), (k // col) * (h * z + 30)
        d.text((x + 2, y + 6), _simples(f"{nome} ({int(m.sum())} px)"), fill=(255, 120, 120) if nome == "SEM PARTE" else (235, 230, 245), font=_fonte(14))
        im.paste(Image.fromarray(a).resize((w * z, h * z), Image.NEAREST), (x, y + 26))
    im.save(caminho)
