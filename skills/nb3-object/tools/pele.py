"""O manequim de cada quadro vestido com o objeto que o usuário aprovou na folha.

O site muda o que o manequim não mostra: a chapa do fecho, as ferragens, a faixa do vaso. Aqui cada quadro da animação sai com essas partes no lugar, como
manchas de uma cor só em xadrez de 1 bloco (a régua do site): a parte parada é a mesma da folha, bloco a bloco, e a parte que se mexe leva as cores que a
folha tem naquele pedaço (a tampa que gira, a folha da porta, a face da moeda). Só o traço escuro entre as peças fica liso.

Só sai manequim: a sombra, o brilho e a textura não passam para cá; quem desenha é sempre o site.
"""

import math

import numpy as np

import manequins as M

VAZIO, LINHA, BRANCO, VAO = 0, 1, 2, 3
PRIMEIRA = 10                       # as cores da folha: 10, 12, 14... e o tom escuro delas (o avesso, a espessura) em 11, 13, 15...
COR_LINHA, COR_BRANCO = (18, 18, 22), (246, 246, 246)
XADREZ = 10
AVESSO = 0.62
LISO = 0.07                         # uma área menor que esta parte do objeto vai lisa: numa peça pequena o site copiou o xadrez
CLARO_MINIMO = 58                   # abaixo disto o xadrez de uma cor escura não aparece
ESCURO = 27                         # L* de um traço preto do desenho


def _viz(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def _beira(m):
    """Os blocos da máscara que encostam no vazio."""
    p = np.pad(~m, 1, constant_values=True)
    return m & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])


def _perto(onde, fontes):
    """Para cada ponto de onde (lista de y, x), o índice da fonte mais perto."""
    fy, fx = fontes
    y, x = onde
    out = np.zeros(len(y), int)
    for a in range(0, len(y), 4000):
        out[a:a + 4000] = ((y[a:a + 4000, None] - fy[None]) ** 2 + (x[a:a + 4000, None] - fx[None]) ** 2).argmin(1)
    return out


def _enche(lab, falta, tem):
    """Os pontos de falta ganham o rótulo do ponto de tem mais perto."""
    if not falta.any() or not tem.any():
        return
    fy, fx = np.nonzero(tem)
    y, x = np.nonzero(falta)
    i = _perto((y, x), (fy, fx))
    lab[y, x] = lab[fy[i], fx[i]]


def _manchas(lab):
    """As manchas de um mapa de rótulos (4 vizinhos), sem o vazio: [(rótulo, ys, xs)]."""
    seen = np.zeros(lab.shape, bool)
    H, W = lab.shape
    out = []
    for y0, x0 in zip(*np.nonzero(lab)):
        if seen[y0, x0]:
            continue
        v, todo, ps = lab[y0, x0], [(y0, x0)], []
        seen[y0, x0] = True
        while todo:
            y, x = todo.pop()
            ps.append((y, x))
            for a, b in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
                if 0 <= a < H and 0 <= b < W and not seen[a, b] and lab[a, b] == v:
                    seen[a, b] = True
                    todo.append((a, b))
        out.append((v, np.array([p[0] for p in ps]), np.array([p[1] for p in ps])))
    return out


def _sem_ciscos(lab, menor, livres=(), onde=None):
    """Tira as manchinhas: cada uma vira a cor vizinha mais comum. livres: rótulos que ficam mesmo pequenos."""
    H, W = lab.shape
    for v, ys, xs in sorted(_manchas(lab), key=lambda c: len(c[1])):
        if len(ys) > menor or v in livres or (onde is not None and not onde[ys, xs].all()):
            continue
        viz = {}
        for y, x in zip(ys, xs):
            for a, b in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
                if 0 <= a < H and 0 <= b < W and lab[a, b] not in (v, VAZIO, LINHA):
                    viz[int(lab[a, b])] = viz.get(int(lab[a, b]), 0) + 1
        if viz:
            lab[ys, xs] = max(viz, key=viz.get)


