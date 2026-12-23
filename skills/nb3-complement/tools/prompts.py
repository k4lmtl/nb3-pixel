"""Os prompts da nb3-complement: a folha de poses do personagem (a mesma da nb3-humanoid) e a ação vestida no manequim.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui: o SKILL.md, o PROMPTS.md
e o ACOES.md só explicam a ficha, a ação e por que cada parte existe.
"""

import acoes as A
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
    return text.replace("grid of coarse virtual pixel blocks", "grid of small virtual pixel blocks")


# a folha de poses do heroic_128 pede as pernas retas, com as mesmas linhas da nb3-humanoid
STAND = {"heroic_128": """- Legs: standing upright on fully STRAIGHT legs in all 4 slots, knees locked, thigh and shin in one vertical line,
  feet flat on the ground side by side. ZERO bent knees, ZERO crouch, especially in Slots 1 and 4.
- Arms relaxed at the sides, a neutral standing pose in all 4 slots.
- Draw ONLY the clothes and items listed here; add nothing else."""}


def _frames(ks):
    return f"Frame {ks[0]}" if len(ks) == 1 else "Frames " + ", ".join(map(str, ks[:-1])) + f" and {ks[-1]}"


def _legs(arch, poses, ks):
    """No heroic_128, em que quadros as pernas estão retas: o site tende a agachar o personagem."""
    if arch != "heroic_128":
        return ""
    st = {i: A.straight_legs(poses[k]) for i, k in enumerate(ks, 1) if poses[k].p["_postura"] in ("em_pe", "passo", "base_larga")}
    out = []
    both = [i for i, s in st.items() if s == "de"]
    if both:
        out.append(f"in {_frames(both)} BOTH legs are fully STRAIGHT, thigh and shin in one line")
    for s, w in (("d", "RIGHT (Bright Silver)"), ("e", "LEFT (Deep Slate)")):
        one = [i for i, x in st.items() if x == s]
        if one:
            out.append(f"in {_frames(one)} the {w} leg is straight")
    if not out:
        return ""
    return "- Legs: " + "; ".join(out) + ".\n  Bend a knee ONLY where its mannequin bends it. ZERO crouching.\n"


def check_sheet(sheet, d, style=None):
    need = list(REQUIRED)
    if ES.has_palette_text(style):
        need.remove("palette")
    need += NEEDED_BY.get(F.FAMILY[d], ())
    missing = [k for k in dict.fromkeys(need) if not str(sheet.get(k, "")).strip()]
    if missing:
        raise SystemExit("a ficha do personagem não tem: " + ", ".join(missing) + " (veja PROMPTS.md)")


def _character(s):
    lines = [f"- Role: {s['role']}", f"- Hair: {s['hair']}.", f"- Outfit: {s['outfit']}."]
    if s.get("accent"):
        lines.append(f"- {s['accent']}")
    lines.append(f"- Skin: {s['skin']}.")
    return "\n".join(lines)


def _look(sheet, style):
    """Paleta, luz e sombra: do estilo do projeto (se houver) e da ficha."""
    return ES.look_lines(style, sheet.get("palette", ""))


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
    gw, gh = f["poses_grid"]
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
{STAND.get(arch, "- Arms relaxed at the sides, feet planted, a neutral standing pose in all 4 slots.")}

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


# ---------------------------------------------------------------- a ação no personagem
def _facing(d):
    if d == "NE":
        return ("Image 1 shows the character standing still, seen from the BACK. Turn it a little to a 3/4 BACK view\n"
                "  facing UP-RIGHT (North-East), going away from the camera.")
    return f"Image 1 shows the character standing still, already in this direction ({F.POSE_WORD[d]})."


