"""As paletas dos efeitos: rampas de seis tons, do mais escuro ao quase branco, com a matiz mudando pelo caminho.

Um efeito de uma cor só, com a mesma matiz do escuro ao claro, fica chapado. Aqui cada rampa anda na roda de cores
(o escuro puxa para o frio ou para o vermelho, o claro para o amarelo ou o ciano), e um efeito pode ter duas rampas
que se misturam no espaço (de um lado ao outro do disco, do centro para a borda).
"""

import re

import numpy as np

RAMPAS = {
    "neon": ["#12061F", "#3B1168", "#8C20CC", "#E23DEB", "#FF9BF7", "#FFF0FF"],
    "eletrico": ["#060A24", "#12287A", "#1F5CE0", "#2FB4FF", "#9BEBFF", "#F0FDFF"],
    "brasa": ["#2A0A16", "#6E1423", "#BC2E1E", "#F0721F", "#FFBC42", "#FFF3C4"],
    "ouro": ["#38170E", "#7C3A12", "#C4761A", "#F0B434", "#FFE27A", "#FFFBE2"],
    "sangue": ["#22060F", "#560B1E", "#95142A", "#D42F3A", "#FF7A62", "#FFE0C8"],
    "rosa": ["#26082E", "#651064", "#B01E94", "#F04CB4", "#FF9AD0", "#FFEAF4"],
    "violeta": ["#160B30", "#3D1A74", "#7030BC", "#A85CF0", "#D8A0FF", "#F8ECFF"],
    "azul": ["#0A1034", "#1B2F80", "#2C62D0", "#46A4F6", "#96DCFF", "#F0FCFF"],
    "gelo": ["#0C1C3C", "#1D4C84", "#2F8CC4", "#5CCBEC", "#B0F2F6", "#F8FFFF"],
    "aqua": ["#06202C", "#0C4C58", "#158A84", "#38CCA8", "#96F4CC", "#F2FFF4"],
    "veneno": ["#0C2016", "#1D5226", "#3F962E", "#8CD23C", "#D6F36C", "#FBFFDC"],
    "fumaca": ["#1C1A24", "#383542", "#5C5864", "#878390", "#B6B2BC", "#E2DFE4"],
    "poeira": ["#3A2A26", "#66493C", "#967458", "#C09E78", "#E0C8A2", "#F6ECD4"],
    # uma rampa pode trocar de cor no meio: a sombra de uma, a luz de outra
    "explosao": ["#1F0D0A", "#5E1220", "#C22A1C", "#F57A1C", "#FFCB3A", "#FFF9E2"],
    "cometa": ["#1C0A1C", "#6A1030", "#CF2A2C", "#FF6C22", "#FFB636", "#FFF4C2"],
    "impacto": ["#43200A", "#94540E", "#DE9A12", "#FFD230", "#FFF08C", "#FFFFF6"],
    "raio": ["#0A1038", "#1C3AA6", "#2E86F0", "#FFD23A", "#FFF29A", "#FFFFFF"],
    "toxico": ["#1C0B2C", "#46206E", "#3E8A22", "#80D02C", "#CDF25C", "#FAFFDC"],
    "cura": ["#0F3324", "#1E6E3C", "#42B45A", "#98E57C", "#FFE27A", "#FFFCE4"],
    "aco": ["#131A2A", "#2F405E", "#5B7698", "#94B2CC", "#D0E4F0", "#FFFFFF"],
    "portal": ["#0C0A2A", "#2C1B7C", "#6E38DC", "#34B6F2", "#B2E6FF", "#F4FDFF"],
    "sombra": ["#0B0812", "#1C1230", "#33204E", "#523472", "#7C559C", "#B892CC"],
}
TONS = 6
# a cor da luz em volta, quando a média da rampa não serve: o amarelo somado num fundo azulado sai verde-oliva
BRILHO = {"explosao": "#FF6418", "cometa": "#FF5A20", "brasa": "#FF6A1A", "raio": "#3C8CFF", "cura": "#58DC82", "toxico": "#86DC30"}
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def rampa(spec):
    """Uma rampa pelo nome ou por uma lista de 3 a 8 cores hex, do escuro ao claro: sempre volta com seis tons."""
    if isinstance(spec, str):
        if spec not in RAMPAS:
            raise SystemExit(f"a rampa '{spec}' não existe: {', '.join(RAMPAS)}, ou uma lista de 3 a 8 cores hex")
        spec = RAMPAS[spec]
    if not (isinstance(spec, list) and 3 <= len(spec) <= 8 and all(isinstance(h, str) and _HEX.match(h) for h in spec)):
        raise SystemExit(f"rampa inválida: {spec}. Use um nome ou uma lista de 3 a 8 cores #RRGGBB, do escuro ao claro")
    c = np.array([rgb(h) for h in spec], float)
    lum = c @ [0.299, 0.587, 0.114]
    if (np.diff(lum) <= 0).any():
        raise SystemExit(f"rampa fora de ordem: {spec}. As cores vão da mais escura à mais clara")
    if len(c) == TONS:
        return c
    x = np.linspace(0, 1, len(c))
    lab = para_lab(c)
    return de_lab(np.stack([np.interp(np.linspace(0, 1, TONS), x, lab[:, k]) for k in range(3)], 1))