# ------------------------------------------------------------------------------------------------ as cores da folha
def lab_de(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def longe(a, b):
    """Quanto duas cores são de peças diferentes: a sombra da mesma cor muda a luz e perde um pouco da cor, mas o tom fica."""
    dl = 0.36 * (a[0] - b[0])
    ca, cb = math.hypot(a[1], a[2]), math.hypot(b[1], b[2])
    pouco, muito = (a, b) if a[0] < b[0] else (b, a)            # na sombra a cor cai junto com a luz: o que foge disso é outra cor (o dourado e o creme)
    cp, cm = math.hypot(pouco[1], pouco[2]), math.hypot(muito[1], muito[2])
    dc = max(0.42 * abs(ca - cb), 0.8 * abs(cp - cm * max(0.0, pouco[0]) / max(1.0, muito[0])) - 6)
    dh2 = max(0.0, (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 - (ca - cb) ** 2)
    return math.sqrt(dl * dl + dc * dc + dh2)


def junta_cores(px, tom=7.5, familia=16.0):
    """As cores lisas da folha, em dois níveis: os tons (tom) e as famílias, que juntam a luz e a sombra da mesma cor. px: n x 3.
    Devolve (cor de cada tom, família de cada tom, tom de cada px, com -1 no que não é cor de nenhum: a mistura do contorno; os
    tons de poucos blocos, que são um detalhe do desenho)."""
    from PIL import Image
    im = Image.fromarray(px[None].astype(np.uint8)).quantize(colors=40, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    idx = np.asarray(im)[0]
    grupos = []
    for v in np.unique(idx):
        m = idx == v
        grupos.append((lab_de(np.median(px[m], 0)), int(m.sum()), [len(grupos)]))

    def junta(gs, limite):
        gs = list(gs)
        while len(gs) > 1:
            d, i, j = min((longe(a[0], b[0]), i, j) for i, a in enumerate(gs) for j, b in enumerate(gs) if i < j)
            if d > limite:
                break
            a, b = gs[i], gs[j]
            n = a[1] + b[1]
            gs[i] = ((a[0] * a[1] + b[0] * b[1]) / n, n, a[2] + b[2])
            del gs[j]
        return sorted(gs, key=lambda g: -g[1])

    tons = junta(grupos, tom)
    fam = np.zeros(len(tons), int)
    for k, g in enumerate(junta([(t[0], t[1], [i]) for i, t in enumerate(tons)], familia)):
        fam[g[2]] = k
    lp = lab_de(px)
    dist = np.stack([[longe(p, t[0]) for t in tons] for p in lp])
    rot = dist.argmin(1)
    perto = dist.min(1)
    rot[(perto > 13) & (lp[:, 0] < 48)] = -1
    sobra = np.nonzero((perto > 13) & (lp[:, 0] >= 40) & (rot >= 0))[0]    # poucos blocos de uma cor só deles: a medalha da coleira, a cor do olho
    livres = []
    while len(sobra) >= 3:
        d = np.array([longe(lp[i], lp[j]) for i in sobra for j in sobra]).reshape(len(sobra), -1)
        i = int((d < 9).sum(1).argmax())
        turma = sobra[d[i] < 9]
        if len(turma) < 3:
            break
        rot[turma] = len(tons)
        fam = np.append(fam, fam.max() + 1)
        livres.append(len(tons))
        tons.append((lp[turma].mean(0), len(turma), []))
        sobra = np.array([j for j in sobra if j not in set(turma)], int)
    cores = []
    for k in range(len(tons)):
        m = rot == k
        if not m.any():
            cores.append(np.zeros(3))
            continue
        light = lp[m][:, 0]
        cores.append(np.median(px[m][light >= np.median(light)], 0))       # a cor na luz, e não na sombra
    return cores, fam, rot, livres


def para_xadrez(c):
    """A cor da peça, clareada se for escura demais para o xadrez aparecer."""
    c = np.asarray(c, float)
    m = float(c @ (0.299, 0.587, 0.114))
    if m < CLARO_MINIMO:
        c = c + (CLARO_MINIMO - m)
    return np.clip(c, 0, 238)


# ------------------------------------------------------------------------------------------------ o objeto aprovado
def linha_da_tampa(px):
    """Quantas linhas, de baixo para cima, são da frente do corpo de um baú: a linha mais escura, de lado a lado, perto do meio."""
    H, W = px.shape[:2]
    lum = np.where(px[..., 3] > 0, px[..., :3].astype(float) @ (.3, .59, .11), 255)
    q = [np.median(lum[y, max(1, W // 10):W - max(1, W // 10)]) for y in range(H)]
    ys = range(max(2, round(H * .3)), min(H - 2, round(H * .72)))
    y = min(ys, key=lambda k: q[k] + abs(k - H / 2) * .6)
    return H - 1 - y if q[y] < np.median(q) * .72 else None


class Pele:
    """px: o item como está na folha (RGBA, cortado rente, 1 pixel por bloco)."""

    def __init__(self, px, modelo, op):
        self.px, self.modelo, self.op, self.fecho_visto = px, modelo, dict(op), {}
        self.h, self.w = px.shape[:2]
        self._cores()
        if modelo == "bau":
            self.op.setdefault("corpo", linha_da_tampa(px) or round(self.h / 2))
            self.chapa = self.op.pop("chapa", None) or "tampa"              # o fecho sobe com a tampa e deixa um encaixe no corpo; "corpo": fica nele
            self.placa = self._placa()
            self._sem_placa()

    def _cores(self):
        f, m = self.px, self.px[..., 3] > 0
        lab3 = np.zeros(m.shape + (3,))
        lab3[m] = lab_de(f[..., :3][m])
        borda = lab_de(np.median(f[..., :3][_beira(m)], 0))
        L, cor, miolo = lab3[..., 0], np.hypot(lab3[..., 1], lab3[..., 2]), m & ~_beira(m)
        traco = m & (L < np.where(cor > 13, ESCURO - 6, ESCURO))
        for y, x in zip(*np.nonzero(m & ~traco & (L < 36))):
            traco[y, x] = longe(lab3[y, x], borda) < 10
        if borda[0] < 40:                                               # a beira escura da folha é contorno, seja qual for o tom
            traco |= _beira(m) & (L < borda[0] + 12)
        liso = m & ~traco
        lab = np.zeros(m.shape, int)
        cores, self.familia, rot, livres = junta_cores(f[..., :3][liso])
        lab[liso] = np.where(rot < 0, 0, PRIMEIRA + 2 * rot)
        traco |= liso & (lab == 0)
        self.livres = [PRIMEIRA + 2 * k for k in livres]
        self.origem = [np.asarray(c) for c in cores]
        self.cores = [para_xadrez(c) for c in cores]
        cheio = lab.copy()
        _enche(cheio, m & (cheio == 0), cheio > 0)
        self._sombra(cheio)
        _sem_ciscos(cheio, 1, self.livres)
        self.cor = cheio                                                # as cores, sem os traços
        v, n = np.unique(cheio[cheio > 0], return_counts=True)
        self.geral = int(v[n.argmax()])
        self.mapa = np.where(traco & miolo, LINHA, cheio)               # e com os traços de dentro
        self._sem_ponto()

    def _sem_ponto(self):
        for _, ys, xs in _manchas((self.mapa == LINHA).astype(int)):    # um ponto preto solto fora do metal é ruído; no metal é o buraco da chave
            if len(ys) < 2:
                self.mapa[ys, xs] = self.cor[ys, xs]
        for y in range(self.h):                                         # a linha de uma tábua: inteira ou nenhuma, e não um tracinho perdido
            li = self.mapa[y] == LINHA
            if li.sum() > .55 * self.w:
                continue
            x = 0
            while x < self.w:
                x1 = x
                while x1 < self.w and li[x1]:
                    x1 += 1
                if x1 - x >= 2 and 0 < y < self.h - 1:
                    meio = np.arange(x, x1)
                    so = meio[(self.mapa[y - 1, meio] != LINHA) & (self.mapa[y + 1, meio] != LINHA) & (self._fam(self.cor[y, meio]) == self._fam(self.geral))]
                    self.mapa[y, so] = self.cor[y, so]
                x = x1 + 1

    def _fam(self, c):
        t = np.append(self.familia, -1)
        c = np.asarray(c)
        return t[np.where(c >= PRIMEIRA, (c - PRIMEIRA) // 2, len(self.familia))]

    def _sombra(self, lab):
        """A sombra e o brilho de uma cor viram a cor; uma mancha cheia de outro tom fica."""
        soma = {}
        for v, n in zip(*np.unique(lab[lab > 0], return_counts=True)):
            soma.setdefault(self.familia[(v - PRIMEIRA) // 2], []).append((n, int(v)))
        geral = {f: max(ns)[1] for f, ns in soma.items()}
        for v, ys, xs in _manchas(lab):
            f = self.familia[(v - PRIMEIRA) // 2]
            if v == geral[f]:
                continue
            m = np.zeros(lab.shape, bool)
            m[ys, xs] = True
            miolo = int((m & ~_beira(m)).sum())
            if miolo < 2 or miolo < 0.12 * len(ys):
                lab[m] = geral[f]

    def moda(self, onde, menos=()):
        """A cor que mais aparece nesses blocos da folha."""
        c = self.cor[onde & (self.cor > 0)]
        c = c[~np.isin(self._fam(c), menos)]
        if not len(c):
            return None
        v, n = np.unique(c, return_counts=True)
        return int(v[n.argmax()])

    # ---- os 8 quadros
    def quadros(self):
        fs = [getattr(self, "_" + self.modelo)(k) for k in range(M.QUADROS)]
        a, c = zip(*fs)
        m = np.stack(a).max(0) > 0
        y, x = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        return [np.where(p[y[0]:y[-1] + 1, x[0]:x[-1] + 1] > 0, q[y[0]:y[-1] + 1, x[0]:x[-1] + 1], 0) for p, q in fs]

    def _pega(self, y, x, traco=True):
        """A cor da folha nesses blocos; fora do desenho, a do bloco mais perto."""
        src = self.mapa if traco else self.cor
        y, x = np.clip(np.asarray(y), 0, self.h - 1), np.clip(np.asarray(x), 0, self.w - 1)
        c = src[y, x]
        fora = c == 0
        if fora.any():
            fy, fx = np.nonzero(self.cor)
            i = _perto((y[fora], x[fora]), (fy, fx))
            c[fora] = self.cor[fy[i], fx[i]]
        return c

    def _materiais(self, faixa):
        """As famílias de cor de uma faixa de linhas dos dois lados do meio, sem as cantoneiras das pontas."""
        a, b = round(self.w * .15), round(self.w * .36)
        return {int(v) for v in np.unique(self._fam(np.concatenate([faixa[:, a:b].ravel(), faixa[:, self.w - b:self.w - a].ravel()])))}

    def _placa(self):
        """A chapa da fechadura de um baú, quando ela é uma peça só que passa por cima da junta da tampa: (y0, y1, x0, x1) com o contorno dela, ou None."""
        junta, perto = self.h - self.op["corpo"] - 1, max(3, round(self.h * .14))
        y0, y1 = max(0, junta - perto), min(self.h, junta + perto + 1)
        fora = self._materiais(self.cor[y0:y1])
        m = (self.cor > 0) & ~np.isin(self._fam(self.cor), list(fora))
        m[:, :round(self.w * .25)] = m[:, self.w - round(self.w * .25):] = False
        pecas = [(ys, xs) for _, ys, xs in _manchas(m.astype(int)) if ys.min() <= junta + 1 and ys.max() >= junta and abs(xs.mean() - (self.w - 1) / 2) < self.w * .15]
        if not pecas:
            return self._placa_do_metal(junta)
        ys, xs = max(pecas, key=lambda p: len(p[0]))
        a, b, c, d = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        if a >= junta or b <= junta + 1 or len(ys) < 6:                 # só na tampa ou só no corpo: cada parte já leva a sua
            return self._placa_do_metal(junta)
        traco = self.mapa == LINHA                                      # o contorno da chapa vai junto
        a -= int(a > 0 and traco[a - 1, c:d].mean() > .6)
        b += int(b < self.h and traco[b, c:d].mean() > .6)
        esq, dire = traco[a:b, c - 1].mean() > .6, traco[a:b, d].mean() > .6
        return a, b, c - int(esq), d + int(dire)

    def _placa_do_metal(self, junta):
        """A chapa ou o cadeado da mesma cor das ferragens: no meio do baú, o que é diferente do que a mesma linha tem logo ao lado."""
        a, b = round(self.w * .28), round(self.w * .36)
        lab = lab_de(self.px[..., :3])
        y0, y1 = max(1, junta - round(self.h * .3)), min(self.h - 1, junta + round(self.h * .3) + 1)
        m = np.zeros((self.h, self.w), int)
        for y in range(y0, y1):
            lado = np.median(np.concatenate([lab[y, a:b], lab[y, self.w - b:self.w - a]]), 0)
            for x in range(b, self.w - b):
                m[y, x] = np.linalg.norm(lab[y, x] - lado) > 14
        cheias = [y for y in range(y0, y1) if m[y].sum() >= 3]
        meio = [y for y in (junta, junta - 1, junta + 1) if y in cheias]
        if not meio:
            return None
        a = b = meio[0]                                                 # uma linha igual à do lado, no meio da peça, não corta a peça
        while a - 1 in cheias or a - 2 in cheias:
            a -= 1
        while b + 1 in cheias or b + 2 in cheias:
            b += 1
        xs = np.flatnonzero(m[a:b + 1].sum(0) >= max(2, .34 * (b + 1 - a)))
        if a >= junta or b <= junta or b + 1 - a < 4 or len(xs) < 3 or xs[-1] + 1 - xs[0] > .36 * self.w:
            return None
        return a, b + 1, int(xs[0]), int(xs[-1]) + 1

    def _sem_placa(self):
        """O baú por baixo da chapa: cada linha da tampa, e a do corpo quando a chapa sobe com a tampa, segue com a cor que tem ao lado dela. No corpo
        fica o encaixe: uma chapinha da mesma cor e da mesma largura, encostada na borda de cima."""
        self.tampa_mapa, self.tampa_cor, self.corpo_mapa = self.mapa, self.cor, self.mapa
        if not self.placa:
            return
        y0, y1, x0, x1 = self.placa
        self.tampa_mapa, self.tampa_cor = self.mapa.copy(), self.cor.copy()
        for t in (self.tampa_mapa, self.tampa_cor):
            t[y0:y1, x0:x1] = t[y0:y1, x0 - 1:x0]
        fundo = self.mapa[y0:y1, x0:x1] == self.tampa_mapa[y0:y1, x0:x1]    # o que não é chapa dentro do retângulo dela: o fundo que chega até a beira
        fora, novo = np.zeros(fundo.shape, bool), _beira(np.ones(fundo.shape, bool)) & fundo
        while (novo & ~fora).any():
            fora |= novo
            novo = _viz(fora) & fundo
        self.e_chapa = ~fora
        for m in (self.e_chapa, self.e_chapa.T):                        # e não tem furo: uma linha dela da cor da ferragem ao lado ainda é dela
            for li in m:
                q = np.flatnonzero(li)
                if len(q):
                    li[q[0]:q[-1] + 1] = True
        if self.chapa == "corpo":
            return
        self.corpo_mapa, borda = self.tampa_mapa.copy(), self.h - self.op["corpo"]
        dentro = self.cor[y0 + 1:y1 - 1, x0 + 1:x1 - 1]
        v, n = np.unique(dentro[(dentro > 0) & self.e_chapa[1:-1, 1:-1]], return_counts=True)
        self.cor_chapa = int(v[n.argmax()]) if len(v) else self.geral
        alto = max(1, min(round(self.h * .1), y1 - borda - 1))
        self.encaixe = (borda, borda + alto + 1, x0, x1)
        self.corpo_mapa[borda:borda + alto + 1, x0:x1] = LINHA
        self.corpo_mapa[borda:borda + alto, x0 + 1:x1 - 1] = self.cor_chapa
        if alto >= 3 and x1 - x0 >= 6:                                  # o buraco por onde o fecho prende
            self.corpo_mapa[borda + 1:borda + alto - 1, (x0 + x1 - 1) // 2:(x0 + x1) // 2 + 1] = LINHA

    def forro(self):
        """A cor do avesso da tampa: a do meio dela, e não a das ferragens dos lados."""
        meio = np.zeros((self.h, self.w), bool)
        meio[:self.h - self.op["corpo"] - 1, round(self.w * .36):self.w - round(self.w * .36)] = True
        c = self.tampa_cor[meio & (self.tampa_cor > 0)]
        v, n = np.unique(c, return_counts=True)
        return int(v[n.argmax()]) if len(v) else self.geral

    def _bau(self, k):
        onde = {}
        sobe = self.placa and self.chapa != "corpo"
        borda = self.h - (self.op.get("corpo") or round(self.h / 2))
        a = M.bau(k, self.w, self.h, onde=onde, quinas=False, placa=(borda - self.placa[0], self.placa[1] - borda) if sobe else None, **dict(self.op, fecho=False))
        H, W = a.shape
        parte, fila = onde["parte"], onde["fila"]
        c = np.zeros((H, W), int)
        y, x = np.nonzero(parte)
        p = parte[y, x]
        v = np.full(len(y), VAO)
        s = p == M.FIXO                                                 # a frente do corpo: a da folha, bloco a bloco
        guarda, self.mapa = self.mapa, self.corpo_mapa
        v[s] = self._pega(self.h - (H - y[s]), x[s])
        s = p == M.MOVE
        self.mapa = self.tampa_mapa
        v[s] = self._pega(self.h - 1 - fila[y[s], x[s]], x[s])
        self.mapa = guarda
        v[p == M.DENTRO] = self.forro() + 1
        c[y, x] = v
        s = np.isin(p, (M.FIXO, M.MOVE)) & (np.minimum(x, W - 1 - x) < W * .15)     # a silhueta é a da folha: as quinas e o que recua dos lados
        linha = np.clip(self.h - 1 - np.where(p == M.MOVE, fila[y, x], H - 1 - y), 0, self.h - 1)
        fora = s & (self.px[linha, x, 3] == 0)
        c[y[fora], x[fora]] = 0
        c[_beira(c > 0)] = LINHA
        if sobe:                                                        # o fecho inteiro gira com a tampa
            y0, y1, x0, x1 = self.placa
            linhas, alto = onde["placa"], y1 - y0
            if k == 0 or len(linhas) >= alto - 1:                       # de frente: inteira e sempre do mesmo tamanho
                y = H - self.h + y0 if k == 0 else max(0, int(round((min(linhas) + max(linhas) + 1 - alto) / 2)))
                c[y:y + alto, x0:x1] = np.where(self.e_chapa, self.mapa[y0:y1, x0:x1], c[y:y + alto, x0:x1])
                self.fecho_visto[k] = alto
            elif len(linhas) > alto * .55:                              # a tampa vira para trás: a mesma chapa, mais baixa
                for lin, q in linhas.items():
                    c[lin, x0:x1] = np.where(self.e_chapa[q], self.mapa[y0 + q, x0:x1], c[lin, x0:x1])
                self.fecho_visto[k] = len(linhas)
            elif linhas:                                                # em pé: só a espessura dela, uma aba na beira de cima
                n = 1 if self.h < 60 else 2
                y = min(linhas) + max(0, len(linhas) - n - 1) // 2
                c[y:y + n + 1, x0:x1] = LINHA
                c[y + 1:y + n + 1, x0 + 1:x1 - 1] = self.cor_chapa
                self.fecho_visto[k] = n
            a = np.where((c > 0) & (a == 0), M.MOVE, a)                 # o fecho pode passar da silhueta da tampa
        elif self.placa:                                                # a chapa inteira fica no corpo: a tampa se mexe por trás dela
            y0, y1, x0, x1 = self.placa
            c[H - self.h + y0:H - self.h + y1, x0:x1] = np.where(self.e_chapa, self.mapa[y0:y1, x0:x1], c[H - self.h + y0:H - self.h + y1, x0:x1])
        return a, c

    def _fogo(self, k):
        a = M.fogo(k, self.w, self.h, **self.op)
        chama = self.op.get("fogo_da")
        dy, dx = (4, 2) if chama is not None else (1, 0)
        if chama is None:
            chama = np.zeros((self.h, self.w), bool)
            chama[:self.op.get("chama") or max(4, int(round(self.h * .38)))] = True
            chama &= self.px[..., 3] > 0
        lum = [float(np.dot(c, (.3, .59, .11))) for c in self.origem]
        t, n = np.unique(self.cor[chama], return_counts=True)
        t = [int(v) for v, q in zip(t, n) if v and q >= max(2, .06 * n.sum())] or [self.geral]
        dentro = max(t, key=lambda v: lum[(v - PRIMEIRA) // 2])
        fora = [int(v) for v in np.unique(self.cor[chama & _beira(chama)]) if v]
        fora = max(fora, key=lambda v: int((self.cor[chama & _beira(chama)] == v).sum())) if fora else dentro
        if fora == dentro and len(t) > 1:
            fora = min(t, key=lambda v: lum[(v - PRIMEIRA) // 2])
        c = np.zeros(a.shape, int)
        y, x = np.nonzero(a == M.FIXO)
        guarda, self.cor = self.cor, np.where(chama, 0, self.cor)
        mapa, self.mapa = self.mapa, np.where(chama, 0, self.mapa)
        c[y, x] = self._pega(y - dy, x - dx)
        self.cor, self.mapa = guarda, mapa
        c[a == M.MOVE], c[a == M.CLARO], c[a == M.TRACO] = fora, dentro if dentro != fora else BRANCO, LINHA
        self.chama = (fora, dentro)
        return a, c

    def _porta(self, k):
        a = M.porta(k, self.w, self.h)
        w, h, b = self.w, self.h, max(2, round(self.w * 4 / 26))
        lw = w - 2 * b
        al = math.radians(M.FOLHA[k])
        larg, sobe = max(3, round(lw * math.cos(al))), lw * math.sin(al) * .3
        y, x = np.mgrid[:h, :w]
        c = np.where(a > 0, self._pega(y.ravel(), x.ravel()).reshape(h, w), 0)
        c[b:h, b:w - b] = VAO
        for i in range(larg):
            base = h - round(sobe * (i + 1) / larg)
            sx = b + min(lw - 1, int((i + .5) / larg * lw))
            linhas = np.arange(b, base)
            sy = b + ((linhas - b + .5) * (h - b) / (base - b)).astype(int)
            c[linhas, b + i] = self._pega(sy, np.full(len(sy), sx))
        c[a == M.TRACO] = LINHA
        return a, c

    def _marca(self):
        """O desenho da face da moeda, em duas cores: (onde está, a cor dele, a cor do campo), ou None se a face for lisa."""
        y, x = np.mgrid[:self.h, :self.w]
        q = np.hypot((x + .5 - self.w / 2) / (self.w / 2), (y + .5 - self.h / 2) / (self.h / 2))
        dela, campo = self.moda(q < .3), self.moda((q > .46) & (q < .66))
        if dela is None or campo is None or dela == campo:
            return None
        a, b = (lab_de(self.origem[(v - PRIMEIRA) // 2]) for v in (dela, campo))
        if longe(a, b) < 5:
            return None
        lab = lab_de(self.px[..., :3])
        perto = np.array([[longe(t, a) < longe(t, b) for t in fila] for fila in lab]) & (q < .66) & (self.px[..., 3] > 0)
        m = np.where(perto, PRIMEIRA, PRIMEIRA + 2)
        _sem_ciscos(m, 2)
        return m == PRIMEIRA, dela, campo

    def _moeda(self, k):
        a = M.moeda(k, self.w, self.h, **{q: v for q, v in self.op.items() if q == "marca"})
        z = M.moeda(0, self.w, self.h, **{q: v for q, v in self.op.items() if q == "marca"})
        campo = self.moda(z == M.MOVE) or self.geral
        c = np.zeros(a.shape, int)
        lum = lambda v: float(np.dot(self.origem[(v - PRIMEIRA) // 2], (.3, .59, .11)))
        for t in (M.MOVE, M.ARO, M.SULCO, M.LUZ, M.CLARO):
            c[a == t] = self.moda(z == t) or campo
        claras = [int(v) for v, n in zip(*np.unique(self.cor[self.cor > 0], return_counts=True)) if n >= 3]
        luz = max(claras, key=lum)
        c[a == M.LUZ] = luz if luz != c[a == M.ARO][:1].sum() else BRANCO
        c[a == M.DENTRO], c[a == M.TRACO] = campo + 1, LINHA
        marca = self._marca()
        al, rx, ry = math.pi * k / M.QUADROS, self.w / 2, self.h / 2      # a marca da face é a da folha, estreitada pelo giro
        cc = abs(math.cos(al))
        if marca is not None and cc > .05:
            mapa, dela, campo_ = marca
            e, lado = max(self.w, self.h) * 3 / 17 * abs(math.sin(al)), 1 if k <= 4 else -1
            meio = round((rx - lado * e / 2) * 2) / 2
            y, x = np.nonzero(np.isin(a, (M.MOVE, M.CLARO)))
            u, v = (x + .5 - meio) / (rx * cc), (y + .5 - ry) / ry
            s = np.hypot(u, v) < .66
            q = mapa[y[s], np.clip(np.floor(rx + u[s] * rx).astype(int), 0, self.w - 1)]
            c[y[s], x[s]] = np.where(q, dela, campo_)
            c[y[~s], x[~s]] = campo_
            _sem_ciscos(c, 1)
        return a, c

    def _brilho(self, k):
        a = M.brilho(k, self.w, self.h, **{q: v for q, v in self.op.items() if q == "forma"})
        c = np.zeros(a.shape, int)
        y, x = np.nonzero(a)
        c[y, x] = self._pega(y - 3, x)
        c[a == M.TRACO] = LINHA
        base = M.brilho(0, self.w, self.h, **{q: v for q, v in self.op.items() if q == "forma"})
        c[(a == M.CLARO) & (base != M.CLARO)] = BRANCO
        return a, c

    def _alavanca(self, k):
        a, z = M.alavanca(k, self.w, self.h), M.alavanca(0, self.w, self.h)
        dy, dx = z.shape[0] - self.h, (z.shape[1] - self.w) // 2
        y, x = np.mgrid[:self.h, :self.w]
        base = self.moda(y >= self.h * .78) or self.geral                # a base embaixo, a bola na ponta de cima, o cabo entre as duas
        bola = self.moda(y < self.h * .3, (int(self._fam(base)),)) or base
        cabo = self.moda((y > self.h * .2) & (y < self.h * .8), (int(self._fam(base)), int(self._fam(bola)))) or base
        movel = np.isin(self._fam(self.cor), [int(self._fam(v)) for v in (bola, cabo) if v != base])
        c = np.zeros(a.shape, int)
        c[a == M.MOVE], c[a == M.CLARO], c[a == M.TRACO] = cabo, bola, LINHA
        yy, xx = np.nonzero(a == M.FIXO)
        guarda, mapa = self.cor, self.mapa                               # a base é a da folha, sem o cabo que passa na frente dela
        self.cor = np.where(movel, 0, self.cor)
        self.mapa = np.where(self.cor > 0, self.mapa, 0)
        c[yy, xx] = self._pega(yy - dy, xx - dx)
        self.cor, self.mapa = guarda, mapa
        self.partes = (cabo, bola, base)
        return a, c

    # ---- as cores dos códigos
    def tinta(self, v):
        if v == LINHA:
            return np.array(COR_LINHA, float)
        if v == BRANCO:
            return np.array(COR_BRANCO, float)
        if v == VAO:
            return np.clip(self.origem[(self.geral - PRIMEIRA) // 2] * .26, 22, 60)
        c = self.cores[(v - PRIMEIRA) // 2]
        return c * (AVESSO if v % 2 else 1)

    def pinta(self, c, X, Y):
        """Os códigos em cores, com o xadrez de 1 bloco. X, Y: a coluna e a linha de cada bloco na imagem inteira."""
        o = np.zeros(c.shape + (3,))
        o[:] = (255, 0, 255)
        regua, areas = np.zeros(c.shape, int), _manchas(np.where(c >= PRIMEIRA, c, 0))
        for _, ys, xs in areas:
            if len(ys) >= LISO * (c > 0).sum() or len(ys) == max(len(t[1]) for t in areas):
                regua[ys, xs] = 1
        for v in np.unique(c[c > 0]):
            m = c == v
            o[m] = self.tinta(v)
            if v >= PRIMEIRA:
                o[m] += (np.where((X + Y) % 2 == 0, XADREZ, -XADREZ) * regua)[m][:, None]
        return np.where((c == 0)[..., None], (255, 0, 255), np.clip(o, 0, 250)).astype(np.uint8)

    # ---- o que o texto do pedido conta
    def fecho_na_tampa(self):
        """O fecho que sobe com a tampa: (linhas dele à vista em cada quadro, (altura, largura) do encaixe no corpo), ou None."""
        if not self.placa or self.chapa == "corpo":
            return None
        self.quadros()
        y0, y1, x0, x1 = self.encaixe
        return [self.fecho_visto.get(k, 0) for k in range(M.QUADROS)], (y1 - y0, x1 - x0)

    def friso(self):
        """Quantas linhas da beirada da tampa aparecem acima do avesso dela, nos quadros 7 e 8 de um baú, como os manequins mostram."""
        out = []
        for f in self.quadros()[6:8]:
            col = [int(v) for v in f[:, f.shape[1] // 4]]
            fim = next((i for i, v in enumerate(col) if v >= PRIMEIRA and v % 2), len(col))
            out.append(sum(v >= PRIMEIRA for v in col[:fim]))
        return tuple(out)

    def fecho(self):
        """A largura da peça de outra cor no meio da borda de baixo da tampa de um baú, ou 0 se não há nenhuma."""
        y = self.h - self.op["corpo"] - 1
        faixa = self.tampa_cor[max(0, y - max(2, round(self.h * .1))):y + 1]
        lado = self._materiais(faixa)
        meio = [x for x in range(self.w) if any(v and int(self._fam(v)) not in lado for v in faixa[:, x])]
        meio = [x for x in meio if abs(x - (self.w - 1) / 2) <= self.w * .2]
        return meio[-1] - meio[0] + 1 if len(meio) >= 2 else 0

    def tons(self, c):
        """O que cada parte colorida do manequim é, em inglês."""
        cor = lambda v: self.nome(v)[0]
        if self.modelo == "bau":
            return [f"the lower box, the same in every mannequin = the BODY of the {c}, which never moves; the colored part above it = the LID, which turns;",
                    f"the plain darker {cor(self.forro())} area = the INSIDE of the lid; almost black = the dark opening of the body."]
        if self.modelo == "fogo":
            self._fogo(0)
            return [f"the {cor(self.chama[0])} shape = the outer FLAME; the {cor(self.chama[1])} shape inside it = its bright core; everything else = the HOLDER, which never moves."]
        if self.modelo == "porta":
            return ["the outer border = the DOOR FRAME, which never moves; the colored shape inside it = the door PANEL, which turns; almost black = the dark doorway."]
        if self.modelo == "moeda":
            return [f"the round part = the FACE of the {c}, with its rim and its mark; the plain darker band at one side = the thin EDGE; the pale blocks at the UPPER LEFT = the one highlight."]
        if self.modelo == "brilho":
            return [f"the colored shape = the {c}, which never moves; pure white = the SPARKLE."]
        self._alavanca(0)
        return [f"the {cor(self.partes[2])} part at the bottom = the BASE, which never moves; the {cor(self.partes[0])} bar = the HANDLE; the {cor(self.partes[1])} ball = the KNOB."]

    def nome(self, v):
        """(nome em inglês, hex) de uma cor da folha."""
        rgb = self.origem[(v - PRIMEIRA) // 2]
        return nome_da_cor(rgb), "#%02X%02X%02X" % tuple(int(round(t)) for t in rgb)

    def fatos(self):
        """As áreas de cor do objeto parado: [(nome, hex, onde)], da maior para a menor."""
        out = []
        for v, n in sorted(zip(*np.unique(self.cor[self.cor > 0], return_counts=True)), key=lambda t: -t[1]):
            if n < 3:
                continue
            ys, xs = np.nonzero(self.cor == v)
            if v == self.geral:
                onde = "most of it"
            else:
                alto = [s for s, a, b in (("top", 0, 1 / 3), ("middle", 1 / 3, 2 / 3), ("bottom", 2 / 3, 1)) if ((ys >= a * self.h) & (ys < b * self.h)).mean() > .2]
                lados = [s for s, a, b in (("left", 0, 1 / 3), ("center", 1 / 3, 2 / 3), ("right", 2 / 3, 1)) if ((xs >= a * self.w) & (xs < b * self.w)).mean() > .2]
                junta = lambda q, tudo: tudo if len(q) == 3 else " and ".join(q)
                onde = f"{junta(alto, 'top to bottom')}, {junta(lados, 'left to right')}"
            out.append((*self.nome(int(v)), onde, int(v)))
        return out


def nome_da_cor(rgb):
    """O nome em inglês de uma cor, para o texto do pedido."""
    L, a, b = lab_de(np.asarray(rgb, float))
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360
    if C < 9:
        return "white" if L > 90 else "light grey" if L > 72 else "grey" if L > 42 else "near-black"
    if 66 <= h < 98 and 55 < L < 84 and C > 44:
        return "gold"
    if 45 <= h < 100 and L > 78 and C < 38:
        return "cream"
    if 45 <= h < 90 and L > 64 and C < 48:
        return "tan"
    if 30 <= h < 85 and L < 62 and C < 52:
        return "dark brown" if L < 33 else "brown"
    for fim, nome in ((18, "pink" if L > 60 else "crimson"), (47, "red" if L < 62 and C > 42 else "salmon"), (75, "orange"), (100, "yellow"), (125, "yellow-green"), (165, "green"),
                      (215, "teal"), (262, "blue"), (300, "blue" if L > 30 else "navy"), (335, "purple"), (361, "pink" if L > 60 else "crimson")):
        if h < fim:
            return nome
