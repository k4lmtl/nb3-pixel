"""Os prompts das criaturas para o site grátis, montados a partir da ficha, do plano e do estilo do projeto.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

import re

import estilo as ES
import layout as L
import rig

CAMERA = {
    "topdown4": ("classic 3/4 top-down game camera, the same as the game's characters: the creature is seen slightly from\n"
                 "above, showing its top and its front, back or side; nothing is seen from below."),
    "side2": "flat 2D side-scroller camera: the creature is seen straight from the side, with no top view and no perspective.",
}

BODY_PLAN = {
    "quadrupede": "a four-legged animal: a body, a head, a tail and four legs",
    "patas": "a creature with many thin jointed legs (eight, like a spider) around a round body",
    "voador": "a flying creature with two wings, seen in the air",
    "flutuante": "a floating creature with no legs: a rounded body that ends in a trailing tail or a wavy hem",
}
BODY_PLAN_GROUND = {"flutuante": "a creature with no legs: a rounded body resting on the floor"}

CYCLE_TEXT = {
    "idle": "an idle loop: it stays in place",
    "move": "a looping move cycle drawn in place: it does not travel across the box",
    "attack": "an attack, played once",
    "run": "a looping run cycle drawn in place: it does not travel across the box",
    "hurt": "a hit reaction, played once",
    "death": "a death, played once; the last frame is held",
}

TAIL = ("- 100% flat solid #FF00FF magenta background, crisp square pixel blocks, ZERO blur, ZERO anti-aliasing,\n"
        "  ZERO text, ZERO numbers, ZERO labels, clean magenta {gap}.")


def body_plan(sheet):
    b = sheet["body"]
    if sheet.get("apoio") == "chao" and b in BODY_PLAN_GROUND:
        return BODY_PLAN_GROUND[b]
    return BODY_PLAN[b]


def _mannequin_rule(things, recorte=False):
    if recorte:
        return ("In each place a simple grey mannequin (light grey near side, dark slate far side, medium grey head,\n"
                "  near-black outline) shows the creature's body plan, pose, facing, place and size. Draw the creature over\n"
                "  each mannequin in the same pose, at the same size and in the same place, so the creature replaces it\n"
                f"  completely. Do NOT draw the grey mannequin or any frame line: around {'the figure' if things == 'box' else 'and between the ' + things} the\n"
                "  background stays pure magenta.\n"
                "- The checkerboard on the mannequins is a RULER: each little square of it is ONE pixel block. Draw with squares\n"
                "  of that size. Do NOT draw the checkerboard itself.")
    return ("Inside each box a simple grey mannequin made of flat grey shapes shows the creature's body plan, pose,\n"
            "  facing, place and size in that box. Draw the creature over the mannequin in the same pose, at the same size\n"
            "  and in the same place, so the creature replaces it completely. The faint checker inside each box marks the\n"
            "  size of ONE pixel block. Do NOT draw the grey boxes, the checker, the grey mannequin or any frame line:\n"
            f"  around and between the {things} the background stays pure magenta, and nothing goes outside a box.")


def _grid_lock(sheet, style, gen, n, things):
    gw, gh = gen["grid"]
    px = L.px_per_block(gen["aspect"], gen["grid"])
    outline = ES.outline_text(style, "1px closed dark colored outline")
    shading = ES.shading_text(style)
    look = ES.look_lines(style, sheet.get("colors", ""))
    lines = ["STRICT GRID & STYLE LOCK:",
             f"- The whole image is a {gw}x{gh} grid of coarse virtual pixel blocks, and every "
             + ("mannequin" if gen.get("recorte") else "box") + " sits on it. Draw every",
             f"  {things.removesuffix('s')} on that same grid: no detail smaller than one block, no thin lines finer than a block.",
             "- Coarse chunky virtual pixel blocks: each block is one "
             + ("checker square of the mannequins" if gen.get("recorte") else "checker square")
             + f" of Image 2, about {px:.4g}x{px:.4g} image",
             "  pixels. ZERO sub-pixel fine lines, ZERO texture or dithering finer than one block.",
             f"- {outline}; {shading}."]
    if look:
        lines.append(f"- {look}")
    lines.append("- Every pixel of the creature is fully opaque, even for a ghost or a slime: no see-through parts, no glow or\n"
                 "  haze fading into the background.")
    lines.append("- No ground, no floor, no cast shadow, no background scenery, no motion lines, no impact effects.")
    lines.append(TAIL.format(gap=f"gap between all {n} {things}" if n > 1 else "all around it"))
    return "\n".join(lines)


def _detail(sheet, d):
    key = {"S": "front", "N": "back", "E": "side", "R": "side", "SE": "front"}[d]
    t = (sheet.get(key) or "").strip().rstrip(".")
    return f" {t[0].upper()}{t[1:]}." if t else ""


def _creature(sheet):
    what = sheet["what"].strip().rstrip(".")
    return f"{what}. Body plan: {body_plan(sheet)}."


def _size_lock(gen, man_sizes):
    mw = max(w for w, _ in man_sizes)
    mh = max(h for _, h in man_sizes)
    b = gen["boxes"][0]
    where = f"in a {b['w']}x{b['h']} area" if gen.get("recorte") else f"inside a {b['w']}x{b['h']} box"
    # o tamanho também em pixels da imagem: com o boneco pequeno na carta o site tende a desenhar a criatura
    # 1,5 a 2 vezes maior (o morcego e o pássaro saíram assim em 21/12)
    px = L.px_per_block(gen["aspect"], gen["grid"])
    gh = gen["grid"][1]
    img = (f"\n  In the image that is about {round(mw * px)} image pixels wide and {round(mh * px)} tall, only about "
           f"{round(100 * mh / gh)}% of the image height; do NOT enlarge it.")
    if mh > 40:
        return (f"SIZE LOCK: the creature is exactly the size of the grey mannequin: about {mh} pixel blocks tall and {mw}\n"
                f"  wide, {where}, with magenta all around it. Keep the whole creature inside that area: it never\n"
                f"  grows taller, never touches the top or the bottom of the image." + img)
    return (f"SIZE LOCK: the creature is SMALL: only about {mh} pixel blocks tall and {mw} wide, the size of the grey\n"
            f"  mannequin, {where}, with magenta all around it. It never fills the image height." + img)


def ref1(sheet, style, gen, man_sizes, img1_kind="look"):
    """O modelo da criatura parada, uma caixa por lado: a folha de poses (diagonal, frente, costas, lado) no top-down,
    ou os lados numa fileira num plano antigo; R de lado. img1_kind "poses": a Imagem 1 é a folha de acabamento de
    criatura ampliada até o bloco desta grade."""
    n = len(gen["boxes"])
    rows = len({b["row"] for b in gen["boxes"]})
    rc = gen.get("recorte")
    word = "Figure" if rc else "Box"
    boxes = "\n".join(f"- {word} {k}: {rig.FACING[b['dir']]}.{_detail(sheet, b['dir'])}"
                      for k, b in enumerate(gen["boxes"], 1))
    b = gen["boxes"][0]
    one = n == 1
    if rc:
        head = (f"Create a NEW {gen['aspect']} image: a turnaround of one pixel-art game creature at rest, drawn {n} times,\n"
                f"once over each grey mannequin of Image 2 and seen from a different side in each, "
                + ("2 on top and 2 below, left\nto right, top row first." if rows > 1 else "side by side in one row,\nleft to right."))
        layout = (f"- Image 2 gives the ONLY layout: {n} grey mannequins on magenta, each centered in its own "
                  + ("quarter of the\n  image, 2 on top and 2 below." if rows > 1 else "quarter of the\n  image width, on the same floor line."))
    else:
        layout = f"- Image 2 gives the ONLY layout: {n} grey box{'es' if n > 1 else ''} of {b['w']}x{b['h']} pixel blocks on magenta."
    if rc and one:
        head = (f"Create a NEW {gen['aspect']} image: one pixel-art game creature at rest, drawn ONE time, over the grey mannequin of Image 2.")
        layout = "- Image 2 gives the ONLY layout: 1 grey mannequin on magenta, in the middle of the image."
    head = head if rc else (f"Create a NEW {gen['aspect']} image: one pixel-art game creature at rest, drawn inside the grey box of Image 2."
            if one else
            f"Create a NEW {gen['aspect']} image: a turnaround of one pixel-art game creature at rest, drawn {n} times,\n"
            f"once inside each grey box of Image 2 and seen from a different side in each, "
            + ("left to right, top row first." if rows > 1 else "side by side in one row, left to right."))
    same = ("" if one else
            f"\nThe SAME creature in every {word.lower()}: same colors, size, proportions, markings and details; only the side it is\n"
            "seen from changes.")
    return f"""{head}

