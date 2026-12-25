"""O manequim com régua e a conta de blocos do pedido em 32, 48 e 64 px, tirados da folha de 4 poses aprovada.

Nesses tamanhos o site mistura dois tamanhos de pixel e muda a cabeça de um quadro para outro. O que resolveu, nos pedidos
ajustados à mão em 23/12/2026, foi um manequim em xadrez de 1 bloco, com o chapéu e os olhos do personagem no lugar e no
tamanho certos, e a conta de blocos de cada parte no texto. Aqui os dois saem da folha, sem edição à mão.

Só sai manequim: do personagem vêm a silhueta da cabeça, pintada de uma cor só, o lugar dos olhos e a altura do sapato.

Os bonecos da folha de 4 poses também saem daqui, com o mesmo xadrez e o sapato marcado, em todos os tamanhos. Eles são o
boneco padrão: carecas e sem nada do personagem, que nessa hora ainda não existe.
"""

import hashlib
import os
import re

import numpy as np
from PIL import Image

import cabeca as CB
import formats as F
import palette as PAL

VAZIO, CLARO, ESCURO, MEIO, LINHA, TOUCA, SAPATO_D, SAPATO_E = range(8)
CORES = {CLARO: F.SILVER, ESCURO: F.SLATE, MEIO: F.HEAD_GREY, LINHA: (18, 18, 22)}
XADREZ = {CLARO: 12, ESCURO: 12, MEIO: 12, TOUCA: 10}      # o sapato fica liso, como no pedido que deu certo
SAPATO_ALTO = {32: 3, 48: 4, 64: 5, 128: 8}
SAPATO_PADRAO = (61, 57, 69)            # o sapato do boneco das 4 poses: escuro e sem cor, para não virar cor da roupa
TOUCA_COR, SAPATO_COR = (206, 184, 120), (139, 90, 43)     # quando a folha não diz
OUTRAS_CORES = 40           # soma das diferenças de cor em que dois hexes da ficha ainda se confundem


