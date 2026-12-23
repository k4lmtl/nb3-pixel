"""Conferência da cabeça entre os quadros de uma direção: mede e avisa, sem mudar nenhum pixel.

O site desenha a cabeça de novo em cada quadro, e às vezes um deles sai com o cabelo mais baixo, um olho fora do lugar ou
uma faixa mais fina. Aqui cada cabeça é comparada com a do quadro que mais se parece com todos (o modelo). O conserto é
um pedido ao Gemini, com o quadro e o que mudar (prompts.head_fix), nunca uma cópia por código.
"""

import numpy as np

NECK = {"chibi_32": 14, "cozy_48": 17, "studio_64": 22, "heroic_128": 23}   # linhas de cabeça, do topo do cabelo
DIFF = 60           # soma das diferenças de cor (0 a 765) a partir da qual um pixel mudou
HAIR = {32: 1, 48: 1, 64: 2, 128: 2}    # de quantos pixels para cima o topo do cabelo fora do lugar aparece
CHANGED = 18.0      # % da cabeça com outra cor ou outro contorno, a partir da qual o quadro destoa
SHARE = 0.03        # fração da cabeça que uma cor ocupa para contar como faixa, mecha ou adereço


def _patch(f, m, y, x, h, w):
    """O retângulo (y, x, h, w) do quadro, só com os pixels da máscara; o que sai do quadro fica vazio."""
    out = np.zeros((h, w, 4), int)
    H, W = m.shape
    y0, y1, x0, x1 = max(0, y), min(H, y + h), max(0, x), min(W, x + w)
    if y0 < y1 and x0 < x1:
        out[y0 - y:y1 - y, x0 - x:x1 - x] = np.where(m[y0:y1, x0:x1, None], f[y0:y1, x0:x1], 0)
    return out


def _differ(a, b):
    return ((a[..., 3] > 0) != (b[..., 3] > 0)) | (np.abs(a[..., :3] - b[..., :3]).sum(2) > DIFF)


def _box(m):
    ys, xs = np.nonzero(m)
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1


def _hair_top(m):
    """A primeira linha do cabelo com 3 pixels ou mais: um fio solto não conta."""
    rows = np.nonzero(m.sum(1) >= 3)[0]
    return int(rows[0]) if len(rows) else _box(m)[0]


def _fit(ref, f, m, y, x, reach=4):
    """O encaixe (dy, dx) em que o pedaço ref, que no modelo está em (y, x), mais bate com o quadro; e quantos pixels sobram."""
    h, w = ref.shape[:2]
    best = None
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            n = int(_differ(ref, _patch(f, m, y + dy, x + dx, h, w)).sum())
            key = (n, abs(dy) + abs(dx))
            if best is None or key < best[0]:
                best = (key, dy, dx)
    return best[1], best[2], best[0][0]


def _skin(f, m, y):
    """A pele: a cor quente que mais aparece da linha y para baixo, e as parecidas com ela."""
    rgb = f[..., :3].astype(int)
    warm = m & (rgb[..., 0] > 110) & (rgb[..., 0] >= rgb[..., 1]) & (rgb[..., 1] >= rgb[..., 2]) & (rgb[..., 0] - rgb[..., 2] > 25)
    warm[:y] = False
    if not warm.any():
        return np.zeros_like(m)
    cols, n = np.unique(rgb[warm], axis=0, return_counts=True)
    return m & (np.abs(rgb - cols[n.argmax()]).sum(2) <= 120)


def _spots(mask, skin, least):
    """As manchas da máscara cercadas de pele (a fração least da volta): [(pixels, (y0, y1, x0, x1))]."""
    seen, out = np.zeros_like(mask), []
    H, W = mask.shape
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        pts, k = [(y, x)], 0
        while k < len(pts):
            cy, cx = pts[k]
            k += 1
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    pts.append((ny, nx))
        p = np.array(pts)
        a, b, c, d = int(p[:, 0].min()), int(p[:, 0].max()) + 1, int(p[:, 1].min()), int(p[:, 1].max()) + 1
        ring = np.zeros_like(mask)
        ring[max(0, a - 1):b + 1, max(0, c - 1):d + 1] = True
        ring[p[:, 0], p[:, 1]] = False
        if b - a >= 2 and b - a <= 8 and d - c <= 8 and skin[ring].mean() >= least:
            out.append((len(pts), (a, b, c, d)))
    return out