ROLE OF EACH IMAGE:
{_img1_line(img1_kind, gen)}
{layout}
  {_mannequin_rule(('figures' if rc else 'boxes') if n > 1 else 'box', rc)}
  {_size_lock(gen, man_sizes)}

CAMERA: {CAMERA[sheet['view']]}

THE CREATURE: {_creature(sheet)}
{boxes}{same}{_de_pe(sheet, word.lower())}

{_grid_lock(sheet, style, gen, n, 'creatures' if n > 1 else 'creature')}"""


def _de_pe(sheet, word):
    """Parada: as patas no chão. Sem isto o site desenha a pata de trás no ar, como fez com o pé da cavaleira."""
    if sheet["body"] != "quadrupede" or sheet.get("apoio") != "chao":
        return ""
    return (f"\nLegs: it stands still on four straight legs, every paw flat on the floor in every {word}. The far legs are only a few blocks\n"
            "higher than the near ones, because of the camera, as on the mannequins. ZERO lifted paw, ZERO step.")


def _img1_line(kind, gen):
    if kind == "poses":
        return (f"- Image 1 is a DIFFERENT creature in the same 4 poses, drawn at exactly the pixel block size to use.\n"
                "  Use it ONLY for the pixel block size (match it EXACTLY), the outline, the shading and the light direction.\n"
                "  Do NOT copy anything else from Image 1: not its species, shape, colors or markings; draw only the creature\n"
                "  described below.")
    return ("- Image 1 shows the project's pixel-art look. Use it ONLY for the pixel block size, the outline, the shading,\n"
            "  the light direction and the color mood. Do NOT copy anything from Image 1: none of its characters or objects;\n"
            "  draw only the creature described below.")


SIDE_WORD = {"SE": "diagonal", "S": "front", "N": "back", "E": "right side"}
PLACE = {4: ("the FIRST figure from the left", "the SECOND figure from the left", "the THIRD figure from the left",
             "the LAST figure, on the right"),
         3: ("the FIRST figure from the left", "the MIDDLE figure", "the LAST figure, on the right")}


EM_DUAS = ("the TOP LEFT figure", "the TOP RIGHT figure", "the BOTTOM LEFT figure", "the BOTTOM RIGHT figure")


def sheet_role(sides, dirs, n):
    """A Imagem 1 é a folha aprovada inteira: diz qual figura vale para a direção, e que as outras só mostram a mesma
    criatura de outros lados. sides: as direções da folha, da esquerda para a direita."""
    listed = ", ".join(f"{k} {SIDE_WORD[d]}" for k, d in enumerate(sides, 1))
    head = (f"- Image 1 is the approved creature sheet: ONE creature at rest, seen from {len(sides)} sides ({listed}).\n")
    keep = ("  Draw that SAME creature in every frame: same design, colors, proportions, outline and pixel size.\n"
            "  Use Image 1 ONLY for the look. The pose, the place and the size of every frame come ONLY from Image 2.\n")
    no_copy = "  Do NOT copy the layout or the resting poses of Image 1: the result is NOT a turnaround sheet."
    if len(dirs) == 1:
        k = sides.index(dirs[0])
        others = ", ".join(f"{i} {SIDE_WORD[d]}" for i, d in enumerate(sides, 1) if i != k + 1)
        return (head + f"  For this animation use FIGURE {k + 1}, {PLACE[len(sides)][k]}: {rig.FACING[dirs[0]]}.\n"
                f"  The other figures ({others}) are there ONLY to show the same creature from other sides: do NOT draw them.\n"
                + keep + no_copy + f" All {n} frames\n  have the SAME facing, and each one is a different moment of the movement.")
    rows = "; ".join(f"row {r} uses FIGURE {sides.index(d) + 1} ({SIDE_WORD[d]})" for r, d in enumerate(dirs, 1))
    unused = [f"{i} {SIDE_WORD[d]}" for i, d in enumerate(sides, 1) if d not in dirs]
    return (head + f"  Each row of the result has one facing: {rows}.\n"
            + (f"  Do NOT draw figure {', '.join(unused)}.\n" if unused else "") + keep + no_copy
            + "\n  In a row, every frame has the SAME facing and is a different moment of the movement.")


def cycle(sheet, style, gen, poses, man_sizes, sides=None):
    """Os quadros de um ciclo: uma direção (quebrando em fileiras) ou várias, uma fileira por direção. sides: as direções
    da folha aprovada, quando ela vai inteira como Imagem 1; None = o recorte da direção."""
    cyc = gen["cycle"]
    n = len(gen["boxes"])
    dirs = gen["dirs"]
    b = gen["boxes"][0]
    per_dir = len(poses)
    rows = len({x["row"] for x in gen["boxes"]})
    if len(dirs) == 1:
        order = "read left to right" + (", top row first" if rows > 1 else "")
        img1 = (f"- Image 1 shows the creature, already approved, {rig.FACING[dirs[0]]}. Draw that SAME creature in every\n"
                "  frame: same design, colors, proportions, outline and pixel size; only the pose changes.")
        facing = f"\nIn every frame it is {rig.FACING[dirs[0]]}.{_detail(sheet, dirs[0])}"
        frame_lines = "\n".join(f"- Frame {k}: {t.strip().rstrip('.')}." for k, (_, t) in enumerate(poses, 1))
        frames_head = f"THE {n} FRAMES ({CYCLE_TEXT[cyc]}):"
    else:
        order = f"one row per facing, {per_dir} frames per row, each row read left to right"
        img1 = ("- Image 1 shows the creature, already approved, from each side. Draw that SAME creature in every frame:\n"
                "  same design, colors, proportions, outline and pixel size; only the pose and the facing change.")
        facing = ""
        parts = []
        for r, d in enumerate(dirs, 1):
            parts.append(f"Row {r}: {rig.FACING[d]}.{_detail(sheet, d)}")
        frame_lines = ("\n".join(parts) + "\nIn every row, the same frames, left to right:\n"
                       + "\n".join(f"- Frame {k}: {t.strip().rstrip('.')}." for k, (_, t) in enumerate(poses, 1)))
        frames_head = f"THE {per_dir} FRAMES OF EACH ROW ({CYCLE_TEXT[cyc]}):"
    if sides:
        img1 = sheet_role(sides, dirs, n)
    size_lock = _size_lock(gen, man_sizes)
    rc = gen.get("recorte")
    where = "over each grey mannequin" if rc else "inside each grey box"
    layout = (f"- Image 2 gives the ONLY layout: {n} grey mannequins on magenta, each centered in its own quarter of the image\n"
              "  width, on the same floor line." if rc else
              f"- Image 2 gives the ONLY layout: {n} grey boxes of the same size ({b['w']}x{b['h']} pixel blocks each) on magenta.")
    return f"""Create a NEW {gen['aspect']} image: {n} frames of a pixel-art game creature animation, the creature drawn once
{where} of Image 2, {order}.

