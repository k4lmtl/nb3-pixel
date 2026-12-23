"""Estilo do projeto: o arquivo pixel_estilo.json que personagens (nb3-humanoid) e objetos (nb3-objects-beta) leem.

Este arquivo é igual nas duas skills; quem mudar um muda o outro. O estilo guarda o que precisa ser igual
em tudo que o jogo desenha: o formato e a vista dos personagens (que dão o tamanho do pixel), a paleta
do projeto, a direção da luz, o contorno, os tons de sombra e uma imagem âncora com o visual aprovado.

Fica na pasta do projeto do jogo. A ficha de um personagem ou de um grupo de objetos acha o estilo
subindo as pastas a partir dela; o campo "style" da ficha aponta outro arquivo, e "style": "none" desliga.
Sem estilo, tudo funciona como antes.
"""

import json
import os

import numpy as np
from PIL import Image

import palette as PAL

FILE = "pixel_estilo.json"
SEARCH_UP = 6

FORMATS = ("chibi_32", "cozy_48", "studio_64", "heroic_128", "side_chibi_64")
VIEWS = ("topdown4", "iso8", "side2")

LIGHTS = {
    "top-left": ("Key light from the TOP-LEFT: lightest tones on the top and left edges of every shape, "
                 "darkest tones on the bottom and right edges."),
    "top-right": ("Key light from the TOP-RIGHT: lightest tones on the top and right edges of every shape, "
                  "darkest tones on the bottom and left edges."),
    "top": "Key light from straight ABOVE: lightest tones on the top edges of every shape, darkest at the bottom.",
    "front": "Soft front light: shapes read by their colors, with only a thin darker shade along the bottom edges.",
}

OUTLINES = {
    "dark": "1px closed dark colored outline (a darker shade of each material, not pure black)",
    "black": "1px PURE BLACK (#000000) outer outline all around every shape",
    "selective": "1px dark outline on the outer silhouette only, with inner lines in darker shades instead of black",
}

TEMPLATE = {
    "name": "",
    "arch": "",
    "view": "",
    "tile": 0,
    "palette": "",
    "light": "top-left",
    "outline": "dark",
    "shading": 3,
    "palette_hex": [],
    "anchor": "",
}


# ---------------------------------------------------------------- achar e ler
def find(start_dir, explicit=None):
    """Caminho do estilo para uma ficha que mora em start_dir, ou None."""
    if explicit:
        if str(explicit).lower() == "none":
            return None
        p = explicit if os.path.isabs(explicit) else os.path.join(start_dir, explicit)
        if os.path.isdir(p):
            p = os.path.join(p, FILE)
        if not os.path.exists(p):
            raise SystemExit(f"a ficha aponta um estilo que não existe: {p}")
        return os.path.abspath(p)
    d = os.path.abspath(start_dir)
    for _ in range(SEARCH_UP + 1):
        p = os.path.join(d, FILE)
        if os.path.exists(p):
            return p
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return None


def problems(st):
    out = []
    if st.get("arch") and st["arch"] not in FORMATS:
        out.append(f"arch '{st['arch']}' não é um formato: {', '.join(FORMATS)}")
    if st.get("view") and st["view"] not in VIEWS:
        out.append(f"view '{st['view']}' não é uma vista: {', '.join(VIEWS)}")
    if st.get("light") and st["light"] not in LIGHTS:
        out.append(f"light '{st['light']}' não existe: {', '.join(LIGHTS)}")
    if st.get("outline") and st["outline"] not in OUTLINES:
        out.append(f"outline '{st['outline']}' não existe: {', '.join(OUTLINES)}")
    sh = st.get("shading")
    if sh not in (None, "", 0) and not (isinstance(sh, int) and 2 <= sh <= 5):
        out.append("shading é o número de tons por material, de 2 a 5")
    for h in st.get("palette_hex") or []:
        if not (isinstance(h, str) and len(h) == 7 and h.startswith("#")):
            out.append(f"palette_hex tem uma cor fora do formato #RRGGBB: {h}")
            break
    a = st.get("anchor")
    if a and not os.path.exists(anchor_path(st)):
        out.append(f"a imagem âncora não existe: {anchor_path(st)}")
    return out


def load(path):
    st = json.load(open(path, encoding="utf-8"))
    st["_path"] = os.path.abspath(path)
    bad = problems(st)
    if bad:
        raise SystemExit(f"o estilo {path} tem problemas:\n  " + "\n  ".join(bad))
    return st


def find_and_load(start_dir, explicit=None):
    p = find(start_dir, explicit)
    return load(p) if p else None


def save(st):
    path = st["_path"]
    data = {k: v for k, v in st.items() if not k.startswith("_")}
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def anchor_path(st):
    a = st.get("anchor")
    if not a:
        return None
    return a if os.path.isabs(a) else os.path.normpath(os.path.join(os.path.dirname(st["_path"]), a))


# ---------------------------------------------------------------- textos do prompt
def outline_text(st, default):
    return OUTLINES[st["outline"]] if st and st.get("outline") else default


def shading_text(st, default="3-4 tone flat shading"):
    if st and st.get("shading"):
        return f"{st['shading']}-tone flat shading per material, no dithering, no gradients"
    return default


