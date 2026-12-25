"""Os prompts da nb3-complement: a folha de poses do personagem (a mesma da nb3-humanoid) e a ação vestida no manequim.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui: o SKILL.md, o PROMPTS.md
e o ACOES.md só explicam a ficha, a ação e por que cada parte existe.
"""

import math
import re

import acoes as A
import estilo as ES
import formats as F
import mesmo_chat as MC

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
    looks = {(A.M.PROPS[k]["en"] if k in A.M.PROPS else k): objeto(sheet, k)[0] for k in (sheet.get("objetos") or {})}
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


# ---------------------------------------------------------------- a ação com o manequim já vestido
def _plain(text):
    """Um texto da ficha sem os hexes entre parênteses e sem o ponto final."""
    return re.sub(r"\s*\([^()]*#[0-9A-Fa-f]{6}[^()]*\)", "", text or "").strip().rstrip(".")


def _who(sheet):
    """Como chamar o personagem: "quem" da ficha, ou o começo de role."""
    if sheet.get("quem"):
        return sheet["quem"]
    text = re.split(r"[,.;:(]|\b(?:in|from|with|who|of|on|at|for)\b", sheet.get("role") or "")[0].strip()
    text = re.sub(r"^(?:(?:an?|the|original|brand-new)\s+)+", "", text, flags=re.I)
    return " ".join(text.split()[-3:]) if 1 <= len(text.split()) <= 6 else "character"


def cor_dos_olhos(tons):
    """O nome em inglês e os códigos da cor da íris: tons = (escuro, claro)."""
    r, g, b = (sum(float(t[i]) for t in tons) / len(tons) for i in range(3))
    hue = math.degrees(math.atan2(1.732 * (g - b), 2 * r - g - b)) % 360
    name = next(n for top, n in ((8, "red"), (40, "brown"), (65, "golden"), (165, "green"), (195, "teal"), (228, "blue"), (300, "purple"),
                                 (345, "wine red"), (361, "red")) if hue < top)
    code = ["#" + "".join(f"{int(round(float(v))):02X}" for v in t) for t in tons]
    return f"{name} ({code[0]}" + (f" in the dark blocks, {code[1]} in the light blocks)" if len(code) > 1 else ")")


def _eyes_line(facts, shut):
    """O tamanho, a distância e a cor dos olhos, medidos na folha. shut: os quadros em que a ação fecha os olhos."""
    eyes = facts["olhos"]
    if not eyes:
        return ""
    a, b, c, e = eyes[0]
    same = "Same eyes, same distance, same place on the face in EVERY frame." if len(eyes) > 1 else "Same eye, same place on the face in EVERY frame."
    size = f"{e - c} block{'s' if e - c > 1 else ''} wide and {b - a} tall"
    if len(eyes) == 1:
        line = f"- EYE: ONE eye, {size}, as in Image 1. {same}"
    else:
        g, up = eyes[1][2] - e, a - eyes[1][0]
        row = "on the same row" if not up else f"the one on the right {abs(up)} block{'s' if abs(up) > 1 else ''} {'higher' if up > 0 else 'lower'}"
        line = f"- EYES: two eyes, each {size}, with EXACTLY {g} block{'s' if g > 1 else ''} between them, {row}, as in Image 1. {same}"
    line += f" Closed ONLY in frame{'s' if len(shut) > 1 else ''} {MC.junta(map(str, shut))}." if shut else " ZERO blinking."
    if facts.get("iris"):
        line += f"\n  The iris is {facts['iris']} in EVERY frame. ZERO other hue."
    return line + "\n"


def objeto(sheet, name):
    """O que a ficha diz de um objeto da mão: (como ele é, {tom: cor}). O campo aceita o texto de antes ou {"en", "cores"}."""
    v = (sheet.get("objetos") or {}).get(name)
    if isinstance(v, dict):
        return (v.get("en") or "").strip().rstrip("."), v.get("cores") or {}
    return (v or "").strip().rstrip("."), {}


