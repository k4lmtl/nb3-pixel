"""Os prompts que funcionaram no site grátis, montados a partir da ficha do personagem.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

import os

import estilo as ES
import formats as F

REQUIRED = ("role", "hair", "outfit", "skin", "face_front", "palette")
NEEDED_BY = {"side": ("face_side", "outfit_side"), "back": ("outfit_back",), "back3q": ("outfit_back",)}

TAIL = """- 100% flat solid pure magenta (#FF00FF) background.
- ZERO ground shadow, ZERO anti-aliasing, ZERO blur, ZERO text or labels, crisp square pixel blocks."""


def _fine(text, arch):
    """No heroic_128 o pixel do desenho é o menor que o site faz: o pedido troca "coarse chunky" por blocos pequenos."""
    if arch != "heroic_128":
        return text
    text = text.replace("Coarse chunky virtual pixel blocks: each virtual pixel is a crisp solid square block",
                        "Small, crisp virtual pixel blocks, about 5x5 image pixels each, so about 256 blocks fit across the image: "
                        "each virtual\n  pixel is one solid square block")
    return text.replace("EXACT coarse virtual pixel grid", "EXACT virtual pixel grid")


def check_sheet(sheet, view, d=None, style=None):
    need = list(REQUIRED)
    if ES.has_palette_text(style):
        need.remove("palette")   # o estilo do projeto já diz a paleta e a luz
    families = [F.DIRS[x][0] for x in ([d] if d else F.VIEWS[view]["dirs"])]
    for fam in families:
        need += NEEDED_BY.get(fam, ())
    missing = [k for k in dict.fromkeys(need) if not str(sheet.get(k, "")).strip()]
    if missing:
        raise SystemExit("a ficha não tem: " + ", ".join(missing))


def _character(s):
    lines = [f"- Role: {s['role']}", f"- Hair: {s['hair']}.", f"- Outfit: {s['outfit']}."]
    if s.get("accent"):
        lines.append(f"- {s['accent']}")
    lines.append(f"- Skin: {s['skin']}.")
    return "\n".join(lines)


def _look(sheet, style):
    """Paleta, luz e sombra: do estilo do projeto (se houver) e da ficha."""
    return ES.look_lines(style, sheet.get("palette", ""))


def _size_lock(arch):
    f = F.fmt(arch)
    cell = f["cell"]
    lo, hi = f["height"]
    bottom = cell - 3
    top = bottom - (lo + hi) // 2 - 1
    return (f"SIZE LOCK: the whole image is a {cell}x{cell} virtual pixel grid. The character stands centered and fills it\n"
            f"from about virtual row {top} (top of hair) to virtual row {bottom} (soles of the shoes): "
            f"~{(lo + hi) // 2} virtual pixels tall.")


def ref1(sheet, arch, view, start, style=None):
    """start: A = sprite do jogo, B = desenho ou foto do usuário, C = só a descrição.
    Com estilo do projeto: contorno, sombra, paleta e luz vêm dele, e a imagem âncora entra no lugar da de acabamento."""
    check_sheet(sheet, view, "S", style)
    f = F.fmt(arch)
    pose = ("Camera & Pose: classic 3/4 top-down view facing South (towards camera), neutral standing pose,\n"
            "  arms relaxed at the sides, compact readable silhouette")
    face = sheet["face_front"]
    outline = ES.outline_text(style, "1px closed dark colored outline")
    shading = ES.shading_text(style)
    craft = f"its virtual pixel block size; the body proportions of a {f['body']}; {outline}; {shading}"
    anchor = bool(style and style.get("anchor"))
    if anchor:
        style_what = "a imagem âncora do projeto (o visual: pixel, contorno, sombra, luz e cores)"
        ref_for = f"the project's look: {craft}; its light direction and color mood"
        dont = "character, clothes, clothing colors, accessories or face"
    else:
        style_what = "a imagem de acabamento (só o tamanho do pixel, o contorno e o sombreado)"
        ref_for = f"pixel craftsmanship: {craft}"
        dont = "character, clothes, colors, accessories or face"
    if start == "C":
        head = (f"Create a brand-new original pixel-art game character as a detailed {f['cell']}x{f['cell']} studio-quality sprite,\n"
                f"using Image 1 ONLY as the reference for {ref_for}.\n"
                f"Do NOT copy Image 1's {dont}.")
        images = [("style", style_what)]
    else:
        what = "simple pixel-art character" if start == "A" else "character drawn or photographed"
        head = (f"Redraw the {what} in Image 1 as a detailed {f['cell']}x{f['cell']} studio-quality pixel-art game sprite,\n"
                f"using Image 2 ONLY as the reference for {ref_for}.\n"
                f"Do NOT copy Image 2's {dont}.")
        images = [("source", "o desenho do usuário"), ("style", style_what)]
    keep = "CHARACTER (from Image 1, keep its identity and palette):" if start != "C" else "CHARACTER:"
    text = f"""{head}

{_size_lock(arch)}

{keep}
{_character(sheet)}
- {pose}.

STRICT RULES:
- Face: {face}
- {_look(sheet, style)}
{TAIL}"""
    return images, "1:1", text


def check_poses_sheet(sheet, style=None):
    """A folha de poses mostra frente, lado e costas: a ficha precisa de tudo."""
    need = list(REQUIRED) + ["face_side", "outfit_side", "outfit_back"]
    if ES.has_palette_text(style):
        need.remove("palette")
    missing = [k for k in need if not str(sheet.get(k, "")).strip()]
    if missing:
        raise SystemExit("a ficha não tem: " + ", ".join(missing))


def poses(sheet, arch, view, start, style=None, style_kind="style"):
    """A folha de poses: o personagem parado 4 vezes (diagonal, frente, costas, lado), numa imagem do tamanho e da
    grade das gerações dos ciclos. start: A = sprite do jogo, B = desenho ou foto do usuário, C = só a descrição.
    style_kind: "poses" quando a imagem de acabamento já é uma folha de 4 poses no pixel da grade."""
    check_poses_sheet(sheet, style)
    f = F.fmt(arch)
    aspect, rows, cols = F.poses_layout(arch)
    gw, gh = f["grid"]
    lo, hi = f["height"]
    outline = ES.outline_text(style, "1px closed dark colored outline")
    shading = ES.shading_text(style)
    anchor = bool(style and style.get("anchor"))
    if rows == 1:
        where = "4 poses side by side in one row, read left to right"
        slots = ["Slot 1 (left)", "Slot 2", "Slot 3", "Slot 4 (right)"]
    else:
        where = "4 poses in a 2x2 grid, read left to right, top row first"
        slots = ["Slot 1 (top left)", "Slot 2 (top right)", "Slot 3 (bottom left)", "Slot 4 (bottom right)"]
    images = []
    if start in ("A", "B"):
        images.append(("source", "o desenho do usuário"))
    k_src = 1 if images else None
    if anchor:
        images.append(("style", "a imagem âncora do projeto (o visual: pixel, contorno, sombra, luz e cores)"))
    elif style_kind == "poses":
        images.append(("style", "a folha de acabamento: outro personagem nas mesmas 4 poses, no mesmo pixel "
                                "(só o pixel, o contorno e o sombreado)"))
    else:
        images.append(("style", "a imagem de acabamento (só o tamanho do pixel, o contorno e o sombreado)"))
    k_style = len(images)
    images.append(("poses", "os 4 bonecos cinza parados (diagonal, frente, costas, lado)"))
    k_card = len(images)
    if start in ("A", "B"):
        what = "simple pixel-art character" if start == "A" else "character drawn or photographed"
        head = f"Redraw the {what} in Image {k_src} as a pixel-art game character, keeping its identity and palette."
    else:
        head = "Create a brand-new original pixel-art game character."
    craft = f"its virtual pixel block size, {outline}, {shading}"
    if anchor:
        style_line = (f"- Image {k_style} is ONLY the reference for the project's look: {craft}; its light direction and color mood.\n"
                      f"  Do NOT copy its character, clothes, clothing colors, accessories or face.")
    elif style_kind == "poses":
        style_line = (f"- Image {k_style} is ONLY the reference for pixel craftsmanship: a DIFFERENT character drawn in the same\n"
                      f"  4 poses, at the virtual pixel block size to use. Match its block size EXACTLY, its {outline}\n"
                      f"  and its {shading}. Do NOT copy its character, clothes, colors, accessories, hair or face.")
    else:
        style_line = (f"- Image {k_style} is ONLY the reference for pixel craftsmanship: {craft}.\n"
                      f"  Do NOT copy its character, clothes, colors, accessories or face.")
    src_line = (f"- Image {k_src} is the character to draw: keep its identity, hair, outfit and palette.\n" if k_src else "")
    pose_lines = "\n".join(f"- {slots[i]}: {F.POSE_WORD[d]}." for i, d in enumerate(F.POSE_ORDER))
    text = f"""{head} Draw the SAME character 4 times on ONE {aspect} image: {where}, one on each
greyscale mannequin of Image {k_card}, standing still, copying each mannequin's position, size and facing exactly.
It is a turnaround sheet of one character, not four characters: identity, hair, outfit, colors and face are
100% identical in all 4 poses; only the facing changes.

ROLE OF EACH IMAGE:
{src_line}{style_line}
- Image {k_card} gives the ONLY layout, size and facing: 4 standing mannequins on a {gw}x{gh} virtual pixel grid.
  Draw over each mannequin, in its place; do NOT draw its grey colors.

THE 4 POSES:
{pose_lines}

CHARACTER:
{_character(sheet)}
- Front (Slot 2) face: {sheet['face_front'].strip().rstrip('.')}.
- Diagonal (Slot 1) face: seen in 3/4, both eyes visible, shifted toward the right side of the face.
- Side (Slot 4): profile facing RIGHT, ONE eye; {sheet['face_side'].strip().rstrip('.')}. Outfit from the side: {sheet['outfit_side']}.
- Back (Slot 3): ZERO eyes, ZERO face, ZERO nose; back of the hair and back of the outfit: {sheet['outfit_back'].strip().rstrip('.')}.
- Legs: standing upright on fully STRAIGHT legs in all 4 slots, knees locked, thigh and shin in one vertical line,
  feet flat on the ground side by side. ZERO bent knees, ZERO crouch, especially in Slots 1 and 4.
- Arms relaxed at the sides, a neutral standing pose in all 4 slots.
- Draw ONLY the clothes and items listed here; add nothing else.

SIZE & GRID LOCK:
- The whole image is ONE {gw}x{gh} virtual pixel grid, the same grid as Image {k_card}. Each character is exactly
  as tall as its mannequin: ~{(lo + hi) // 2} virtual pixels from the top of the hair to the soles ({f['body']}).
  Do NOT enlarge the characters to fill the empty space, and do NOT shrink them.
- Coarse chunky virtual pixel blocks: each virtual pixel is a crisp solid square block, ZERO sub-pixel fine lines,
  no detail smaller than one block.
- {_look(sheet, style)}
- {outline}; {shading}.
{TAIL}
- Clean magenta gap between the 4 characters; nothing else in the image."""
    return images, aspect, _fine(text, arch)


def _sheet_role(d, pose):
    """A Imagem 1 é a folha de 4 poses inteira: diz qual pose vale para a direção e que as outras são só identidade."""
    k = F.POSE_ORDER.index(pose) + 1
    where = {1: "the FIRST figure from the left", 2: "the SECOND figure from the left",
             3: "the THIRD figure from the left", 4: "the LAST figure, on the right"}[k]
    others = ", ".join(f"{i + 1} {n}" for i, n in enumerate(("diagonal", "front", "back", "side")) if i + 1 != k)
    face = (f"Every new frame shows the character from that SAME angle: {F.POSE_WORD[pose]}." if d != "NE" else
            "Every new frame shows the character from the back, turned a little to a 3/4 BACK view facing UP-RIGHT (North-East).")
    return (f"Image 1 is the approved character sheet: ONE character standing still in 4 poses (1 diagonal, 2 front, 3 back, 4 side),\n"
            f"  drawn at the exact virtual pixel size to use. For this animation use POSE {k}, {where}.\n"
            f"  {face}\n"
            f"  The other three figures ({others}) are there ONLY to show the same person and outfit from other sides:\n"
            f"  do NOT draw them.")


def _sheet_no_copy(n, cycle):
    moment = ("each one is its mannequin's moment of the breathing" if cycle == "idle"
              else "each one is a different moment of the movement")
    return (f"Do NOT copy the layout or the standing poses of Image 1: the result is NOT a turnaround sheet. All {n} frames have the SAME\n"
            f"  facing, and {moment}.")

WALK_LEGS = {None: "", "h0": """- Legs: in Frame 1 the leading RIGHT leg is straight; in Frame 3 the supporting RIGHT leg is fully straight and vertical while
  the LEFT knee lifts; in Frame 4 both legs are almost straight. Bend a knee ONLY where its mannequin bends it. ZERO crouching walk.""",
             "h1": """- Legs: in Frame 5 the leading LEFT leg is straight; in Frame 7 the supporting LEFT leg is fully straight and vertical while
  the RIGHT knee lifts; in Frame 8 both legs are almost straight. Bend a knee ONLY where its mannequin bends it. ZERO crouching walk."""}


def _turned(d, pose):
    """O que dizer da Imagem 1 quando ela é o recorte da folha de poses: já virada, ou a um passo da direção."""
    if pose == "SE" and d == "SE" or pose == "S" and d == "S" or pose == "N" and d == "N" or pose == "E" and d == "E":
        return (f"Image 1 shows the character standing still, already in this direction ({F.POSE_WORD[pose]}),\n"
                "  drawn at the exact virtual pixel size to use. Keep that facing.")
    if pose == "N" and d == "NE":
        return ("Image 1 shows the character standing still, seen from the BACK. Turn it a little to a 3/4 BACK view\n"
                "  facing UP-RIGHT (North-East), going away from the camera. Keep its virtual pixel size.")
    raise SystemExit(f"a pose {pose} não serve para a direção {d}")


def _role_and_look(sheet, view, d, cycle, n, style=None, pose=None, whole=False):
    fam = F.DIRS[d][0]
    moving = F.CYCLE_WORD[cycle]
    if fam == "front":
        turn = "Image 1 shows the character standing still."
        go = f"Its {n} mannequins are {moving}, facing the camera"
        look = f"""FRONT-VIEW LOOK:
- Camera & Facing: {F.VIEWS[view]['camera']}, facing South (towards camera).
- Face: {sheet['face_front']}"""
    elif fam == "front3q":
        turn = ("Image 1 shows the character standing still, seen from the FRONT. Turn the character to a 3/4 view\n"
                "  facing DOWN-RIGHT (South-East).")
        go = f"Its {n} mannequins are {moving} toward the lower right"
        look = f"""3/4 FRONT LOOK:
- Camera & Facing: {F.VIEWS[view]['camera']}, facing South-East (3/4 front, turned to the viewer's right).
- Face seen in 3/4: both eyes visible, shifted toward the right side of the face. {sheet['face_front']}"""
    elif fam == "side":
        turn = ("Image 1 shows the character standing still, seen from the FRONT. Turn the character to a SIDE PROFILE\n"
                "  facing RIGHT. Do NOT draw the front view of Image 1.")
        go = f"Its {n} mannequins are {moving} to the RIGHT in side profile"
        look = f"""SIDE-VIEW LOOK:
- Hair: {sheet['hair']}, seen from the side, covering the back of the head; ear visible.
- Face: profile facing RIGHT, ONE eye, {sheet['face_side']}
- Outfit: {sheet['outfit_side']}"""
    elif fam == "back3q":
        turn = ("Image 1 shows the character standing still, seen from the FRONT. Turn the character AROUND to a 3/4 BACK\n"
                "  view facing UP-RIGHT (North-East), going away from the camera. Do NOT draw the front view of Image 1.")
        go = f"Its {n} mannequins are {moving} toward the upper right, away from the camera"
        look = f"""3/4 BACK LOOK:
- BACK 3/4 VIEW ONLY: back of the hair and back of the outfit, turned to the viewer's right.
  ZERO eyes, ZERO face, ZERO nose visible; at most the edge of one cheek or ear.
- Outfit: {sheet['outfit_back']}"""
    else:
        turn = ("Image 1 shows the character standing still, seen from the FRONT. Turn the character AROUND: draw it\n"
                "  from BEHIND, going AWAY from the camera. Do NOT draw the front view of Image 1.")
        go = f"Its {n} mannequins are {moving} away from the camera"
        look = f"""BACK-VIEW LOOK:
- BACK VIEW ONLY: back of the hair, neck, and back of the outfit.
  ZERO eyes, ZERO face, ZERO nose visible. Ears may show as small skin-colored bumps at the sides.
- Outfit: {sheet['outfit_back']}"""
    pose_word = "pose" if cycle != "idle" else "breathing pose"
    keep_pose = ("Draw every frame in its mannequin's pose, not in the pose of Image 1." if cycle == "idle"
                 else "Do NOT draw the standing pose of Image 1.")
    if pose:
        turn = _sheet_role(d, pose) if whole else _turned(d, pose)
    if whole:
        keep_pose = _sheet_no_copy(n, cycle)
        if sheet.get("outfit_ref") and fam in ("front", "front3q"):
            look += f"\n- Outfit exactly as in Image 1: {sheet['outfit_ref']}"
    role = f"""ROLE OF EACH IMAGE:
- {turn}
  Use Image 1 ONLY for the look: face, hair, outfit, colors, pixel style and height.
  {keep_pose}
- Image 2 gives the ONLY poses. {go}: copy the legs, feet, arms and head height of each one, slot by slot
  (each {pose_word} as drawn)."""
    return role, look


def _legend(view, d):
    fam = F.DIRS[d][0]
    if fam == "side":
        return ("side profile facing RIGHT; Bright Silver = the character's RIGHT leg and arm, the near side, closest to the "
                "viewer;\nDeep Slate = the LEFT leg and arm, the far side")
    if fam in ("front", "front3q"):
        return ("the character faces the camera, so the character's LEFT side is on the viewer's RIGHT;\n"
                "Deep Slate = character's LEFT limbs, Bright Silver = character's RIGHT limbs")
    return ("seen from behind, so the character's LEFT side is on the viewer's LEFT;\n"
            "Deep Slate = character's LEFT limbs, Bright Silver = character's RIGHT limbs. The leg that steps\n"
            "forward goes AWAY from the camera, so its shoe is HIGHER on the image")


def generation(sheet, arch, view, cycle, d, half, style=None, pose=None, whole=False):
    """Prompt de uma geração de quadros: imagens, formato e texto. pose: a pose da folha de poses que vale para a
    direção (None = o ref1). whole: a Imagem 1 é a folha inteira; senão, é o recorte da pose."""
    check_sheet(sheet, view, d, style)
    f = F.fmt(arch)
    card = F.card(arch, view, cycle, d, half)
    lay = f["layout"]
    n = 8 if lay == "2x4" else 4
    first = 5 if half == "h1" else 1
    if lay == "2x4":
        strip = ("a grid of 8 frames in 2 rows of 4, read left to right, top row first (Frames 1-4 on top,\n"
                 "Frames 5-8 below)")
    else:
        strip = "a horizontal strip of 4 frames"
    head = (f"Create a NEW {F.aspect(arch)} image: {strip}, the character {F.CYCLE_WORD[cycle]}. Draw the pixel-art character\n"
            f"from Image 1 {n} times, once on each greyscale mannequin of Image 2, copying each mannequin's\n"
            "pose, position and size exactly.")
    whole = bool(pose and whole)
    fine = arch == "heroic_128"
    if whole:
        k = F.POSE_ORDER.index(pose) + 1
        head = (f"Create a NEW {F.aspect(arch)} image: {strip} of ONE character {F.CYCLE_WORD[cycle]}. The character is the one on the\n"
                f"sheet of Image 1, seen as in its POSE {k} ({F.POSE_NAME_EN[pose]}). Draw it {n} times, once on each greyscale mannequin\n"
                "of Image 2, copying each mannequin's pose, position and size exactly.")
    role, look = _role_and_look(sheet, view, d, cycle, n, style, pose, whole)
    poses = F.describe_poses(arch, view, cycle, d, card, first)
    if fine and cycle == "walk":
        poses = poses.replace("- Arms: copy", WALK_LEGS[half] + "\n- Arms: copy", 1)
    gw, gh = f["grid"]
    if style and style.get("outline"):
        style_extra = f"- Outline: {ES.outline_text(style, '')}, the same on every frame as in Image 1."
        if style.get("shading"):
            style_extra += f"\n- {ES.shading_text(style)}."
        style_extra += ("\n- Keep clear brightness contrast between the coat or shirt, the trousers and the shoes so the\n"
                        "  legs read on every frame; a long coat or robe gets a hem that parts over the leading knee.")
    else:
        style_extra = ("- Keep clear brightness contrast between the coat or shirt, the trousers and the shoes so the\n"
                       "  legs read on every frame; a long coat or robe gets a hem that parts over the leading knee.")
    if fine and not (style and style.get("outline")):
        style_extra = ("- Shoes have the same 1px closed DARK outline as the rest of the figure on every frame.\n"
                       "- Keep clear brightness contrast between the top, the trousers and the shoes so the legs read on every frame.")
    text = f"""{head}

{role}

{look}

THE {n} POSES ({_legend(view, d)}):
{poses}

STRICT GRID & STYLE LOCK:
- Match Image 2's EXACT coarse virtual pixel grid ({gw}x{gh} blocks; {f['body']}).
  Keep each character the same size as its mannequin in Image 2: do NOT shrink or enlarge it.
- Coarse chunky virtual pixel blocks: each virtual pixel is a crisp solid square block, ZERO sub-pixel fine lines,
  no detail smaller than one block.
- Keep identity, hair, outfit, colors and face 100% consistent across all {n} frames.
{style_extra}
- {_look(sheet, style)}
- 100% flat solid #FF00FF magenta background, crisp square pixel blocks, ZERO blur, ZERO anti-aliasing,
  ZERO ground shadow, ZERO text or labels, clean magenta gap between all {n} frames."""
    img1 = (f"a folha aprovada, com as 4 poses (o prompt usa a pose {F.POSE_NAME[pose]})" if whole else
            f"a pose de {F.POSE_NAME[pose]} da folha de poses aprovada (só a aparência)" if pose
             else "o ref1 aprovado (só a aparência)")
    return [("ref1", img1), ("card", f"os bonecos cinza ({d}, {half or 'quadros 1-' + str(n)})")], \
        F.aspect(arch), _fine(text, arch), card


ORDINAL = ("FIRST", "SECOND", "THIRD", "FOURTH")


def _figure(arch, k):
    """Como dizer ao site de que figura se fala: o quadro k (0 a 7) pela posição dele na imagem."""
    if F.fmt(arch)["layout"] == "2x4":
        return f"the {ORDINAL[k % 4]} figure of the {'BOTTOM' if k > 3 else 'TOP'} row"
    return f"the {ORDINAL[k % 4]} figure from the left"


def _join_words(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _capital(s):
    return s[0].upper() + s[1:]


def _edit(arch, only, wrong, do, rest=True, attached=""):
    """O pedido de correção, para a mesma conversa que fez a imagem: o que mudar, o que está errado, o que fazer e o que
    não muda. O modelo são os pedidos que funcionaram no site em 23/12/2026."""
    gw, gh = F.fmt(arch)["grid"]
    size = f"{F.px_per_block(arch):.2f}".rstrip("0").rstrip(".")
    text = f"""(Same conversation where you generated these frames.)

Edit your last image. Change ONLY {only}.
Everything else stays identical, block by block. Same grid of {gw}x{gh} square blocks, each block {size} x {size} image pixels.
ZERO smaller pixels.
{attached}
What is wrong now:
""" + "\n".join("- " + x for x in wrong) + "\n\nWhat to do:\n" + "\n".join("- " + x for x in do)
    if rest:
        text += "\n- The other figures do not change at all."
    return text + "\n- Background stays 100% flat pure magenta (#FF00FF)."


def head_fix(arch, wrong, good, outside=False):
    """O pedido de correção da cabeça. wrong: {quadro (0 a 7): [o que está errado, em inglês]}, com as listas vazias quando
    a imagem inteira tem outra cabeça; good: o quadro de onde o site copia a cabeça certa; outside: ele está na outra
    metade, que vai anexada."""
    n = 8 if F.fmt(arch)["layout"] == "2x4" else 4
    every = len(wrong) == n
    src = _figure(arch, good) + (" of the attached image" if outside else "")
    if any(wrong.values()):
        lines = [f"{_capital(_figure(arch, k))}: {'; '.join(why)}." for k, why in sorted(wrong.items())]
    else:
        lines = [f"All {n} figures: the head is not drawn the same way as in the attached image."]
    return _edit(arch, "the head of " + ("every figure" if every else _join_words([_figure(arch, k) for k in sorted(wrong)])), lines,
                 [f"Copy the head of {src} exactly: same hair, same height of the hair\n  above the face, same eyes and same gap "
                  "between them, same face, same colors, same outline.",
                  "Each corrected head stays where it is now, on the same neck and with the same tilt.",
                  "Body, arms, hands, legs, feet, clothes and poses do not change."], rest=not every,
                 attached=("The attached image is the other half of the same animation. Use it ONLY for the look of the head: "
                           "do NOT copy its poses.\n" if outside else ""))


def height_fix(arch, off):
    """O pedido para a cabeça que está alta ou baixa demais na pose. off: {quadro (0 a 7): pixels, positivo = alta demais}."""
    move = lambda n: f"{abs(n)} block{'s' if abs(n) > 1 else ''}"
    return _edit(arch, "the height of the head and the upper body of " + _join_words([_figure(arch, k) for k in sorted(off)]),
                 [f"{_capital(_figure(arch, k))}: the head is {move(n)} too {'high' if n > 0 else 'low'} for this pose." for k, n in sorted(off.items())],
                 [f"{_capital(_figure(arch, k))}: move the head, torso and arms together, as one piece, {move(n)} {'DOWN' if n > 0 else 'UP'}; "
                  "redraw only the legs between them and the shoes." for k, n in sorted(off.items())]
                 + ["The shoes stay exactly where they are now. The drawing of the head, face, hair and clothes does not change."])


def detail_fix(arch, wrong, good, what):
    """O pedido para um detalhe da roupa que sumiu ou mudou. wrong: os quadros (0 a 7); good: o quadro em que ele está certo."""
    return _edit(arch, f"{what} on " + _join_words([_figure(arch, k) for k in wrong]),
                 [f"{_capital(_figure(arch, k))}: {what} is missing or drawn differently." for k in wrong],
                 [f"Draw {what} exactly as on {_figure(arch, good)}: same shape, same size, same colors,\n  same place on the clothes.",
                  "An arm, a hand or a strap that passes in front of it stays in front of it.",
                  "Head, face, body, arms, hands, legs, feet and poses do not change."])