def _sheet_role(d, same_grid):
    """A Imagem 1 é a folha de 4 poses aprovada, inteira (o mesmo texto da nb3-humanoid): qual pose vale para a direção,
    e que as outras são só identidade."""
    pose = F.POSE_FOR[d]
    k = F.POSE_ORDER.index(pose) + 1
    where = {1: "the FIRST figure from the left", 2: "the SECOND figure from the left",
             3: "the THIRD figure from the left", 4: "the LAST figure, on the right"}[k]
    others = ", ".join(f"{i + 1} {n}" for i, n in enumerate(("diagonal", "front", "back", "side")) if i + 1 != k)
    face = (f"Every new frame shows the character from that SAME angle: {F.POSE_WORD[pose]}." if d != "NE" else
            "Every new frame shows the character from the back, turned a little to a 3/4 BACK view facing UP-RIGHT (North-East).")
    size = ("drawn at the exact virtual pixel size to use" if same_grid else
            "for the look only; the pixel size to use is the one of Image 2")
    return (f"Image 1 is the approved character sheet: ONE character standing still in 4 poses (1 diagonal, 2 front, 3 back, 4 side),\n"
            f"  {size}. For this animation use POSE {k}, {where}.\n"
            f"  {face}\n"
            f"  The other three figures ({others}) are there ONLY to show the same person and outfit from other sides:\n"
            f"  do NOT draw them.")


def _view_look(sheet, view, d):
    cam = F.VIEWS[view]["camera"]
    fam = F.FAMILY[d]
    if fam == "front":
        return f"- Camera & Facing: {cam}, facing South (towards camera).\n- Face: {sheet['face_front']}"
    if fam == "front3q":
        return (f"- Camera & Facing: {cam}, facing South-East (3/4 front, turned to the viewer's right).\n"
                f"- Face seen in 3/4: both eyes visible, shifted toward the right side of the face. {sheet['face_front']}")
    if fam == "side":
        return (f"- Camera & Facing: {cam}, side profile facing RIGHT, ONE eye. {sheet['face_side']}\n"
                f"- Hair: {sheet['hair']}, seen from the side.\n- Outfit from the side: {sheet['outfit_side']}")
    turn = "3/4 back view, turned to the viewer's right" if fam == "back3q" else "seen from behind"
    return (f"- Camera & Facing: {cam}, {turn}: back of the hair and back of the outfit, ZERO eyes, ZERO face, ZERO nose.\n"
            f"- Outfit from the back: {sheet['outfit_back']}")


def _limbs(d):
    fam = F.FAMILY[d]
    if fam == "side":
        return ("Bright Silver = the character's RIGHT arm and leg, the near side, closest to the viewer;\n"
                "Deep Slate = the LEFT arm and leg, the far side; Mid Grey = head and waist")
    if fam in ("front", "front3q"):
        return ("the character's RIGHT side is on the viewer's LEFT. Bright Silver = the character's RIGHT arm and leg;\n"
                "Deep Slate = the LEFT arm and leg; Mid Grey = head and waist")
    return ("seen from behind, the character's RIGHT side is on the viewer's RIGHT. Bright Silver = the character's RIGHT\n"
            "arm and leg; Deep Slate = the LEFT arm and leg; Mid Grey = head and waist")


def _props(action, sheet):
    # ficha["objetos"]: como o site desenhou o objeto na primeira imagem, para as outras saírem com o mesmo
    looks = {(A.M.PROPS[k]["en"] if k in A.M.PROPS else k): v.strip().rstrip(".") for k, v in (sheet.get("objetos") or {}).items()}
    used = A.props_used(action)
    zero = action.get("zero_en", "")
    if not used:
        return ("- PROPS: the hands are EMPTY. Draw ONLY the character's body and clothing: STRICTLY ZERO chairs, benches,\n"
                "  tables, beds, doors, walls, tools or any other object, even when the pose suggests one"
                + (f" ({zero})" if zero else "") + ". The game adds them.")
    what = "; ".join(f"{en}, held in the {hand} hand" + (f" ({looks[en]})" if en in looks else "") for en, hand in used)
    return (f"- PROPS: the near-white shape in the mannequin's hand is {what}. Draw it as that object, with its own\n"
            "  materials and colors and the same dark outline, at the same place, angle and size, the same object in every\n"
            "  frame that shows it. STRICTLY ZERO other objects: no chairs, benches, tables, beds, doors or scenery, even\n"
            "  when the pose suggests one" + (f" ({zero})" if zero else "") + ". The game adds them.")


