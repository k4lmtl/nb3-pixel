"""Formatos, cartas e leitura das poses dos bonecos.

Os bonecos usam quatro cores fixas: prata = braço e perna DIREITOS e tronco, ardósia = braço e perna
ESQUERDOS, cinza médio = cabeça e cintura, quase preto = contorno. Daí sai a descrição em palavras das
poses de cada carta, que o prompt leva junto com a imagem.
"""

import hashlib
import json
import os
import shutil
import tempfile

import numpy as np
from PIL import Image

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = os.path.join(SKILL, "cards")
# As cartas vêm juntas em poucas imagens (cards/<formato>/<vista>_<ciclo>.png), com cards/atlas.json
# dizendo o retângulo de cada uma: o claude.ai aceita no máximo 200 arquivos por skill e recusa zip
# dentro do zip. Na primeira vez as cartas do formato são recortadas para uma pasta de cache gravável
# (a pasta da skill pode ser só leitura). NB3_CACHE escolhe outra pasta de cache.
ATLAS_INDEX = os.path.join(CARDS, "atlas.json")

SILVER = (216, 220, 227)
SLATE = (94, 98, 107)
HEAD_GREY = (156, 160, 166)
MANNEQUIN_GREYS = (SILVER, SLATE, HEAD_GREY)   # o contorno quase preto fica de fora: o personagem também tem

SITE_WIDTH = {"4:3": 1152, "16:9": 1344}   # o que o site grátis entrega

# layout: "2x4" = 8 quadros numa imagem 4:3; "halves" = duas imagens 16:9 de 4 quadros (h0, h1).
FORMATS = {
    "chibi_32": {
        "cell": 32, "views": ("topdown4", "topdown8", "iso8"), "layout": "2x4", "grid": (104, 78), "height": (22, 26),
        "leg": 0.30, "body": "~1.8-head chibi (~23-26 virtual pixel blocks tall, head ~11 blocks wide)",
    },
    "cozy_48": {
        "cell": 48, "views": ("topdown4", "topdown8", "iso8"), "layout": "2x4", "grid": (128, 96), "height": (33, 39),
        "leg": 0.32, "body": "~2.2-head cozy RPG (~34-37 virtual pixel blocks tall, head ~13 blocks wide)",
    },
    "studio_64": {
        "cell": 64, "views": ("topdown4", "topdown8", "iso8"), "layout": "halves", "grid": (160, 90), "height": (54, 59),
        "leg": 0.35, "body": "~2.7-head studio RPG (~54-59 virtual pixel blocks tall, head ~17-19 blocks wide)",
    },
    "heroic_128": {
        "cell": 128, "views": ("topdown4", "topdown8", "iso8"), "layout": "halves", "grid": (256, 144), "height": (84, 94),
        "leg": 0.42, "body": ("~3.7-head heroic adventurer (~84-94 virtual pixel blocks tall, head ~22-26 blocks wide, "
                              "long legs, slim adult build)"),
    },
}

# O cozy_48 era pedido em 140x105 (8,23 px por bloco), e o site desenhou em 128x96 (9 px certos) mesmo assim. Desde 24/12/2026
# a grade dele é essa; um personagem começado antes continua na antiga, com este nome só por dentro (Char.arch).
# O chibi_32 punha as figuras a 25 blocos umas das outras numa imagem em que cada uma tem 26: elas escorregavam para a esquerda,
# e a 4a ficava a 2 blocos da borda. Os pedidos que deram certo tinham 26; um personagem começado antes segue com 25.
OLD_GRID = {"cozy_48_140": dict(FORMATS["cozy_48"], grid=(140, 105), base="cozy_48"),
            "chibi_32_25": dict(FORMATS["chibi_32"], base="chibi_32"),
            # os 8 quadros de 64 px numa imagem só, 2 fileiras de 4, no pixel do heroic_128 (5,25 px). A folha de 4 poses continua na grade dela
            "studio_64_8": dict(FORMATS["studio_64"], layout="2x4", grid=(256, 144), aspect="16:9", base="studio_64", folha="studio_64")}