ROLE OF EACH IMAGE:
{img1}
{layout}
  {_mannequin_rule('frames', rc)}
  The creature keeps the SAME size in every frame.
  {size_lock}

CAMERA: {CAMERA[sheet['view']]}

THE CREATURE: {_creature(sheet)}{facing}

{frames_head}
{frame_lines}

{_grid_lock(sheet, style, gen, n, 'frames')}"""


MOVE = {"idle": "standing still and breathing", "move": "moving in place", "run": "running in place", "attack": "attacking once", "hurt": "reacting to a hit",
        "death": "dying, and the last frame is held"}
MOVE_BODY = {"quadrupede": {"move": "walking in place", "run": "running in place, a gallop"}, "voador": {"idle": "hovering in place, wings beating slowly",
             "move": "flying in place", "run": "flying fast in place"}, "patas": {"move": "crawling in place", "run": "scurrying in place"},
             "flutuante": {"idle": "floating in place", "move": "drifting in place", "run": "rushing in place"}}


def _linhas(rows):
    """"rows 23, 24, 23 and 22"."""
    rows = [str(r) for r in rows]
    return ", ".join(rows[:-1]) + " and " + rows[-1]


TIPO_EN = {"cao": "dog", "gato": "cat", "rato": "rat", "cavalo": "horse", "urso": "bear", "aranha": "spider", "morcego": "bat"}
SEM_BONECO = {"quadrupede": "ears, tail, muzzle, mane or horns", "voador": "beak, ears, feathers or tail", "patas": "head, jaws, shell or tail",
              "flutuante": "hem, arms, hood or horns"}


def limb_word(corpo):
    return {"quadrupede": "of the 4 legs", "voador": "wing", "patas": "leg", "flutuante": "arm"}.get(corpo, "limb")


def _aparencia(sheet, d, corpo):
    """O que a Imagem 1 decide, um item por linha: as partes que a ficha descreve deste lado, e a luz e a sombra."""
    campo = {"S": "front", "SE": "front", "E": "side", "R": "side", "NE": "back", "N": "back"}.get(d, "side")
    texto = str(sheet.get(campo, "")).strip().rstrip(".")
    partes = [x.strip() for x in re.split(r",\s*(?:and\s+)?|;\s*|:\s+", texto) if len(x.strip()) > 3]
    linhas = [f"  * {x}." for x in partes[:8]]
    linhas.append(f"  * {SEM_BONECO.get(corpo, 'ears, tail or horns')}, where the creature has them: the shape and the size of Image 1 in ALL the frames.\n"
                  "    They may swing a little with the movement, but they never turn into those of the mannequin.")
    linhas.append("  * colors and shading: every light and shadow of Image 1, with 3-4 tones of each color, lighter on top, darker in the folds, under the body and on the far side.\n"
                  "    ZERO flat one-color body.")
    return "\n".join(linhas)


def cycle_vestido(c, gen, sides, em_duas=False):
    """Uma metade da animação sobre os manequins. c: a criatura (cria.Creature); sides: as direções da folha, em ordem (em_duas: 2 em cima e 2 embaixo). O boneco padrão, cinza e em
    xadrez, dá só a pose, o lugar e o tamanho, e a aparência inteira vem da folha; numa geração pedida antes com o manequim vestido (sem "boneco"), as
    áreas de cor dele dizem onde fica cada parte."""
    sheet, style, pele = c.sheet, c.style, c.pele()
    padrao = c.padrao(gen)
    cyc, d = gen["cycle"], gen["dirs"][0]
    allf = rig.frames(c.body, cyc)
    ks = [b["frame"] for b in gen["boxes"]]
    n, N = len(ks), len(allf)
    gw, gh = gen["grid"]
    W, H = L.SITE[gen["aspect"]]
    px = f"{W / gw:.2f}".rstrip("0").rstrip(".")
    first, last = ks[0] + 1, ks[-1] + 1
    move = MOVE_BODY.get(c.body, {}).get(cyc, MOVE[cyc])
    if c.body == "flutuante" and c.apoio == "chao":
        move = {"idle": "resting and wobbling", "move": "hopping in place", "run": "hopping fast in place"}.get(cyc, MOVE[cyc])
    cods = [c.man(gen, b, allf[b["frame"]][0]) for b in gen["boxes"]]
    tops = [b["y"] + int((m > 0).any(1).argmax()) for b, m in zip(gen["boxes"], cods)]
    ends = [b["y"] + m.shape[0] - 1 - int((m > 0).any(1)[::-1].argmax()) for b, m in zip(gen["boxes"], cods)]
    high = max(int((m > 0).any(1).sum()) for m in cods)
    wide = max(int((m > 0).any(0).sum()) for m in cods)
    zonas, cabeca = pele.fatos(d) if pele else ([], None)
    partes = "\n".join(f"  * {nome} ({hexa} in Image 1): on the {' and the '.join(onde)}." for nome, hexa, onde in zonas)
    limbs = {"voador": "wing", "flutuante": "arm"}.get(c.body, "leg")
    olhos = d not in ("N",)
    outline = ES.outline_text(style, "1px closed dark colored outline")
    shading = ES.shading_text(style)
    look = ES.look_lines(style, sheet.get("colors", ""))
    k = sides.index(d) if d in sides else 0
    outras = len(sides) - 1
    lugar = ("the ONLY figure" if not outras else EM_DUAS[k] if em_duas else PLACE.get(len(sides), PLACE[4])[k])
    what = sheet["what"].strip().rstrip(".")
    metade = N > n
    filas = sorted({b["row"] for b in gen["boxes"]})
    duas, por = len(filas) > 1, sum(b["row"] == filas[0] for b in gen["boxes"])
    ORD = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")
    linhas = []
    chaos = [max(e for e, b in zip(ends, gen["boxes"]) if b["row"] == f) for f in filas]
    for i, (b, f) in enumerate(zip(gen["boxes"], ks), 1):
        fila = filas.index(b["row"])
        chao = chaos[fila]
        lugar_ = f" ({'top' if fila == 0 else 'bottom'} row, {ORD[(i - 1) % por]} from the left)" if duas else ""
        linhas.append(f"- Frame {i}{lugar_}: {allf[f][1].strip().rstrip('.')}.")
        if c.body == "quadrupede" and cyc != "death" and pele:
            onde = []
            for nome, x, y in pele.patas(d, allf[f][0]):
                alto = chao - (b["y"] + y)
                folga = 3 if "far" in nome or ("back" in nome and d == "S") or ("front" in nome and d == "N") else 1
                onde.append(f"{nome} at column {b['x'] + x}, " + ("at the floor line" if alto <= folga else f"{alto} up"))
            linhas.append(f"  The 4 paws, from left to right (N up = N blocks above the floor line): {'; '.join(onde)}.")
    frames = "\n".join(linhas)
    pernas = ""
    if c.body == "quadrupede":
        pernas = ("\n- FOUR LEGS IN EVERY FRAME: 2 front and 2 back." + (f" The 2 far legs are the {'dark grey' if padrao else 'darker'} shapes behind the {'light grey' if padrao else 'lighter'} near legs: draw each one where it shows,\n"
                  f"  complete down to its paw, with its own outline and a slightly darker shade of the same {'color' if padrao else 'fur'}. ZERO frame with only two legs." if d in ("E", "R") else
                  " The back legs show between or beside the front ones only where the mannequin shows them."))
    elif c.body == "patas":
        pernas = "\n- EIGHT LEGS: draw every leg that the mannequin shows, each one with its own outline."
    sola = "lowest paws or feet" if c.apoio == "chao" else "lowest points"
    if duas:
        fim = [f"{'top' if k == 0 else 'bottom'} row: they start on rows {_linhas([y for y, b in zip(tops, gen['boxes']) if b['row'] == f])}, {sola} on rows "
               f"{_linhas([y for y, b in zip(ends, gen['boxes']) if b['row'] == f])}" for k, f in enumerate(filas)]
        meio = [max(ends[:por]) + 1, min(tops[por:]) - 1]
        forma = (f"{n} frames, 2 rows of {por}, read left to right, top row first (frames 1 to {por} on top, {por + 1} to {n} below), all of one "
                 f"{'looping ' if rig.CYCLES[cyc]['loop'] else ''}animation.")
        lugares = "- PLACE, in block rows counted from the top of the image (the same as the mannequins):\n  " + ";\n  ".join(fim) + f""".
