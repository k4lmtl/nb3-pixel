"""Os prompts das criaturas para o site grátis, montados a partir da ficha, do plano e do estilo do projeto.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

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
        "  ZERO text, ZERO numbers, ZERO labels, clean magenta gap between all {n} {things}.")


def body_plan(sheet):
    b = sheet["body"]
    if sheet.get("apoio") == "chao" and b in BODY_PLAN_GROUND:
        return BODY_PLAN_GROUND[b]
    return BODY_PLAN[b]


def _mannequin_rule(things, recorte=False):
    if recorte:
        return ("In each place a simple flat-grey mannequin (light grey near side, dark slate far side, medium grey head,\n"
                "  near-black outline) shows the creature's body plan, pose, facing, place and size. Draw the creature over\n"
                "  each mannequin in the same pose, at the same size and in the same place, so the creature replaces it\n"
                "  completely; the mannequin's own pixel blocks show the block size to use. Do NOT draw the grey mannequin\n"
                f"  or any frame line: around and between the {things} the background stays pure magenta.")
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
             f"  {things[:-1]} on that same grid: no detail smaller than one block, no thin lines finer than a block.",
             "- Coarse chunky virtual pixel blocks: each block is one "
             + ("pixel block of the mannequins" if gen.get("recorte") else "checker square")
             + f" of Image 2, about {px:.0f}x{px:.0f} image",
             "  pixels. ZERO sub-pixel fine lines, ZERO texture or dithering finer than one block.",
             f"- {outline}; {shading}."]
    if look:
        lines.append(f"- {look}")
    lines.append("- Every pixel of the creature is fully opaque, even for a ghost or a slime: no see-through parts, no glow or\n"
                 "  haze fading into the background.")
    lines.append("- No ground, no floor, no cast shadow, no background scenery, no motion lines, no impact effects.")
    lines.append(TAIL.format(n=n, things=things))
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
                f"once over each grey mannequin of Image 2 and seen from a different side in each, side by side in one row,\n"
                "left to right.")
        layout = (f"- Image 2 gives the ONLY layout: {n} grey mannequins on magenta, each centered in its own quarter of the\n"
                  "  image width, on the same floor line.")
    else:
        layout = f"- Image 2 gives the ONLY layout: {n} grey box{'es' if n > 1 else ''} of {b['w']}x{b['h']} pixel blocks on magenta."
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
{boxes}{same}

{_grid_lock(sheet, style, gen, n, 'creatures' if n > 1 else 'creature')}"""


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


def prev_half_note(k):
    """A linha da metade 2: a Imagem k é a metade 1 aprovada, e estes quadros continuam o movimento dela."""
    return (f"Image {k} shows frames 1 to 4 of this same animation, already drawn and approved. These new frames "
            "CONTINUE the motion right\nafter its last figure: do NOT repeat its poses, and draw the same creature, "
            "size, place and floor line.")
