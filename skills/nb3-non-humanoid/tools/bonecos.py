"""Os bonecos cinza da nb3-non-humanoid, gerados no site do Gemini em vez de desenhados por código.

Para quem mantém a skill. Cada corpo (quadrupede, voador, patas, flutuante) ganha um conjunto de bonecos: primeiro
a folha de poses (o boneco parado na diagonal, de frente, de costas e de lado), depois cada ciclo em cada direção
(parado, mover, atacar, dano, morte; frente, direita, costas), com a pose de cada quadro dita em palavras (as frases
de rig.POSES). Tudo segue os bonecos da nb3-humanoid: os mesmos tons (claro na frente, escuro atrás, cinza médio na
cabeça, contorno quase preto separando as partes) e o mesmo recorte (até 4 figuras numa fileira 16:9, cada uma no
meio do seu quarto da largura, todas na mesma linha do chão, sem caixa nem moldura). A folha de poses leva como
Imagem 1 a folha de poses dos bonecos de gente (cards/bonecos/estilo_humanoide.png), só pelo estilo, pelo recorte e
pela escala: a carta 16:9 da nb3-humanoid com os mesmos pixels numa tela de 2 vezes a largura e a altura, para as
figuras ficarem com um terço da altura da imagem (o site desenha o bicho na escala dos bonecos da Imagem 1);
cada ciclo leva como Imagem 1 o boneco aprovado daquela direção recortado da folha, copiado em cada lugar de quadro.
O boneco é todo do site. O conjunto aprovado vai para cards/bonecos/<corpo>.png e .json, que tools/rig.py usa no
lugar do desenho por código.

O conjunto mora numa pasta de trabalho fora da skill (bonecos/<corpo>/) com ficha.json, plan.json, cards/, raw/,
frames/ e out/:

    python bonecos.py plan    --dir bonecos/quadrupede --body quadrupede      (plano e cartas; --redo <geração>)
    python bonecos.py prompt  --dir bonecos/quadrupede --gen poses
    python bonecos.py check   --dir bonecos/quadrupede --gen poses --extract  (confere e, se passar, recorta)
    python bonecos.py status  --dir bonecos/quadrupede
    python bonecos.py install --dir bonecos/quadrupede --skill <pasta da skill>   (todas as gerações extraídas)
"""

import argparse
import json
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grade as G  # noqa: E402
import layout as L  # noqa: E402
import rig as R  # noqa: E402

R.use_frames(8)     # os bonecos têm sempre 8 quadros por ciclo, como a nb3-humanoid; uma criatura de 4 usa um sim um não

DIRS = ["S", "E", "N"]
POSE_ORDER = ["SE", "S", "N", "E"]
DIR_NAME = {"S": "frente", "E": "direita", "N": "costas", "SE": "diagonal"}
ROW_GRID = ("16:9", (256, 144))   # como as metades da nb3-humanoid: até 4 figuras lado a lado numa imagem 16:9
ROW_MAX = 4
SLOTS = 4           # o recorte da nb3-humanoid: cada figura no meio do seu quarto da largura da imagem
WIDE = 0.85         # figura da folha de poses mais larga que isto do quarto: os ciclos daquela direção vão 3 por imagem
FLOOR = 0.87        # a linha do chão, em fração da altura (onde ficam os pés dos bonecos de gente)
GREY_MIN = 0.55     # parte da figura nas quatro cores do boneco; abaixo disso o site coloriu o boneco
PAL = R.HUMANO
HEX = {k: "#%02X%02X%02X" % c for k, c in PAL.items()}
STYLE = os.path.join(os.path.dirname(HERE), "cards", "bonecos", "estilo_humanoide.png")

MANNEQUIN = {
    "quadrupede": ("a generic four-legged animal (like a dog or a cat, no species details): an oval body, a round head\n"
                   "  with two pointed ears and a short muzzle, a thin tail and four straight legs with round paws"),
    "patas": ("a generic many-legged creature (like a spider): a round body, a small head at the front with two dot eyes and\n"
              "  eight thin jointed legs, four on each side, each bending up at the knee and down to the floor"),
    "voador": ("a generic flying creature (like a bat or a bird, no species details): a small round body, a round head with\n"
               "  two dot eyes, two big wings and two tiny feet, flying in the air"),
    "flutuante": ("a generic floating creature with NO legs (like a small ghost): a rounded head and body in one piece that\n"
                  "  narrows into a wavy trailing hem at the bottom, two short stubby arms and two dot eyes, floating in the air"),
}
MANNEQUIN_GROUND = {"flutuante": ("a generic legless blob creature (like a slime): a rounded body resting on the floor, "
                                  "two dot eyes")}


