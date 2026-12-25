"""Os prompts que funcionaram no site grátis, montados a partir da ficha do personagem.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

import math
import os
import re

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
                      f"  and its {shading}. Do NOT copy its character, clothes, colors, accessories, hair, face, stance or feet.")
    else:
        style_line = (f"- Image {k_style} is ONLY the reference for pixel craftsmanship: {craft}.\n"
                      f"  Do NOT copy its character, clothes, colors, accessories, face, stance or feet.")
    src_line = (f"- Image {k_src} is the character to draw: keep its identity, hair, outfit and palette.\n" if k_src else "")
    up = lambda d: f"{F.pe_de_tras(arch, d)} virtual pixel{'s' if F.pe_de_tras(arch, d) > 1 else ''}"
    pose_lines = "\n".join(f"- {slots[i]}: {F.POSE_WORD[d]}." for i, d in enumerate(F.POSE_ORDER))
    text = f"""{head} Draw the SAME character 4 times on ONE {aspect} image: {where}, one on each
greyscale mannequin of Image {k_card}, standing still, copying each mannequin's position, size and facing exactly.
It is a turnaround sheet of one character, not four characters: identity, hair, outfit, colors and face are
100% identical in all 4 poses; only the facing changes.

ROLE OF EACH IMAGE:
{src_line}{style_line}
- Image {k_card} gives the ONLY layout, size and facing: 4 standing mannequins on a {gw}x{gh} virtual pixel grid.
  Draw over each mannequin, in its place; do NOT draw its grey colors.
- The checkerboard on the mannequins is a RULER: each little square of it is ONE virtual pixel. Draw with squares of that size.
  Do NOT draw the checkerboard itself. The flat dark end of each leg is the shoe.

THE 4 POSES:
{pose_lines}

CHARACTER:
{_character(sheet)}
- Front (Slot 2) face: {sheet['face_front'].strip().rstrip('.')}.
- Diagonal (Slot 1) face: seen in 3/4, both eyes visible, shifted toward the right side of the face.
- Side (Slot 4): profile facing RIGHT, ONE eye; {sheet['face_side'].strip().rstrip('.')}. Outfit from the side: {sheet['outfit_side']}.
- Back (Slot 3): ZERO eyes, ZERO face, ZERO nose; back of the hair and back of the outfit: {sheet['outfit_back'].strip().rstrip('.')}.
- Legs: standing upright on fully STRAIGHT legs in all 4 slots, knees locked, thigh and shin in one vertical line.
  BOTH feet flat on the SAME ground, side by side. In Slots 2 and 3 the two soles end on the same row. The far foot
  is only {up("SE")} higher in Slot 1 and {up("E")} higher in Slot 4, half hidden behind the near one. ZERO lifted foot, ZERO step, ZERO bent knees, ZERO crouch.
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


# ---------------------------------------------------------------- 32, 48 e 64 px: o pedido com régua
# O modelo são os pedidos de 23/12/2026 (chibi_32, cozy_48 e studio_64, andar em SE), que funcionaram com a conta escrita à
# mão. Os números vêm de regua.monta; as frases do SE são as daqueles pedidos, e as das outras direções seguem o molde delas.
RULER = {"SE": {
    1: "the RIGHT leg (bright) is in front, straight, reaching toward the lower right. The LEFT leg (dark) is behind it, almost hidden. "
       "The LEFT arm (dark) swings forward, to the viewer's right.",
    2: "the RIGHT leg takes the weight. The LEFT foot is off the floor behind it, almost hidden. The LEFT arm is still forward.",
    3: "PASSING STEP. The RIGHT leg is straight under the body, foot flat on the floor. The LEFT knee is bent and passes in front, and "
       "the LEFT foot is IN THE AIR: its sole is {pe} the sole of the RIGHT foot. Both arms hang close to the body.",
    4: "the LEFT leg (dark) steps ahead, on the viewer's right. The RIGHT leg is behind, on the viewer's left. Both feet on the floor, "
       "apart. The RIGHT arm (bright) starts to swing forward, in front of the body.",
    5: "the LEFT leg (dark) is in front, straight, on the viewer's right. The RIGHT leg (bright) is behind, on the viewer's left, heel up. "
       "This is the widest step. The RIGHT arm swings forward, in front of the body.",
    6: "the LEFT leg takes the weight, straight. The RIGHT knee is bent and the RIGHT foot is behind it, on the viewer's left, heel up. "
       "The RIGHT arm is still forward.",
    7: "PASSING STEP. The LEFT leg is straight, foot flat on the floor. The RIGHT knee is bent and passes in front of it, and the RIGHT "
       "foot is IN THE AIR: its sole is {pe} the sole of the LEFT foot, so the LEFT shoe shows below it. The two shoes are NEVER side by "
       "side on the floor. Both arms hang close to the body.",
    8: "the RIGHT leg (bright) steps ahead, on the viewer's right. The LEFT leg is behind, almost hidden. The LEFT arm (dark) starts to "
       "swing forward, to the viewer's right."}}
STEP_WORDS = {
    # para onde vai a perna da frente, onde fica a de trás, por onde passa o pé esquerdo (quadro 3) e o direito (quadro 7)
    "S": ("toward the camera, LOWER on the image", "HIGHER on the image, partly hidden", "beside it", "beside it"),
    "E": ("to the RIGHT", "to the LEFT", "behind it, partly hidden", "in front of it"),
    "NE": ("toward the upper right, HIGHER on the image", "LOWER on the image, to the left", "behind it, partly hidden", "in front of it"),
    "N": ("away from the camera, HIGHER on the image", "LOWER on the image, closer to the camera", "beside it", "beside it")}