def _hold(act, sheet, who):
    """O objeto da mão, que a folha aprovada não mostra: o que ele é, com as cores, e que é o mesmo em todos os quadros."""
    used, zero = A.props_used(act), act.get("zero_en", "")
    names = {A.M.PROPS[k]["en"]: k for k in A.M.PROPS}
    if not used:
        return ("- HANDS: both hands are EMPTY. STRICTLY ZERO chairs, benches, tables, beds, doors, walls, tools or any other object, even when the pose\n"
                "  suggests one" + (f" ({zero})" if zero else "") + ". The game adds them.\n")
    out = []
    for en, hand in used:
        look, cores = objeto(sheet, names.get(en, en))
        short = re.sub(r"\s*\(.*?\)", "", en)
        noun = re.sub(r"^an? ", "", short)
        out.append(f"- THE {noun.upper()} IS NEW: Image 1 does not show it. It is " + (look or short)
                   + f", held in the {hand} hand.\n  On each mannequin it is the {'colored' if cores else 'near-white'} shape in that hand: draw it right there, with the same length, "
                     "width and angle, and with the same\n  1-block dark outline as the character. It is the SAME object in every frame: same shape, same size, same colors.")
    return "\n".join(out) + ("\n  STRICTLY ZERO other objects: no chairs, tables, beds, doors or scenery" + (f" ({zero})" if zero else "")
                             + ". ZERO motion lines, ZERO slash trails, ZERO glow.\n")