def _eyes(f, m):
    """As caixas (y0, y1, x0, x1) dos dois olhos do modelo, da esquerda para a direita, ou None (costas, perfil, rosto
    coberto): duas manchas parecidas na mesma altura, cercadas de pele, na metade de baixo da cabeça. Um olho cujo cílio
    encosta no cabelo só aparece sem as cores do cabelo, na segunda tentativa."""
    y0, y1, x0, x1 = _box(m)
    low = y0 + int((y1 - y0) * 0.35)
    skin = _skin(f, m, low)
    rest = m & ~skin
    rest[:low] = False
    top = m.copy()
    top[y0 + max(3, (y1 - y0) // 4):] = False
    rgb = f[..., :3].astype(int)
    hair = np.zeros_like(m)
    for c in np.unique(rgb[top], axis=0):
        hair |= np.abs(rgb - c).sum(2) <= 30
    for mask, least in ((rest, 0.5), (rest & ~hair, 0.25)):
        pairs = []
        spots = _spots(mask, skin, least)
        for i, p in enumerate(spots):
            for q in spots[i + 1:]:
                u, v = sorted((p[1], q[1]), key=lambda t: t[2])
                gap = v[2] - u[3]
                tone = [np.mean(rgb[b[0]:b[1], b[2]:b[3]][mask[b[0]:b[1], b[2]:b[3]]], 0) for b in (u, v)]
                if (1 <= gap <= 0.32 * (x1 - x0) and abs(u[0] - v[0]) <= 2 and abs(u[1] - v[1]) <= 2
                        and max(p[0], q[0]) <= 2.5 * min(p[0], q[0]) and np.abs(tone[0] - tone[1]).sum() <= 120):
                    pairs.append((p[0] + q[0], (u, v)))
        if pairs:
            return max(pairs)[1]
    return None


def _colors(a):
    """Quantos pixels de cada cor há na cabeça."""
    px = a[a[..., 3] > 0][:, :3]
    cols, n = np.unique(px, axis=0, return_counts=True)
    return {tuple(int(v) for v in c): int(k) for c, k in zip(cols, n)}


def _near(counts, col):
    return sum(n for c, n in counts.items() if sum(abs(u - v) for u, v in zip(c, col)) <= DIFF)


def measure(frames, masks):
    """Compara a cabeça de cada quadro com a do modelo. frames: quadros RGBA; masks: a máscara da cabeça de cada um.
    Devolve (índice do modelo, medidas de cada quadro, diferença em % entre cada par de quadros)."""
    n = len(frames)
    boxes = [_box(m) for m in masks]
    whole = [_patch(f, m, b[0], b[2], b[1] - b[0], b[3] - b[2]) for f, m, b in zip(frames, masks, boxes)]

    def versus(i, j):
        """O encaixe da cabeça i no quadro j, pela parte de baixo dela (o rosto ou a nuca, não o topo do cabelo), e os
        pixels que não batem, com 3 de folga em volta."""
        y0, y1, x0, _ = boxes[i]
        cut = int((y1 - y0) * 0.35)
        jy, jx = boxes[j][0] - y0, boxes[j][2] - x0
        dy, dx, _ = _fit(whole[i][cut:], frames[j], masks[j], y0 + cut + jy, x0 + jx)
        dy, dx = dy + jy, dx + jx
        h, w = whole[i].shape[:2]
        d = _differ(np.pad(whole[i], ((3, 3), (3, 3), (0, 0))), _patch(frames[j], masks[j], y0 + dy - 3, x0 + dx - 3, h + 6, w + 6))
        d[h + 3:] = False                          # abaixo do modelo já é pescoço ou gola
        return dy, dx, d

    size = [int((w[..., 3] > 0).sum()) for w in whole]
    pct = np.array([[100.0 * versus(i, j)[2].sum() / size[i] if i != j else 0 for j in range(n)] for i in range(n)])
    ref = int(pct.sum(1).argmin())
    y0, _, x0, _ = boxes[ref]
    top, height, width = _hair_top(masks[ref]), whole[ref].shape[0], whole[ref].shape[1]
    eyes = _eyes(frames[ref], masks[ref])
    out = []
    for k in range(n):
        dy, dx, d = versus(ref, k)
        r = {"dx": dx, "topo": _hair_top(masks[k]), "mudou": 100.0 * d.sum() / size[ref]}
        r["cabelo"] = (top + dy) - r["topo"]       # positivo: o topo do cabelo está mais longe do rosto que no modelo
        r["altura"] = height - (top - y0) + r["cabelo"]
        r["em_cima"] = bool(d[:3 + height // 2].sum() >= d[3 + height // 2:].sum())
        r["olhos"] = None
        if eyes:
            move = []
            for a, b, c, e in eyes:
                box = _patch(frames[ref], masks[ref], a, c - 1, b - a, e - c + 2)
                _, ex, miss = _fit(box, frames[k], masks[k], a + dy, c - 1 + dx, 2)
                move.append(ex if miss <= 0.5 * box.shape[0] * box.shape[1] else None)
            if None not in move:
                r["olhos"] = eyes[1][2] - eyes[0][3] + move[1] - move[0]
        r["cores"] = _colors(_patch(frames[k], masks[k], y0 + dy - 3, x0 + dx - 3, height + 3, width + 6))
        out.append(r)
    return ref, out, pct


def _plural(n):
    return f"{n} block" + ("s" if n > 1 else "")


def compare(frames, masks, cell):
    """Mede e diz o que destoa. Devolve um dicionário: modelo, medidas, destoa {quadro: [(o que se vê, em inglês para o
    pedido)]} e, com 8 quadros, dentro e entre: quanto a cabeça muda dentro de cada metade e de uma para a outra (%)."""
    ref, rs, pct = measure(frames, masks)
    total = sum(rs[ref]["cores"].values())
    cols = sorted(c for c, k in rs[ref]["cores"].items() if k >= SHARE * total)
    hair = int(np.median([r["cabelo"] for r in rs]))
    odd = {}
    for k, r in enumerate(rs):
        why = []
        off = r["cabelo"] - hair
        if abs(off) >= HAIR[cell]:
            why.append((f"o topo do cabelo está {abs(off)} px mais {'longe' if off > 0 else 'perto'} do rosto",
                        f"the top of the hair is {_plural(abs(off))} too {'high' if off > 0 else 'low'} above the face"))
        eyes, want = r["olhos"], rs[ref]["olhos"]
        if eyes is not None and eyes != want:
            why.append((f"há {eyes} px entre os olhos, e no modelo {want}",
                        f"the gap between the eyes is {_plural(eyes)} and it must be {_plural(want)}"))
        for c in cols:
            have = [_near(q["cores"], c) for q in rs]
            med = float(np.median(have))
            if abs(have[k] - med) >= max(0.3 * med, SHARE * total):
                name = "#%02X%02X%02X" % c
                why.append((f"a cor {name} ocupa {have[k]} px, e nos outros uns {med:.0f}",
                            f"the color {name} covers {have[k]} blocks and it must cover about {med:.0f}"))
        if r["mudou"] >= CHANGED and not why:
            why.append((f"{r['mudou']:.0f}% da cabeça não bate com o modelo, mais " + ("no cabelo" if r["em_cima"] else "no rosto ou na nuca"),
                        f"the {'hair' if r['em_cima'] else 'lower part of the head'} is not drawn the same way"))
        if why:
            odd[k] = why
    res = {"modelo": ref, "medidas": rs, "destoa": odd, "dentro": None, "entre": None}
    if len(rs) == 8:
        same = [pct[i][j] for i in range(8) for j in range(8) if i != j and i // 4 == j // 4]
        res["dentro"], res["entre"] = float(np.median(same)), float(np.median(np.concatenate([pct[:4, 4:].ravel(), pct[4:, :4].ravel()])))
    return res


def halves_differ(res):
    """A cabeça de uma imagem do site não é a da outra: entre elas muda bem mais que dentro de cada uma."""
    return res["entre"] is not None and res["entre"] >= 10 and res["entre"] >= 2 * res["dentro"]
