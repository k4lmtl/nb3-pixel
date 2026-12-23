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
MANNEQUIN_GREYS = (M.RIGHT[:3], M.LEFT[:3], M.MID[:3])

# grids: as grades em que os quadros da ação podem ir, da mais grossa (a dos ciclos da nb3-humanoid) à mais fina; uma
# ação larga (espada, braços abertos, corpo deitado) passa para a próxima em que o quadro cabe. rows: fileiras de 4.
FORMATS = {
    "chibi_32": {"cell": 32, "aspect": "4:3", "rows": 2, "poses_grid": (104, 78), "poses_foot": 55, "height": (22, 26),
                 "grids": [(104, 78), (128, 96), (144, 108), (192, 144)],
                 "body": "~1.8-head chibi (~23-26 virtual pixel blocks tall, head ~11 blocks wide)"},
    "cozy_48": {"cell": 48, "aspect": "4:3", "rows": 2, "poses_grid": (140, 105), "poses_foot": 75, "height": (33, 39),
                "grids": [(140, 105), (160, 120), (192, 144), (216, 162)],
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


def fmt(arch):
    if arch not in FORMATS:
        raise SystemExit(f"formato '{arch}' não tem manequim nesta skill. Há: {', '.join(FORMATS)}"
                         + {"side_chibi_64": " (o formato de plataforma não existe mais nas skills de personagem)"}.get(arch, ""))
    return FORMATS[arch]


def cam(view, d):
    """A câmera do manequim: no top-down, S, E e N usam a do topdown4 e as diagonais a do iso8, como na nb3-humanoid."""
    return "iso8" if view == "iso8" or d in ("SE", "NE") else "topdown4"


def style_image(arch):
    return os.path.join(CARDS, "style", f"{arch}.png")


def style_poses_image(arch):
    return os.path.join(CARDS, "style", f"{arch}_poses.png")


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


def save_card(a, grid, aspect, path, arch=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    size = FORMATS.get(arch, {}).get("card_size") or CARD_SIZE.get(tuple(grid), SITE[aspect])
    Image.fromarray(a).resize(size, Image.NEAREST).save(path)
    return path


def poses_card(arch, view, path):
    """Os 4 manequins parados, no meio de cada quarto da largura, na grade dos ciclos da nb3-humanoid."""
    f = fmt(arch)
    gw, gh = f["poses_grid"]
    body = M.BODIES[arch]
    a = np.zeros((gh, gw, 3), np.uint8)
    a[:] = MAGENTA
    pose = M.solve(body, {})
    base = f["poses_foot"]
    for k, d in enumerate(POSE_ORDER):
        im, _ = M.render(body, pose, d, cam(view, d))
        s = np.array(im)
        ys, xs = np.nonzero(s[..., 3])
        cut = s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        x = round((k + 0.5) * gw / 4 - cut.shape[1] / 2)
        y = base + (int(ys.min()) - round(body["foot_y"]))
        sub = a[y:y + cut.shape[0], x:x + cut.shape[1]]
        sub[cut[..., 3] > 0] = cut[..., :3][cut[..., 3] > 0]
    return save_card(a, (gw, gh), f["aspect"], path, arch)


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


def plan_grid(arch, w, h, n):
    """A grade e os lugares de n quadros de w x h: 4 por fileira na grade mais grossa em que cabem com folga; se nem na
    mais fina cabem, 3 ou 2 por fileira. Devolve (formato, grade, por fileira, fileiras)."""
    f = fmt(arch)
    for per, rows in f.get("layouts", ()):
        g = f["grids"][0]
        if per == 3 and n <= 4:                 # 3 + 1 deixaria um quadro sozinho numa imagem: melhor 2 + 2
            continue
        if g[0] / per >= w + 3 and g[1] / rows >= h + 7:
            return f["aspect"], g, per, rows
    for per in () if "layouts" in f else (4, 3, 2):
        rows = f["rows"] if n > per else 1
        for g in f["grids"] if per == 4 else f["grids"][-2:]:
            if g[0] / per >= w + 3 and g[1] / rows >= h + 7:
                return f["aspect"], g, per, rows
    raise SystemExit(f"os quadros desta ação têm {w}x{h} blocos e não cabem nem 2 por imagem; diminua o alcance (um"
                     " objeto mais curto, o corpo mais perto do meio)")


def slots(arch, grid, per, rows, box, n):
    """O canto de cada quadro na grade: o meio do quadro no meio do lugar, o chão sempre na mesma linha da fileira."""
    gw, gh = grid
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    out = []
    used = math.ceil(n / per)
    for k in range(n):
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