def vestida(sheet, arch, view, act, gen, body, poses, facts, style=None):
    """O pedido de uma geração em que a Imagem 1 é o recorte da folha aprovada e a Imagem 2 são os manequins já vestidos (roupa.py), as duas
    na mesma grade. facts: o que roupa.Acao.fatos mediu, mais "veste", "lugar", "alturas" e "iris"."""
    d = gen["dir"]
    check_sheet(sheet, d, style)
    fam = F.FAMILY[d]
    ks = [b["frame"] for b in gen["boxes"]]
    n, total = len(ks), act["quadros"]
    gw, gh = gen["grid"]
    asp = gen["aspect"]
    W, H = F.SITE[asp]
    px = f"{W / gw:.2f}".rstrip("0").rstrip(".")
    who = _who(sheet)
    what = act["en"].strip().rstrip(".")
    shoe = next((w for w in ("boots", "sandals", "sneakers", "slippers") if w in sheet.get("outfit", "").lower()), "shoes")
    one = shoe[:-1]
    rows = sorted({b["row"] for b in gen["boxes"]})
    per = [sum(b["row"] == r for b in gen["boxes"]) for r in rows]
    span = f"frame {ks[0] + 1}" if n == 1 else f"frames {ks[0] + 1} to {ks[-1] + 1}"
    lay = (f"a horizontal strip of {n} frames" if len(rows) == 1 else f"a grid of {n} frames in {len(rows)} rows ({' + '.join(map(str, per))})")
    lay += f" ({span} of {total} in one animation), read left to right" + ("" if len(rows) == 1 else ", top row first")
    part = (f"These are ONLY {span} of the {total}; the others go in another image. Draw exactly these {n} poses: do NOT squeeze the whole action into them."
            if n < total and not gen.get("repete") else f"These {n} frames are the WHOLE movement. Draw exactly these {n} poses, with nothing added between them.")
    count = "; ".join(f"{('each ' + one) if k == 'each shoe' else k} {v}" for k, v in facts["conta"].items() if k != "gap between the eyes")
    worn = "\n".join(f"  * {a}: {b}." for a, b in facts["veste"])
    pose = F.POSE_FOR[d]
    at = {"SE": "the FIRST figure on the left (3/4 front view, facing down-right)", "S": "the SECOND figure from the left (front view)",
          "N": "the THIRD figure from the left (back view)", "E": "the LAST figure, on the right (side view, facing right)"}[pose]
    turn = " Turn it a little to a 3/4 back view facing up-right." if d == "NE" else ""
    side = {"side": "the near side, closest to the viewer"}.get(fam, "viewer's right side" if fam.startswith("back") else "viewer's left side")
    facing = {"S": "facing the camera, front view", "SE": "facing down-right, 3/4 front view", "E": "facing RIGHT, side profile",
              "NE": "facing up-right, 3/4 back view", "N": "seen from behind, facing away from the camera"}[d]
    small = lambda t: t.replace("(Bright Silver arm)", "(lighter arm)").replace("(Deep Slate arm)", "(darker arm)")
    lines = small("\n".join(A.describe(act, body, poses[k], i) for i, k in enumerate(ks, 1)))
    if fam in ("front", "front3q"):
        look, face = f"{_plain(sheet['hair'])}. {MC.alta(_plain(sheet.get('outfit_ref') or sheet['outfit']))}", f"- Face: {_plain(sheet['face_front'])}.\n"
    elif fam == "side":
        look, face = f"{_plain(sheet['hair'])}. {MC.alta(_plain(sheet['outfit_side']))}", f"- Face: profile facing RIGHT, ONE eye. {MC.alta(_plain(sheet['face_side']))}.\n"
    else:
        look, face = MC.alta(_plain(sheet["outfit_back"])), "- BACK VIEW ONLY: ZERO eyes, ZERO face, ZERO nose in every frame.\n"
        if "hair" not in look.lower():
            look = f"{_plain(sheet['hair'])}. {look}"
    shut = [i for i, k in enumerate(ks, 1) if poses[k].p.get("olhos") == "fechados"]
    eyes = "" if fam.startswith("back") else _eyes_line(facts, shut)
    cloth = re.search(r"\b(skirt|dress|gown|robe|kilt|tunic|coat|cloak|cape)\b", sheet.get("outfit", "").lower())
    skirt = (f"- The {cloth[1]} has the same length as in Image 1 in every frame and covers the top of the legs: only what shows below it in Image 1 shows here."
             + (" It is ONE\n  closed piece of cloth with ONE hem in front of both legs: ZERO gap or arch between the legs, never like shorts."
                if cloth[1] not in ("coat", "cloak", "cape") else "") + "\n" if cloth else "")
    hair = ("- The long hair hangs down behind the shoulder in every frame. Where a raised arm covers it, it shows again below the arm, as on the mannequins.\n"
            if any("falling to" in b for _, b in facts["veste"]) else "")
    hands = ""
    if arch == "heroic_128" and act.get("maos_en"):
        hands = "- Hand shape: the mannequin's round hand only marks the PLACE of the hand. " + act["maos_en"].strip().rstrip(".") + ".\n"
    nums = lambda j, part_: (", ".join(str(r[j]) for r in part_[:-1]) + f" and {part_[-1][j]}") if len(part_) > 1 else str(part_[0][j])
    places, i = [], 0
    for r, m in enumerate(per):
        q = facts["lugar"][i:i + m]
        i += m
        name = "" if len(per) == 1 else ("top row: " if r == 0 else "bottom row: ")
        places.append(f"{name}heads start on row{'s' if m > 1 else ''} {nums(0, q)}, lowest soles on row{'s' if m > 1 else ''} {nums(1, q)}")
    fila = ""
    if len(per) > 1:
        meio = facts["vazio"]
        fila = (f"\n- TWO ROWS: frames {1} to {per[0]} are on top and {per[0] + 1} to {n} below, each {who} in the middle of its own part of the width. Rows {meio[0]} to {meio[1]} are pure magenta"
                " from side to side.\n  The bottom row is as big as the top row: do NOT enlarge any figure to fill the space, do NOT let two figures touch."
                f"\n- ORDER: the movement goes on from frame {per[0]} (top right) to frame {per[0] + 1} (bottom left). The bottom row is NOT a copy of the top row"
                + (f"; after frame {n} comes frame 1 again." if act["repete"] and n == total else "."))
    outline = ES.outline_text(style, "1px closed dark colored outline").replace("1px", "1-block")
    if style and style.get("light"):
        light = ES.LIGHTS[style["light"]]
    else:
        hit = re.search(r"[^.]*\b(?:key )?light (?:is )?from\b[^.]*|[^.]*-(?:left|right) (?:key )?light\b[^.]*", sheet.get("palette") or "", re.I)
        light = hit.group(0).strip() + "." if hit else ""
    dressed = f"""Create a NEW {asp} pixel-art image: {lay}.
The {who} from Image 1 performs this action: {what}.
Draw the same {who} {n} times, once on each dressed mannequin of Image 2.
{part}

PIXEL SIZE, THE MOST IMPORTANT RULE:
- The whole image is ONE grid of {gw}x{gh} square blocks. In a {W}x{H} image each block is {px} x {px} image pixels.
- One block is the SMALLEST thing you can draw. Everything is made of whole blocks of this one size: hair, headwear, face, folds of the clothes, hands, {shoe}, object and outline.
  ZERO smaller pixels anywhere, ZERO half blocks, ZERO fine detail.
- Image 1 is already drawn with these exact blocks. Match them.
- The checkerboard on the mannequins of Image 2 is a RULER: each little square of it is ONE block. Draw with squares of that size.
  Do NOT draw the checkerboard itself.
- Low resolution on purpose: standing, the {who} is only {facts['altura']} blocks tall. Count the blocks: {count}; outline 1.
  Do NOT enlarge the figures to fill the empty space and do NOT shrink them.
- THE MANNEQUINS ALREADY WEAR THIS CHARACTER, as flat colored areas. Each area is the exact place, outline and size of one part:
{worn}
  Fill every area with that same part of Image 1, block by block, and keep its outline. The parts have the SAME size and shape in all
  the frames of the animation: ZERO bigger or smaller headwear, hair, clothes or {shoe}.
- The head, the clothes and the legs use blocks of the same size. Do NOT mix two pixel sizes.

ROLE OF EACH IMAGE:
- Image 1 is the approved character sheet, ONE {who} in 4 standing poses. Copy the look from {at}.{turn} The other 3 figures
  only show the same {who} from other sides: do NOT draw them, and do NOT copy the standing pose. The result is
  NOT a character sheet.
- Image 2 gives the ONLY poses, places and sizes. Replace each mannequin completely with the {who}: same head height, arms, hands, legs and feet, in
  the same place. No grey may be left. Lighter limbs are the RIGHT arm and leg ({side}); darker limbs are the LEFT arm and leg.
  The flat colors only show WHERE each part is: every real color, light, shadow and detail comes from Image 1. The grey face gets the face of Image 1.
- TRACE Image 2: put every head, arm, hand, leg and {one} on top of the same part of its mannequin. Do NOT invent other poses.
- PLACE, in block rows counted from the top of the image (the same as the mannequins): {'; '.join(places)}.{fila}

THE {n} FRAMES (all {facing}, seen from slightly above; keep this facing in every frame):
{lines}
- Height of the head: {facts['alturas']}.
- {shoe.upper()}: every leg you can see ends in a {one}. ZERO legs ending without a {one}.
{_legs(arch, poses, ks)}{hands}{_hold(act, sheet, who)}
SAME {who.upper()} IN ALL {total} FRAMES OF THE ANIMATION:
- {MC.alta(look)}.
{face}{eyes}- The {'hair, anything worn on the head and the back of the clothes' if fam.startswith('back') else 'hair, anything worn on the head, face, eyes and the top of the clothes'} are IDENTICAL in every frame, block by block, only moved or tilted with the mannequin.
{skirt}{hair}- Use only the flat colors of Image 1{' and the colors of the object given above' if A.props_used(act) else ''}. {MC.alta(outline)} all the way around, {shoe} included. {light}

BACKGROUND:
- 100% flat solid pure magenta (#FF00FF), clean magenta between the {n} figures. ZERO floor, ZERO shadow, ZERO blur, ZERO anti-aliasing, ZERO text."""
    return dressed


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


