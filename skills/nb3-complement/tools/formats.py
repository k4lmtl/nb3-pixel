"""Formatos, vistas, a folha de poses e onde fica cada quadro na imagem do site.

Os formatos e as grades são os da nb3-humanoid, para o personagem feito com uma skill servir na outra; os bonecos saem
de manequim.py em vez de cartas prontas.
"""

import math
import os

import numpy as np
from PIL import Image

import manequim as M

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = os.path.join(SKILL, "cards")
SITE = {"4:3": (1152, 864), "16:9": (1344, 756)}        # o que o site grátis entrega
SITE_WIDTH = {k: v[0] for k, v in SITE.items()}
MAGENTA = (255, 0, 255)
SILVER, SLATE, HEAD_GREY = M.RIGHT[:3], M.LEFT[:3], M.MID[:3]
MANNEQUIN_GREYS = (SILVER, SLATE, HEAD_GREY)
CARD_COLORS = (MAGENTA, SILVER, SLATE, HEAD_GREY, M.OUTLINE[:3])      # os números dos quadros soltos: 0 a 4, os de regua.py

# grids: as grades em que os quadros da ação podem ir, da mais grossa (a dos ciclos da nb3-humanoid) à mais fina; uma
# ação larga (espada, braços abertos, corpo deitado) passa para a próxima em que o quadro cabe. rows: fileiras de 4.
FORMATS = {
    "chibi_32": {"cell": 32, "aspect": "4:3", "rows": 2, "poses_grid": (104, 78), "poses_foot": 55, "height": (22, 26),
                 "grids": [(104, 78), (128, 96), (144, 108), (192, 144)],
                 "body": "~1.8-head chibi (~23-26 virtual pixel blocks tall, head ~11 blocks wide)"},
    "cozy_48": {"cell": 48, "aspect": "4:3", "rows": 2, "poses_grid": (128, 96), "poses_foot": 66, "height": (33, 39),
                "grids": [(128, 96), (144, 108), (192, 144), (216, 162)],
                "body": "~2.2-head cozy RPG (~34-37 virtual pixel blocks tall, head ~13 blocks wide)"},
    "studio_64": {"cell": 64, "aspect": "16:9", "rows": 1, "poses_grid": (160, 90), "poses_foot": 75, "height": (54, 59),
                  "grids": [(160, 90), (192, 108), (224, 126), (256, 144)],
                  "body": "~2.7-head studio RPG (~54-59 virtual pixel blocks tall, head ~17-19 blocks wide)"},
    # aqui a grade já é a do menor pixel que o site desenha (~5,25 px): uma ação larga não passa para outra mais fina, vai
    # com menos quadros por imagem (layouts, na ordem em que se tenta: quadros por fileira e fileiras)
    "heroic_128": {"cell": 128, "aspect": "16:9", "rows": 1, "poses_grid": (256, 144), "poses_foot": 127, "height": (84, 94),
                   "grids": [(256, 144)], "layouts": ((4, 1), (2, 2), (3, 1), (2, 1)), "card_size": (2560, 1440),
                   "body": "~3.7-head heroic adventurer (~84-94 virtual pixel blocks tall, head ~22-26 blocks wide, "
                           "long legs, slim adult build)"},
}
# O cozy_48 era pedido em 140x105, e o site desenhou em 128x96 mesmo assim. Um personagem começado antes continua na grade antiga, com este
# nome só por dentro (Char.arch), igual ao da nb3-humanoid.
OLD_GRID = {"cozy_48_140": dict(FORMATS["cozy_48"], poses_grid=(140, 105), poses_foot=75, base="cozy_48",
                                grids=[(140, 105), (160, 120), (192, 144), (216, 162)])}
M.BODIES.setdefault("cozy_48_140", M.BODIES["cozy_48"])
for _f in (*FORMATS.values(), *OLD_GRID.values()):
    _f["grid"] = _f["poses_grid"]               # a grade da folha, com o nome que regua.py e vestir.py usam
# o tamanho em que a carta é salva nas grades da nb3-humanoid (as outras saem no tamanho do site)
CARD_SIZE = {(160, 90): (2560, 1440), (104, 78): (2184, 1638), (140, 105): (2100, 1575)}