def para_lab(c):
    """RGB 0-255 para OKLab: misturar duas cores aqui não passa por cinza sujo."""
    x = np.asarray(c, float) / 255
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    m = x @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376],
                      [0.0514459929, 0.1073969566, 0.6299787005]])
    return np.cbrt(m) @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662],
                                  [-0.0040720468, 0.4505937099, -0.8086757660]])


def de_lab(lab):
    m = np.asarray(lab, float) @ np.array([[1, 1, 1], [0.3963377774, -0.1055613458, -0.0894841775],
                                           [0.2158037573, -0.0638541728, -1.2914855480]])
    x = (m ** 3) @ np.array([[4.0767416621, -1.2684380046, -0.0041960863], [-3.3077115913, 2.6097574011, -0.7034186147],
                             [0.2309699292, -0.3413193965, 1.7076147010]])
    x = np.clip(x, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return np.round(np.clip(x, 0, 1) * 255)


def recolore(q, de, para):
    """A pintura q (RGBA) das rampas 'de' para as rampas 'para': cada cor vai para o mesmo degrau da rampa nova, e a que cai entre dois
    degraus fica entre os mesmos dois. O preto puro (um núcleo) continua preto."""
    ra, rb = [para_lab(rampa(v)) for v in de.values()], [rampa(v) for v in para.values()]
    q = q.copy()
    op = q[..., 3] > 0
    cor, volta = np.unique(q[op][:, :3], axis=0, return_inverse=True)
    lab, novo = para_lab(cor.astype(float)), cor.astype(float)
    for i, p in enumerate(lab):
        if cor[i].max() < 24 and np.ptp(cor[i].astype(int)) < 8:
            continue
        melhor = None
        for f, r in enumerate(ra):
            d = np.diff(r, axis=0)
            t = np.clip(((p - r[:-1]) * d).sum(1) / (d ** 2).sum(1), 0, 1)
            e = np.linalg.norm(r[:-1] + t[:, None] * d - p, axis=1)
            k = int(e.argmin())
            if melhor is None or e[k] < melhor[0]:
                melhor = (e[k], min(f, len(rb) - 1), k + round(float(t[k]) * 4) / 4)
        _, f, t = melhor
        k = min(int(t), TONS - 2)
        novo[i] = rb[f][round(t)] if t == round(t) else de_lab((1 - t + k) * para_lab(rb[f][k]) + (t - k) * para_lab(rb[f][k + 1]))
    q[op, :3] = np.round(novo).astype(np.uint8)[volta.ravel()]
    return q


PASSOS = 5      # degraus entre uma rampa e outra: degradê de matiz em faixas, não liso


def mistura(a, b):
    """(PASSOS, TONS, 3): a rampa a virando a rampa b."""
    la, lb = para_lab(a), para_lab(b)
    ca, cb = np.hypot(la[:, 1], la[:, 2]), np.hypot(lb[:, 1], lb[:, 2])
    ha, hb = np.arctan2(la[:, 2], la[:, 1]), np.arctan2(lb[:, 2], lb[:, 1])
    volta = (hb[3] - ha[3] + np.pi) % (2 * np.pi) - np.pi               # o lado mais curto da roda, o mesmo em todos os tons
    dh = volta + ((hb - ha - volta + np.pi) % (2 * np.pi) - np.pi)
    out = []
    for k in range(PASSOS):
        m = k / (PASSOS - 1)
        cr = ca * (1 - m) + cb * m
        h = ha + dh * m * cb / np.maximum(cr, 1e-6)      # um cinza não puxa a matiz: o fogo vira fumaça sem passar por rosa
        out.append(de_lab(np.stack([la[:, 0] * (1 - m) + lb[:, 0] * m, cr * np.cos(h), cr * np.sin(h)], 1)))
    out[0], out[-1] = np.round(a), np.round(b)
    return np.array(out)


def matiz(c):
    """(matiz em graus, saturação 0-1, valor 0-1) de cores RGB."""
    c = np.asarray(c, float) / 255
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
        s = np.where(mx > 0, d / mx, 0)
    return np.where(d > 0, h, 0), s, mx
