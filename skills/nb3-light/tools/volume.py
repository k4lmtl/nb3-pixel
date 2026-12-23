"""O mapa de volume (normal map): para que lado cada pixel do desenho está virado.

O desenho não diz a profundidade, então ela é suposta pela forma. Cada parte do corpo (um material: pele, cabelo, casaco)
incha como um balão, a silhueta inteira incha também, e a inclinação das duas superfícies somadas dá a direção do pixel.
O claro e o escuro do desenho não entram na conta: usados como altura, eles virariam buracos e calombos onde há só pintura.
O que tem face reta (geladeira, baú, caixote) não é balão: faces.json diz onde fica cada face e para que lado ela olha.
"""

import numpy as np

VIZ = ((1, 0), (-1, 0), (1, 1), (-1, 1))

# para que lado cada face olha: x para a direita, y para BAIXO (como na imagem), z para quem vê
LADOS = {
    "frente": (0.0, 0.0, 1.0), "cima": (0.0, -0.85, 0.53), "baixo": (0.0, 0.85, 0.53),
    "esquerda": (-0.85, 0.0, 0.53), "direita": (0.85, 0.0, 0.53),
    "frente-esquerda": (-0.55, 0.0, 0.83), "frente-direita": (0.55, 0.0, 0.83),
    "frente-cima": (0.0, -0.5, 0.87), "frente-baixo": (0.0, 0.5, 0.87),
}


# ---------------------------------------------------------------- partes
def lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    x = (c @ m.T) / [.95047, 1, 1.08883]
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def paleta(im, maximo=48):
    """As cores da folha. Com cores demais, junta as parecidas, só para achar os materiais: o desenho não muda."""
    px = im[im[..., 3] > 0][:, :3]
    cor, n = np.unique(px, axis=0, return_counts=True)
    if len(cor) <= maximo:
        return cor.astype(float)
    L = lab(cor)
    centro = [int(n.argmax())]
    d = np.linalg.norm(L - L[centro[0]], axis=1)
    while len(centro) < maximo:
        centro.append(int((d * np.sqrt(n)).argmax()))
        d = np.minimum(d, np.linalg.norm(L - L[centro[-1]], axis=1))
    return cor[centro].astype(float)


def materiais(pal, limite=17.0, peso_l=.45):
    """Um número por cor: tons do mesmo material (claro e escuro da mesma matiz) ficam juntos."""
    L = lab(pal) * [peso_l, 1, 1]
    D = np.linalg.norm(L[:, None] - L[None], axis=-1)
    g = [[i] for i in range(len(pal))]
    while len(g) > 1:
        dist, i, j = min((D[np.ix_(g[i], g[j])].max(), i, j) for i in range(len(g)) for j in range(i))
        if dist > limite:
            break
        g[j] += g[i]
        del g[i]
    f = np.zeros(len(pal), int)
    for k, x in enumerate(g):
        f[x] = k
    return f


def indices(im, pal):
    d = np.abs(im[..., None, :3].astype(float) - pal[None, None]).sum(-1)
    return d.argmin(-1)


def manchas(m, mat):
    """Um número por mancha ligada do mesmo material."""
    H, W = m.shape
    rot, n = -np.ones((H, W), int), 0
    for y, x in zip(*np.nonzero(m)):
        if rot[y, x] >= 0:
            continue
        pilha = [(y, x)]
        rot[y, x] = n
        while pilha:
            a, b = pilha.pop()
            for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= u < H and 0 <= v < W and m[u, v] and rot[u, v] < 0 and mat[u, v] == mat[y, x]:
                    rot[u, v] = n
                    pilha.append((u, v))
        n += 1
    return rot


def pares(rot):
    """Os vizinhos de manchas diferentes: (mancha a, mancha b, pixel de a, pixel de b)."""
    H, W = rot.shape
    i = np.arange(H * W).reshape(H, W)
    p = np.concatenate([np.stack([i[:, :-1].ravel(), i[:, 1:].ravel()], 1), np.stack([i[:-1].ravel(), i[1:].ravel()], 1)])
    r = rot.ravel()
    p = p[(r[p[:, 0]] != r[p[:, 1]]) & (r[p] >= 0).all(1)]
    return r[p[:, 0]], r[p[:, 1]], p[:, 0], p[:, 1]