def action(sheet, arch, view, act, gen, body, poses, sizes, style=None, whole=False):
    """O prompt de uma geração da ação: act é a ação, gen a geração do plano, poses as poses resolvidas de todos os
    quadros e sizes o (largura, altura) dos manequins desta imagem, em blocos. whole: a Imagem 1 é a folha de 4 poses
    aprovada, inteira; sem ele, é o recorte da pose (o plano B)."""
    d = gen["dir"]
    check_sheet(sheet, d, style)
    f = F.fmt(arch)
    ks = [b["frame"] for b in gen["boxes"]]
    n, total = len(ks), act["quadros"]
    gw, gh = gen["grid"]
    aspect = gen["aspect"]
    rows = len({b["row"] for b in gen["boxes"]})
    px = F.SITE[aspect][0] / gw
    if rows > 1:
        per = [sum(b["row"] == r for b in gen["boxes"]) for r in sorted({b["row"] for b in gen["boxes"]})]
        strip = (f"a grid of {n} frames in {rows} rows ({' + '.join(map(str, per))}), read left to right, top row first")
    else:
        strip = f"a horizontal strip of {n} frames, read left to right"
    what = act["en"].strip().rstrip(".")
    part = ""
    if gen.get("repete"):
        part = (f"\nThese {n} frames are the WHOLE movement, which the animation then plays again."
                f"\nDraw exactly these {n} poses, with nothing added between them.")
    elif n < total:
        a, b = ks[0] + 1, ks[-1] + 1
        part = (f"\nThese are ONLY frames {a} to {b} of the {total} frames of this animation; the others are drawn in another image."
                f"\nDraw exactly these {n} poses: do NOT squeeze the whole action into them.")
    elif n == 4:
        part = (f"\nThese {n} frames are the WHOLE animation, from start to end; each one is a different moment of the action."
                f"\nDraw exactly these {n} poses, with nothing added between them.")
    lines = "\n".join(A.describe(act, body, poses[k], i) for i, k in enumerate(ks, 1))
    outline = ES.outline_text(style, "1px closed dark colored outline")
    tall = max(h for _, h in sizes)
    who, keep = _facing(d), "Do NOT draw the standing pose of Image 1."
    if whole:
        who = _sheet_role(d, tuple(gen["grid"]) == tuple(f["poses_grid"]))
        moment = "each one is a different moment of the action" if n > 1 else "it shows one moment of the action"
        keep = ("Do NOT copy the layout or the standing poses of Image 1: the result is NOT a turnaround sheet. "
                + (f"All {n} frames have the SAME\n  facing, and {moment}." if n > 1 else f"\n  Draw ONE frame; {moment}."))
    look = _view_look(sheet, view, d)
    shoes = hands = ""
    if arch == "heroic_128":
        if act.get("maos_en"):                  # nos formatos menores a mão tem 2 ou 3 pixels e isso não cabe
            hands = ("- Hand shape: the mannequin's round hand only marks the PLACE of the hand. "
                     + act["maos_en"].strip().rstrip(".") + ".\n")
        if whole and sheet.get("outfit_ref") and F.FAMILY[d] in ("front", "front3q"):
            look += f"\n- Outfit exactly as in Image 1: {sheet['outfit_ref']}"
        if not (style and style.get("outline")):
            shoes = "\n- Shoes have the same 1px closed DARK outline as the rest of the figure on every frame."
    text = f"""Create a NEW {aspect} image: {strip}, of the character performing this action:
{what}.
Draw the pixel-art character from Image 1, {n} times, once on each greyscale mannequin of Image 2, copying each
mannequin's pose, position and size exactly.{part}

ROLE OF EACH IMAGE:
- {who}
  Use Image 1 ONLY for the look: face, hair, outfit, colors, pixel style and proportions.
  {keep}
- Image 2 gives the ONLY poses. Its {n} mannequins act out the animation frame by frame: copy the torso, the head tilt,
  both arms, both hands, the legs and the feet of each one, slot by slot. Dress each mannequin as the character so
  the character replaces it completely; do NOT leave any part of the grey mannequin.

VIEW:
{look}
- Keep this facing in every frame, whatever the pose does.

THE {n} POSES ({_limbs(d)}):
{lines}
{_legs(arch, poses, ks)}{hands}- Hair and loose clothes follow the pose: they hang straight down and rest on the body as it bends, sits or lies.
  The outfit keeps its length and never hides which arm and which leg is doing the action.
{_props(act, sheet)}

STRICT GRID & STYLE LOCK:
- The whole image is ONE {gw}x{gh} grid of coarse virtual pixel blocks, the same grid as Image 2: each block is about
  {px:.0f}x{px:.0f} image pixels. Each character is exactly as big as its mannequin (the tallest one here is {tall} blocks,
  {round(100 * tall / gh)}% of the image height; {f['body']} when standing).
  Do NOT enlarge the characters to fill the empty space, and do NOT shrink them.
- Coarse chunky virtual pixel blocks: each virtual pixel is a crisp solid square block, ZERO sub-pixel fine lines,
  no detail smaller than one block.
- Identity, hair, outfit, colors and face are 100% consistent across all {n} frames; the feet that stand on the ground stay
  on the same floor line as the mannequins' feet.
- {outline}; {ES.shading_text(style)}.{shoes}
- {ES.look_lines(style, sheet.get('palette', ''))}
- 100% flat solid #FF00FF magenta background, crisp square pixel blocks, ZERO blur, ZERO anti-aliasing,
  ZERO ground shadow, ZERO motion lines, ZERO effects, ZERO text or labels, clean magenta gap between all {n} frames."""
    return _fine(text, arch)