VIEWS = {
    "topdown4": {"dirs": ("S", "E", "N"), "camera": "3/4 top-down camera"},
    "topdown8": {"dirs": ("S", "SE", "E", "NE", "N"), "camera": "3/4 top-down camera"},
    "iso8": {"dirs": ("S", "SE", "E", "NE", "N"), "camera": "2:1 isometric camera"},
}
DIRS = ("S", "SE", "E", "NE", "N")
MIRROR = {"SW": "SE", "W": "E", "NW": "NE"}
DIR_NAME = {"S": "frente", "SE": "diagonal da frente", "E": "lado direito", "NE": "diagonal de costas", "N": "costas",
            "SW": "diagonal da frente, à esquerda", "W": "lado esquerdo", "NW": "diagonal de costas, à esquerda"}
FAMILY = {"S": "front", "SE": "front3q", "E": "side", "NE": "back3q", "N": "back"}

# a folha de poses, como na nb3-humanoid: 1 diagonal, 2 frente, 3 costas, 4 lado
POSE_ORDER = ("SE", "S", "N", "E")
POSE_NAME = {"SE": "diagonal", "S": "frente", "N": "costas", "E": "lado"}
POSE_WORD = {"SE": "3/4 FRONT view facing DOWN-RIGHT (South-East)", "S": "FRONT view facing the camera (South)",
             "N": "BACK view facing away from the camera (North)", "E": "SIDE profile facing RIGHT (East)",
             "NE": "3/4 BACK view facing UP-RIGHT (North-East), going away from the camera"}
POSE_FOR = {"S": "S", "SE": "SE", "E": "E", "N": "N", "NE": "N"}     # a pose que vai como Imagem 1 em cada direção


def base(arch):
    """O formato como a ficha o escreve: é o nome dos arquivos da skill."""
    return OLD_GRID[arch]["base"] if arch in OLD_GRID else arch


def folha_grid(arch):
    """A grade da folha de 4 poses, com o nome que regua.py e vestir.py usam."""
    return fmt(arch)["poses_grid"]


def fmt(arch):
    if arch in OLD_GRID:
        return OLD_GRID[arch]
    if arch not in FORMATS:
        raise SystemExit(f"formato '{arch}' não tem manequim nesta skill. Há: {', '.join(FORMATS)}"
                         + {"side_chibi_64": " (o formato de plataforma não existe mais nas skills de personagem)"}.get(arch, ""))
    return FORMATS[arch]


def card_view(view, d):
    """De que vista vem o boneco de uma direção, com o nome que vestir.py e regua.py usam."""
    return cam(view, d)


def numeros(rgba):
    """Um quadro do motor nos números de CARD_COLORS."""
    a = np.asarray(rgba).astype(int)
    n = np.stack([np.abs(a[..., :3] - np.array(c)).sum(2) for c in CARD_COLORS]).argmin(0)
    n[a[..., 3] == 0] = 0
    return n


def atlas_frames(arch, v, cycle, d):
    """O boneco parado de uma direção, como vestir.py o pede (na nb3-humanoid ele vem das cartas; aqui, do motor, e sai igual)."""
    body = M.BODIES[arch]
    return [numeros(M.render(body, M.solve(body, {}), d, v)[0])]