FROM_ATLAS = {"cozy_48": "cozy_48_140", "chibi_32": "chibi_32_25", "studio_64_8": "studio_64"}      # em que lugar as cartas do atlas têm cada quadro

# onde fica cada quadro nas cartas de 8 quadros: colunas do meio e linhas do chão (os da extração), e o chão do quadro solto
LAYOUT = {
    "chibi_32": {"centers": (14, 40, 66, 92), "base": (35, 74), "foot_y": 27},
    "chibi_32_25": {"centers": (14, 39, 64, 89), "base": (35, 73), "foot_y": 27},
    "cozy_48": {"centers": (15, 47, 79, 111), "base": (42, 90), "foot_y": 40},
    "cozy_48_140": {"centers": (18, 53, 88, 123), "base": (48, 100), "foot_y": 40},
    "studio_64": {"centers": (20, 60, 100, 140), "base": (75,), "foot_y": 58},
    "studio_64_8": {"centers": (32, 96, 160, 224), "base": (64, 136), "foot_y": 58},
}
# o heroic_128 não entra em LAYOUT, porque o pedido e a conferência dele são outros; aqui, só o lugar de cada quadro na carta
LUGARES = {**LAYOUT, "heroic_128": {"centers": (32, 96, 160, 224), "base": (127,), "foot_y": 110}}
CARD_SCALE = {"heroic_128": 10, "chibi_32": 21, "chibi_32_25": 21, "cozy_48": 18, "cozy_48_140": 15, "studio_64": 16, "studio_64_8": 10}
# o andar com o pé que passa bem no ar nos quadros 3 e 7: cards/andar/<formato>.png, 1 pixel por bloco, uma fileira por direção
WALK2 = (("topdown4", "S"), ("topdown4", "E"), ("topdown4", "N"),
         ("iso8", "S"), ("iso8", "SE"), ("iso8", "E"), ("iso8", "NE"), ("iso8", "N"))
CARD_COLORS = ((255, 0, 255), SILVER, SLATE, HEAD_GREY, (18, 18, 22))     # os números dos quadros soltos: 0 a 4


def base(arch):
    """O formato como a ficha o escreve: é o nome dos arquivos da skill."""
    return OLD_GRID[arch]["base"] if arch in OLD_GRID else arch


VIEWS = {
    "topdown4": {"dirs": ("S", "E", "N"), "mirrored": {"W": "E"}, "camera": "3/4 top-down camera",
                 "cycles": ("walk", "run", "idle")},
    # topdown8: o top-down de 4 com as diagonais. S, E e N usam os bonecos do topdown4; SE e NE, os do iso8, que
    # andam na diagonal (a câmera continua a 3/4 de cima, como no topdown4).
    "topdown8": {"dirs": ("S", "SE", "E", "NE", "N"), "mirrored": {"SW": "SE", "W": "E", "NW": "NE"},
                 "camera": "3/4 top-down camera", "cycles": ("walk", "run", "idle")},
    "iso8": {"dirs": ("S", "SE", "E", "NE", "N"), "mirrored": {"SW": "SE", "W": "E", "NW": "NE"},
             "camera": "2:1 isometric camera", "cycles": ("walk", "run", "idle")},
}

# família de vista de cada direção, vetor "para a frente" na imagem (y para baixo) e como dizer "mais à frente"
DIRS = {
    "S": ("front", (0.0, 1.0), "LOWER on the image (closer to the camera)"),
    "SE": ("front3q", (0.894, 0.447), "further DOWN and to the RIGHT"),
    "E": ("side", (1.0, 0.0), "further to the RIGHT"),
    "NE": ("back3q", (0.894, -0.447), "further UP and to the RIGHT"),
    "N": ("back", (0.0, -1.0), "HIGHER on the image (further from the camera)"),
}