- TWO ROWS: rows {meio[0]} to {meio[1]} are pure magenta from side to side. The {por} creatures of each row stand on the same floor line, each one in the middle of
  its own {'quarter' if por == 4 else 'half' if por == 2 else 'part'} of the width. The bottom row is as big as the top row: do NOT enlarge any creature to fill the space, do NOT let two creatures touch.
- ORDER: the movement goes on from frame {por} (top right) to frame {por + 1} (bottom left). The bottom row is NOT a copy of the top row{'; after frame ' + str(n) + ' comes frame 1 again' if rig.CYCLES[cyc]['loop'] else ''}."""
    else:
        forma = (f"a horizontal strip of {n} frames ({f'frames {first} to {last} of {N} in one looping animation' if rig.CYCLES[cyc]['loop'] else f'frames {first} to {last} of {N} in one animation'}),"
                 " read left to right.")
        lugares = (f"- PLACE, in block rows counted from the top of the image (the same as the mannequins): the creatures start on rows {_linhas(tops)}, {sola} on"
                   f" rows {_linhas(ends)}.")
    if padrao:
        bicho = TIPO_EN.get(str(sheet.get("tipo") or ""), "creature")
        sem = SEM_BONECO.get(c.body, "ears, tail or horns")
        lados = (f"Lighter {limbs}s are the near ones, darker {limbs}s are the far ones." if d in ("E", "R") else
                 f"Lighter {limbs}s are on its RIGHT side, darker {limbs}s on its LEFT side: the two greys only tell them apart.")
        lugares = lugares.replace("(the same as the mannequins):", "(the creature itself, which can be shorter or taller than the grey mannequin where their heads or tails differ):")
        return f"""Create a NEW {gen['aspect']} pixel-art image: {forma}