# ---------------------------------------------------------------- pasta de trabalho
class Set:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: bonecos.py plan --dir {path} --body <corpo>")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        self.body = self.sheet["body"]
        self.w, self.h = self.sheet["size"]
        self.apoio = self.sheet.get("apoio") or R.BODIES[self.body]["apoio"]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def plan(self):
        fp = self.p("plan.json")
        return json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"gens": []}

    def save_plan(self, plan):
        json.dump(plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def gen(self, gid):
        for g in self.plan()["gens"]:
            if g["id"] == gid:
                return g
        raise SystemExit(f"geração '{gid}' não está no plano (bonecos.py status lista)")


def cycles_of(body):
    return [c for c in R.CYCLE_ORDER if c in R.POSES[body]]


SAME = re.compile(r"\(the same as Frame (\d+)\)")


def same_as(body, cycle, k):
    """O quadro que este repete (pela frase "(the same as Frame N)"), ou None."""
    m = SAME.search(R.POSES[body][cycle][k][1])
    return int(m.group(1)) - 1 if m else None


FILL = 0.72         # largura pedida da figura em fração do quarto: o site desenha um pouco maior, e o ciclo de mover
                    # e o de atacar abrem as pernas; com folga, 4 cópias de lado cabem numa fileira sem encostar


def box_size(body):
    """A caixa dos bonecos: o tamanho grande do corpo, reduzido (mesma proporção) até ocupar FILL do quarto da grade
    16:9 de 5,25 px por bloco, a mesma das metades da nb3-humanoid."""
    w, h = R.BODIES[body]["tamanhos"]["grande"]
    gw, gh = ROW_GRID[1]
    room = FILL * gw / SLOTS
    k = min(1.0, room / w, (gh - 2 * L.MARGIN) / h)
    return int(w * k), int(h * k)


def floor_y(gh, row=0, rows=1):
    """A linha do chão (em blocos) da fileira row: com uma fileira, FLOOR da altura; com duas, cada fileira é meia
    altura e tem o seu chão a FLOOR dela."""
    return round(gh / rows * FLOOR) + row * gh // rows


def row_boxes(n, w, h, apoio="chao", slots=SLOTS, row=0, rows=1):
    """n lugares de quadro numa fileira, como na nb3-humanoid: cada um é um quarto da largura (com menos de 4, os do
    meio), a caixa do quadro no meio dele; no chão os pés ficam na linha do chão, no ar a caixa fica no meio da altura.
    Devolve (x, y, fileira, (x0, x1) do lugar)."""
    gw, gh = ROW_GRID[1]
    sw = gw / slots
    first = (slots - n) / 2
    y = floor_y(gh, row, rows) - h + 2 if apoio == "chao" else row * gh // rows + (gh // rows - h) // 2
    out = []
    for i in range(n):
        x0, x1 = round((first + i) * sw), round((first + i + 1) * sw)
        out.append((round((x0 + x1 - w) / 2), y, row, (x0, x1)))
    return out


def wide_dirs(s):
    """As direções em que o boneco aprovado na folha de poses ocupa quase o quarto todo: lado a lado de 4 em 4, as
    cópias encostariam, então os ciclos dela vão em terços (3 por imagem), com a mesma escala e a mesma linha do chão."""
    try:
        g = s.gen("poses")
    except SystemExit:
        return set()
    if not g.get("extracted") or not os.path.exists(s.raw("poses")):
        return set()
    out = set()
    for r in read(s, g, s.raw("poses")):
        b = r["box"]
        if r["n"] and r["bbox"][2] - r["bbox"][0] > WIDE * (b["slot"][1] - b["slot"][0]):
            out.add(b["dir"])
    return out


def build(s):
    w, h = s.w, s.h
    wide = wide_dirs(s)
    aspect, grid = ROW_GRID
    pos = row_boxes(4, w, h, s.apoio)
    boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": 0, "row": row, "slot": list(sl)}
             for (x, y, row, sl), d in zip(pos, POSE_ORDER)]
    gens = [{"id": "poses", "type": "poses", "aspect": aspect, "grid": list(grid), "boxes": boxes}]
    for cyc in cycles_of(s.body):
        n = R.n_frames(s.body, cyc)
        frames = [k for k in range(n) if not (k >= ROW_MAX and same_as(s.body, cyc, k) is not None)]
        for d in DIRS:
            if R.mirror_texts(s.body, cyc, d):          # metade 1 só; a 2 é ela espelhada
                pos = row_boxes(ROW_MAX, w, h, s.apoio)
                boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row, "slot": list(sl)}
                         for (x, y, row, sl), k in zip(pos, range(ROW_MAX))]
                gens.append({"id": f"{cyc}_{d}_h0", "type": "cycle", "cycle": cyc, "dir": d, "aspect": aspect,
                             "grid": list(grid), "boxes": boxes, "slots": ROW_MAX, "espelho": True})
                continue
            if d == "E" and R.side8_texts(s.body, cyc):  # os 8 numa imagem só, duas fileiras de 4
                boxes = []
                for row in range(2):
                    pos = row_boxes(ROW_MAX, w, h, s.apoio, row=row, rows=2)
                    boxes += [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": row * ROW_MAX + i, "row": rw,
                               "slot": list(sl)} for i, (x, y, rw, sl) in enumerate(pos)]
                gens.append({"id": f"{cyc}_{d}", "type": "cycle", "cycle": cyc, "dir": d, "aspect": aspect,
                             "grid": list(grid), "boxes": boxes, "slots": ROW_MAX, "fileiras": 2})
                continue
            if d == "E" and R.side_texts(s.body, cyc):  # poses-chave (1, 3, 5, 7) e depois as do meio (2, 4, 6, 8)
                pos = row_boxes(ROW_MAX, w, h, s.apoio)
                for hi, ks in enumerate(([0, 2, 4, 6], [1, 3, 5, 7])):
                    boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row, "slot": list(sl)}
                             for (x, y, row, sl), k in zip(pos, ks)]
                    gens.append({"id": f"{cyc}_{d}_h{hi}", "type": "cycle", "cycle": cyc, "dir": d, "aspect": aspect,
                                 "grid": list(grid), "boxes": boxes, "slots": ROW_MAX, "intercalado": True})
                continue
            per = 3 if d in wide else ROW_MAX
            nch = -(-len(frames) // per)
            sz = [len(frames) // nch + (1 if i < len(frames) % nch else 0) for i in range(nch)]
            chunks, i0 = [], 0
            for z in sz:
                chunks.append(frames[i0:i0 + z])
                i0 += z
            for ci, ks in enumerate(chunks):
                pos = row_boxes(len(ks), w, h, s.apoio, per)
                boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row, "slot": list(sl)}
                         for (x, y, row, sl), k in zip(pos, ks)]
                gid = f"{cyc}_{d}" + (f"_h{ci}" if len(chunks) > 1 else "")
                gens.append({"id": gid, "type": "cycle", "cycle": cyc, "dir": d, "aspect": aspect,
                             "grid": list(grid), "boxes": boxes, "slots": per})
    return gens