def partes(m, mat, L, degrau=24.0, matiz=11.0):
    """As partes do desenho: manchas do mesmo material, mais duas junções.
    1. Tons da mesma matiz que se encostam num degrau pequeno são a mesma parte com luz e sombra pintadas (meio rosto claro,
       meio escuro). Sem isso, a divisa da sombra viraria um vinco no volume. Cabelo e pele se separam por um degrau grande.
    2. Uma mancha muito pequena (olho, botão) entra na vizinha com mais contato."""
    rot = manchas(m, mat)
    lab_ = L.reshape(-1, 3)
    minimo = max(8, m.sum() * .012)
    while True:
        a, b, i, j = pares(rot)
        if not len(a):
            return rot
        k = rot.max() + 1
        chave = np.minimum(a, b) * k + np.maximum(a, b)
        u, inv, cnt = np.unique(chave, return_inverse=True, return_counts=True)
        inv = inv.reshape(-1)
        dif = np.abs(lab_[i] - lab_[j])
        dl = np.bincount(inv, dif[:, 0]) / cnt
        dc = np.bincount(inv, np.hypot(dif[:, 1], dif[:, 2])) / cnt
        tam = np.bincount(rot[rot >= 0], minlength=k)
        ok = (dl < degrau) & (dc < matiz) & (cnt >= 4) & (np.minimum(tam[u // k], tam[u % k]) >= minimo)
        if ok.any():
            c = u[np.where(ok, dl + dc, 1e9).argmin()]
            rot[rot == c % k] = c // k
            continue
        peq = [(tam[r], r) for r in np.unique(rot[rot >= 0]) if tam[r] < minimo]
        peq = [(t, r) for t, r in sorted(peq) if ((u // k == r) | (u % k == r)).any()]
        if not peq:
            return rot
        r = peq[0][1]
        z = np.nonzero((u // k == r) | (u % k == r))[0]
        c = u[z[cnt[z].argmax()]]
        rot[rot == r] = c // k + c % k - r


# ---------------------------------------------------------------- balao
def infla(m, rot):
    """Altura de um balão preso na borda de cada rótulo. m e rot: (n, H, W), todos os quadros juntos."""
    n, H, W = m.shape
    M = np.pad(m, ((0, 0), (1, 1), (1, 1)))
    R = np.pad(np.where(m, rot, -1), ((0, 0), (1, 1), (1, 1)), constant_values=-1)
    viz = [((R == np.roll(R, s, a + 1)) & M).astype(np.float32) for s, a in VIZ]
    h = np.zeros(M.shape, np.float32)
    # a borda manda no miolo: quanto mais larga a forma, mais voltas para o ar chegar ao meio
    larg = max(1, int(m.any(1).sum(-1).max()), int(m.any(2).sum(-1).max()))
    for _ in range(int(min(1500, max(200, larg * larg / 5)))):
        t = 1.0
        for v, (s, a) in zip(viz, VIZ):
            t = t + v * np.roll(h, s, a + 1)
        h = np.where(M, t / 4, 0).astype(np.float32)
    return np.sqrt(2 * h)[:, 1:-1, 1:-1]


def inclina(h):
    p = np.pad(h, ((0, 0), (1, 1), (1, 1)))
    return (p[:, 1:-1, 2:] - p[:, 1:-1, :-2]) / 2, (p[:, 2:, 1:-1] - p[:, :-2, 1:-1]) / 2


def unitario(n):
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)


def suaviza(n, m, voltas=1):
    """Média com os vizinhos do próprio desenho: tira o pixel solto que piscaria na luz."""
    for _ in range(voltas):
        w = m.astype(float)
        N = np.pad(n * w[..., None], ((0, 0), (1, 1), (1, 1), (0, 0)))
        s = 2 * N + sum(np.roll(N, d, a + 1) for d, a in VIZ)
        n = np.where(m[..., None], unitario(s[:, 1:-1, 1:-1]), n)
    return n


def todas_partes(quadros, folha):
    """As partes de cada quadro, com os materiais tirados da folha inteira (os mesmos em todos os quadros)."""
    pal = paleta(folha)
    mat, L = materiais(pal), lab(pal)
    r = []
    for a in quadros:
        i = indices(a, pal)
        r.append(partes(a[..., 3] > 0, mat[i], L[i]))
    return np.stack(r)


def mapa(im, grade, forca=1.0, corpo=.45, parte=.75, faces=None):
    """A direção de cada pixel da folha, (H, W, 3): x direita, y para baixo, z para quem vê."""
    cx = [(sy, sx) for _, _, sy, sx in grade.caixas()]
    q = [im[c] for c in cx]
    m = np.stack([a[..., 3] > 0 for a in q])
    rot = todas_partes(q, im)
    a, b = inclina(infla(m, np.zeros_like(rot))), inclina(infla(m, rot))
    gx, gy = (corpo * a[i] + parte * b[i] for i in (0, 1))
    n = np.stack([-gx * forca, -gy * forca, np.ones_like(gx)], -1)
    n[~m] = (0, 0, 1)
    n = suaviza(unitario(n), m)
    if faces:
        for i in range(len(q)):
            n[i] = aplica_faces(n[i], m[i], faces)
    out = np.zeros(im.shape[:2] + (3,))
    out[..., 2] = 1
    for c, x in zip(cx, n):
        out[c] = x
    return out, max(len(np.unique(r[r >= 0])) for r in rot)


# ---------------------------------------------------------------- faces retas
def dentro(pontos, H, W):
    """Os pixels cujo centro está dentro do polígono. Os pontos são cantos de pixel: (0,0) é o canto de cima, à esquerda."""
    y, x = np.mgrid[:H, :W] + .5
    d = np.zeros((H, W), bool)
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:] + pontos[:1]):
        if y1 != y2:
            cruza = (y1 > y) != (y2 > y)
            d ^= cruza & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return d


def direcao(face):
    olha = face["olha"]
    if isinstance(olha, str):
        if olha not in LADOS:
            raise SystemExit(f"face com 'olha': {olha!r}; use {', '.join(LADOS)} ou [x, y, z] (y para baixo, z para quem vê)")
        olha = LADOS[olha]
    v = np.array(olha, float)
    if v.shape != (3,) or v[2] <= 0:
        raise SystemExit(f"face com 'olha' {olha}: são três números, e o último (para quem vê) é maior que zero")
    return v / np.linalg.norm(v)


def aplica_faces(n, m, faces):
    """Cada face fica chapada na direção dela. 'curva' (0 a 1) mistura um pouco do balão, para um canto arredondado."""
    H, W = m.shape
    n = n.copy()
    for f in faces:
        z = dentro([tuple(p) for p in f["pontos"]], H, W) & m
        k = float(f.get("curva", 0))
        n[z] = unitario(direcao(f) * (1 - k) + n[z] * k)
    return n


def sem_face(m, faces):
    """Quantos pixels do desenho ficaram fora de toda face (continuam balão)."""
    z = np.zeros_like(m)
    for f in faces:
        z |= dentro([tuple(p) for p in f["pontos"]], *m.shape)
    return int((m & ~z).sum())


# ---------------------------------------------------------------- imagem
def para_imagem(n, alfa):
    """Formato OpenGL (verde = para cima), o que o Godot lê em 2D e em 3D. Fora do desenho, a cor neutra."""
    c = np.stack([n[..., 0], -n[..., 1], n[..., 2]], -1) * .5 + .5
    c[alfa == 0] = (.5, .5, 1)
    return np.dstack([np.rint(c * 255), alfa]).astype(np.uint8)


def de_imagem(im):
    v = im[..., :3].astype(float) / 255 * 2 - 1
    return np.stack([v[..., 0], -v[..., 1], v[..., 2]], -1)