FRAME_MS = {"walk": 111, "run": 83, "idle": 166}
CYCLE_WORD = {"walk": "walking", "run": "running", "idle": "idle (standing and breathing)"}


def extractor_grid_mismatches():
    """A grade de cada formato vive aqui; a extração (nb3/extract_nb3_strip.py) tem suas próprias tabelas, com os
    centros e limites calculados para essa grade. Devolve as diferenças, para a ferramenta parar antes de extrair errado."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nb3", "extract_nb3_strip.py")
    spec = importlib.util.spec_from_file_location("_nb3_extract", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = []
    for arch, f in {**FORMATS, **OLD_GRID}.items():
        table = mod.ARCH_GRID_2X4 if f["layout"] == "2x4" else mod.ARCH_GRID
        row = table.get(arch)
        if row is None:
            out.append(f"{arch}: a extração não tem a grade do layout {f['layout']}")
        elif tuple(row["grid"]) != tuple(f["grid"]) or row["cell"] != f["cell"]:
            out.append(f"{arch}: formats.py diz grade {f['grid']} e quadro {f['cell']}, a extração diz {tuple(row['grid'])} e {row['cell']}")
        elif arch in LAYOUT:
            own = LAYOUT[arch]
            theirs = (tuple(row["centers"]), tuple(row["row_base_y"]) if "row_base_y" in row else (row["base_y"],), row["foot_y"])
            if theirs != (own["centers"], own["base"], own["foot_y"]):
                out.append(f"{arch}: o lugar dos quadros em formats.py não é o da extração")
    return out


# o formato de plataforma existiu até 23/12/2026; quem abre um personagem dele recebe este aviso, e não um erro solto
GONE = ("o formato de plataforma (side_chibi_64, vista side2, com a animação de pular) saiu da nb3-humanoid. Os arquivos deste "
        "personagem continuam na pasta dele. Para continuar igual, use a versão anterior da skill; para usar esta, crie o "
        "personagem numa vista de cima: walk.py new --arch " + "|".join(FORMATS) + " --view topdown4|topdown8|iso8")


def fmt(arch):
    if arch == "side_chibi_64":
        raise SystemExit(GONE)
    if arch in OLD_GRID:
        return OLD_GRID[arch]
    if arch not in FORMATS:
        raise SystemExit(f"formato desconhecido: {arch}. Há: {', '.join(FORMATS)}")
    return FORMATS[arch]


def check_view(view):
    if view == "side2":
        raise SystemExit(GONE)
    if view not in VIEWS:
        raise SystemExit(f"vista desconhecida: {view}. Há: {', '.join(VIEWS)}")
    return view


def aspect(arch):
    return fmt(arch).get("aspect") or ("4:3" if fmt(arch)["layout"] == "2x4" else "16:9")


def da_folha(arch):
    """O formato em que a folha de 4 poses está desenhada: quase sempre o mesmo da animação."""
    return fmt(arch).get("folha", arch)


def folha_grid(arch):
    return fmt(da_folha(arch))["grid"]


def px_per_block(arch):
    return SITE_WIDTH[aspect(arch)] / fmt(arch)["grid"][0]


def steps(arch, view, cycle):
    """As gerações de um ciclo, em ordem: (passo, direção, metade ou None)."""
    out = []
    for d in VIEWS[view]["dirs"]:
        if fmt(arch)["layout"] == "halves":
            out += [(f"{d}_h0", d, "h0"), (f"{d}_h1", d, "h1")]
        else:
            out.append((d, d, None))
    return out


def _cache_root():
    env = os.environ.get("NB3_CACHE")
    places = [env] if env else []
    places += [os.path.join(os.path.expanduser("~"), ".cache", "nb3-humanoid"),
               os.path.join(tempfile.gettempdir(), "nb3-humanoid")]
    for place in places:
        try:
            os.makedirs(place, exist_ok=True)
            probe = tempfile.NamedTemporaryFile(dir=place, delete=True)
            probe.close()
            return place
        except OSError:
            continue
    raise SystemExit("nenhuma pasta gravável para extrair as cartas (defina NB3_CACHE)")


_DIRS = {}


def atlas_index():
    if not os.path.exists(ATLAS_INDEX):
        raise SystemExit(f"falta {ATLAS_INDEX}: baixe a skill de novo")
    return json.load(open(ATLAS_INDEX, encoding="utf-8"))


def card_dir(arch):
    """Pasta com as cartas do formato, recortadas dos atlas na primeira vez."""
    arch = base(arch)
    if arch in _DIRS:
        return _DIRS[arch]
    index = {k: v for k, v in atlas_index().items() if k.startswith(arch + "/")}
    if not index:
        raise SystemExit(f"o formato {arch} não tem cartas em {ATLAS_INDEX}")
    atlases = sorted({v["atlas"] for v in index.values()})
    h = hashlib.sha256(json.dumps(index, sort_keys=True).encode())
    for rel in atlases:
        path = os.path.join(CARDS, rel)
        if not os.path.exists(path):
            raise SystemExit(f"falta o atlas de cartas {rel}: baixe a skill de novo")
        h.update(f"{rel}:{os.path.getsize(path)}".encode())
    root = _cache_root()
    out = os.path.join(root, f"{arch}-{h.hexdigest()[:12]}")
    if not os.path.isdir(out):
        tmp = tempfile.mkdtemp(dir=root, prefix=f".{arch}-")
        try:
            old = Image.MAX_IMAGE_PIXELS
            Image.MAX_IMAGE_PIXELS = None      # um atlas tem dezenas de cartas empilhadas
            try:
                for rel in atlases:
                    with Image.open(os.path.join(CARDS, rel)) as im:
                        big = im.convert("RGB")
                    for key, r in index.items():
                        if r["atlas"] != rel:
                            continue
                        dest = os.path.join(tmp, *key.split("/")[1:])
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        big.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])).save(dest, compress_level=1)
            finally:
                Image.MAX_IMAGE_PIXELS = old
        except OSError as e:
            shutil.rmtree(tmp, ignore_errors=True)
            raise SystemExit(f"não deu para recortar as cartas de {arch} ({e}): baixe a skill de novo")
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        try:
            os.replace(tmp, out)
        except OSError:          # outra execução recortou ao mesmo tempo
            shutil.rmtree(tmp, ignore_errors=True)
            if not os.path.isdir(out):
                raise
    _DIRS[arch] = out
    return out


def card_file(arch, view, name):
    path = os.path.join(card_dir(arch), view, name)
    if not os.path.exists(path):
        raise SystemExit(f"carta não existe: {arch}/{view}/{name}")
    return path


def card_view(view, d):
    """De que vista vêm os bonecos de uma direção: o topdown8 usa os do topdown4 e, nas diagonais, os do iso8."""
    if view == "topdown8":
        return "iso8" if d in ("SE", "NE") else "topdown4"
    return view


def card(arch, view, cycle, d, half, walk2=False):
    """A carta de uma geração. walk2: o andar com o pé bem no ar (32, 48 e 64 px)."""
    lay = fmt(arch)["layout"]
    suffix = half if lay == "halves" else "2x4"
    v = card_view(view, d)
    if walk2 and cycle == "walk" and arch in LAYOUT:
        return _made(arch, v, f"ref2_walk2_{d}_{suffix}.png", lambda: walk2_frames(arch, v, d), half)
    if arch in FROM_ATLAS:                      # os bonecos são os do atlas, cada um no lugar de agora
        return _made(arch, v, f"ref2_{cycle}_{d}_{suffix}.png", lambda: atlas_frames(arch, v, cycle, d), half)
    return card_file(arch, v, f"ref2_{cycle}_{d}_{suffix}.png")


def walk2_frames(arch, v, d):
    path = os.path.join(CARDS, "andar", f"{base(arch)}.png")
    if not os.path.exists(path):
        raise SystemExit(f"falta {path}: baixe a skill de novo")
    a = np.asarray(Image.open(path)).astype(int)
    c, r = fmt(arch)["cell"], WALK2.index((v, d))
    return [a[r * c:(r + 1) * c, k * c:(k + 1) * c] for k in range(8)]


def atlas_frames(arch, v, cycle, d):
    """Os 8 quadros soltos de uma carta do atlas, em números (CARD_COLORS), cada um no quadro do formato."""
    src = FROM_ATLAS.get(arch, arch)
    f, lay = fmt(src), LUGARES[src]
    c, (gw, gh) = f["cell"], f["grid"]
    rows = 2 if f["layout"] == "2x4" else 1
    out = []
    for k in range(8):
        name = "2x4" if rows == 2 else f"h{k // 4}"
        a = np.asarray(Image.open(card_file(src, v, f"ref2_{cycle}_{d}_{name}.png")).convert("RGB").resize((gw, gh), Image.NEAREST)).astype(int)
        num = np.stack([np.abs(a - np.array(col)).sum(2) for col in CARD_COLORS]).argmin(0)
        r = k // 4 if rows == 2 else 0
        o = np.zeros((c, c), int)
        for y in range(c):
            yy = y - lay["foot_y"] + lay["base"][r]
            if not r * gh // rows <= yy < (r + 1) * gh // rows:
                continue
            for x in range(c):
                xx = x - c // 2 + lay["centers"][k % 4]
                if (k % 4) * gw // 4 <= xx < (k % 4 + 1) * gw // 4:
                    o[y, x] = num[yy, xx]
        out.append(o)
    return out


def place(arch, k):
    """Quanto somar à (linha, coluna) do quadro solto k (0 a 7) para o lugar dele na carta; nas metades, na metade dele."""
    lay, c = LUGARES[arch], fmt(arch)["cell"]
    return lay["base"][(k // 4) % len(lay["base"])] - lay["foot_y"], lay["centers"][k % 4] - c // 2


def lay_out(arch, frames, half, paint):
    """A carta inteira: cada quadro solto no lugar dele. paint(quadro, colunas, linhas) dá as cores."""
    gw, gh = fmt(arch)["grid"]
    img = np.zeros((gh, gw, 3), np.uint8)
    img[:] = (255, 0, 255)
    for k in range(4, 8) if half == "h1" else range(4) if half == "h0" else range(8):
        o, (dy, dx) = frames[k], place(arch, k)
        ys, xs = np.nonzero(o)
        Y, X = np.mgrid[:o.shape[0], :o.shape[1]]
        rgb = paint(o, X + dx, Y + dy)
        ok = (ys + dy >= 0) & (ys + dy < gh) & (xs + dx >= 0) & (xs + dx < gw)
        img[ys[ok] + dy, xs[ok] + dx] = rgb[ys[ok], xs[ok]]
    s = CARD_SCALE[arch]
    return Image.fromarray(img).resize((gw * s, gh * s), Image.NEAREST)


def _made(arch, view, name, frames, half):
    """Uma carta montada aqui, guardada no cache ao lado das do atlas."""
    src = os.path.join(CARDS, "andar", f"{base(arch)}.png")
    mark = hashlib.sha256(open(src, "rb").read()).hexdigest()[:8]
    path = os.path.join(card_dir(arch), f"montadas-{arch}-{mark}", view, name)
    if not os.path.exists(path):
        pal = np.array(CARD_COLORS, np.uint8)
        img = lay_out(arch, frames(), half, lambda o, X, Y: pal[o])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.png"
        img.save(tmp, compress_level=1)
        os.replace(tmp, path)
    return path


# ---------------------------------------------------------------- folha de poses
# A primeira geração desenha o personagem quatro vezes, parado, numa imagem do mesmo tamanho e da mesma grade das
# gerações dos ciclos: 1 diagonal (frente 3/4, virado para baixo e para a direita), 2 frente, 3 costas, 4 lado
# (perfil para a direita; o lado esquerdo sai espelhado). Assim o site desenha o personagem uma vez só para todos os
# lados, com o mesmo pixel que vai usar nos quadros. A folha aprovada vai inteira como Imagem 1 de cada ciclo, e o prompt
# diz qual pose vale para aquela direção (o recorte de uma pose só fica como plano B).
POSE_ORDER = ("SE", "S", "N", "E")
POSE_NAME = {"SE": "diagonal", "S": "frente", "N": "costas", "E": "lado"}
POSE_NAME_EN = {"SE": "diagonal", "S": "front", "N": "back", "E": "side"}
POSE_WORD = {"SE": "3/4 FRONT view facing DOWN-RIGHT (South-East)", "S": "FRONT view facing the camera (South)",
             "N": "BACK view facing away from the camera (North)", "E": "SIDE profile facing RIGHT (East)"}
# a pose da folha que vale em cada direção dos ciclos
POSE_FOR = {"S": "S", "SE": "SE", "E": "E", "N": "N", "NE": "N"}


def poses_layout(arch):
    """(formato do site, fileiras, colunas): as 4 poses lado a lado numa fileira. Nas metades, como os 4 quadros de uma
    metade; na imagem de 8 quadros, como uma fileira de quadros, no meio da altura, na mesma grade."""
    lay = fmt(arch)["layout"]
    if lay == "halves":
        return "16:9", 1, 4
    return "4:3", 1, 4


def pe_de_tras(arch, d):
    """Quantos blocos o pé de trás fica acima do da frente na pose parada: só o que a câmera de cima pede."""
    cell = fmt(arch)["cell"]
    return {"SE": max(1, round(cell / 40)), "E": max(1, cell // 64)}.get(d, 0)


def pose_boxes(arch, W, H):
    """As caixas de cada pose numa imagem W x H da folha, na ordem de POSE_ORDER: (x0, y0, x1, y1)."""
    _, rows, cols = poses_layout(arch)
    out = []
    for k in range(4):
        r, c = divmod(k, cols)
        out.append((c * W // cols, r * H // rows, (c + 1) * W // cols, (r + 1) * H // rows))
    return out


def style_image(arch):
    return os.path.join(CARDS, "style", f"{base(arch)}.png")


# Formatos em que a folha de acabamento de 4 poses não vai no pedido, só a pose de frente. O cozy_48 esteve aqui enquanto a folha dele tinha os pés
# desnivelados e o site os copiava (25/12/2026); com a folha corrigida, saiu.
SO_A_FRENTE = ()


def style_poses_image(arch):
    """A folha de acabamento de 4 poses do formato (outro personagem nas 4 poses, recortado da imagem do site sem
    mexer nos pixels: um quadrado por pose, lado a lado), se o formato tiver uma."""
    return os.path.join(CARDS, "style", f"{base(arch) if arch == 'chibi_32_25' else arch}_poses.png")       # a do cozy_48_140 está na grade antiga dele


def reference_images(arch):
    """O que mostrar ao usuário antes de criar: a folha de 4 poses de outro personagem no formato (ou, enquanto o formato
    não tem uma, a figura única de acabamento) e, se houver, um exemplo já animado. Devolve [(o que é, caminho)]."""
    sheet = style_poses_image(arch)
    out = [("folha de 4 poses de exemplo", sheet)] if sheet and os.path.exists(sheet) else \
        [("figura de exemplo", style_image(arch))]
    gif = os.path.join(CARDS, "exemplos", f"{base(arch)}_andar.gif")
    return out + ([("exemplo já animado", gif)] if os.path.exists(gif) else [])


def card_slots(path, n_rows):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    H, W = a.shape[:2]
    return [a[r * H // n_rows:(r + 1) * H // n_rows, c * W // 4:(c + 1) * W // 4]
            for r in range(n_rows) for c in range(4)], W


def read_poses(arch, path):
    """Para cada quadro: topo e base da figura, e (y, x) da sola de cada pé, em pixels do desenho."""
    f = fmt(arch)
    rows = 2 if f["layout"] == "2x4" else 1
    slots, W = card_slots(path, rows)
    block = W / f["grid"][0]
    res = []
    for s in slots:
        fig = ~((s[..., 0] == 255) & (s[..., 1] == 0) & (s[..., 2] == 255))
        ys, _ = np.where(fig)
        top, bot = ys.min(), ys.max()
        leg0 = int(bot - (bot - top) * f["leg"])
        info = {"top": top / block, "bot": bot / block}
        for name, col in (("R", SILVER), ("L", SLATE)):
            m = (s == np.array(col)).all(2)
            m[:leg0] = False
            yy, xx = np.where(m)
            if len(yy) == 0:
                info[name] = None
                continue
            low = yy.max()
            sel = yy >= low - 2 * block
            info[name] = (low / block, xx[sel].mean() / block)
        res.append(info)
    return res


def _frames_list(ks):
    ks = [str(k) for k in ks]
    return ("Frame " + ks[0]) if len(ks) == 1 else ("Frames " + ", ".join(ks[:-1]) + " and " + ks[-1])


def describe_poses(arch, view, cycle, d, path, first_frame=1):
    """Texto das poses de uma carta, só com fatos da imagem: qual pé está mais à frente, quanto, e o balanço."""
    family, fwd, ahead = DIRS[d]
    f_cell = fmt(arch)["cell"]
    poses = read_poses(arch, path)
    lines = []
    feet = [(p["R"], p["L"]) for p in poses]
    still = all(r and l for r, l in feet) and \
        max(abs(r[0] - feet[0][0][0]) + abs(r[1] - feet[0][0][1]) + abs(l[0] - feet[0][1][0]) + abs(l[1] - feet[0][1][1])
            for r, l in feet) <= 2.5 * max(1.0, f_cell / 64)      # a folga cresce com o quadro
    for i, p in enumerate(poses):
        k = first_frame + i
        r, l = p["R"], p["L"]
        parts = []
        if r is None or l is None:
            seen = "Bright Silver (RIGHT)" if r else "Deep Slate (LEFT)"
            parts.append(f"only the {seen} leg shows below the body; the other is hidden behind it")
        elif still:
            parts.append("both feet stay planted on the same spot as in the other frames")
        else:
            pr = r[1] * fwd[0] + r[0] * fwd[1]
            pl = l[1] * fwd[0] + l[0] * fwd[1]
            gap = abs(pr - pl)
            if gap < 1.5:
                parts.append("passing pose: both legs under the body, shoes close together")
            else:
                lead, back = ("RIGHT leg (Bright Silver)", "LEFT shoe") if pr > pl else ("LEFT leg (Deep Slate)", "RIGHT shoe")
                parts.append(f"the {lead} leads: its shoe is {ahead} than the {back}, by about {round(gap)} pixels")
            if family == "side":
                dy = r[0] - l[0]
                if abs(dy) >= 2:
                    up = "LEFT (Deep Slate)" if dy > 0 else "RIGHT (Bright Silver)"
                    parts.append(f"the {up} foot is lifted about {round(abs(dy))} pixels off the ground")
        lines.append(f"- Frame {k}: " + "; ".join(parts) + ".")
    tops = [p["top"] for p in poses]
    hi = [first_frame + i for i, t in enumerate(tops) if t <= min(tops) + 0.5]
    lo = [first_frame + i for i, t in enumerate(tops) if t >= max(tops) - 0.5]
    if max(tops) - min(tops) < 0.5:
        lines.append("- The head stays at the same height in every frame.")
    else:
        lines.append(f"- The head follows the mannequins' heads: highest on {_frames_list(hi)}, "
                     f"lowest on {_frames_list(lo)} (a {round(max(tops) - min(tops))}-pixel bob).")
    if cycle == "idle":
        lines.append("- Arms rest exactly as each mannequin's arms; only the breathing moves.")
    else:
        lines.append("- Arms: copy each mannequin's arms exactly; they swing opposite to the legs.")
    return "\n".join(lines)