def cmd_plan(a):
    fp = os.path.join(a.dir, "ficha.json")
    if not os.path.exists(fp):
        if not a.body:
            raise SystemExit("diga --body na primeira vez")
        os.makedirs(a.dir, exist_ok=True)
        json.dump({"body": a.body, "size": list(box_size(a.body)), "apoio": R.BODIES[a.body]["apoio"]},
                  open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    s = Set(a.dir)
    for sub in ("cards", "raw", "frames", "out"):
        os.makedirs(s.p(sub), exist_ok=True)
    old = {g["id"]: g for g in s.plan()["gens"]}
    gens = build(s)
    for g in gens:
        prev = old.get(g["id"])
        if prev and prev.get("extracted") and prev["grid"] == g["grid"] and prev["boxes"] == g["boxes"]:
            g["extracted"] = True
        if g["id"] in (a.redo or []):
            src = s.raw(g["id"])
            if os.path.exists(src):
                k = 1
                while os.path.exists(s.p("raw", f"{g['id']}_tentativa{k}.png")):
                    k += 1
                shutil.move(src, s.p("raw", f"{g['id']}_tentativa{k}.png"))
                print(f"{g['id']}: imagem anterior guardada como tentativa {k}")
            g.pop("extracted", None)
    s.save_plan({"gens": gens})
    print(f"bonecos de {s.body}: caixa {s.w}x{s.h}, apoio {s.apoio}, {len(gens)} gerações")
    for g in gens:
        st = "extraída" if g.get("extracted") else ("imagem em raw/" if os.path.exists(s.raw(g["id"])) else "a gerar")
        print(f"  {g['id']:<10} {len(g['boxes'])} quadros, {g['aspect']} {g['grid'][0]}x{g['grid'][1]}   [{st}]")
    print("PLANO OK")


# ---------------------------------------------------------------- prompt
PARTS = {   # (perto, longe, cinza médio) de cada corpo, como braço e perna, braço e perna de trás, cabeça e cintura
    "quadrupede": ("the near legs and the near ear", "the far legs and the far ear", "the head and the tail"),
    "voador": ("the near wing and the near foot", "the far wing and the far foot", "the head"),
    "patas": ("the near legs", "the far legs", "the head"),
    "flutuante": ("the near arm", "the far arm", "the head and the wavy hem at the bottom"),
}


def colors_block(body):
    near, far, mid = PARTS[body]
    return (f"COLORS: ONLY these 4 flat colors, exactly the scheme of the human mannequins (no skin, fur or eye colors, no\n"
            f"  shading, no gradients):\n"
            f"- {HEX[R.NEAR]} light grey: the body (torso) and the parts on the near side, closest to the viewer: {near}.\n"
            f"- {HEX[R.FAR]} dark slate grey: the parts on the far side, behind the body: {far}.\n"
            f"- {HEX[R.BODY]} medium grey: {mid} (like the head and the waist of the human mannequins).\n"
            f"- {HEX[R.LINE]} near-black: a 1-block outline all around the figure AND a 1-block line between touching parts\n"
            f"  (head and body, body and each leg), so every part reads apart; also the two eyes.")


def plan_text(s):
    if s.apoio == "chao" and s.body in MANNEQUIN_GROUND:
        return MANNEQUIN_GROUND[s.body]
    return MANNEQUIN[s.body]


def size_text(s, g):
    b = g["boxes"][0]
    gw, gh = g["grid"]
    n = len(g["boxes"])
    where = (f"its feet on the floor line, {gh - (b['y'] + b['h'] - 2)} blocks above the bottom edge, the same line for all "
             f"{n} figures" if s.apoio == "chao" else f"floating at the middle of the image height, all {n} at the same height")
    ns = g.get("slots", SLOTS)
    part = {4: "quarter", 3: "third"}[ns]
    slots = (f"each figure centered in its own {part} of the image width" if n == ns else
             f"each figure centered in its own place one {part} of the image width wide, the {n} places together in the "
             "middle of the image")
    if g.get("fileiras"):
        slots = (f"two rows of {ns}: the top row stands on a floor line in the upper half of the image, the bottom row on a "
                 f"floor line in the lower half;\n  each figure centered in its own {part} of the image width, in its row")
    if g["type"] == "cycle":
        return (f"SIZE AND PLACE: the image is a {gw}x{gh} grid of pixel blocks. Each figure keeps EXACTLY the size of the "
                f"mannequin in Image 1 and stays in the place of its copy, its feet on the same floor line. Do NOT zoom in\n"
                f"  and do NOT draw it bigger: the empty magenta "
                + ("between the two rows and around the figures" if g.get("fileiras") else "above the figures")
                + f" stays as large as in Image 1;\n  {slots}. "
                "Nothing touches the next figure or the image edge: a clear magenta gap between all of them.")
    return (f"SIZE AND PLACE: the image is a {gw}x{gh} grid of pixel blocks. Each figure fits in about {b['w']}x{b['h']} "
            f"blocks: at most {round(100 * b['h'] / gh)}% of the image height and {round(100 * b['w'] / (gw / ns))}% of "
            f"its {part}'s width, even in side view, {where};\n  {slots}. Nothing touches the next figure or the image "
            "edge: a clear magenta gap between all of them.")


def pose_crop(s, d):
    """O boneco daquela direção na folha de poses aprovada, como o site desenhou (sem mexer nos pixels): uma janela da
    altura toda e de duas vezes a largura do lugar, só com a figura daquele lugar (o resto fica magenta), e o x da
    janela na imagem. Devolve (imagem RGBA, x0)."""
    g = s.gen("poses")
    if not g.get("extracted"):
        raise SystemExit("a folha de poses ainda não foi extraída: entregue e confira a geração poses primeiro")
    src = Image.open(s.raw("poses")).convert("RGB")
    gw, gh = g["grid"]
    k = src.width / gw
    r = next(x for x in read(s, g, s.raw("poses")) if x["box"]["dir"] == d)
    m = r["mask"]
    grow = m.copy()                         # um bloco a mais em volta: o contorno que o site desenhou entre blocos
    grow[1:] |= m[:-1]
    grow[:-1] |= m[1:]
    grow[:, 1:] |= grow[:, :-1].copy()
    grow[:, :-1] |= grow[:, 1:].copy()
    big = np.asarray(Image.fromarray(grow.astype(np.uint8) * 255).resize(src.size, Image.NEAREST)) > 0
    arr = np.asarray(src).astype(int)
    fig = big & (np.abs(arr - [255, 0, 255]).max(-1) > 60)
    rgba = np.zeros(arr.shape[:2] + (4,), np.uint8)
    rgba[..., :3] = np.asarray(src)
    rgba[..., 3] = fig * 255
    b = r["box"]
    sw = b["slot"][1] - b["slot"][0]
    x0 = round(((b["slot"][0] + b["slot"][1]) / 2 - sw) * k)
    x1 = round(((b["slot"][0] + b["slot"][1]) / 2 + sw) * k)
    out = Image.fromarray(rgba).crop((x0, 0, x1, src.height))
    return out, x0


def bottom_card(s, g):
    """A Imagem 1 da geração que refaz só a fileira de baixo do andar de lado: a fileira de cima são os quadros 1 a 4
    aprovados e a de baixo é cada um deles com as pernas de perto e de longe trocadas (o rascunho que o site limpa)."""
    src = s.gen(g["de"])
    gw, gh = src["grid"]
    sw = gw // SLOTS
    canvas = np.zeros((gh, gw, 3), np.uint8)
    canvas[:] = (255, 0, 255)
    rows = g.get("fileiras", 1)
    for b in (src["boxes"] if rows == 2 else g["boxes"]):
        k = b["frame"] % ROW_MAX
        t = np.asarray(Image.open(s.p("frames", f"{g['cycle']}_{g['dir']}_{k}.png")).convert("RGB"))
        if b["frame"] >= ROW_MAX:
            t = swap_legs(t)
        x0 = (b["slot"][0] + b["slot"][1]) // 2 - sw
        y0 = floor_y(gh, b.get("row", 0), rows) - floor_y(gh)
        fig = ~(t == (255, 0, 255)).all(-1)
        for yy, xx in zip(*np.nonzero(fig)):
            Y, X = y0 + yy, x0 + xx
            if 0 <= Y < gh and 0 <= X < gw:
                canvas[Y, X] = t[yy, xx]
    size = Image.open(s.raw(g["de"])).size
    path = s.p("cards", f"{g['id']}.png")
    Image.fromarray(canvas).resize(size, Image.NEAREST).save(path)
    return path


def cycle_card(s, g):
    """A Imagem 1 de um ciclo, no recorte da nb3-humanoid: a imagem 16:9 do tamanho da folha de poses, magenta, com o
    boneco aprovado daquela direção copiado (sem mexer nos pixels) no lugar de cada quadro."""
    src = Image.open(s.raw("poses"))
    crop, x0 = pose_crop(s, g["dir"])
    pg = s.gen("poses")
    k = src.width / pg["grid"][0]
    pb = next(x for x in pg["boxes"] if x["dir"] == g["dir"])
    off = x0 - round((pb["slot"][0] + pb["slot"][1]) / 2 * k)   # a janela em relação ao centro do lugar na folha
    out = Image.new("RGB", src.size, (255, 0, 255))
    gh = g["grid"][1]
    rows = g.get("fileiras", 1)
    for b in g["boxes"]:
        dy = floor_y(gh, b.get("row", 0), rows) - floor_y(gh)      # a fileira de cima sobe o boneco até o chão dela
        out.paste(crop, (round((b["slot"][0] + b["slot"][1]) / 2 * k) + off, round(dy * k)), crop)
    path = s.p("cards", f"{g['id']}.png")
    out.save(path)
    return path


def prev_half(s, g):
    """A metade 1 já aprovada (extraída e com imagem) da metade 2 desta geração, ou None."""
    if g["type"] != "cycle" or not g["id"].endswith("_h1"):
        return None
    try:
        p = s.gen(g["id"][:-1] + "0")
    except SystemExit:
        return None
    return p if p.get("extracted") and os.path.exists(s.raw(p["id"])) else None


def cmd_prompt(a):
    s = Set(a.dir)
    g = s.gen(a.gen)
    grid = f"{g['grid'][0]}x{g['grid'][1]}"
    lock = (f"STRICT GRID: the whole image is a {grid} grid of coarse pixel blocks (each block about 5x5 image\n"
            "  pixels). Crisp square blocks, ZERO anti-aliasing, ZERO blur, ZERO fine lines.\n"
            "- 100% flat solid #FF00FF magenta background everywhere around the figures. No boxes, no frames, no lines\n"
            "  between the figures.\n"
            "- ZERO text, ZERO numbers, ZERO ground, ZERO shadow.")
    camera = "CAMERA: classic 3/4 top-down game camera, the same as Image 1: seen slightly from above, never from below."
    if g["type"] == "poses":
        images = [(STYLE, "os bonecos de gente da nb3-humanoid nas 4 poses (só os tons e o recorte)")]
        lines = "\n".join(f"- Figure {k}{' (left)' if k == 1 else ' (right)' if k == 4 else ''}: {R.FACING[b['dir']]}."
                           for k, b in enumerate(g["boxes"], 1))
        text = f"""Create a NEW {g['aspect']} image: a turnaround of ONE simple flat-grey posing mannequin for a pixel-art game, drawn 4 times
side by side in one row, read left to right, standing still, seen from a different side each time.

ROLE OF IMAGE 1: Image 1 shows the mannequin style of this game, made for HUMAN characters, in the same 4 sides
(diagonal, front, back, side). Copy ONLY its style and its layout, NOT its human body:
- the same 4 flat colors and the same way they split the body by depth: light grey for the torso and the near side,
  dark slate for the far side, medium grey for the head and the waist, near-black outline around everything and
  between touching parts;
- the same flat pixel-art look and the same simple readable shapes;
- the same layout: 4 figures in one row on pure magenta, each one centered in its own quarter of the image width,
  all on the same floor line, nothing else in the image. The figures are SMALL, at the scale of Image 1:
  each one a little shorter than the human figures there, with wide magenta all around; even the side view
  leaves a wide magenta gap on both sides inside its quarter.

THE MANNEQUIN: {plan_text(s)}.
It is a plain posing mannequin, not a finished creature: flat shapes, a clear readable silhouette, the same size,
proportions and shapes in all 4 figures; only the side it is seen from changes. Neutral resting pose.

THE 4 FIGURES, left to right:
{lines}

{colors_block(s.body)}

{size_text(s, g)}

{camera}

{lock}"""
    else:
        d = g["dir"]
        card = bottom_card(s, g) if g.get("de") else cycle_card(s, g)
        n = len(g["boxes"])
        images = [(card, ("o rascunho dos quadros 5 a 8 do andar de lado, com as pernas trocadas" if g.get("limpa") else
                           "o andar de lado: em cima os quadros 1 a 4 aprovados, embaixo o rascunho dos 5 a 8 com as pernas trocadas")
                   if g.get("de") else f"o boneco aprovado, {DIR_NAME[d]}, em cada lugar de quadro ({n})")]
        prev = prev_half(s, g)
        if prev:
            images.append((s.raw(prev["id"]), "as 4 poses-chave aprovadas (quadros 1, 3, 5 e 7)" if g.get("intercalado")
                           else "a metade 1 aprovada desta animação (quadros 1 a 4)"))
        elif g.get("intercalado") and g["id"].endswith("_h1"):
            raise SystemExit("as poses-chave (metade 1) ainda não foram extraídas: entregue e confira a metade 1 primeiro")
        allp = R.POSES[s.body][g["cycle"]]
        mt = (R.mirror_texts(s.body, g["cycle"], d) if g.get("espelho") else
              R.side8_texts(s.body, g["cycle"]) if g.get("fileiras") or g.get("limpa") else
              R.side_texts(s.body, g["cycle"]) if d == "E" else None)
        fb = s.gen(g["de"])["boxes"] if g.get("de") else g["boxes"]   # a fileira de baixo: as 8 frases, a de cima é copiada
        if g.get("de"):
            n = len(fb)
        frames = "\n".join(f"- Figure {i}: {(mt[b['frame']] if mt else SAME.sub(lambda m: '', allp[b['frame']][1]).strip()).rstrip('.')}."
                            + (" (top row: copy it as it is)" if g.get("de") and b["row"] == 0 else "")
                            for i, b in enumerate(fb, 1))
        what = {"idle": "an idle loop", "move": "a looping move cycle drawn in place", "attack": "an attack",
                "hurt": "a hit reaction", "death": "a death; the last frame is held"}[g["cycle"]]
        total = R.n_frames(s.body, g["cycle"])
        ks = [x["frame"] for x in g["boxes"]]
        half = ("" if n == total or g.get("intercalado") else
                f"\nThese are frames {ks[0] + 1} to {ks[-1] + 1} of the {total} frames of the whole animation "
                + ("(the first half)." if g.get("espelho") else
                   "(the first half; the second half is drawn separately)." if ks[0] == 0 else
                   "(the second half, continuing right after the first half)."))
        if g.get("de"):
            half = ("\nThe TOP row (frames 1 to 4) is already approved: copy it EXACTLY, block for block. Change ONLY the "
                    "BOTTOM row (frames 5 to 8).\nThe bottom row is the second half of the same step: each bottom figure "
                    "is the figure right above it with the NEAR\nand FAR legs swapped. Image 1 already shows this swap "
                    "as a rough draft; redraw it clean: the light grey legs are the near\nlegs, drawn IN FRONT, each one "
                    "starting at the outline of the body; the dark slate legs are the far legs, BEHIND the body;\nevery "
                    "leg is ONE color from where it leaves the body down to the paw (no light patch at the top of a dark "
                    "leg).\nDo NOT copy the top row into the bottom row: the bottom figures must keep the swapped legs.")
        elif g.get("fileiras"):
            half = ("\nThese 8 figures are ONE complete walk cycle, read like text: the top row is frames 1 to 4, left to "
                    "right, and the bottom\nrow is frames 5 to 8, left to right; frame 8 leads straight back into frame 1. "
                    "Each frame moves the legs only a\nlittle from the frame before it, so the 8 frames play as one smooth "
                    "step after another.")
        if g.get("intercalado") and not prev:
            half = ("\nThese 4 figures are the 4 KEY POSES of ONE complete walk cycle, evenly spaced (frames 1, 3, 5 and 7 "
                    "of 8);\nthe in-between frames are drawn separately.")
        elif g.get("intercalado"):
            half = ("\nImage 2 shows the 4 key poses of this walk cycle, already drawn and approved (frames 1, 3, 5 and 7 "
                    "of 8). Draw the 4\nIN-BETWEEN poses (frames 2, 4, 6 and 8): each new figure is exactly halfway "
                    "between two neighbouring key poses,\nas its line says. Keep the same mannequin, size, place and "
                    "floor line as Image 2.")
        elif prev:
            half += ("\nImage 2 shows frames 1 to 4 of this same animation, already drawn and approved. These new frames "
                     "CONTINUE the motion\nright after its last figure: do NOT repeat its poses, and keep the same mannequin, "
                     "size, place and floor line.")
        elif g.get("espelho"):
            half += ("\nFrames 5 to 8 will be these same 4 frames mirrored left to right, so in these 4 frames ONLY the legs on "
                     "the LEFT side\nof the image step; the legs on the right side of the image stay planted on the floor.")
        elif n < total:
            half += ("\nThe whole motion takes all 8 frames: in these 4 frames draw ONLY the first part of it, exactly as "
                     "the frame lines say;\ndo NOT squeeze a complete cycle into these 4 frames.")
        layout = ("in two rows of 4,\nthe top row first, each row read left to right" if g.get("fileiras") else
                  "side by side in one\nrow, read left to right")
        role = (f"""ROLE OF IMAGE 1: Image 1 shows this walk cycle of the mannequin {R.FACING[d]}: the top row is the
approved frames 1 to 4, the bottom row a rough draft of frames 5 to 8 with the legs swapped. Keep EVERYTHING of the
top row, and in the bottom row keep the same body, head, tail, size, place and floor line; fix ONLY the legs.""" if g.get("de") else
                f"""ROLE OF IMAGE 1: Image 1 shows the approved mannequin {R.FACING[d]}, standing still, copied once in the place of each
frame. Keep EVERYTHING of it: the same shapes, proportions, size, colors, outline, pixel blocks, place in the image
and floor line. Change ONLY the pose of each copy into the pose of its frame below. Do NOT leave a frame in the
standing pose unless its line asks for it.""")
        if g.get("limpa"):
            fl = "\n".join(f"- Figure {i}: {mt[b['frame']].rstrip('.')}." for i, b in enumerate(g["boxes"], 1))
            text = f"""Edit Image 1: clean up 4 frames of a pixel-art walk cycle of a flat-grey mannequin, side by side in one row, read
left to right. They are frames 5 to 8 of an 8-frame walk; the poses are ALREADY RIGHT in Image 1.

ROLE OF IMAGE 1: Image 1 shows the 4 frames as a rough draft. Keep EVERYTHING of each figure: the same pose, the same
place of every leg and paw, the same shapes, size, place in the image and floor line. Fix ONLY the colors of the legs.

WHAT TO FIX: in Image 1 some dark slate legs have a light grey patch at their top, where they meet the body. Paint each
of those legs dark slate along its WHOLE length, from the belly line down to the paw, with the 1-block outline around it.
- Do NOT change which legs are light and which are dark: a leg whose paw is dark slate in Image 1 stays dark slate, a
  leg whose paw is light grey in Image 1 stays light grey. Do NOT move, swap or redraw any leg.
- The light grey legs are the near legs, IN FRONT; the dark slate legs are the far legs, BEHIND the body.
- In every figure TWO legs are dark slate and TWO are light grey, exactly where Image 1 has them.

THE MANNEQUIN: {plan_text(s)}. In every frame it is {R.FACING[d]}.

THE 4 FRAMES (what each one already shows):
{fl}

{colors_block(s.body)}

SIZE AND PLACE: the same 256x144 grid of pixel blocks as Image 1. Each figure keeps EXACTLY its size and place in
  Image 1, its feet on the same floor line, each one centered in its own quarter of the image width. Do NOT zoom in.

{camera}

{lock}"""
        else:
            text = f"""Edit Image 1 into {n} frames of a pixel-art game animation, {what}: the same flat-grey mannequin, {layout}.{half}

{role}

THE MANNEQUIN: {plan_text(s)}. In every frame it is {R.FACING[d]}.

THE {n} FRAMES (one per figure):
{frames}

{colors_block(s.body)}

{size_text(s, g)}

{camera}

{lock}"""
    for i, (path, what) in enumerate(images, 1):
        print(f"IMAGEM {i}: {path}\n  legenda: Imagem {i}: {what}")
    print(f"FORMATO: {g['aspect']}")
    print(f"SALVAR COMO: {s.raw(g['id'])}")
    print("PROMPT:")
    print(text)


# ---------------------------------------------------------------- check / extract
def regions(g):
    """A área de cada quadro: o lugar dele (um quarto da largura), a altura toda, em blocos."""
    gh = g["grid"][1]
    rows = g.get("fileiras", 1)
    return [(b["slot"][0], b.get("row", 0) * gh // rows, b["slot"][1], (b.get("row", 0) + 1) * gh // rows)
            for b in g["boxes"]]


def read(s, g, image):
    gw, gh = g["grid"]
    rgb, _ = G.sample(image, gw, gh)
    a = G.remove_magenta(rgb)
    fg = a[..., 3] > 0
    lab, sizes = G.components(fg)
    regs = regions(g)
    owner, merged = {}, set()
    for comp in range(1, len(sizes)):
        if sizes[comp] < 3:
            continue
        ys, xs = np.nonzero(lab == comp)
        cy, cx = ys.mean(), xs.mean()
        for i, (x0, y0, x1, y1) in enumerate(regs):
            if x0 <= cx < x1 and y0 <= cy < y1:
                owner[comp] = i
                if ((xs < x0 - 1) | (xs >= x1 + 1) | (ys < y0 - 1) | (ys >= y1 + 1)).mean() > 0.2:
                    merged.add(i)
    res = []
    greys = np.array(list(PAL.values()))
    for i, b in enumerate(g["boxes"]):
        m = np.zeros_like(fg)
        for comp, o in owner.items():
            if o == i:
                m |= lab == comp
        n = int(m.sum())
        bbox = None
        if n:
            ys, xs = np.nonzero(m)
            bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        near = np.abs(rgb[m].astype(int)[:, None, :] - greys[None]).max(-1).min(-1) <= 22 if n else np.array([])
        res.append({"box": b, "mask": m, "n": n, "bbox": bbox, "merged": i in merged,
                    "grey": float(near.mean()) if n else 0.0,
                    "rgb": rgb})
    return res


def cmd_check(a):
    s = Set(a.dir)
    g = s.gen(a.gen)
    image = a.image or s.raw(g["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    im = Image.open(image).convert("RGB")
    W, H = im.size
    want = L.SITE[g["aspect"]]
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o site dá {want[0]}x{want[1]} em {g['aspect']})")
    if abs(W / H - want[0] / want[1]) > 0.03:
        print(f"TAMANHO: a proporção não é {g['aspect']}")
        print("CHECK: GERAR DE NOVO (formato errado)")
        return False
    arr = np.asarray(im).astype(int)
    border = np.concatenate([arr[:4].reshape(-1, 3), arr[-4:].reshape(-1, 3), arr[:, :4].reshape(-1, 3), arr[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso")
        problems.append("fundo")
    rs = read(s, g, image)
    ref_h = {}
    if g["type"] == "cycle" and s.gen("poses").get("extracted"):
        for r in read(s, s.gen("poses"), s.raw("poses")):
            if r["n"]:
                ref_h[r["box"]["dir"]] = r["bbox"][3] - r["bbox"][1]
    for i, r in enumerate(rs, 1):
        b = r["box"]
        label = f"figura {i} ({DIR_NAME[b['dir']]}" + (f", quadro {b['frame'] + 1})" if g["type"] == "cycle" else ")")
        if r["n"] < 30:
            print(f"{label}: VAZIO")
            problems.append("figura faltando")
            continue
        x0, y0, x1, y1 = r["bbox"]
        bad = []
        if r["grey"] < GREY_MIN:
            bad.append(f"CORES: só {r['grey'] * 100:.0f}% da figura nas quatro cores do boneco")
            problems.append("cores")
        if r["merged"]:
            bad.append("JUNTAS: encosta na figura vizinha")
            problems.append("juntas")
        if x0 == 0 or y0 == 0 or x1 == g["grid"][0] or y1 == g["grid"][1]:
            bad.append("CORTADA: encosta na borda da imagem")
            problems.append("cortada")
        print(f"{label}: figura de {x1 - x0}x{y1 - y0}, {r['grey'] * 100:.0f}% nos cinzas" + ("   <- " + "; ".join(bad) if bad else ""))
    if g["type"] == "cycle":
        ok = [r for r in rs if r["n"] >= 30]
        if len(ok) > 1 and all((x["mask"] == ok[0]["mask"]).all() for x in ok[1:]):
            print("QUADROS IGUAIS: os quadros não mudam")
            problems.append("quadros iguais")
        d = g["dir"]
        if d in ref_h and ok and g["cycle"] in ("idle", "move", "hurt"):
            hs = sorted(r["bbox"][3] - r["bbox"][1] for r in ok)
            k = hs[len(hs) // 2] / ref_h[d]
            print(f"altura contra a folha de poses: {k:.2f}x")
            if abs(k - 1) > 0.2:
                print("TAMANHO DO BONECO: o site desenhou o boneco " + ("maior" if k > 1 else "menor") + " que na folha de poses")
                problems.append("tamanho do boneco")
    if problems:
        print("CHECK: GERAR DE NOVO (" + ", ".join(dict.fromkeys(problems)) + ")")
        return False
    print("CHECK OK" + (f", mas olhe a imagem ({', '.join(dict.fromkeys(notes))})" if notes else "")
          + "; as poses pedidas, a direção certa e o mesmo boneco da folha ficam para o olho")
    if a.extract:
        print("---- extract")
        extract(s, g, rs)
    return True


def frame_key(g, b):
    return f"pose_{b['dir']}" if g["type"] == "poses" else f"{g['cycle']}_{b['dir']}_{b['frame']}"


def swap_legs(tile):
    """O mesmo quadro de lado com as pernas trocadas: abaixo da barriga, o cinza claro (pernas de perto) vira o escuro
    (pernas de longe) e o escuro vira o claro. No andar de lado, os quadros 5 a 8 são os 1 a 4 com as pernas de perto
    e as de longe trocadas; o site costuma repetir a fileira de cima igual, então a de baixo sai daqui."""
    near = (tile == PAL[R.NEAR]).all(-1)
    far = (tile == PAL[R.FAR]).all(-1)
    ys = np.nonzero(~(tile == (255, 0, 255)).all(-1))[0]
    mid = (ys.min() + ys.max()) // 2
    rows = [y for y in range(mid, tile.shape[0]) if far[y].sum() >= 3]   # o topo das pernas de longe: a barriga
    if not rows:
        return tile.copy()
    below = np.zeros_like(near)
    below[min(rows):] = True
    out = tile.copy()
    out[near & below] = PAL[R.FAR]
    out[far & below] = PAL[R.NEAR]
    return out


def extract(s, g, rs):
    """Cada quadro: uma janela da altura toda e de duas vezes a largura do lugar, com o centro no centro do lugar, só a
    figura daquele lugar, nas quatro cores do boneco. A janela é a mesma em todas as gerações (mesma grade, mesmos
    lugares, mesma linha do chão), então o tamanho e o lugar da figura valem entre elas; o site costuma desenhar maior
    que o pedido, e a janela larga não corta o rabo nem a pata que passa do lugar."""
    tiles = []
    redone = any(x.get("de") == g["id"] and x.get("extracted") for x in s.plan()["gens"])
    for r in rs:
        b = r["box"]
        if redone and b.get("row") == 1:   # a fileira de baixo já veio da geração que a refez
            continue
        gw, gh = g["grid"]
        sw = gw // SLOTS
        w, h = 2 * sw, gh
        tile = np.zeros((h, w, 3), np.uint8)
        tile[:] = (255, 0, 255)
        layers = R.to_layers(np.where(r["mask"][..., None], r["rgb"], np.array([255, 0, 255], np.uint8)), PAL)
        rgb = R.to_rgb(layers, PAL)
        x0 = (b["slot"][0] + b["slot"][1]) // 2 - sw
        y0 = floor_y(gh, b.get("row", 0), g.get("fileiras", 1)) - floor_y(gh)   # o chão da fileira vai para o chão do quadro
        for yy in range(h):
            for xx in range(w):
                Y, X = y0 + yy, x0 + xx
                if 0 <= Y < gh and 0 <= X < gw and r["mask"][Y, X]:
                    tile[yy, xx] = rgb[Y, X]
        if b["frame"] in g.get("flip", []):   # quadro em que o site mexeu a perna do outro lado: espelhado
            tile = np.ascontiguousarray(tile[:, ::-1])
        if g.get("limpa"):   # o site pinta as pernas de perto um tom abaixo do claro (lê como cinza médio): voltam ao claro
            ys = np.nonzero(~(tile == (255, 0, 255)).all(-1))[0]
            low = np.zeros(tile.shape[:2], bool)
            low[ys.max() - 11:] = True
            tile[low & (tile == PAL[R.BODY]).all(-1)] = PAL[R.NEAR]
        if g.get("troca") and b["frame"] >= ROW_MAX:   # a fileira de baixo: a de cima com as pernas trocadas
            tile = swap_legs(tiles[b["frame"] - ROW_MAX])
        path = s.p("frames", f"{frame_key(g, b)}.png")
        Image.fromarray(tile).save(path)
        tiles.append(tile)
        if g.get("espelho"):    # a metade 2: o mesmo quadro espelhado (a janela é centrada no lugar, o espelho não anda)
            Image.fromarray(np.ascontiguousarray(tile[:, ::-1])).save(s.p("frames", f"{g['cycle']}_{b['dir']}_{b['frame'] + ROW_MAX}.png"))
    k = 5
    gap = 2
    W = sum(t.shape[1] for t in tiles) + gap * (len(tiles) + 1)
    H = max(t.shape[0] for t in tiles) + 2 * gap
    prev = np.zeros((H, W, 3), np.uint8)
    prev[:] = (40, 38, 46)
    x = gap
    for t in tiles:
        m = ~((t[..., 0] == 255) & (t[..., 1] == 0) & (t[..., 2] == 255))
        sub = prev[gap:gap + t.shape[0], x:x + t.shape[1]]
        sub[m] = t[m]
        x += t.shape[1] + gap
    out = s.p("out", f"{g['id']}_preview.png")
    Image.fromarray(prev).resize((W * k, H * k), Image.NEAREST).save(out)
    plan = s.plan()
    for x in plan["gens"]:
        if x["id"] == g["id"]:
            x["extracted"] = True
    s.save_plan(plan)
    print(f"{len(tiles)} quadros em frames/; prévia: {out}")
    print("EXTRACT OK")


# ---------------------------------------------------------------- status / install
def cmd_flip(a):
    """Espelha quadros de uma geração já extraída (o site mexeu a perna do lado errado) e extrai de novo."""
    s = Set(a.dir)
    plan = s.plan()
    g = next((x for x in plan["gens"] if x["id"] == a.gen), None)
    if not g:
        raise SystemExit(f"geração '{a.gen}' não está no plano")
    ks = sorted({int(k) - 1 for k in a.frames})
    have = [b["frame"] for b in g["boxes"]]
    if any(k not in have for k in ks):
        raise SystemExit(f"quadros de {a.gen}: " + ", ".join(str(k + 1) for k in have))
    g["flip"] = sorted(set(g.get("flip", [])) ^ set(ks))
    s.save_plan(plan)
    print(f"{a.gen}: quadros espelhados: " + (", ".join(str(k + 1) for k in g["flip"]) or "nenhum"))
    extract(s, g, read(s, g, s.raw(g["id"])))


def cmd_troca(a):
    """Andar de lado em duas fileiras: liga ou desliga fazer a fileira de baixo com a de cima de pernas trocadas."""
    s = Set(a.dir)
    plan = s.plan()
    g = next((x for x in plan["gens"] if x["id"] == a.gen), None)
    if not g or not g.get("fileiras"):
        raise SystemExit(f"'{a.gen}' não é uma geração de duas fileiras")
    g["troca"] = not g.get("troca")
    s.save_plan(plan)
    print(f"{a.gen}: fileira de baixo " + ("feita da de cima com as pernas trocadas" if g["troca"] else "como o site desenhou"))
    extract(s, g, read(s, g, s.raw(g["id"])))


def cmd_status(a):
    s = Set(a.dir)
    nxt = None
    for g in s.plan()["gens"]:
        st = "extraída" if g.get("extracted") else ("imagem em raw/, falta conferir" if os.path.exists(s.raw(g["id"])) else "a gerar")
        nxt = nxt or (None if g.get("extracted") else g["id"])
        print(f"{g['id']:<10} {st}")
    print(f"próxima: {nxt}" if nxt else "todas extraídas: bonecos.py install")


def cmd_install(a):
    s = Set(a.dir)
    gens = s.plan()["gens"]
    missing = [g["id"] for g in gens if not g.get("extracted")]
    if missing and not a.parcial:
        raise SystemExit("faltam extrair: " + ", ".join(missing) + " (--parcial instala o que já há; o resto fica no desenho por código)")
    tiles, meta = [], {}
    y = 0
    for g in gens:
        if not g.get("extracted"):
            continue
        keys = [frame_key(g, b) for b in g["boxes"]]
        if g.get("espelho"):
            keys += [f"{g['cycle']}_{b['dir']}_{b['frame'] + ROW_MAX}" for b in g["boxes"]]
        for key in keys:
            if key in meta:     # a fileira de baixo refeita numa geração à parte: já está
                continue
            t = np.asarray(Image.open(s.p("frames", f"{key}.png")).convert("RGB"))
            meta[key] = [0, y, t.shape[1], t.shape[0]]
            tiles.append(t)
            y += t.shape[0]
    for cyc in cycles_of(s.body):
        for d in DIRS:
            for k in range(R.n_frames(s.body, cyc)):
                key = f"{cyc}_{d}_{k}"
                src = same_as(s.body, cyc, k)
                if key not in meta and src is not None and f"{cyc}_{d}_{src}" in meta:
                    meta[key] = meta[f"{cyc}_{d}_{src}"]
    W = max(t.shape[1] for t in tiles)
    atlas = np.zeros((y, W, 3), np.uint8)
    atlas[:] = (255, 0, 255)
    yy = 0
    for t in tiles:
        atlas[yy:yy + t.shape[0], :t.shape[1]] = t
        yy += t.shape[0]
    dest = os.path.join(a.skill, "cards", "bonecos")
    os.makedirs(dest, exist_ok=True)
    Image.fromarray(atlas).save(os.path.join(dest, f"{s.body}.png"), optimize=True)
    json.dump({"body": s.body, "box": [s.w, s.h], "janela": "2 lugares de largura, altura toda", "paleta": "humano", "quadros": 8, "frames": meta,
               "source": "gerados no site do Gemini (bonecos.py)"},
              open(os.path.join(dest, f"{s.body}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(meta)} quadros de {s.body} em {dest}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--dir", required=True)
    p.add_argument("--body", choices=list(R.BODIES))
    p.add_argument("--redo", nargs="*")
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("prompt")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.set_defaults(fn=cmd_prompt)
    p = sub.add_parser("check")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.add_argument("--image")
    p.add_argument("--extract", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("flip", help="espelha quadros de uma geração extraída (números de quadro do ciclo, de 1 a 8)")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.add_argument("frames", nargs="+")
    p.set_defaults(fn=cmd_flip)
    p = sub.add_parser("troca", help="andar de lado: a fileira de baixo vira a de cima com as pernas trocadas (liga/desliga)")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.set_defaults(fn=cmd_troca)
    p = sub.add_parser("status")
    p.add_argument("--dir", required=True)
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("install")
    p.add_argument("--dir", required=True)
    p.add_argument("--skill", required=True, help="a pasta da skill nb3-non-humanoid")
    p.add_argument("--parcial", action="store_true")
    p.set_defaults(fn=cmd_install)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