The creature from Image 1 is {move}. Draw the same creature {n} times, once in the pose of each grey mannequin of Image 2.
The LOOK comes only from Image 1. The POSE, the place and the size come only from Image 2.
""" + (f"""These are ONLY frames {first} to {last} of the {N}; the others go in another image. Draw exactly these {n} poses: do NOT squeeze the whole movement into them.
""" if metade else "") + f"""
PIXEL SIZE, THE MOST IMPORTANT RULE:
- The whole image is ONE grid of {gw}x{gh} square blocks. In a {W}x{H} image each block is {px} x {px} image pixels.
- One block is the SMALLEST thing you can draw. Everything is made of whole blocks of this one size: head, eyes, body, {limbs}s, tail and outline.
  ZERO smaller pixels anywhere, ZERO half blocks, ZERO fine detail.
- Image 1 is already drawn with these exact blocks. Match them, with the same amount of shading.
- The checkerboard on the mannequins of Image 2 is a RULER: each little square of it is ONE block. Draw with squares of that size.
  The result has ZERO checkerboard and ZERO grey from the mannequins.
- The creature is SMALL on purpose: at most {high} blocks tall and {wide} blocks wide in these frames; its head is as big as in Image 1.
  Do NOT enlarge it to fill the empty space and do NOT shrink it.