def _steps(d, k, pe):
    """A pose do quadro k (1 a 8) do andar, em palavras."""
    pe = f"{pe} block{'s' if pe > 1 else ''} higher than" if pe else "clearly higher than"
    if d in RULER:
        return RULER[d][k].format(pe=pe)
    ahead, back, left, right = STEP_WORDS[d]
    return {
        1: f"the RIGHT leg (bright) is in front, straight, reaching {ahead}. The LEFT leg (dark) is behind, {back}. The LEFT arm (dark) swings forward.",
        2: "the RIGHT leg takes the weight. The LEFT leg is behind it, heel up. The LEFT arm is still forward.",
        3: f"PASSING STEP. The RIGHT leg is straight under the body, foot flat on the floor. The LEFT knee is bent, the LEFT leg passes {left}, "
           f"and the LEFT foot is IN THE AIR: its sole is {pe} the sole of the RIGHT foot. Both arms hang close to the body.",
        4: f"the LEFT leg (dark) steps ahead, {ahead}. The RIGHT leg is behind. The RIGHT arm (bright) starts to swing forward.",
        5: f"the LEFT leg (dark) is in front, straight, reaching {ahead}. The RIGHT leg (bright) is behind, {back}, heel up. This is the widest step. "
           "The RIGHT arm swings forward.",
        6: "the LEFT leg takes the weight, straight. The RIGHT knee is bent and the RIGHT foot is behind it, heel up. The RIGHT arm is still forward.",
        7: f"PASSING STEP. The LEFT leg is straight under the body, foot flat on the floor. The RIGHT knee is bent, the RIGHT leg passes {right}, "
           f"and the RIGHT foot is IN THE AIR: its sole is {pe} the sole of the LEFT foot. The two shoes are NEVER side by side on the floor. "
           "Both arms hang close to the body.",
        8: f"the RIGHT leg (bright) steps ahead, {ahead}. The LEFT leg is behind. The LEFT arm (dark) starts to swing forward."}[k]


def _run_steps(d, k):
    """A pose do quadro k (1 a 8) da corrida, em palavras: apoio, apoio baixo, passagem e voo, de um lado e do outro."""
    ahead, back, _, _ = STEP_WORDS.get(d, ("toward the lower right", "to the LEFT, partly hidden", "", ""))
    lead, rear = (("RIGHT", "bright"), ("LEFT", "dark")) if k < 5 else (("LEFT", "dark"), ("RIGHT", "bright"))
    step = (k - 1) % 4 + 1
    if step == 1:
        return (f"the {lead[0]} leg ({lead[1]}) lands in front, reaching {ahead}, foot on the floor. The {rear[0]} foot ({rear[1]}) is IN THE AIR behind, "
                f"{back}, knee bent. The {rear[0]} arm swings forward.")
    if step == 2:
        return (f"the {lead[0]} leg takes the weight, knee a little bent: the lowest moment of the body. The {rear[0]} foot is still in the air behind it. "
                f"The {rear[0]} arm is still forward.")
    if step == 3:
        return (f"PASSING STEP. The {lead[0]} leg is under the body, foot flat on the floor. The {rear[0]} knee is bent and passes it, and the {rear[0]} foot is "
                "IN THE AIR. Both arms hang close to the body.")
    return (f"FLIGHT. BOTH feet are off the floor and apart: the {rear[0]} leg reaches ahead, {ahead}; the {lead[0]} leg is behind, knee bent. "
            f"The {lead[0]} arm swings forward.")


def _plain(text):
    """Um texto da ficha sem os hexes entre parênteses e sem o ponto final."""
    return re.sub(r"\s*\([^()]*#[0-9A-Fa-f]{6}[^()]*\)", "", text or "").strip().rstrip(".")


def _who(sheet):
    """Como chamar o personagem: "quem" da ficha, ou o começo de role ("an original young blacksmith in a..." vira
    "young blacksmith"). Os pedidos que deram certo diziam quem ele é."""
    if sheet.get("quem"):
        return sheet["quem"]
    text = re.split(r"[,.;:(]|\b(?:in|from|with|who|of|on|at|for)\b", sheet.get("role") or "")[0].strip()
    text = re.sub(r"^(?:(?:an?|the|original|brand-new)\s+)+", "", text, flags=re.I)
    return " ".join(text.split()[-3:]) if 1 <= len(text.split()) <= 6 else "character"


SOLTOS = ("knot", "tails", "bow", "ponytail", "pigtails", "braid", "bun", "backpack", "satchel", "quiver", "sword", "hood", "cape", "wings", "tail")


def _hidden_names(sheet, fam):
    """As peças que a ficha só descreve de outro lado, como o nó da faixa: o site já o levou para um quadro da diagonal."""
    front = " ".join(sheet.get(k) or "" for k in ("hair", "outfit", "outfit_ref"))
    texts = {"front": front, "front3q": front, "side": f"{sheet.get('hair', '')} {sheet['outfit_side']}"}
    here = texts.get(fam, f"{sheet.get('hair', '')} {sheet['outfit_back']}").lower()
    every = f"{front} {sheet['outfit_side']} {sheet['outfit_back']}".lower()
    has = lambda w, s: re.search(rf"\b{w}\b", s)
    return [w for w in SOLTOS if has(w, every) and not has(w, here)]