def pe_de_tras(arch, d):
    """Quantos blocos o pé de trás fica acima do da frente na pose parada: só o que a câmera de cima pede."""
    cell = fmt(arch)["cell"]
    return {"SE": max(1, round(cell / 40)), "E": max(1, cell // 64)}.get(d, 0)


def cam(view, d):
    """A câmera do manequim: no top-down, S, E e N usam a do topdown4 e as diagonais a do iso8, como na nb3-humanoid."""
    return "iso8" if view == "iso8" or d in ("SE", "NE") else "topdown4"


def style_image(arch):
    return os.path.join(CARDS, "style", f"{base(arch)}.png")


def style_poses_image(arch):
    return os.path.join(CARDS, "style", f"{base(arch)}_poses.png")


def reference_images(arch):
    """O que mostrar ao usuário antes de criar: a folha de 4 poses de outro personagem no formato (ou, enquanto o formato
    não tem uma, a figura única de acabamento)."""
    sheet = style_poses_image(arch)
    return [("folha de 4 poses de exemplo", sheet)] if os.path.exists(sheet) else [("figura de exemplo", style_image(arch))]


# ---------------------------------------------------------------- folha de poses
def poses_layout(arch):
    return fmt(arch)["aspect"], 1, 4


def pose_boxes(arch, W, H):
    return [(k * W // 4, 0, (k + 1) * W // 4, H) for k in range(4)]


def xadrez(a):
    """Os manequins de uma carta (1 pixel por bloco) em xadrez de 1 bloco, a régua do site; o contorno e o fundo ficam lisos."""
    Y, X = np.mgrid[:a.shape[0], :a.shape[1]]
    out = a.astype(int)
    m = ~((a == np.array(MAGENTA)).all(2) | (a.astype(int).sum(2) < 80))
    out[m] += np.where((X + Y) % 2 == 0, 12, -12)[m][:, None]
    return np.clip(out, 0, 250).astype(np.uint8)


def xadrez_deixado(rgb, m):
    """A parte da figura que ficou com o xadrez do manequim: blocos vizinhos que clareiam e escurecem alternados, do mesmo tanto."""
    c = rgb[..., :3].astype(int)
    d = c[:, 1:] - c[:, :-1]
    Y, X = np.mgrid[:d.shape[0], :d.shape[1]]
    d = d * np.where((X + Y) % 2 == 0, 1, -1)[..., None]
    par = m[:, 1:] & m[:, :-1]
    n = max(1, int(par.sum()))
    return max(float(((s * d > 5) & (s * d < 40)).all(2)[par].sum()) / n for s in (1, -1))


def save_card(a, grid, aspect, path, arch=None, inteira=False):
    """inteira: um número inteiro de pixels por bloco, o mesmo da outra imagem do pedido."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if inteira:
        k = escala(grid, aspect)
        Image.fromarray(a).resize((grid[0] * k, grid[1] * k), Image.NEAREST).save(path)
        return path
    size = FORMATS.get(base(arch) if arch else None, {}).get("card_size") or CARD_SIZE.get(tuple(grid), SITE[aspect])
    Image.fromarray(a).resize(size, Image.NEAREST).save(path)
    return path


def poses_card(arch, view, path):
    """A imagem dos 4 bonecos parados (diagonal, frente, costas, lado), a mesma da nb3-humanoid: em xadrez de 1 bloco, com o sapato marcado e os dois
    pés no chão. O boneco do parado tem um pé mais alto que o outro, e o site desenhava o personagem com esse pé no ar."""
    import regua as RG
    f = fmt(arch)
    gw, gh = f["poses_grid"]
    cell, floor, w = f["cell"], {"chibi_32": 54, "cozy_48_140": 74}.get(arch, f["poses_foot"]), gw // 4
    tall = RG.SAPATO_ALTO[cell]
    body = M.BODIES[arch]
    o = np.zeros((gh, gw), int)
    for k, d in enumerate(POSE_ORDER):
        im, _ = M.render(body, M.solve(body, {}), d, cam(view, d))
        n = numeros(im)
        ys, xs = np.nonzero(n)
        q = np.zeros((gh, w), int)
        x, y = xs - cell // 2 + w // 2, ys + floor - round(body["foot_y"])
        ok = (x >= 0) & (x < w)
        q[y[ok], x[ok]] = n[ys[ok], xs[ok]]
        q = RG._cabeca_lisa(q, cell)
        base_ = RG._sola(q, RG.CLARO)[1] if k == 0 else base_      # o chão é o do pé da frente na diagonal, a primeira pose
        q = RG._pe_na_linha(q, RG.CLARO, base_, tall)
        if d == "E":
            q = RG._pe_de_tras(q, tall, pe_de_tras(arch, d), min(4, max(2, round(cell / 21))))
        else:
            q = RG._pe_na_linha(q, RG.ESCURO, base_ - pe_de_tras(arch, d), tall)
        RG._sapatos(q, tall, cell, parado=True)
        o[:, k * w:(k + 1) * w] = q
    Y, X = np.mgrid[:gh, :gw]
    return save_card(RG.pinta(o, X, Y, RG.TOUCA_COR, RG.SAPATO_PADRAO).astype(np.uint8), (gw, gh), f["aspect"], path, arch)


# ---------------------------------------------------------------- quadros da ação na imagem
def limits(images, origin):
    """O retângulo que todos os quadros ocupam, contado a partir do ponto do chão no meio do corpo: (x0, y0, x1, y1)."""
    x0 = y0 = 10 ** 6
    x1 = y1 = -10 ** 6
    for im in images:
        ys, xs = np.nonzero(np.array(im)[..., 3])
        x0, x1 = min(x0, int(xs.min())), max(x1, int(xs.max()) + 1)
        y0, y1 = min(y0, int(ys.min())), max(y1, int(ys.max()) + 1)
    ox, oy = origin
    return x0 - ox, y0 - oy, x1 - ox, y1 - oy


# as grades em que o site já desenhou certo o pixel pedido; nas do meio ele escolhe outro pixel. É nelas que vão as ações de manequim vestido
PROVADAS = {"chibi_32": [(104, 78), (128, 96), (192, 144)], "cozy_48": [(128, 96), (192, 144)], "cozy_48_140": [(128, 96), (192, 144)],
           "studio_64": [(160, 90), (256, 144)]}


def escala(grid, aspect):
    """Quantos pixels por bloco têm as duas imagens de uma geração, para o bloco sair inteiro."""
    return max(4, (2560 if aspect == "16:9" else 2304) // grid[0])


def chao(arch, grid, rows=1):
    """A linha da sola numa imagem de uma fileira."""
    f = fmt(arch)
    return f["poses_foot"] if "layouts" in f or tuple(grid) == tuple(f["poses_grid"]) else round(grid[1] * 0.833)


VAO_ALTO = 6            # blocos de fundo entre as duas fileiras de uma imagem com os 8 quadros


def plan_inteira(arch, w, h, n):
    """Os n quadros de w x h numa imagem só, em 2 fileiras de 4, na grade mais fina em que o site desenha certo o pixel pedido; None quando eles não
    cabem (uma ação larga, como a da espada, e o heroic_128) ou quando o formato já sai em 2 fileiras."""
    f = fmt(arch)
    if f["rows"] > 1 or "layouts" in f or not 4 < n <= 8:
        return None
    g = PROVADAS[arch][-1]
    return (f["aspect"], g, 4, 2) if g[0] / 4 >= w + 3 and g[1] / 2 >= h + VAO_ALTO else None


def plan_grid(arch, w, h, n, grids=None):
    """A grade e os lugares de n quadros de w x h: 4 por fileira na grade mais grossa em que cabem com folga; se nem na
    mais fina cabem, 3 ou 2 por fileira. Devolve (formato, grade, por fileira, fileiras)."""
    f = fmt(arch)
    for per, rows in f.get("layouts", ()):
        g = f["grids"][0]
        if per == 3 and n <= 4:                 # 3 + 1 deixaria um quadro sozinho numa imagem: melhor 2 + 2
            continue
        if g[0] / per >= w + 3 and g[1] / rows >= h + 7:
            return f["aspect"], g, per, rows
    grids = grids or f.get("grids")
    for per in () if "layouts" in f else (4, 3, 2):
        rows = f["rows"] if n > per else 1
        for g in grids if per == 4 else grids[-2:]:
            if g[0] / per >= w + 3 and g[1] / rows >= h + 7:
                return f["aspect"], g, per, rows
    raise SystemExit(f"os quadros desta ação têm {w}x{h} blocos e não cabem nem 2 por imagem; diminua o alcance (um"
                     " objeto mais curto, o corpo mais perto do meio)")


def slots(arch, grid, per, rows, box, n, larguras=None):
    """O canto de cada quadro na grade: o meio do quadro no meio do lugar, o chão sempre na mesma linha da fileira. larguras: a de cada
    quadro, quando cada um é centrado por si."""
    gw, gh = grid
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    out = []
    used = math.ceil(n / per)
    for k in range(n):
        w = larguras[k] if larguras else w
        r, c = divmod(k, per)
        x = round((c + 0.5) * gw / per - w / 2)
        rh = gh / max(rows, used)
        if rows == 1:
            foot = fmt(arch)["poses_foot"] if "layouts" in fmt(arch) else round(gh * 0.833)
            y = foot + y0
            y = min(y, gh - 4 - h)
            y = max(3, y)
        else:
            y = round(r * rh + (rh - h) / 2 + 1)
        out.append((x, y, r))
    return out