# ---------------------------------------------------------------- a correção na mesma conversa (mesmo_chat.py)
IGUAIS = "Everything else stays as in the first request: same character, same colors, same poses, same places."
FIXO = "Head, face, body, arms, hands, legs, feet and poses do not change."
REFAZ = {
    "fundo": ("the background is not one flat color", "paint the whole background with flat pure magenta (#FF00FF): ZERO floor, ZERO shadow, ZERO gradient, ZERO scenery"),
    "formato errado": ("the image has the wrong aspect ratio", "keep the aspect ratio named above"),
    "quadro vazio": ("a figure is missing", "draw one character on EVERY mannequin of Image 2, none left out"),
    "manequim no desenho": ("the grey mannequin is still visible", "cover every mannequin completely with the character, in its real colors: no grey and no checkerboard left"),
    "xadrez": ("the checkerboard of the mannequins is still in the drawing", "draw flat clean color areas with the shading of Image 1: the checkerboard is only a ruler, ZERO checkered squares on the character"),
    "cortado": ("a figure touches the edge of the image", "keep every character inside the image, in the place and size of its mannequin, with magenta all around it"),
    "juntos": ("two figures touch each other", "keep clean magenta between the characters, each one in the place and size of its mannequin"),
    "quadros iguais": ("the frames show the same pose", "each frame copies the pose of its OWN mannequin in Image 2: the poses are different"),
    "espelhado": ("the character looks to the wrong side", "every character faces the same way as its mannequin in Image 2"),
    "parado, sem a ação": ("the character is standing still, as in Image 1", "draw the action: trace the pose of each mannequin of Image 2, arms and legs included"),
    "ordem": ("the poses are in another order", "follow the order of the mannequins of Image 2"),
    "poses": ("the poses do not follow the mannequins closely", "trace the pose of each mannequin of Image 2, in the same order"),
    "pixel fino": ("the drawing has pixels smaller than the grid", "redraw everything with whole blocks of the grid: ZERO smaller pixels, ZERO fine lines, simpler shapes"),
    "maior": ("the character is bigger than its mannequins", "draw it at the exact size of its mannequins in Image 2, with more magenta around it"),
    "menor": ("the character is smaller than its mannequins", "draw it at the exact size of its mannequins in Image 2"),
    "passa do quadro": ("a part of the character goes past its mannequin", "keep every part inside the outline of its mannequin in Image 2"),
}