def _place_line(rows):
    """Onde cada figura começa e pisa, em linhas de blocos: o site já desenhou todas na mesma altura, fora dos manequins."""
    out = []
    for i, name in enumerate(("top row", "bottom row") if len(rows) == 8 else ("",)):
        part = rows[i * 4:i * 4 + 4]
        nums = lambda j: ", ".join(str(r[j]) for r in part[:-1]) + f" and {part[-1][j]}"
        out.append((f"{name}: " if name else "") + f"heads start on rows {nums(0)}, lowest soles on rows {nums(1)}")
    return ("- PLACE, in block rows counted from the top of the image (the same as the mannequins): " + "; ".join(out)
            + ".\n  The figures do NOT share one floor line.")


def _light(sheet, style):
    """Só a luz: a paleta vem da Imagem 1, e descrevê-la de novo tirava peso dos manequins."""
    if style and style.get("light"):
        return ES.LIGHTS[style["light"]]
    hit = re.search(r"[^.]*\b(?:key )?light (?:is )?from\b[^.]*|[^.]*-(?:left|right) (?:key )?light\b[^.]*", sheet.get("palette") or "", re.I)
    return hit.group(0).strip() + "." if hit else ""


def _sem_tamanho_do_olho(face, facts):
    """Com o olho medido na folha, o tamanho que a ficha pediu para ele sai do texto: duas medidas diferentes confundem o Gemini."""
    return re.sub(r",? about \d+ blocks? wide and \d+ blocks? tall(?: each)?", "", face) if facts["olhos"] else face


def _eyes_line(facts, sheet):
    """A linha dos olhos: tamanho, distância e se um fica mais alto, medidos na folha."""
    eyes, own = facts["olhos"], sheet.get("medidas") or {}
    if not eyes:
        gap = own.get("gap between the eyes")
        return ("- EYES: " + (f"EXACTLY {gap} blocks between them, as in Image 1. " if gap else "as in Image 1. ")
                + "Same eyes, same distance, same place on the face in EVERY frame. ZERO blinking.")
    (a, b, c, e) = eyes[0]
    size = f"{e - c} block{'s' if e - c > 1 else ''} wide and {b - a} tall"
    if len(eyes) == 1:
        return f"- EYE: ONE eye, {size}, as in Image 1. Same eye, same place on the face in EVERY frame. ZERO blinking."
    g = eyes[1][2] - e
    up = a - eyes[1][0]
    row = "on the same row" if not up else f"the one on the right {abs(up)} block{'s' if abs(up) > 1 else ''} {'higher' if up > 0 else 'lower'}"
    return (f"- EYES: two eyes, each {size}, with EXACTLY {g} block{'s' if g > 1 else ''} between them, {row}, as in Image 1. "
            "Same eyes, same distance, same place on the face in EVERY frame. ZERO blinking."
            + (f"\n  The iris is {facts['iris']} in EVERY frame, both eyes the same. ZERO other hue." if facts.get("iris") else ""))