- THE MANNEQUINS ARE A PLAIN GREY {bicho.upper()}, NOT THIS CREATURE. They have none of its colors, markings or accessories, and the wrong {sem}. Do NOT copy
  their shape or their outline: draw the creature of Image 1 from scratch, in the same pose.

ROLE OF EACH IMAGE:
- Image 1 is the approved creature sheet, ONE creature at rest""" + (f""" in {len(sides)} poses. Copy the look from {lugar}: {rig.FACING[d]}. The other {outras} figures only show
  the same creature from other sides: do NOT draw them, and do NOT copy the resting pose.""" if outras else ". Copy the look from it; do NOT copy the resting pose.") + f""" The result is NOT a creature sheet.
- Image 2 gives ONLY the poses, the places and the size: where the body, the head and each {limb_word(c.body)} are in each frame. {lados}
  Do NOT invent other poses.
- The LOOK is that figure of Image 1, redrawn in each pose:
{_aparencia(sheet, d, c.body)}
- Every part and accessory has the SAME shape, size and colors in all {N} frames of the animation. They only move with the body.
{lugares}

CAMERA: {CAMERA[sheet['view']]}

THE {n} FRAMES (all {rig.FACING[d]}; keep this facing in every frame):
{frames}{pernas}

SAME CREATURE IN ALL {N} FRAMES OF THE ANIMATION:
- {what}. Body plan: {body_plan(sheet)}.
- The head""" + (", the eyes, the nose" if olhos else "") + f""" and every marking and accessory are IDENTICAL in every frame, block by block, only moved with the pose.""" + (""" ZERO blinking.""" if olhos else " No face visible.") + f"""
- {outline}, all the way around; {shading}. Use only the flat colors of Image 1.""" + (f"\n- {look}." if look else "") + """
- Every pixel of the creature is fully opaque, even for a ghost or a slime: no see-through parts, no glow.