SHEET_SLOT = {"SE": "the FIRST figure on the left (3/4 view)", "S": "the SECOND figure from the left (front view)",
              "N": "the THIRD figure from the left (back view)", "E": "the LAST figure, on the right (side view)"}


def sheet_fix(sheet, arch, wrong):
    """O pedido de correção da folha de 4 poses, para a mesma conversa que a desenhou. wrong: [(defeito, pose ou None, número)].
    Diz só o que mudar; o personagem que saiu fica como está."""
    f = F.fmt(arch)
    gw, gh = F.folha_grid(arch)
    aspect = F.poses_layout(arch)[0]
    px = f"{F.SITE_WIDTH[aspect] / gw:.2f}".rstrip("0").rstrip(".")
    shoes = next((w for w in ("boots", "sandals", "sneakers", "slippers") if w in sheet.get("outfit", "").lower()), "shoes")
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
                bad.append(f"{MC.alta(who)}: one {shoe} is {blocks(n)} higher than the other, so that foot looks lifted.")
                do.append(f"{MC.alta(who)}: bring the higher {shoe} and its lower leg {blocks(n)} DOWN, until both soles end on the SAME row.")
            else:
                only.append(f"the far {shoe} of {who}")
                bad.append(f"{MC.alta(who)}: the far {shoe}, half hidden behind the near one, is {blocks(n)} higher than the near {shoe}, "
                           "so that foot looks lifted off the floor.")
                do.append(f"{MC.alta(who)}: move ONLY the far {shoe} and its lower leg {blocks(n - up)} DOWN, so its sole ends just {blocks(up)} above\n"
                          f"  the sole of the near {shoe}. Both feet stand flat on the same floor. The near {shoe} does not move.")
        elif kind == "altura":
            only.append(f"the size of {who}")
            bad.append(f"{MC.alta(who)}: it is {n} blocks tall, too {'big' if n > tall else 'small'}.")
            do.append(f"{MC.alta(who)}: redraw the same character {tall} blocks tall, from the top of the head to the soles, standing where its mannequin of\n"
                      "  Image 2 stands.")
        elif kind == "boneco":
            only.append(f"the grey left on {who}")
            bad.append(f"{MC.alta(who)}: part of the grey mannequin is still visible.")
            do.append(f"{MC.alta(who)}: cover every grey part of the mannequin with the character: skin, hair, clothes and {shoes}. No checkerboard.")
        elif kind in ("junto", "cortado"):
            only.append(f"the place of {who}")
            bad.append(f"{MC.alta(who)}: " + ("it touches the space of the next figure." if kind == "junto" else "it is cut by the edge of the image."))
            do.append(f"{MC.alta(who)}: move the whole figure back onto its mannequin of Image 2, with clean magenta all around it.")
        elif kind == "vazio":
            only.append(f"the empty place of {who}")
            bad.append(f"{MC.alta(who)} is missing.")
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

Edit your last image. Change ONLY {MC.junta(only)}.
Everything else stays identical, block by block: same character, same face, same colors, same 4 poses. Same grid of {gw}x{gh} square blocks,
each block {px} x {px} image pixels. ZERO smaller pixels.

What is wrong now:
""" + "\n".join("- " + x for x in bad) + "\n\nWhat to do:\n" + "\n".join("- " + x for x in do)
            + "\n- Nothing else in the image changes.\n- Background stays 100% flat pure magenta (#FF00FF).")