def ruled(sheet, arch, view, cycle, d, half, facts, style=None, pose=None, whole=True, card=None):
    """O pedido de uma geração em 32, 48 ou 64 px, com o manequim de regua.monta como Imagem 2."""
    check_sheet(sheet, view, d, style)
    f = F.fmt(arch)
    fam, asp = F.DIRS[d][0], F.aspect(arch)
    gw, gh = f["grid"]
    px = f"{F.px_per_block(arch):.2f}".rstrip("0").rstrip(".")
    site = f"{F.SITE_WIDTH[asp]}x{F.SITE_WIDTH[asp] * (3 if asp == '4:3' else 9) // (4 if asp == '4:3' else 16)}"
    ks = range(5, 9) if half == "h1" else range(1, 5) if half == "h0" else range(1, 9)
    n = len(ks)
    who = _who(sheet)
    word = {"walk": "walking", "run": "running", "idle": "idle"}[cycle]
    doing = {"walk": "is walking", "run": "is running", "idle": "is standing still and breathing"}[cycle]
    lay = (f"a grid of 8 frames of one {word} animation, 2 rows of 4, read left to right, top row first (frames 1 to 4 on top, 5 to 8 below)"
           if n == 8 else f"a horizontal strip of 4 frames (frames {ks[0]} to {ks[-1]} of 8 in one {word} animation), read left to right")
    shoe = next((w for w in ("boots", "sandals", "sneakers", "slippers") if w in sheet.get("outfit", "").lower()), "shoes")
    one = shoe[:-1]
    count = "; ".join(f"{('each ' + one) if k == 'each shoe' and facts.get('veste') else k} {v}" for k, v in facts["conta"].items() if k != "gap between the eyes"
                      and (not facts.get("veste") or k in ("face", "each eye", "the eye", "each shoe") or k in (sheet.get("medidas") or {})))
    head = ""
    if facts["cabeca"]:
        w, h = facts["cabeca"]
        down = facts["comprido"]
        long = f"\n  The long hair goes on to {down} blocks below the chin, as in Image 1: the same length in every frame." if down else ""
        if facts["chapeu"]:
            name, hw, hh = facts["chapeu"]
            hat = name.split()[-1]
            head = (f"""
- THE {hat.upper()} USES THE SAME BLOCKS AS THE BODY AND THE {shoe.upper()}. Do NOT enlarge the {hat} and do NOT draw it with bigger blocks. The tinted
  shape on the head of each mannequin is the exact size and place of the {hat}: {hw} blocks wide from tip to tip, {hh} blocks from its top to the
  lowest tip. Fill that shape with the {hat} of Image 1, block by block.{long}""")
        if down and not head and facts["coroa"]:
            cw, ch = facts["coroa"]
            head = (f"""
- THE HEAD USES THE SAME BLOCKS AS THE BODY. Do NOT enlarge it. With the hair it is {w} blocks wide and {h} blocks from its top to the chin.
- TOP OF THE HAIR: from its highest block down to the {'level of the eyes' if fam.startswith('back') else 'eyes'}, the outline of every mannequin's head is already the exact outline of the
  hair: {cw} blocks wide and {ch} blocks tall, the SAME shape in all the frames. Fill that shape with the hair of Image 1 and keep its outline
  block by block: same crown, same left side, same right side. Below {'that line' if fam.startswith('back') else 'the eyes'} the mannequin's head is only a guide: there the hair falls as in Image 1.{long}""")
        if down and not head:
            head = (f"""
- THE HEAD USES THE SAME BLOCKS AS THE BODY. Do NOT enlarge it. With the hair it is {w} blocks wide and {h} blocks from its top to the chin.{long}""")
        shape = "tinted shape on the head" if facts["tinta"] else "outline of the head"
        head = head or (f"""
- THE HEAD USES THE SAME BLOCKS AS THE BODY. Do NOT enlarge it. The {shape} of each mannequin is the exact size and place of the hair and
  headwear: {w} blocks wide and {h} blocks from its top to the chin.{long}""")
    worn = facts.get("veste")
    if worn:                                    # o manequim já veste o personagem: o que cada mancha é, e que ela não muda de quadro para quadro
        head = ("\n- THE MANNEQUINS ALREADY WEAR THIS CHARACTER, as flat colored areas. Each area is the exact place, outline and size of one part:\n"
                + "\n".join(f"  * {n}: {m}." for n, m in worn)
                + f"\n  Fill every area with that same part of Image 1, block by block, and keep its outline. The parts have the SAME size and shape in all\n"
                  f"  the frames of the animation: ZERO bigger or smaller {'headwear, ' if facts['chapeu'] else ''}hair, clothes or {shoe}.")
    k = F.POSE_ORDER.index(pose) + 1 if pose else 1
    facing = {"S": "facing the camera, front view", "SE": "facing down-right, 3/4 front view", "E": "facing RIGHT, side profile",
              "NE": "facing up-right, 3/4 back view", "N": "seen from behind, going away from the camera"}[d]
    if whole:
        at = {1: "the FIRST figure on the left", 2: "the SECOND figure from the left", 3: "the THIRD figure from the left",
              4: "the LAST figure, on the right"}[k]
        pv = {"SE": "3/4 front view, facing down-right", "S": "front view", "N": "back view", "E": "side view, facing right"}[pose]
        turn = " Turn it a little to a 3/4 back view facing up-right." if d == "NE" else ""
        names = _hidden_names(sheet, fam)
        also = f" or the {_join_words(names)} they show" if names else ""
        role1 = (f"- Image 1 is the approved character sheet, ONE {who} in 4 standing poses. Copy the look from {at} ({pv}).{turn} "
                 f"The other 3 figures\n  only show the same {who} from other sides: do NOT draw them{also}, and do NOT copy the standing pose. "
                 "The result is\n  NOT a character sheet.")
    else:
        role1 = "- " + _turned(d, pose) + "\n  Copy only its look. Do NOT copy the standing pose."
    side = {"side": "the near side, closest to the viewer"}.get(fam, "viewer's right side" if fam.startswith("back") else "viewer's left side")
    if cycle == "walk":
        lines = "\n".join(f"- Frame {i}: " + _steps(d, q, facts["pe"].get(q)) for i, q in enumerate(ks, 1))
        gait = "- A calm, relaxed walk with small steps. ZERO running, ZERO crouching.\n"
        air = [str(i) for i, q in enumerate(ks, 1) if q in (3, 7)]
        shoes = (f"- {shoe.upper()}: every leg you can see ends in a {one}, also when that foot is in the air (frame{'s' if len(air) > 1 else ''} "
                 f"{' and '.join(air)}). ZERO legs ending without a {one}.\n")
    else:
        lines = F.describe_poses(arch, view, cycle, d, F.card(arch, view, cycle, d, half))
        if cycle == "run":
            lines = "\n".join(f"- Frame {i}: " + _run_steps(d, q) for i, q in enumerate(ks, 1)) + "\n- Arms: copy each mannequin's arms exactly."
        lines = "\n".join(x for x in lines.replace("pixels", "blocks").replace("Bright Silver", "bright").replace("Deep Slate", "dark").splitlines() if not re.search(r"\bheads?\b", x.lower()))
        gait = ("- A quick, light run. Bend each knee as its mannequin does.\n" if cycle == "run" else
                "- Only the breathing moves. ZERO steps, both feet stay on the floor.\n")
        shoes = f"- {shoe.upper()}: every leg you can see ends in a {one}. ZERO legs ending without a {one}.\n"
    if fam in ("front", "front3q"):
        look = f"{_plain(sheet['hair'])}. {_capital(_plain(sheet.get('outfit_ref') or sheet['outfit']))}"
        face = f"- Face: {_plain(_sem_tamanho_do_olho(sheet['face_front'], facts))}.\n"
    elif fam == "side":
        look = f"{_plain(sheet['hair'])}. {_capital(_plain(sheet['outfit_side']))}"
        face = f"- Face: profile facing RIGHT, ONE eye. {_capital(_plain(_sem_tamanho_do_olho(sheet['face_side'], facts)))}.\n"
    else:
        look = _capital(_plain(sheet["outfit_back"]))
        if "hair" not in look.lower():
            look = f"{_plain(sheet['hair'])}. {look}"
        face = "- BACK VIEW ONLY: ZERO eyes, ZERO face, ZERO nose in every frame.\n"
    eyes = "" if fam.startswith("back") else _eyes_line(facts, sheet) + "\n"
    limbs = (f"Lighter limbs are the RIGHT arm and leg ({side}); darker limbs are the LEFT arm and leg.\n"
             "  The flat colors only show WHERE each part is: every real color, light, shadow and detail comes from Image 1. The grey face gets the face of Image 1."
             if worn else
             f"Bright limbs are the RIGHT arm and leg ({side}); dark limbs are the LEFT arm and leg.\n"
             f"  The flat-colored end of each leg is the {one}. The tones are only a guide: every color comes from Image 1.")
    fixed = ("hair, anything worn on the head and the back of the clothes" if fam.startswith("back") else
             "hair, anything worn on the head, face, eyes and the top of the clothes")
    moves = "the arms, the legs and the loose hem of the clothes move" if cycle != "idle" else "the chest and the arms move, by the breathing"
    cloth = re.search(r"\b(skirt|dress|gown|robe|kilt|tunic|coat|cloak|cape)\b", sheet.get("outfit", "").lower())
    skirt = (f"- The {cloth[1]} has the same length as in Image 1 and covers the top of the mannequins' legs: only what shows below it in Image 1 "
             "shows here." + (f" It is ONE closed piece of cloth with ONE hem in front of both legs: ZERO gap or arch between the legs, never like shorts."
                              if cloth[1] not in ("coat", "cloak", "cape") else "") + "\n" if cloth and cycle != "idle" else "")
    place = _place_line(facts["lugar"])
    if cycle == "walk" and n == 8:
        place += "\n- The bottom row is NOT a copy of the top row: in frame 3 the LEFT foot is in the air, in frame 7 the RIGHT foot is."
    room = "\n  Do NOT enlarge the figures to fill the empty space and do NOT shrink them." if F.da_folha(arch) != arch else ""
    outline = ES.outline_text(style, "1px closed dark colored outline").replace("1px", "1-block")
    colors = _light(sheet, style)
    text = f"""Create a NEW {asp} pixel-art image: {lay}.
The {who} from Image 1 {doing}. Draw the same {who} {n} times, once on each {'dressed ' if worn else 'grey '}mannequin of Image 2.

PIXEL SIZE, THE MOST IMPORTANT RULE:
- The whole image is ONE grid of {gw}x{gh} big square blocks. In a {site} image each block is {px} x {px} image pixels.
- One block is the SMALLEST thing you can draw. Everything is made of whole blocks of this one size: hair, headwear, face, folds of the clothes, {shoe} and outline.
  ZERO smaller pixels anywhere, ZERO half blocks, ZERO fine detail.
- Image 1 is already drawn with these exact blocks. Match them.
- The checkerboard on the mannequins of Image 2 is a RULER: each little square of it is ONE block. Draw with squares of that size.
  Do NOT draw the checkerboard itself.
- Low resolution on purpose: standing, the {who} is only {facts['altura']} blocks tall. Count the blocks: {count}; outline 1.{room}{head}
- The head, the clothes and the legs use blocks of the same size. Do NOT mix two pixel sizes.

ROLE OF EACH IMAGE:
{role1}
- Image 2 gives the ONLY poses, places and sizes. Replace each mannequin completely with the {who}: same head height, arms, legs and feet, in
  the same place. No grey may be left. {limbs}
- TRACE Image 2: put every head, arm, leg and {one} on top of the same part of its mannequin. Do NOT invent other poses.
{place}

THE {n} FRAMES (all {facing}, seen from slightly above):
{lines}
- Height of the head: {facts['alturas']}.
{shoes}{gait}
SAME {who.upper()} IN ALL 8 FRAMES OF THE ANIMATION:
- {_capital(look)}.
{face}{eyes}- The {fixed} are IDENTICAL in every frame, block by block, only moved up or down with the mannequin's head.
- Only {moves}.
{skirt}- Use only the flat colors of Image 1. {_capital(outline)} all the way around, {shoe} included. {colors}

BACKGROUND:
- 100% flat solid pure magenta (#FF00FF), clean magenta between the {n} figures. ZERO floor, ZERO shadow, ZERO blur, ZERO anti-aliasing, ZERO text.
"""
    img1 = (f"a folha aprovada, com as 4 poses (o prompt usa a pose {F.POSE_NAME[pose]})" if whole else
            f"a pose de {F.POSE_NAME[pose]} da folha de poses aprovada (só a aparência)")
    return [("ref1", img1), ("card", f"os manequins em xadrez deste personagem ({d}, {half or 'quadros 1-8'})")], asp, text.rstrip("\n"), card