def look_lines(st, own_palette=""):
    """As linhas de paleta e luz do prompt (a sombra entra junto com o contorno). Sem estilo, só a paleta da ficha."""
    parts = []
    if st:
        if st.get("palette"):
            parts.append(st["palette"].strip().rstrip(".") + ".")
        if st.get("light"):
            parts.append(LIGHTS[st["light"]])
    if own_palette and own_palette.strip():
        parts.append(own_palette.strip())
    return "\n- ".join(parts)


def has_palette_text(st):
    return bool(st and (st.get("palette") or st.get("light")))


# ---------------------------------------------------------------- cores
def outline_rgba(st, fallback, own_hex=None):
    """Cor que troca a franja roxa: preto se o estilo pede contorno preto; senão a mais escura da paleta."""
    if st and st.get("outline") == "black":
        return (0, 0, 0, 255)
    hexes = own_hex or (st or {}).get("palette_hex")
    if hexes:
        cols = PAL.from_hex(hexes)
        return tuple(int(v) for v in cols[np.argmin(cols @ np.array([0.299, 0.587, 0.114]))]) + (255,)
    return fallback


def merge_palette(own, project, tol=22):
    """Cada cor própria perto de uma cor do projeto vira a do projeto; as outras ficam. Devolve (lista, quantas do projeto)."""
    proj = PAL.from_hex(project)
    out, from_proj = [], 0
    for h in own:
        c = PAL.from_hex([h])[0]
        d = PAL.dist(c, proj)
        i = int(d.argmin())
        nh = project[i] if d[i] <= tol else h
        if nh not in out:
            out.append(nh)
            from_proj += nh in project
    cols = PAL.from_hex(out)
    order = np.argsort(cols @ np.array([0.299, 0.587, 0.114]))
    return [out[i] for i in order], from_proj


def palette_from_image(path, n):
    """Paleta de uma imagem: as cores todas, se forem poucas (uma paleta pronta); senão as das áreas lisas."""
    im = Image.open(path).convert("RGB")
    cols = im.getcolors(65)
    if cols:
        return [PAL.to_hex(c) for _, c in sorted(cols, key=lambda kc: sum(kc[1]))
                if not PAL.is_magenta(np.array([[c]]))[0, 0]], "todas as cores da imagem"
    hexes, used = PAL.build(path, n)
    return hexes, f"{used} px lisos"


# ---------------------------------------------------------------- comando "style"
def add_command(sub, fn):
    p = sub.add_parser("style", help="mostra, cria ou ajusta o estilo do projeto (pixel_estilo.json)")
    p.set_defaults(fn=fn)
    p.add_argument("--from", dest="start", default=".", help="pasta de onde procurar o estilo, subindo (padrão: a atual)")
    p.add_argument("--new", help="cria o estilo nesta pasta (ou neste arquivo)")
    p.add_argument("--arch", choices=FORMATS)
    p.add_argument("--view", choices=VIEWS)
    p.add_argument("--palette-from", help="imagem de onde tirar a paleta do projeto (um ref1 aprovado ou uma paleta pronta)")
    p.add_argument("--colors", type=int, default=32, help="cores da paleta tirada de uma imagem (padrão 32)")
    p.add_argument("--anchor", help="imagem com o visual aprovado (um ref1 ou uma folha de objetos aprovada)")
    return p


def cmd_style(a):
    if a.new:
        path = a.new if a.new.endswith(".json") else os.path.join(a.new, FILE)
        if os.path.exists(path):
            raise SystemExit(f"já existe: {path}")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        st = dict(TEMPLATE, name=os.path.basename(os.path.dirname(os.path.abspath(path))))
        st["_path"] = os.path.abspath(path)
        if a.arch:
            st["arch"] = a.arch
        if a.view:
            st["view"] = a.view
        save(st)
        print("criado:", path)
    else:
        path = find(a.start)
        if not path:
            raise SystemExit(f"nenhum {FILE} em {os.path.abspath(a.start)} nem acima. Crie com: style --new <pasta do jogo> "
                             "--arch <formato> --view <vista>")
    st = json.load(open(path, encoding="utf-8"))
    st["_path"] = os.path.abspath(path)
    changed = False
    if a.arch and not a.new:
        st["arch"], changed = a.arch, True
    if a.view and not a.new:
        st["view"], changed = a.view, True
    if a.palette_from:
        hexes, how = palette_from_image(a.palette_from, a.colors)
        st["palette_hex"], changed = hexes, True
        print(f"paleta do projeto: {len(hexes)} cores ({how} de {os.path.basename(a.palette_from)})")
        sw = os.path.splitext(path)[0] + "_paleta.png"
        PAL.swatch(hexes, sw)
        print("amostra:", sw)
    if a.anchor:
        rel = os.path.relpath(os.path.abspath(a.anchor), os.path.dirname(st["_path"]))
        st["anchor"], changed = rel, True
    if changed:
        save(st)
    show(st)


def show(st):
    print("estilo:", st["_path"])
    for k in ("name", "arch", "view", "tile", "palette", "light", "outline", "shading"):
        print(f"  {k}: {st.get(k) if st.get(k) not in (None, '') else '(vazio)'}")
    pal = st.get("palette_hex") or []
    print(f"  palette_hex: {len(pal)} cores" if pal else "  palette_hex: (vazio; style --palette-from <imagem>)")
    print(f"  anchor: {anchor_path(st) or '(vazio; style --anchor <imagem aprovada>)'}")
    bad = problems(st)
    print("ESTILO OK" if not bad else "ESTILO COM PROBLEMAS:\n  " + "\n  ".join(bad))