ORDINAL = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH")
PART_EN = {1: "head", 2: "torso", 3: "waist and the clothes around it", 4: "RIGHT arm", 5: "LEFT arm", 6: "RIGHT leg",
           7: "LEFT leg", 20: "object in the RIGHT hand", 21: "object in the LEFT hand"}


def _figure(gen, frame):
    """Como dizer ao site de que figura se fala: o quadro pela posição dele naquela imagem."""
    box = next(b for b in gen["boxes"] if b["frame"] == frame)
    rows = sorted({b["row"] for b in gen["boxes"]})
    k = [b["frame"] for b in gen["boxes"] if b["row"] == box["row"]].index(frame)
    if len(rows) == 1:
        return f"the {ORDINAL[k]} figure from the left"
    return f"the {ORDINAL[k]} figure of the {'TOP' if box['row'] == rows[0] else 'BOTTOM'} row"


def part_fix(gen, good, wrong):
    """O pedido de correção de uma imagem cujas partes paradas não batem com as da outra, para a mesma conversa que a fez,
    com a outra imagem anexada. wrong: {quadro: [(parte, %, quadro da outra imagem com a mesma pose, "desenho" ou "cor")]}."""
    gw, gh = gen["grid"]
    size = f"{F.SITE[gen['aspect']][0] / gw:.2f}".rstrip("0").rstrip(".")
    words = lambda x: x[0] if len(x) == 1 else ", ".join(x[:-1]) + " and " + x[-1]
    every = len(wrong) == len(gen["boxes"])
    some = "every figure" if every else words([_figure(gen, t) for t in sorted(wrong)])
    rest = "" if every else "- The other figures do not change at all.\n"
    by = {}                                         # uma linha por parte, com um quadro só de modelo: o que mais serve
    for t in sorted(wrong):
        for p, _, s, kind in wrong[t]:
            by.setdefault((p, kind), []).append((t, s))
    lines = []
    for (p, kind), ts in sorted(by.items()):
        model = max({s for _, s in ts}, key=lambda s: ([x for _, x in ts].count(s), -s))
        where = "every figure" if len(ts) == len(gen["boxes"]) else words([_figure(gen, t) for t, _ in ts])
        name = PART_EN[p][0].upper() + PART_EN[p][1:]
        lines.append(f"- {name}, on {where}:\n  " + (f"draw it exactly as on {_figure(good, model)} of the attached image, same shape, same size, same colors, same outline."
                     if kind == "desenho" else f"same colors and same design as on {_figure(good, model)} of the attached image."))
    lines = "\n".join(lines)
    return f"""(Same conversation where you generated these frames.)

Edit your last image. Change ONLY the parts listed below, on {some}.
Everything else stays identical, block by block. Same grid of {gw}x{gh} square blocks, each block {size} x {size} image pixels.
ZERO smaller pixels.
The attached image shows other frames of the same animation. Use it ONLY for the look of those parts: do NOT copy its poses.

What to do:
{lines}
- Each corrected part stays where it is now, at the angle it has now, with the hand and the clothes that belong to it.
- Everything not listed stays exactly as it is now, the pose and the expression included.
{rest}- Background stays 100% flat pure magenta (#FF00FF)."""