def _figure(arch, k):
    """Como dizer ao site de que figura se fala: o quadro k (0 a 7) pela posição dele na imagem."""
    if F.fmt(arch)["layout"] == "2x4":
        return f"the {ORDINAL[k % 4]} figure of the {'BOTTOM' if k > 3 else 'TOP'} row"
    return f"the {ORDINAL[k % 4]} figure from the left"


def _join_words(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _capital(s):
    return s[0].upper() + s[1:]


def _edit(arch, only, wrong, do, rest=True, attached="", fresh=False):
    """O pedido de correção, para a mesma conversa que fez a imagem (com fresh, para uma conversa nova, com ela anexada): o que mudar, o que está errado, o que fazer e o que
    não muda. O modelo são os pedidos que funcionaram no site em 23/12/2026."""
    gw, gh = F.fmt(arch)["grid"]
    size = f"{F.px_per_block(arch):.2f}".rstrip("0").rstrip(".")
    if fresh:                       # o começo que funcionou em 24/12/2026: a imagem a corrigir vai anexada, e não há conversa para confundir
        start = f"Edit Image 1, a 16:9 pixel-art strip of 4 frames. Return the same strip."
        same, now = " to Image 1", " in Image 1"
    else:
        start = "(Same conversation where you generated these frames.)\n\nEdit your last image."
        same, now = "", ""
    text = f"""{start} Change ONLY {only}.
Everything else stays identical{same}, block by block. Same grid of {gw}x{gh} square blocks, each block {size} x {size} image pixels.
ZERO smaller pixels.
{attached}
What is wrong now{now}:
""" + "\n".join("- " + x for x in wrong) + "\n\nWhat to do:\n" + "\n".join("- " + x for x in do)
    if rest:
        text += "\n- The other figures do not change at all."
    return text + "\n- Background stays 100% flat pure magenta (#FF00FF)."


SHEET_SLOT = {"SE": "the FIRST figure on the left (3/4 view)", "S": "the SECOND figure from the left (front view)",
              "N": "the THIRD figure from the left (back view)", "E": "the LAST figure, on the right (side view)"}


def _shoe(sheet):
    return next((w for w in ("boots", "sandals", "sneakers", "slippers") if w in sheet.get("outfit", "").lower()), "shoes")


def sheet_fix(sheet, arch, wrong):
    """O pedido de correção da folha de 4 poses, para a mesma conversa que a desenhou. wrong: [(defeito, pose ou None, número)].
    Diz só o que mudar; o personagem que saiu fica como está."""
    f = F.fmt(arch)
    gw, gh = f["grid"]
    aspect = F.poses_layout(arch)[0]
    px = f"{F.px_per_block(arch):.2f}".rstrip("0").rstrip(".")
    shoes = _shoe(sheet)
    shoe = shoes[:-1]
    blocks = lambda n: f"{n} block{'s' if n != 1 else ''}"
    tall = (f["height"][0] + f["height"][1]) // 2
    only, bad, do = [], [], []
    for kind, d, n in wrong:
        who = SHEET_SLOT.get(d, "")
        if kind == "pé":
            up = F.pe_de_tras(arch, d)
            if d in ("S", "N"):
                only.append(f"the higher {shoe} of {who}")
                bad.append(f"{_capital(who)}: one {shoe} is {blocks(n)} higher than the other, so that foot looks lifted.")
                do.append(f"{_capital(who)}: bring the higher {shoe} and its lower leg {blocks(n)} DOWN, until both soles end on the SAME row.")
            else:
                only.append(f"the far {shoe} of {who}")
                bad.append(f"{_capital(who)}: the far {shoe}, half hidden behind the near one, is {blocks(n)} higher than the near {shoe}, "
                           "so that foot looks lifted off the floor.")
                do.append(f"{_capital(who)}: move ONLY the far {shoe} and its lower leg {blocks(n - up)} DOWN, so its sole ends just {blocks(up)} above\n"
                          f"  the sole of the near {shoe}. Both feet stand flat on the same floor. The near {shoe} does not move.")
        elif kind == "altura":
            only.append(f"the size of {who}")
            bad.append(f"{_capital(who)}: it is {n} blocks tall, too {'big' if n > tall else 'small'}.")
            do.append(f"{_capital(who)}: redraw the same character {tall} blocks tall, from the top of the head to the soles, standing where its mannequin of\n"
                      "  Image 2 stands.")
        elif kind == "boneco":
            only.append(f"the grey left on {who}")
            bad.append(f"{_capital(who)}: part of the grey mannequin is still visible.")
            do.append(f"{_capital(who)}: cover every grey part of the mannequin with the character: skin, hair, clothes and {shoes}. No checkerboard.")
        elif kind in ("junto", "cortado"):
            only.append(f"the place of {who}")
            bad.append(f"{_capital(who)}: " + ("it touches the space of the next figure." if kind == "junto" else "it is cut by the edge of the image."))
            do.append(f"{_capital(who)}: move the whole figure back onto its mannequin of Image 2, with clean magenta all around it.")
        elif kind == "vazio":
            only.append(f"the empty place of {who}")
            bad.append(f"{_capital(who)} is missing.")
            do.append(f"Draw the same character there, on its mannequin of Image 2: {F.POSE_WORD[d]}.")
        elif kind == "fundo":
            only.append("the background")
            bad.append("The background is not one flat color.")
            do.append("Paint the whole background with flat solid pure magenta (#FF00FF).")
        elif kind == "rosa":
            only.append("the pink and magenta tones on the character")
            bad.append("Some colors of the character are too close to the magenta of the background.")
            do.append("Change only those tones to a color far from pink and magenta that fits the outfit.")
        elif kind == "formato":
            only.append("the format of the image")
            bad.append(f"The image is not {aspect}.")
            do.append(f"Make the same sheet again as ONE {aspect} image, with the 4 figures on the mannequins of Image 2.")
    return (f"""(Same conversation where you generated this character sheet.)

Edit your last image. Change ONLY {_join_words(only)}.
Everything else stays identical, block by block: same character, same face, same colors, same 4 poses. Same grid of {gw}x{gh} square blocks,
each block {px} x {px} image pixels. ZERO smaller pixels.

What is wrong now:
""" + "\n".join("- " + x for x in bad) + "\n\nWhat to do:\n" + "\n".join("- " + x for x in do)
            + "\n- Nothing else in the image changes.\n- Background stays 100% flat pure magenta (#FF00FF).")


def redo_fix(arch, wrong, fresh=False):
    """O pedido para refazer a tira inteira na mesma conversa, quando o defeito não é de um pedaço só. wrong: os nomes de walk.check."""
    f = F.fmt(arch)
    gw, gh = f["grid"]
    n = 8 if f["layout"] == "2x4" else 4
    aspect = F.aspect(arch)
    px = f"{F.px_per_block(arch):.2f}".rstrip("0").rstrip(".")
    say = {
        "formato errado": ("the image does not have the right shape.", f"Make ONE {aspect} image."),
        "quadro vazio": ("one or more of the frames are missing.", f"Draw all {n} frames, one on each mannequin of Image 2."),
        "pixel de outro tamanho": ("the blocks have the wrong size.", f"The whole image is ONE grid of {gw}x{gh} square blocks, each block {px} x {px} image pixels, "
                                   "the same size as the checkerboard squares on the mannequins. ZERO smaller pixels."),
        "poses fora dos manequins": ("the figures are not on top of the mannequins of Image 2.", "Put every head, arm, leg and shoe on top of the same part of its mannequin "
                                     "in Image 2: same place, same height, same pose. Do NOT invent poses."),
        "poses de outro ciclo": ("the poses are not the ones of the mannequins.", "Copy the pose of each mannequin of Image 2 exactly, leg by leg and arm by arm."),
        "fora de ordem": ("the frames are in another order.", "Keep the frames in the same order as the mannequins of Image 2, read left to right."),
        "espelhado": ("the character faces the opposite side.", "The character faces the same side as the mannequins of Image 2."),
        "cópia": ("the image repeats an earlier strip.", "Draw the poses of the mannequins of Image 2 of THIS request, not the poses of an earlier image."),
        "cópia da folha": ("the image repeats the standing character sheet.", f"Do NOT draw the character sheet. Draw {n} frames of the same view, one on each mannequin of Image 2."),
    }
    bad, do = zip(*(say[w] for w in wrong if w in say))
    return ("(Same conversation where you generated this image.)\n\nYour last image did not follow the request. Make the strip AGAIN as a new image, with the same Image 1 (the "
            "character)\nand the same Image 2 (the mannequins) of this conversation, and with everything else from the first request.\n\nWhat was wrong:\n"
            + "\n".join("- " + _capital(x) for x in bad) + "\n\nWhat to do:\n" + "\n".join("- " + x for x in do)
            + "\n- The character is exactly the one of Image 1: same face, same hair, same clothes, same colors.\n- Background stays 100% flat pure magenta (#FF00FF).")


def head_fix(arch, wrong, good, outside=False, crown=False, fresh=False):
    """O pedido de correção da cabeça. wrong: {quadro (0 a 7): [o que está errado, em inglês]}, com as listas vazias quando
    a imagem inteira tem outra cabeça; good: o quadro de onde o site copia a cabeça certa; outside: ele está na outra
    metade, que vai anexada; crown: o alto do cabelo muda de forma entre os quadros (o texto segue o que consertou o cabelo da menina
    de 64 em 23/12/2026)."""
    n = 8 if F.fmt(arch)["layout"] == "2x4" else 4
    every = len(wrong) == n
    src = _figure(arch, good) + ((" of Image 2" if fresh else " of the attached image") if outside else "")
    if any(wrong.values()):
        lines = [f"{_capital(_figure(arch, k))}: {'; '.join(why)}." for k, why in sorted(wrong.items())]
    else:
        lines = [f"All {n} figures: the head is not drawn the same way as in " + ("Image 2." if fresh else "the attached image.")]
    part = "the hair on the head, from the top of the head down to the eyes, of " if crown else "the head of "
    return _edit(arch, part + ("every figure" if every else _join_words([_figure(arch, k) for k in sorted(wrong)])), lines,
                 ([f"The frames play one after the other, so the hair must have ONE shape. Copy the hair of {src},\n  block by block: "
                   "same crown, same width, same height above the eyes, same fringe, same left side, same right side,\n  same hair "
                   "accessories, same highlights in the same places, same dark 1-block outline.",
                   "The hair sits over each face in the same position as on that figure. The FACE does not move and does not\n  change: "
                   "same eyes, same gap between them, same mouth."] if crown else
                  [f"Copy the head of {src} exactly: same hair, same height of the hair\n  above the face, same eyes and same gap "
                   "between them, same face, same colors, same outline."]) + [
                  "Each corrected head stays where it is now, on the same neck and with the same tilt.",
                  "Body, arms, hands, legs, feet, clothes and poses do not change."], rest=not every,
                 attached=(("Image 2" if fresh else "The attached image") + " is the other half of the same animation. Use it ONLY for the look of the head: "
                           "do NOT copy its poses.\n" if outside else ""), fresh=fresh)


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


def cor_dos_olhos(rgb):
    """O nome em inglês e o código da cor da íris; com dois tons, (escuro, claro)."""
    tons = rgb if isinstance(rgb, tuple) else (rgb,)
    r, g, b = (sum(float(t[i]) for t in tons) / len(tons) for i in range(3))
    hue = math.degrees(math.atan2(1.732 * (g - b), 2 * r - g - b)) % 360
    name = next(n for top, n in ((8, "red"), (40, "brown"), (65, "golden"), (165, "green"), (195, "teal"), (228, "blue"), (300, "purple"),
                                 (345, "wine red"), (361, "red")) if hue < top)
    code = ["#" + "".join(f"{int(round(float(v))):02X}" for v in t) for t in tons]
    return f"{name} ({code[0]}" + (f" in the dark blocks, {code[1]} in the light blocks)" if len(code) > 1 else ")")


def volta_fix(arch, iris=(), eye="", came="", saia=(), cloth="the skirt", solto=(), where="", detalhe=None, like=""):
    """O pedido para o que o site mudou no personagem, tudo numa mensagem só: iris, os quadros (0 a 7) com os olhos de outra cor, e eye, a cor certa,
    de cor_dos_olhos; saia, os quadros em que a barra se abre entre as pernas, como num short;
    solto e where, os quadros com um pedacinho que não é do personagem e onde ele está; detalhe,
    (quadros, quadro certo, o que é), para uma parte da roupa que veio diferente; like, a peça que já tem a cor certa dos olhos."""
    n = 8 if F.fmt(arch)["layout"] == "2x4" else 4
    names = lambda ks: f"all {n} figures" if len(ks) == n else _join_words([_figure(arch, k) for k in ks])
    only, wrong, do = [], [], []
    if iris:
        only.append(f"the colored part of the eyes on {names(iris)}")
        wrong.append(f"{_capital(names(iris))}: the iris changed color{', it is ' + came if came else ''}. In Image 1 it is {eye}.")
        do.append(f"Repaint only the iris blocks of both eyes with the colors of the FIRST figure of Image 1:\n  {eye}. "
                  + (f"It is the same hue as the {like}, which is right.\n  " if like else "")
                  + (f"ZERO {came.split(' (')[0]}: " if came else "") + "every iris block on every figure gets one of these colors.\n  The white of the eye, the dark lashes, the size and the place of each eye do not change.")
    if saia:
        only.append(f"the bottom edge of {cloth} on {names(saia)}")
        wrong.append(f"{_capital(names(saia))}: {cloth} is split between the legs and looks like shorts.")
        do.append(f"Close {cloth} between the two legs on {names(saia)}: ONE single piece of cloth that hangs in front of both legs, with ONE straight\n  "
                  "hem going from its left side to its right side, at the height it has now, with the same dark 1-block outline. No gap, no\n  "
                  "notch and no arch between the legs. Same color and same folds. Below the hem, the legs and the boots stay as they are.")
    if solto:
        only.append(f"the spot {where} on {names(solto)}")
        wrong.append(f"{_capital(names(solto))}: there is a tiny loose piece {where}. It is not part of the character.")
        do.append(f"Remove that tiny loose piece on {names(solto)}: the spot becomes flat magenta background, and the outline next to it closes in one clean line.")
    if detalhe:
        ks, good, what = detalhe
        only.append(f"{what} on {names(ks)}")
        wrong.append(f"{_capital(names(ks))}: {what} is darker and smaller than on {_figure(arch, good)}.")
        do.append(f"Draw {what} on {names(ks)} as on {_figure(arch, good)}: same colors, same width across the arm or the body,\n  "
                  "same number of blocks, following the direction it has now. What passes in front of it stays in front of it.")
    whole = len(iris) == n
    do.append("Head, hair, mouth, body, arms, hands, legs, feet and poses do not change and do not move.")
    return _edit(arch, "; ".join(only[:-1]) + ("; and " if only[1:] else "") + only[-1], wrong, do, rest=not whole)


def extra_fix(arch, wrong, good, what, where):
    """O pedido para tirar uma peça solta que não existe no personagem. wrong: os quadros (0 a 7); good: um quadro sem ela."""
    return _edit(arch, f"the area {where} on " + _join_words([_figure(arch, k) for k in wrong]),
                 [f"{_capital(_figure(arch, k))}: {what} {where}. It is not part of the character." for k in wrong],
                 [f"Remove that loose piece. The area {where} shows only the clothes and the outline, or the magenta background, as on {_figure(arch, good)}.",
                  "Head, face, hair, body, arms, hands, legs, feet, clothes and poses do not change."])