BACKGROUND:
- 100% flat solid pure magenta (#FF00FF), clean magenta between the """ + f"""{n} figures. ZERO floor, ZERO shadow, ZERO motion lines, ZERO effects, ZERO blur, ZERO anti-aliasing, ZERO text."""
    return f"""Create a NEW {gen['aspect']} pixel-art image: {forma}
The creature from Image 1 is {move}. Draw the same creature {n} times, once on each dressed mannequin of Image 2.
""" + (f"""These are ONLY frames {first} to {last} of the {N}; the others go in another image. Draw exactly these {n} poses: do NOT squeeze the whole movement into them.
""" if metade else "") + f"""
PIXEL SIZE, THE MOST IMPORTANT RULE:
- The whole image is ONE grid of {gw}x{gh} square blocks. In a {W}x{H} image each block is {px} x {px} image pixels.
- One block is the SMALLEST thing you can draw. Everything is made of whole blocks of this one size: head, eyes, body, {limbs}s, tail and outline.
  ZERO smaller pixels anywhere, ZERO half blocks, ZERO fine detail.
- Image 1 is already drawn with these exact blocks. Match them.
- The checkerboard on the mannequins of Image 2 is a RULER: each little square of it is ONE block. Draw with squares of that size.
  Do NOT draw the checkerboard itself.
- The creature is SMALL on purpose: at most {high} blocks tall and {wide} blocks wide in these frames""" + (f"; its head is {cabeca[0]} blocks wide and {cabeca[1]} tall" if cabeca else "") + f""".
  Do NOT enlarge it to fill the empty space and do NOT shrink it.
- THE MANNEQUINS ALREADY WEAR THIS CREATURE, as flat colored areas. Each area is the exact place, outline and size of one part of it:
{partes}
  Fill every area with that same part of Image 1, block by block, and keep its outline. The parts have the SAME size and shape in all the frames of the
  animation: ZERO bigger or smaller head, ears, muzzle, tail or body, ZERO new or missing parts.

ROLE OF EACH IMAGE:
- Image 1 is the approved creature sheet, ONE creature at rest""" + (f""" in {len(sides)} poses. Copy the look from {lugar}: {rig.FACING[d]}. The other {outras} figures only show
  the same creature from other sides: do NOT draw them, and do NOT copy the resting pose.""" if outras else ". Copy the look from it; do NOT copy the resting pose.") + f""" The result is NOT a creature sheet.
- Image 2 gives the ONLY poses, places and sizes. Replace each mannequin completely with the creature: same head, body, {limbs}s and tail, in the same place.
  Lighter {limbs}s are on its RIGHT side; darker {limbs}s are on its LEFT side: the darker tone only tells them apart, the real colors are those of Image 1.
  The flat colors only show WHERE each part is: every real color, light, shadow and detail comes from Image 1.
- TRACE Image 2: put every part on top of the same part of its mannequin. Do NOT invent other poses.
{lugares}

CAMERA: {CAMERA[sheet['view']]}

THE {n} FRAMES (all {rig.FACING[d]}; keep this facing in every frame):
{frames}{pernas}

SAME CREATURE IN ALL {N} FRAMES OF THE ANIMATION:
- {what}. Body plan: {body_plan(sheet)}.{_detail(sheet, d)}
- The head""" + (", the eyes, the nose" if olhos else "") + f""" and every marking and accessory are IDENTICAL in every frame, block by block, only moved with the mannequin.""" + (""" ZERO blinking.""" if olhos else " No face visible.") + f"""
- {outline}, all the way around; {shading}. Use only the flat colors of Image 1.""" + (f"\n- {look}." if look else "") + """
- Every pixel of the creature is fully opaque, even for a ghost or a slime: no see-through parts, no glow.

BACKGROUND:
- 100% flat solid pure magenta (#FF00FF), clean magenta between the """ + f"""{n} figures. ZERO floor, ZERO shadow, ZERO motion lines, ZERO effects, ZERO blur, ZERO anti-aliasing, ZERO text."""


# ---------------------------------------------------------------- a correção na mesma conversa (mesmo_chat.py)
IGUAIS = "Everything else stays as in the first request: same creature, same colors, same poses, same places."
FIXO = "The rest of the creature and its pose do not change."
REFAZ = {
    "fundo": ("the background is not one flat color", "paint the whole background with flat pure magenta (#FF00FF): ZERO floor, ZERO shadow, ZERO gradient, ZERO scenery"),
    "formato errado": ("the image has the wrong aspect ratio", "keep the aspect ratio named above"),
    "caixa vazia": ("a figure is missing", "draw one creature on EVERY mannequin of Image 2, none left out"),
    "caixa cinza": ("the grey boxes of Image 2 are still in the drawing", "draw only the creatures on pure magenta, without the grey boxes and lines"),
    "boneco cinza": ("the grey mannequin is still visible", "cover every mannequin completely with the creature, in its real colors: no grey mannequin left"),
    "xadrez": ("the checkerboard of the mannequins is still in the drawing", "draw flat clean color areas: the checkerboard is only a ruler, ZERO checkered squares on the creature"),
    "cortada": ("a figure touches the edge of the image", "keep every creature inside the image, in the place and size of its mannequin, with magenta all around it"),
    "juntas": ("two figures touch each other", "keep clean magenta between the creatures, each one in the place and size of its mannequin"),
    "quadros iguais": ("the frames show the same pose", "each frame copies the pose of its OWN mannequin in Image 2: the poses are different"),
    "espelhado": ("the creature looks to the wrong side", "every creature faces the same way as its mannequin in Image 2"),
    "errado": ("the poses are not the poses of the mannequins", "trace the pose of each mannequin of Image 2, in the same order, left to right"),
    "ordem": ("the poses are in another order", "follow the order of the mannequins of Image 2, left to right"),
    "poses": ("the poses do not follow the mannequins closely", "trace the pose of each mannequin of Image 2"),
    "fraco": ("the creature does not match its mannequins", "trace each mannequin of Image 2: same pose, same place, same size"),
    "pixel fino": ("the drawing has pixels smaller than the grid", "redraw everything with whole blocks of the grid: ZERO smaller pixels, ZERO fine lines, simpler shapes"),
    "maior": ("the creature is bigger than its mannequins", "draw it at the exact size of its mannequins in Image 2, with more magenta around it"),
    "menor": ("the creature is smaller than its mannequins", "draw it at the exact size of its mannequins in Image 2"),
    "passa do quadro": ("a part of the creature goes past its mannequin", "keep every part inside the outline of its mannequin in Image 2"),
}


def prev_half_note(k):
    """A linha da metade 2: a Imagem k é a metade 1 aprovada, e estes quadros continuam o movimento dela."""
    return (f"Image {k} shows frames 1 to 4 of this same animation, already drawn and approved. These new frames "
            "CONTINUE the motion right\nafter its last figure: do NOT repeat its poses, and draw the same creature, "
            "size, place and floor line.")