# ------------------------------------------------------------------------------------------------ a folha no pixel dela
def nativa(path, grid):
    """A folha com 1 pixel por bloco: a mediana do centro de cada bloco, sem o fundo. grid: a grade em que ela foi pedida;
    se o site a desenhou em outra parecida (o cozy_48 pedido em 140x105 saiu em 128x96), vale a do desenho."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(int)
    H, W = a.shape[:2]
    from walk import pixel_rhythm
    p, clear = pixel_rhythm(a, 0.8 * W / grid[0], 1.25 * W / grid[0])
    gw = grid[0]
    if clear:
        near = int(round(W / p / 4.0)) * 4
        if abs(W / p - near) < 0.6:
            gw = near
    gh = int(round(gw * H / W))
    bx, by = W / gw, H / gh
    best = None
    for oy in (-0.3, -0.15, 0.0, 0.15, 0.3):               # onde o miolo dos blocos é mais liso
        for ox in (-0.3, -0.15, 0.0, 0.15, 0.3):
            xs = np.clip(((np.arange(gw) + 0.5 + ox) * bx).astype(int), 1, W - 2)
            ys = np.clip(((np.arange(gh) + 0.5 + oy) * by).astype(int), 1, H - 2)
            s = np.stack([a[ys + d][:, xs + e] for d in (-1, 0, 1) for e in (-1, 0, 1)])
            key = (round(float((s.max(0) - s.min(0)).mean()), 2), abs(ox) + abs(oy))
            if best is None or key < best[0]:
                best = (key, np.median(s, 0).astype(int))
    rgb = best[1]
    solid = ~((rgb[..., 0] - rgb[..., 1] > 90) & (rgb[..., 2] - rgb[..., 1] > 90))
    out = np.dstack([rgb, solid * 255]).astype(np.uint8)
    out[~solid] = 0
    return out


def _maior(m):
    """A maior mancha ligada da máscara."""
    lab, sizes = _manchas(m)
    return lab == int(np.argmax(sizes)) + 1 if sizes else np.zeros_like(m)


def _manchas(m, diag=True):
    lab, sizes = np.zeros(m.shape, int), []
    H, W = m.shape
    steps = [(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1) if (y or x) and (diag or not (y and x))]
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]:
            continue
        n, todo = 0, [(y, x)]
        lab[y, x] = len(sizes) + 1
        while todo:
            cy, cx = todo.pop()
            n += 1
            for dy, dx in steps:
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = len(sizes) + 1
                    todo.append((ny, nx))
        sizes.append(n)
    return lab, sizes


def _hexes(text):
    return [m.group(1) for m in re.finditer(r"#([0-9A-Fa-f]{6})", text or "")]


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])


# ------------------------------------------------------------------------------------------------ o que a pose mostra
class PoseDaFolha:
    """O que o manequim e a conta precisam de uma pose da folha. Tudo em blocos; o que não dá para ver fica None."""

    def __init__(self, low, d, sheet, cell):
        w = low.shape[1] // 4
        k = F.POSE_ORDER.index(d)
        f = low[:, k * w:(k + 1) * w]
        m = _maior(f[..., 3] > 0)
        ys, xs = np.nonzero(m)
        if not len(ys):
            raise SystemExit(f"a pose {F.POSE_NAME[d]} da folha está vazia")
        self.d, self.cell, self.f, self.m = d, cell, f, m
        self.rgb = f[..., :3].astype(int)
        self.top, self.sole = int(ys.min()), int(ys.max())
        self.height = self.sole - self.top + 1
        self.skin_hex = _rgb(_hexes(sheet.get("skin"))[0]) if _hexes(sheet.get("skin")) else None
        self.skin = self._skin()
        others = [_rgb(h) for k in ("hair", "outfit", "accent") for h in _hexes(sheet.get(k))]
        if self.skin_hex is not None:           # cabelo ruivo e couro têm tom parecido com o da pele
            own = np.abs(self.rgb - self.skin_hex).sum(2)
            for o in others:
                if np.abs(o - self.skin_hex).sum() > OUTRAS_CORES:
                    self.skin &= np.abs(self.rgb - o).sum(2) >= own
        self.eyes = None if d == "N" else self._eyes()
        self.face, self.chin = (None, None) if d == "N" else self._face()

    def _skin(self):
        near = np.zeros_like(self.m)
        if self.skin_hex is not None:
            near = self.m & (np.abs(self.rgb - self.skin_hex).sum(2) <= 110)
        head = np.zeros_like(self.m)
        head[self.top:self.top + int(self.height * 0.62)] = True
        if (near & head).sum() >= 8:
            # o tom que a folha usou, que pode não ser bem o da ficha, e a sombra dele
            cols, n = np.unique(self.rgb[near & head], axis=0, return_counts=True)
            near |= self.m & (np.abs(self.rgb - cols[n.argmax()]).sum(2) <= 120)
            return near
        return CB._skin(self.f, self.m & head, self.top + int(self.height * 0.2))

    def _eyes(self):
        """Os olhos, da esquerda para a direita: [(y0, y1, x0, x1)]. Dois de frente e na diagonal, um de lado."""
        want = 1 if self.d == "E" else 2
        lum = self.rgb @ np.array([0.299, 0.587, 0.114])
        low, high = self.top + int(self.height * 0.15), self.top + int(self.height * 0.6)
        tone = np.median(lum[self.skin]) if self.skin.any() else 160
        dark = self.m & ~self.skin & (lum < min(110, tone - 35))
        dark[:low] = dark[high:] = False
        lab, sizes = _manchas(dark, diag=False)
        spots, quase = [], []
        for i, n in enumerate(sizes, 1):
            ys, xs = np.nonzero(lab == i)
            a, b, c, e = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            if not (2 <= b - a <= max(3, self.cell // 14) and e - c <= max(1, self.cell // 14)):
                continue
            ring = np.zeros_like(dark)
            ring[a - 1:b + 1, c - 1:e + 1] = True
            ring &= lab != i
            side = self.skin[a:b, c - 1].mean(), self.skin[a:b, min(e, dark.shape[1] - 1)].mean()
            if self.skin[ring].mean() >= 0.4 and max(side) >= 0.5:
                spots.append((int(n), (int(a), int(b), int(c), int(e))))
            elif self.cell <= 48 and self.d == "S" and self.skin[ring].mean() >= 0.28 and max(side) >= 0.5:
                quase.append((int(n), (int(a), int(b), int(c), int(e))))        # o olho encostado na franja
        if len(spots) == 1 and quase:
            spots += quase
        if want == 1:
            right = [s for s in spots if s[1][2] >= np.nonzero(self.m)[1].mean()]
            return [max(right, key=lambda s: (s[0], s[1][2]))[1]] if right else None
        best = None
        for i, p in enumerate(spots):
            for q in spots[i + 1:]:
                u, v = sorted((p[1], q[1]), key=lambda t: t[2])
                if 1 <= v[2] - u[3] <= self.cell // 8 and abs(u[0] - v[0]) <= 2 and abs((u[1] - u[0]) - (v[1] - v[0])) <= 1:
                    key = (-abs(p[0] - q[0]), p[0] + q[0])
                    if best is None or key > best[0]:
                        best = (key, [u, v])
        if best:
            return best[1]
        # um olho com cor e brilho (64 px): a medida que a conferência da cabeça já usa
        head = self.m.copy()
        head[self.top + CB.NECK.get({32: "chibi_32", 48: "cozy_48", 64: "studio_64", 128: "heroic_128"}[self.cell]):] = False
        pair = CB._eyes(self.f, head)
        return [tuple(int(t) for t in e) for e in pair] if pair else None

    def _face(self):
        """O rosto (a mancha de pele dos olhos) e a linha do queixo."""
        area = self.skin.copy()
        area[self.top + int(self.height * 0.62):] = False
        if self.eyes:
            for a, b, c, e in self.eyes:
                area[a:b, c:e] = True
        lab, sizes = _manchas(area, diag=False)
        if not sizes:
            return None, None
        if self.eyes:
            a, b, c, e = self.eyes[0]
            i = int(lab[b - 1, c])
        else:
            i = int(np.argmax(sizes)) + 1
        face = lab == i
        width = np.array([(lambda x: x[-1] - x[0] + 1 if len(x) else 0)(np.nonzero(r)[0]) for r in face])
        start = self.eyes[0][1] - 1 if self.eyes else int(np.argmax(width))
        big = width[max(0, start - 3):start + 3].max()
        chin = start
        while chin + 1 < len(width) and width[chin + 1] >= max(2, 0.5 * big):
            chin += 1
        face[chin + 1:] = False
        for _ in range(4):                                      # boca, sobrancelha e sombra dentro do rosto
            q = np.pad(face, 1).astype(int)
            face |= (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) >= 3
        face &= self.m
        return face, chin

    # -------------------------------------------------------------------------------------------- a cabeça e o sapato
    def head(self, rows=None):
        """A silhueta da cabeça até o queixo, com cabelo e chapéu. rows: a altura dela, para as costas."""
        end = self.top + rows - 1 if rows else None if self.chin is None else self.chin + 1      # com a linha do queixo
        if end is None:
            return None
        h = self.m.copy()
        h[end + 1:] = False
        return _maior(h)

    def hair(self, head):
        """O cabelo comprido, que continua abaixo do queixo: as cores do alto da cabeça, ligadas a ela."""
        cap = CB_erode(head)
        if self.face is not None:
            cap &= ~cresce(cresce(self.face))
        cap[self.top + int(head.any(1).sum() * 0.6):] = False
        px = self.rgb[cap]
        if len(px) < 8:
            return head
        tones, n = np.unique(px // 16, axis=0, return_counts=True)
        near = np.zeros_like(self.m)
        for t in tones[n >= 0.05 * len(px)]:
            near |= self.m & (np.abs(self.rgb - px[(px // 16 == t).all(1)].mean(0)).sum(2) <= 36)
        near[self.top + int(self.height * 0.72):] = False       # calça ou sapato da mesma cor não é cabelo
        # as mechas têm riscos escuros no meio: vale onde a cor do cabelo é a maioria em volta; uma linha solta não é
        p = np.pad(near, 1).astype(int)
        around = sum(np.roll(np.roll(p, y, 0), x, 1) for y in (-1, 0, 1) for x in (-1, 0, 1))[1:-1, 1:-1]
        solid = self.m & (around >= 5)
        lab, _ = _manchas(solid | head)
        y, x = np.argwhere(head)[0]
        more = (lab == lab[y, x]) & self.m
        end = int(np.nonzero(head.any(1))[0][-1])
        return more if more[end + 3:].any() else head

    def tint(self, area, fallback, least=105, darker=True):
        """A cor que mais aparece na área, clareada até least para o xadrez aparecer sem virar uma parte escura. Uma cor que
        se confunde com os cinzas do boneco (cabelo preto ou branco) dá None: a cabeça fica cinza, só com a forma. Uma cor
        inventada ali não ajudou: na primeira geração com ela, em 24/12/2026, o site nem seguiu os manequins."""
        px = self.rgb[area]
        if len(px) < 4:
            return fallback
        lum = px @ np.array([0.299, 0.587, 0.114])
        if darker:
            px = px[lum > np.percentile(lum, 35)]
        cols, n = np.unique(px // 24, axis=0, return_counts=True)
        c = px[(px // 24 == cols[n.argmax()]).all(1)].mean(0)
        light = float(c @ np.array([0.299, 0.587, 0.114]))
        if light < least:
            c = c + (255 - c) * (least - light) / (255 - light)
        if darker and any(np.abs(c - np.array(g)).sum() < 60 for g in (F.SILVER, F.SLATE, F.HEAD_GREY)):
            return None
        return tuple(int(v) for v in c)

    def shoe(self, sheet):
        """(altura, cor) do sapato: a cor da sola para cima, enquanto ela continua. Sem um corte claro, a altura comum."""
        usual = SAPATO_ALTO[self.cell]
        inner = CB_erode(self.m)
        row = inner.copy()
        row[:self.sole - 2] = False
        if row.sum() < 2:
            return usual, SAPATO_COR
        col = np.median(self.rgb[row], 0)
        n = 0
        for y in range(self.sole - 1, self.sole - 2 * usual - 1, -1):
            r = inner[y]
            if not r.any() or (np.abs(self.rgb[y][r] - col).sum(1) <= 90).mean() < 0.5:
                break
            n += 1
        tall = min(max(n, usual), usual + 2) if n <= usual + 2 else usual       # calça da mesma cor: não há corte
        zone = inner.copy()
        zone[:self.sole - 2] = False
        return tall, self.tint(zone, SAPATO_COR, 60, False)


def CB_erode(m):
    p = np.pad(m, 1)
    return m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def cresce8(m):
    """A máscara com 1 bloco a mais em volta, cantos também: a cabeça e o contorno dela."""
    q = np.pad(m, 1)
    return np.any([np.roll(np.roll(q, y, 0), x, 1) for y in (-1, 0, 1) for x in (-1, 0, 1)], 0)[1:-1, 1:-1]


def cresce(m):
    p = np.pad(m, 1)
    return m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


# ------------------------------------------------------------------------------------------------ a conta de blocos
def _partes_da_ficha(sheet):
    """As peças que a ficha diz com nome e cor: [(nome, cor, dá para medir?)]. Não dá quando a cor se confunde com a da pele
    ou a de outra peça."""
    out = []
    for key in ("hair", "outfit", "accent"):
        text = sheet.get(key) or ""
        for m in re.finditer(r"([^,;:.()]+)\(\s*#([0-9A-Fa-f]{6})", text):
            c = _rgb(m.group(2))
            name = re.split(r"\b(?:and|with|over|under|by|on|in)\b", m.group(1))[-1].strip()
            if key == "accent":                 # "Green accent (#...): the hat band only."
                after = re.match(r"[^)]*\)\s*:\s*([^,;.()]+)", text[m.end():])
                name = re.split(r"\b(?:and|with|only)\b", after.group(1))[0].strip() if after else ""
            name = re.sub(r"^(?:(?:a|an|the|one|two|his|her|their|short|long|small)\s+)+", "", name)
            if any(np.abs(c - o).sum() < 12 for _, o in out):
                continue
            out.append((name, c))
    skin = [_rgb(h) for h in _hexes(sheet.get("skin"))[:1]]
    return [(name, c, bool(name) and all(np.abs(c - r).sum() > OUTRAS_CORES for r in skin + [o for j, (_, o) in enumerate(out) if j != i]))
            for i, (name, c) in enumerate(out)]


def chapeu(p, sheet, head):
    """O chapéu, quando ele é a maior parte da cabeça: (nome na ficha, os blocos dele, os blocos do cabelo que fica de fora).
    No pedido que deu certo em 32 px só o chapéu ia tingido; com o cabelo na mesma cor, o site pode aumentar o chapéu."""
    parts = _partes_da_ficha(sheet)
    own = [c for c in (_rgb(h) for h in _hexes(sheet.get("hair"))[:1])]
    if head is None or not own or len(parts) < 2:
        return None
    cap = CB_erode(head) if p.face is None else CB_erode(head) & ~p.face
    for a, b, c, e in p.eyes or ():
        cap[a:b, c:e] = False
    skin = [p.skin_hex] if p.skin_hex is not None else []      # a pele clara é parecida com palha
    cols = np.stack([c for _, c, _ in parts] + skin)
    dist = np.abs(p.rgb[:, :, None, :] - cols[None, None]).sum(3)
    who = np.where(cap & (dist.min(2) <= 130), dist.argmin(2), -1)
    who[p.skin] = -1
    i = int(np.bincount(who[who >= 0], minlength=len(cols)).argmax()) if (who >= 0).any() else 0
    hair = int(np.abs(cols - own[0]).sum(1).argmin())
    if i in (hair, len(parts)) or (who == i).sum() < 0.4 * cap.sum() or not (who == hair).any():
        return None
    hat = _maior(cap & ~p.skin & ~np.isin(who, (hair, len(parts))))      # com a fita e a sombra
    q = np.pad(hat, 1).astype(int)
    few = sum(np.roll(np.roll(q, y, 0), x, 1) for y in (-1, 0, 1) for x in (-1, 0, 1))[1:-1, 1:-1] <= 4
    under = np.zeros_like(cap)
    for x in range(cap.shape[1]):               # o chapéu desce do alto de cada coluna até o primeiro cabelo ou pele;
        on = True                               # a sombra da pele lembra a palha: um fio solto embaixo dele não conta
        for y in np.nonzero(cap[:, x])[0]:
            on = on and hat[y, x] and not (few[y, x] and cap[y - 1, x])
            under[y, x] = not on
    under &= cap
    hat = cap & ~under
    return (parts[i][0], hat, under) if under.sum() >= 3 and hat.any() else None


def conta(p, sheet):
    """As medidas da pose, em inglês, para a linha Count the blocks. As da ficha em "medidas" entram por cima."""
    box = lambda m: (int(np.ptp(np.nonzero(m)[1])) + 1, int(np.ptp(np.nonzero(m)[0])) + 1)
    out = {}
    head = p.head()
    if head is not None:
        w, h = box(head)
        out["whole head (hair and headwear included, from its top to the chin)"] = f"{w} wide and {h} tall"
    parts = _partes_da_ficha(sheet)
    cols = np.stack([c for _, c, _ in parts] + ([p.skin_hex] if p.skin_hex is not None else [])) if parts else None
    if cols is not None:
        dist = np.abs(p.rgb[:, :, None, :] - cols[None, None]).sum(3)
        who = np.where(p.m & (dist.min(2) <= 100), dist.argmin(2), -1)
        for i, (name, _, alone) in enumerate(parts):
            if not alone or re.search(r"\bhair\b|boot|shoe|sandal|sneaker|slipper|trouser|pants|leggings|stocking|sock", name):
                continue
            m = who == i
            if m.sum() < 6:
                continue
            big = _maior(m)
            if big.sum() >= max(6, 0.5 * m.sum()):          # em pedaços, a medida não diria nada
                w, h = box(big)
                col = big.sum(0)[big.any(0)]
                thick = int(np.median(col))             # uma faixa inclinada: vale a grossura, não a caixa em volta dela
                band = thick <= 3 and thick < h and w >= 4 * thick and (np.abs(col - thick) <= 1).mean() >= 0.8
                out[name] = f"{w} wide and {thick} thick" if band else f"{w} wide and {h} tall"
    if p.face is not None:
        rows = np.pad(p.face, 1).astype(int)     # a maior linha seguida: uma ponta solta de pele não alarga o rosto
        runs = [e - s for r in rows for s, e in zip(np.nonzero(np.diff(r) == 1)[0], np.nonzero(np.diff(r) == -1)[0])]
        out["face"] = f"{max(runs)} wide"
    if p.eyes:
        a, b, c, e = p.eyes[0]
        out["each eye" if len(p.eyes) == 2 else "the eye"] = f"{e - c} wide and {b - a} tall" + (", its white included" if e - c > 2 else "")
    out["each shoe"] = f"{p.shoe(sheet)[0]} tall"
    out.update(sheet.get("medidas") or {})
    return out


# ------------------------------------------------------------------------------------------------ o manequim do personagem
def _cabeca(q, cell):
    """A cabeça do manequim: a mancha cinza média do alto. Devolve (máscara com os olhos, topo, coluna do meio)."""
    ys = np.nonzero((q > 0).any(1))[0]
    top, h = int(ys[0]), int(ys[-1] - ys[0] + 1)
    g = q == MEIO
    g[top + int(h * 0.62):] = False
    lab, sizes = _manchas(g, diag=False)
    y0 = np.argwhere(g)[0]
    m = lab == lab[tuple(y0)]
    ys, xs = np.nonzero(m)
    for y in range(ys.min(), ys.max() + 1):                 # os olhos ficam dentro
        c = np.nonzero(m[y])[0]
        if len(c):
            m[y, c[0]:c[-1] + 1] = True
    return m, int(ys.min()), (xs.min() + xs.max()) / 2.0


def coroa(head, corte, boneco):
    """A cabeça do manequim com cabelo comprido: a do personagem do topo até a linha corte (a de baixo dos olhos), com o
    contorno do cabelo dele, e dali até o queixo fechada em curva, como a do boneco. O cabelo que cai no ombro fica de fora:
    recortado ali, ele virava um retalho. boneco: a máscara da cabeça do boneco parado."""
    out = head.copy()
    out[corte + 1:] = False
    cols, end = np.nonzero(head[corte])[0], int(np.nonzero(head.any(1))[0][-1])
    wide = boneco.sum(1)[boneco.any(1)]
    for i, w in enumerate(wide[len(wide) - (end - corte):]):
        inset = int(wide.max() - w) // 2
        out[corte + 1 + i, cols[0] + inset:cols[-1] + 1 - inset] = True
    return out


def _poe(o, m, y, x, v):
    """Pinta v nos pixels de m deslocados de (y, x), sem sair do quadro."""
    ys, xs = np.nonzero(m)
    ys, xs = ys + y, xs + x
    ok = (ys >= 0) & (ys < o.shape[0]) & (xs >= 0) & (xs < o.shape[1])
    o[ys[ok], xs[ok]] = v[np.nonzero(m)][ok] if isinstance(v, np.ndarray) else v


def _encaixe(p, idle):
    """Onde a figura da folha fica em cima do boneco parado: a mesma sola, e a coluna em que os corpos mais batem."""
    fig = idle > 0
    dy = int(np.nonzero(fig.any(1))[0][-1]) - p.sole
    ys, xs = np.nonzero(p.m)
    keep = ys >= p.top + int(p.height * 0.5)
    ys, xs = ys[keep] + dy, xs[keep]
    best = None
    mid = int(round(np.nonzero(fig)[1].mean() - np.nonzero(p.m)[1].mean()))
    for dx in range(mid - 5, mid + 6):
        ok = (ys >= 0) & (ys < fig.shape[0]) & (xs + dx >= 0) & (xs + dx < fig.shape[1])
        key = (-int(fig[ys[ok], xs[ok] + dx].sum()), abs(dx - mid))
        if best is None or key < best[0]:
            best = (key, dx)
    return dy, best[1]


def veste(frames, idle, p, sheet, head=None, hat=None):
    """Os quadros do manequim com a cabeça do tamanho e no lugar da do personagem e o sapato marcado.
    frames: os quadros da carta, em números (CLARO, ESCURO...); idle: o boneco parado dessa direção; p: a pose da folha;
    head: a silhueta da cabeça, ou None para ficar a do boneco; hat: o chapéu; com ele, a cabeça
    do boneco fica, lisa, e só o chapéu e os olhos entram por cima, como no pedido que deu certo em 32 px. Devolve [(quadro, chão à parte)]."""
    out = []
    tall = p.shoe(sheet)[0]
    if head is not None:
        dy, dx = _encaixe(p, idle)
        _, top0, mid0 = _cabeca(idle, p.cell)
        tone = np.zeros(head.shape, int)
        tone[head] = TOUCA
        if p.face is not None:
            tone[p.face & head] = MEIO
        tone[head & ~CB_erode(head)] = LINHA
        for a, b, c, e in p.eyes or ():
            tone[a:b, c:e] = LINHA
        if hat is not None:
            tone[~hat] = VAZIO
            eyes = np.zeros(head.shape, int)
            for a, b, c, e in p.eyes or ():
                eyes[a:b, c:e] = LINHA
    for q in frames:
        o = q.copy()
        if head is not None and hat is not None:
            old, top, mid = _cabeca(q, p.cell)
            y0, x0 = dy + top - top0, dx + int(np.floor(mid - mid0 + 0.5))
            if p.eyes:
                o[old] = MEIO
                _poe(o, eyes > 0, y0, x0, eyes)
            on = np.zeros(o.shape, int)
            _poe(on, hat, y0, x0, tone)
            skull = cresce8(old)
            for x in np.nonzero(skull.any(0))[0]:           # a cabeça do boneco só aparece embaixo do chapéu
                ys = np.nonzero(on[:, x])[0]
                if len(ys):
                    o[:ys[-1] + 1, x][skull[:ys[-1] + 1, x]] = VAZIO
            o[on > 0] = on[on > 0]
        elif head is not None:
            old, top, mid = _cabeca(q, p.cell)
            o[old] = VAZIO
            body = (o > 0) & (o != LINHA)
            o[(o == LINHA) & ~cresce(body)] = VAZIO
            o[cresce(body) & (o == VAZIO)] = LINHA
            _poe(o, head, dy + top - top0, dx + int(np.floor(mid - mid0 + 0.5)), tone)
        _sapatos(o, tall, p.cell)
        out.append(o)
    return out


def _sapatos(o, tall, cell, parado=False):
    """Marca o sapato de cada perna. parado: na folha de 4 poses, o pouco que aparece da perna de trás já é o pé."""
    ys = np.nonzero((o > 0).any(1))[0]
    low = int(ys[-1])
    span = low - int(ys[0])
    for tone, mark in ((CLARO, SAPATO_D), (ESCURO, SAPATO_E)):
        leg = o == tone
        leg[:low - int(span * 0.30)] = False
        lab, sizes = _manchas(leg, diag=False)
        if not sizes:
            continue
        bottom = int(np.nonzero(leg.any(1))[0][-1])
        i = int(lab[bottom][leg[bottom]][0])
        foot = lab == i
        foot[:bottom - tall + 1] = False
        if np.ptp(np.nonzero(foot)[1]) + 1 < (1 if parado else max(3, cell // 14)):        # só um pedaço de canela atrás da outra perna
            continue
        o[foot] = mark


def _perna_escondida(frames):
    """Em 32 e 48 px, na corrida em diagonal, o pé de trás some atrás da perna em três quadros, e o personagem parece ter uma perna só. Ele volta a
    aparecer, com a forma que o outro pé tem no mesmo momento da passada, um pouco mais perto do corpo."""
    out, small = [q.copy() for q in frames], frames[0].shape[0] == 32
    for k, perto in ((7, 1), (0, 1), (1, -1)) if small else ((7, 2), (0, 2), (1, 1)):           # os quadros em que o pé do lado escuro está atrás, e quanto ele chega ao corpo
        q, o, other = frames[k], out[k], frames[(k + 4) % 8]
        ys = np.nonzero((q > 0).any(1))[0]
        hip = ys[0] + int(round((ys[-1] - ys[0]) * 0.68))
        if not small and (q[hip:] == ESCURO).sum() >= 14:
            continue
        leg = (other == CLARO) & (np.mgrid[:q.shape[0], :q.shape[1]][0] >= hip)
        g, sizes = _manchas(leg, diag=False)
        if not sizes:
            continue
        foot = np.roll(g == 1 + int(np.argmax(sizes)), perto, 1)
        near = cresce(foot) & ~foot
        o[near & (o == VAZIO)] = LINHA
        free = foot & ((q == VAZIO) | (q == ESCURO) | (q == LINHA) & ~cresce((q == CLARO) | (q == MEIO)))
        o[free] = ESCURO
    return out


def _passada_de_lado(frames):
    """Em 64 px, na corrida de lado, os dois pés se tapam nos quadros 3 e 7, e o personagem parece ter uma perna só. O pé de trás volta a aparecer
    com a forma que o outro pé tem no mesmo momento da passada: no 3 ele está no ar, atrás; no 7, no chão, um pouco à frente."""
    out = [q.copy() for q in frames]
    row = np.mgrid[:frames[0].shape[0], :frames[0].shape[1]][0]
    for k, first, dy, dx in ((2, 49, -3, -5), (6, 53, -3, 4)):
        q, o, other = frames[k], out[k], frames[(k + 4) % 8]
        if k == 6:                              # a pontinha da sola que sobrava embaixo do outro pé
            o[(q == ESCURO) & (row >= first)] = VAZIO
            o[(o == LINHA) & (row >= first) & ~cresce8(o == CLARO)] = VAZIO
        g, sizes = _manchas((other == CLARO) & (row >= first), diag=False)
        foot = np.roll(g == 1 + int(np.argmax(sizes)), (dy, dx), (0, 1))
        free = foot & ((q == VAZIO) | (q == ESCURO) | (q == LINHA) & ~cresce((q == CLARO) | (q == MEIO)))
        o[cresce(foot) & ~foot & (o == VAZIO)] = LINHA
        o[free] = ESCURO
    return out


def _braco_solto(frames, cycle):
    """De frente e de costas, o braço claro e o tronco do boneco são uma mancha só, com pedaços de risco. O braço escuro é limpo, e o claro faz
    o mesmo que ele meia passada depois: a forma dele, espelhada, separa o braço claro do tronco com um contorno inteiro."""
    from vestir import Boneco
    out, cell = [q.copy() for q in frames], frames[0].shape[0]
    bs = [Boneco(q, cell) for q in frames]
    row, col = np.mgrid[:cell, :cell]
    for k, (q, b, o) in enumerate(zip(frames, bs, out)):
        g = bs[k if cycle == "idle" else (k + 4) % 8]
        ys, xs = np.nonzero(g.arms[ESCURO][0])
        if len(ys) < cell // 6:
            continue
        ys, xs = ys + b.top - g.top, np.rint(b.mid + g.mid - xs).astype(int)
        ok = (ys >= 0) & (ys < cell) & (xs >= 0) & (xs < cell)
        arm = np.zeros(q.shape, bool)
        arm[ys[ok], xs[ok]] = True
        arm &= (q > 0) & ~b.head
        if not arm.any() or (arm & (q == ESCURO)).any():
            continue
        side = (col < b.mid) == (xs.mean() < b.mid)
        inner = (q == LINHA) & side & ~b.head & (row > b.neck) & (row <= b.hip + 2) & ~cresce8((q == VAZIO) | (q == ESCURO))
        o[inner] = CLARO
        o[arm] = CLARO
        ring = cresce(arm) & ~arm & (o > 0) & ~b.head
        o[ring] = LINHA
    return out


def pinta(o, X, Y, touca, sapato, mais=None):
    """O quadro em cores, com o xadrez de 1 bloco. X, Y: a coluna e a linha de cada bloco na imagem inteira."""
    dark = tuple(int(v * 0.72) for v in sapato)
    cores = dict(CORES)
    cores.update({TOUCA: touca, SAPATO_D: sapato, SAPATO_E: dark})
    cores.update(mais or {})
    rgb = np.zeros(o.shape + (3,), int)
    rgb[:] = (255, 0, 255)
    sign = np.where((X + Y) % 2 == 0, 1, -1)
    for k, c in cores.items():
        m = o == k
        rgb[m] = np.clip(np.array(c) + (sign[m] * (XADREZ.get(k, 0) if k < 20 else 10))[:, None], 0, 250)
    return rgb.astype(np.uint8)


def altura_do_pe(o, frente):
    """Quantos blocos a sola do pé que passa fica acima da outra. frente: o pé no ar é o direito (quadro 7)?"""
    low = o.shape[0] * 6 // 10
    sole = {}
    for side, tones in (("d", (CLARO, SAPATO_D)), ("e", (ESCURO, SAPATO_E))):
        ys = np.nonzero(np.isin(o[low:], tones).any(1))[0]
        if not len(ys):
            return None
        sole[side] = int(ys[-1])
    n = sole["e"] - sole["d"] if frente else sole["d"] - sole["e"]
    return n if n > 0 else None


def alturas_da_cabeca(frames):
    """A frase da altura da cabeça nos quadros da imagem, pelos topos dos bonecos."""
    tops = [int(np.nonzero((f > 0).any(1))[0][0]) for f in frames]
    words = lambda ks: f"frame {ks[0]}" if len(ks) == 1 else "frames " + ", ".join(map(str, ks[:-1])) + f" and {ks[-1]}"
    levels = sorted(set(tops))
    if len(levels) == 1:
        return "the same in every frame"
    first = "highest in " + words([i + 1 for i, t in enumerate(tops) if t == levels[0]])
    rest = [f"{t - levels[0]} block{'s' if t - levels[0] > 1 else ''} lower in " + words([i + 1 for i, u in enumerate(tops) if u == t])
            for t in levels[1:]]
    return ", ".join([first] + rest)


def monta(arch, view, cycle, d, half, sheet, folha, out):
    """Monta a Imagem 2 do personagem em out e devolve o que o texto do pedido precisa dizer dela.
    folha: a folha de 4 poses aprovada; dela saem a cabeça, os olhos, o sapato e a conta de blocos."""
    f, v = F.fmt(arch), F.card_view(view, d)
    cell = f["cell"]
    low = nativa(folha, F.folha_grid(arch))
    frames = F.walk2_frames(arch, v, d) if cycle == "walk" and arch in F.LAYOUT else F.atlas_frames(arch, v, cycle, d)
    if F.fmt(arch)["cell"] in (32, 48) and cycle == "run" and d == "SE":
        frames = _perna_escondida(frames)
    if cell == 64 and cycle == "run" and d == "E" and v == "topdown4":
        frames = _passada_de_lado(frames)
    if d in ("S", "N"):
        frames = _braco_solto(frames, cycle)
    idle = F.atlas_frames(arch, v, "idle", d)[0]
    p = PoseDaFolha(low, F.POSE_FOR[d], sheet, cell)
    head, notes = None, []
    if d == "N":                                # de costas não há queixo: a altura da cabeça é a da pose de frente
        q = PoseDaFolha(low, "S", sheet, cell)
        head = p.head(q.chin + 1 - q.top + 1) if q.chin else None
    elif d != "NE":                             # no NE a folha não tem a pose: fica a cabeça do boneco
        head = p.head()
    if d == "NE":
        notes.append("NOTA: a folha não tem a pose do NE; a cabeça do manequim é a do boneco, sem a forma do cabelo")
    if head is not None:
        h, w = (int(np.ptp(np.nonzero(head)[i])) + 1 for i in (0, 1))
        if not (0.2 * p.height <= h <= 0.62 * p.height and w >= 0.12 * cell):
            head = None
    if head is None and d != "NE":
        notes.append("AVISO: CABEÇA: não achei o queixo na folha (a cor da pele na ficha bate com o desenho?); ficou a cabeça do boneco")
    if d in ("S", "SE", "E") and not p.eyes:
        notes.append('AVISO: OLHOS: não medidos na folha; diga na ficha, em "medidas", como {"each eye": "1 wide and 2 tall", '
                     '"gap between the eyes": "2"}')
    whole = p.hair(head) if head is not None else None
    hat = chapeu(p, sheet, head)
    edge = None
    if hat:                                     # o chapéu com o contorno
        edge = (cresce(hat[1]) & head & ~hat[2] & ~(p.face if p.face is not None else np.zeros_like(head))) | hat[1]
    # o cabelo comprido recortado em cima do ombro vira um retalho no manequim, e com a cabeça lisa do boneco o alto do cabelo mudava
    # de forma entre os quadros e piscava: entra só o alto dele, até os olhos, igual nos 8 quadros; o texto diz até onde ele desce
    below = lambda all_, up_to: int(np.nonzero(all_.any(1))[0][-1] - np.nonzero(up_to.any(1))[0][-1])
    down = below(whole, head) if whole is not None else 0
    if d == "N" and head is not None and not down:          # de costas uma mochila pode tapar a ponta do cabelo: vale o da frente
        down = below(q.hair(q.head()), q.head())
    shape, crown = head, None
    if down and not hat:
        r = q if d == "N" else p                # de costas, a linha dos olhos é a da pose de frente
        shape = None                            # sem os olhos não há onde cortar: fica a cabeça do boneco
        if r.eyes:
            first = int(np.nonzero(head.any(1))[0][0])
            cut = first + max(e[1] for e in r.eyes) - 1 - r.top
            shape = coroa(head, cut, _cabeca(idle, cell)[0])
            crown = int(np.ptp(np.nonzero(shape[:cut + 1])[1])) + 1, cut + 1 - first
    import vestir as V
    roupa = V.prepara(arch, view, low, sheet, d)
    if roupa and roupa.pec.eyes and not p.eyes:             # olho claro, com branco: a régua não o achava
        p.eyes = roupa.pec.eyes
        notes = [n for n in notes if not n.startswith("AVISO: OLHOS")]
    dressed = [roupa.veste(q) for q in frames] if roupa else veste(frames, idle, p, sheet, shape, edge)
    if head is not None:
        cap = hat[1] if hat else head & ~(p.face if p.face is not None else np.zeros_like(head))
        touca = p.tint(cap, TOUCA_COR)
    else:
        touca = TOUCA_COR
    if not roupa and (touca is None or crown):  # no cabelo comprido, só a forma
        for o in dressed:
            o[o == TOUCA] = MEIO
    shoe = p.shoe(sheet)
    F.lay_out(arch, dressed, half, lambda o, X, Y: pinta(o, X, Y, touca or TOUCA_COR, shoe[1], roupa.cores() if roupa else None)).save(out, compress_level=6)
    grade = np.mgrid[:cell, :cell]              # os 8 quadros soltos, para o GIF do movimento
    quadros = [np.dstack([pinta(q, grade[1], grade[0], touca or TOUCA_COR, shoe[1], roupa.cores() if roupa else None), (q > 0) * np.uint8(255)]) for q in dressed]
    ks = range(4, 8) if half == "h1" else range(4) if half == "h0" else range(8)
    size = None
    if head is not None:
        size = tuple(int(np.ptp(np.nonzero(head)[i])) + 1 for i in (1, 0))
    counts, over = conta(p, sheet), None
    if hat and touca is not None:               # o chapéu com o contorno, como a forma tingida do manequim
        over = (hat[0], *(int(np.ptp(np.nonzero(edge)[i])) + 1 for i in (1, 0)))
        counts = {k: v for k, v in counts.items() if not k.startswith("whole head")}
        if hat[0] in counts and hat[0] not in (sheet.get("medidas") or {}):
            counts[hat[0]] = f"{over[1]} wide and {over[2]} tall including the brim" if "brim" in hat[0] else f"{over[1]} wide and {over[2]} tall"
    rows = []                                   # onde começa a cabeça e onde pisa a sola mais baixa, em linhas da imagem
    for k in ks:
        ys = np.nonzero((dressed[k] > 0).any(1))[0] + F.place(arch, k)[0]
        rows.append((int(ys[0]) + 1, int(ys[-1]) + 1))
    if roupa and roupa.med["perna"] and "each shoe" not in (sheet.get("medidas") or {}):
        counts["each shoe"] = f"{roupa.med['perna'][0][1]} tall"
    return {"quadros": quadros, "veste": V.lista(roupa, d) if roupa else None, "lugar": rows, "tinta": head is not None and touca is not None and not (down and not hat), "altura": p.height, "conta": counts, "chapeu": over, "olhos": p.eyes, "cabeca": size,
            "comprido": down, "coroa": crown, "sapato": shoe[0],
            "pe": {k + 1: altura_do_pe(dressed[k], k == 6) for k in (2, 6) if k in ks} if cycle == "walk" else {},
            "alturas": alturas_da_cabeca([dressed[k] for k in ks]), "notas": notes, "folha": low.shape[1]}


# ------------------------------------------------------------------------------------------------ os bonecos da folha de 4 poses
def _cabeca_lisa(q, cell):
    """O boneco sem as pontas de 1 ou 2 blocos que a redução deixou em volta da cabeça, que o site poderia ler como orelha ou enfeite."""
    o, (old, _, _) = q.copy(), _cabeca(q, cell)
    new = old.copy()
    for side in (lambda m: m[::1], lambda m: m.T, lambda m: m[:, ::-1].T):       # em cima, à esquerda e à direita
        v = side(new)
        first = int(np.nonzero(v.any(1))[0][0])
        if v[first].sum() <= 2:
            v[first] = False
    o[old & ~new] = LINHA
    inside = np.pad((o > 0) & (o != LINHA), 1)
    fill = np.any([np.roll(np.roll(inside, y, 0), x, 1) for y in (-1, 0, 1) for x in (-1, 0, 1) if not (y and x)], 0)[1:-1, 1:-1]
    o[(o == LINHA) & cresce8(cresce8(old)) & ~fill & ~old] = VAZIO
    return o


def _sola(o, tone):
    """A perna do tom, só na parte de baixo do boneco, e a linha da sola dela."""
    ys = np.nonzero((o > 0).any(1))[0]
    leg = o == tone
    leg[:int(ys[-1] - np.ptp(ys) * 0.30)] = False
    return leg, int(np.nonzero(leg.any(1))[0][-1])


def _pe_na_linha(o, tone, linha, tall):
    """O boneco com a sola da perna desse tom na linha: a canela estica ou encolhe acima do sapato, e o resto não muda."""
    leg, sole = _sola(o, tone)
    move, cut = linha - sole, sole - tall + 1
    if not move:
        return o
    o = o.copy()
    foot = leg.copy()
    foot[:cut + min(move, 0)] = False                       # encolher come a canela, nunca o sapato
    shoe = leg.copy()
    shoe[:cut] = False
    new = np.zeros_like(leg)
    ys, xs = np.nonzero(shoe)
    new[ys + move, xs] = True
    for y in range(cut, cut + move):                        # esticar repete a linha de cima do sapato
        new[y] |= leg[cut - 1] if leg[cut - 1].any() else leg[cut]
    o[foot] = VAZIO
    other = (o > 0) & (o != LINHA) & (o != tone)
    o[new & ((o == VAZIO) | ((o == LINHA) & ~cresce(other)))] = tone
    fill = (o > 0) & (o != LINHA)
    near = cresce8(cresce8(foot | new))
    o[near & (o == LINHA) & ~cresce(fill)] = VAZIO
    o[near & (o == VAZIO) & cresce(fill)] = LINHA
    return o


def _pe_de_tras(o, tall, lift, ahead):
    """De perfil, parado: o sapato de trás é o da frente, lift blocos acima e ahead à frente, só no que aparece atrás dele; a
    canela de trás fica escondida pela da frente."""
    o = o.copy()
    back, _ = _sola(o, ESCURO)
    front, sole = _sola(o, CLARO)
    front[:sole - tall + 1] = False
    o[back] = VAZIO
    new = np.zeros_like(front)
    ys, xs = np.nonzero(front)
    new[ys - lift, xs + ahead] = True
    other = (o > 0) & (o != LINHA)
    o[new & ((o == VAZIO) | ((o == LINHA) & ~cresce(other)))] = ESCURO
    fill = (o > 0) & (o != LINHA)
    near = cresce8(cresce8(back | new))
    o[near & (o == LINHA) & ~cresce(fill)] = VAZIO
    o[near & (o == VAZIO) & cresce(fill)] = LINHA
    return o


def pes_da_pose(m, d):
    """Quantos blocos a sola do outro pé fica acima da mais baixa, na pose parada d da folha (m: a silhueta, 1 pixel por
    bloco). De frente e de costas, a metade que ficou mais alta; na diagonal e de lado, o pé de trás, à direita do da
    frente. None quando só um pé aparece."""
    f = _maior(m)
    ys, _ = np.nonzero(f)
    low = f[:int(ys.max()) + 1][-max(3, int((np.ptp(ys) + 1) * 0.12)):]
    cols = np.nonzero(low.any(0))[0]
    up = np.array([low.shape[0] - 1 - int(np.nonzero(low[:, x])[0][-1]) for x in cols])
    if d in ("S", "N"):
        half = (cols[0] + cols[-1]) / 2.0
        a, b = up[cols < half], up[cols > half]
        return int(abs(a.min() - b.min())) if len(a) and len(b) else None
    after = up[np.nonzero(up == 0)[0][-1] + 2:]             # a coluna logo depois é o canto da sola da frente
    return int(after.min()) if len(after) >= 2 else None


def _sola_reta(o, tone, linha):
    """O pé de trás da diagonal com a sola inteira na linha dele. Em 48 e 128 px só 2 blocos da ponta chegavam lá e o resto ficava 1 acima, e o site
    desenhava o pé 1 bloco mais alto (nos dois tamanhos); em 32 e 64 px, com a sola reta, ele acertou. A linha é a do contorno."""
    o = o.copy()
    leg, sole = _sola(o, tone)
    cols = [x for x in range(o.shape[1]) if leg[sole - 1:sole + 1, x].any()]
    if not cols:
        return o
    for x in cols[:-1] if len(cols) > 3 else cols:            # a ponta de fora continua redonda
        if o[sole, x] in (VAZIO, LINHA):
            o[sole, x] = tone
    fill = (o > 0) & (o != LINHA)
    near = cresce8(o == tone)
    o[near & (o == VAZIO) & cresce(fill)] = LINHA
    return o


def bonecos_da_folha(arch, view):
    """A imagem dos 4 bonecos parados (diagonal, frente, costas, lado), a mesma para todo personagem: o primeiro quadro do parado de
    cada direção (o diagonal do iso8 no top-down), no lugar que ele tem na carta, em xadrez de 1 bloco e com o sapato marcado.
    Os dois pés ficam no chão: de frente e de costas na mesma linha, e de lado e na diagonal o de trás só um pouco acima, pela câmera. O boneco do
    parado tem um pé mais alto que o outro, e o site desenhava o personagem com esse pé no ar. Fica no cache, ao lado das cartas."""
    f = F.fmt(arch)
    gw, gh = f["grid"]
    _, rows, cols = F.poses_layout(arch)
    half = f["layout"] == "halves"
    srcs = []
    for d in F.POSE_ORDER:
        v = view if view == "iso8" else F.card_view("topdown8", d)
        srcs.append(F.card(arch, v, "idle", d, "h0" if half else None))
    mark = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:8]
    out = os.path.join(F.card_dir(arch), "poses", f"bonecos_{arch}_{view}_{mark}.png")
    if os.path.exists(out):
        return out
    o = np.zeros((gh, gw), int)
    h, w = gh if half else gh // 2, gw // 4
    tall, floor = SAPATO_ALTO[f["cell"]], None
    for k, src in enumerate(srcs):
        a = np.asarray(Image.open(src).convert("RGB").resize((gw, gh), Image.NEAREST)).astype(int)[:h, :w]      # o quadro 1
        q = np.stack([np.abs(a - np.array(c)).sum(2) for c in F.CARD_COLORS]).argmin(0)
        q = _cabeca_lisa(q, f["cell"])
        floor = _sola(q, CLARO)[1] if floor is None else floor      # o chão é o do pé da frente na diagonal, a primeira pose
        d = F.POSE_ORDER[k]
        q = _pe_na_linha(q, CLARO, floor, tall)
        if d == "E":
            q = _pe_de_tras(q, tall, F.pe_de_tras(arch, d), min(4, max(2, round(f["cell"] / 21))))
        else:
            q = _pe_na_linha(q, ESCURO, floor - F.pe_de_tras(arch, d), tall)
            if d == "SE" and f["cell"] in (48, 128):
                q = _sola_reta(q, ESCURO, floor - F.pe_de_tras(arch, d))
        _sapatos(q, tall, f["cell"], parado=True)
        o[(gh - h) // 2:(gh - h) // 2 + h, k * w:(k + 1) * w] = q
    Y, X = np.mgrid[:gh, :gw]
    img = Image.fromarray(pinta(o, X, Y, TOUCA_COR, SAPATO_PADRAO))
    s = Image.open(srcs[0]).size[0] // gw
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + f".{os.getpid()}.png"
    img.resize((gw * s, gh * s), Image.NEAREST).save(tmp, compress_level=6)
    os.replace(tmp, out)
    return out
