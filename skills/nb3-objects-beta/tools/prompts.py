"""Os prompts de objetos e itens para o site grátis, montados a partir da ficha do grupo e do estilo do projeto.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

import estilo as ES
import layout as L

CAMERA = {
    "topdown4": ("classic top-down RPG camera, the same as the game's characters: the camera stands straight in FRONT of each\n"
                 "object and looks slightly down, so each object shows its front face and its top; the front face is the taller\n"
                 "part, and nothing is seen from below. Every object faces the viewer squarely, its front face parallel to the\n"
                 "bottom edge of the image. Anything with corners (a chest, a crate, a cabinet, a table) shows EXACTLY two faces, the\n"
                 "front and the top: ZERO side faces, ZERO corner pointing at the viewer, NOT isometric, NOT turned."),
    "iso8": ("2:1 isometric camera: each object shows its top and two side faces (left and right), with horizontal "
             "edges drawn as 2:1 pixel stairs (2 pixels across for each pixel up)."),
    "side2": "flat 2D side-scroller camera: each object is seen straight from the side, with no top face and no perspective.",
}
# a frase curta: nas animações (a vista do objeto já vem da Imagem 1) e nos grupos começados antes de 23/12/2026
CAMERA_SHORT = {**CAMERA, "topdown4": (
    "3/4 top-down camera, the same as the game's characters: each object shows its front face and its top; "
    "the front face is the taller part, and nothing is seen from below.")}
ICON_CAMERA = ("inventory icons: each item seen from the front (a slight 3/4 turn is fine if it reads better), centered "
               "in its box, with no floor and no perspective.")

# animações prontas: quadros em palavras, o que se mexe, tempo por quadro, se repete e onde o objeto se apoia
ANIMS = {
    "bau": {
        "what_moves": "only the lid moves; the body of the chest stays exactly the same in every frame",
        "frames": ["the chest closed, lid shut",
                   "the lid lifted just a crack at the front: a thin dark gap between the lid and the body",
                   "the lid half open, tilted back; the dark inside of the chest shows",
                   "the lid fully open, tilted back above the body; the inside shows, with a soft glow from what is in it"],
        "ms": 120, "loop": False, "anchor": "chao",
        "hint": "a caixa precisa de ~1,5x a altura do baú fechado, para a tampa aberta caber",
    },
    "fogo": {
        "what_moves": "only the flame moves; the holder (torch handle, brazier or logs) stays exactly the same, and the flame's base stays on it",
        "frames": ["the flame tall and narrow, leaning slightly to the left",
                   "the flame shorter and wider, round at the top",
                   "the flame tall and narrow, leaning slightly to the right",
                   "the flame of medium height, with a single 1-pixel spark just above its tip"],
        "ms": 120, "loop": True, "anchor": "chao",
        "hint": "tocha, fogueira, vela ou braseiro; a caixa precisa de espaço acima da chama mais alta",
    },
    "porta": {
        "what_moves": "the door frame stays exactly the same; only the door panel turns on its left hinges",
        "frames": ["the door closed",
                   "the door opened a little: the panel is a bit narrower and a narrow dark gap shows on its right",
                   "the door half open: the panel is half as wide and the dark doorway shows beside it",
                   "the door fully open: only the edge of the panel shows at the left side of the frame; the doorway is dark"],
        "ms": 110, "loop": False, "anchor": "chao",
        "hint": "porta vista de frente (top-down ou de lado)",
    },
    "moeda": {
        "what_moves": "the coin spins in place around its vertical axis; its center stays at the same spot in every frame",
        "frames": ["the coin seen face-on: a full round coin",
                   "the coin turned about 60 degrees: a narrower oval",
                   "the coin edge-on: a thin vertical bar",
                   "the coin turned about 60 degrees the other way: the same narrow oval as Frame 2"],
        "ms": 100, "loop": True, "anchor": "centro",
        "hint": "moeda, gema ou qualquer coisa que gira",
    },
    "brilho": {
        "what_moves": "the object itself stays exactly the same in every frame; only the sparkle changes",
        "frames": ["the object as it is, with no sparkle",
                   "a small 1-pixel glint appears on its top-left edge",
                   "the glint grows into a small 4-point star sparkle, its brightest pixels near white",
                   "the sparkle fades back to a single dim pixel"],
        "ms": 140, "loop": True, "anchor": "centro",
        "hint": "item raro, cristal, pickup; a caixa precisa de 2-3 pixels de folga para a estrela",
    },
    "alavanca": {
        "what_moves": "the base stays exactly the same; only the handle turns around its pivot",
        "frames": ["the lever pushed all the way to the left",
                   "the lever straight up, in the middle",
                   "the lever pushed all the way to the right"],
        "ms": 150, "loop": False, "anchor": "chao",
        "hint": "alavanca, interruptor",
    },
}

TAIL = ("- 100% flat solid #FF00FF magenta background, crisp square pixel blocks, ZERO blur, ZERO anti-aliasing,\n"
        "  ZERO text, ZERO numbers, ZERO labels, clean magenta gap between all {n} {things}.")


def camera(sheet, short=False):
    return ICON_CAMERA if sheet.get("kind") == "icone" else (CAMERA_SHORT if short else CAMERA)[sheet["view"]]


def shape_word(w, h):
    if w >= h * 1.3:
        return "wide"
    if h >= w * 1.3:
        return "tall"
    return "square"


def _image1(kind, gen=None):
    if kind == "native":
        # a folha de exemplo é a imagem do site como veio (como a folha de poses da nb3-humanoid): o pixel dela é o que
        # o site desenha nesta carta, e o extract tira cada item nesse pixel, sem perder o detalhe
        return ("- Image 1 shows example objects in the project's finished pixel-art look, drawn on a sheet like this one.\n"
                "  Match its pixel size exactly (the same pixels, never smaller ones), its outline, its shading and its\n"
                "  light direction. Do NOT copy any of its objects: draw only the objects listed below.")
    if kind == "grid":
        # um personagem de exemplo já no pixel desta carta (right_pixel em obj.py): o texto que o site seguiu em 23/12/2026
        px = L.px_per_block(gen["aspect"], gen["grid"])
        return ("- Image 1 is ONLY the reference for the pixel look: a character drawn on the right pixel grid. Copy its pixel block\n"
                f"  size (about {px:.0f}x{px:.0f} image pixels, exactly one checker square of Image 2), its chunky simplified shapes, its few flat\n"
                "  tones per material and its 1-block dark outline. Do NOT draw the character or anything it wears.")
    if kind == "item":
        return ("- Image 1 shows the object, already approved. Draw that SAME object in every frame: same shape, size,\n"
                "  colors, outline and pixel size. Only what the frames below describe changes.")
    return ("- Image 1 shows the project's pixel-art look. Use it ONLY for the pixel block size, the outline, the shading,\n"
            "  the light direction and the color mood. Do NOT copy anything from Image 1: none of its objects or characters;\n"
            "  draw only the objects listed below.")


def _boxes_rule(plain, anim=False):
    checker = "" if plain else (" The faint checker inside each box marks the size of ONE pixel\n  block.")
    size = ("The object keeps the SAME size in every frame; the frame where it is largest fills its box,\n"
            "  and nothing ever goes outside a box." if anim else
            "Draw exactly one {thing} inside each box, as big as the box: it touches the box's left and right edges, or its\n"
            "  top and bottom edges, and never goes outside it.")
    return (f"{size}{checker} Do NOT draw the grey boxes, the checker\n"
            "  or any frame line: around and between the {things} the background stays pure magenta.")


def _grid_lock(sheet, style, gen, n, things, low_detail=False):
    gw, gh = gen["grid"]
    px = L.px_per_block(gen["aspect"], gen["grid"])
    outline = ES.outline_text(style, "1px closed dark colored outline")
    shading = ES.shading_text(style)
    look = ES.look_lines(style, sheet.get("palette", ""))
    lines = [f"STRICT GRID & STYLE LOCK:",
             f"- The whole image is a {gw}x{gh} grid of coarse virtual pixel blocks, and every box sits on it. Draw every",
             f"  {things[:-1]} on that same grid: no detail smaller than one block, no thin lines finer than a block.",
             f"- Coarse chunky virtual pixel blocks: each block is one checker square of Image 2, about {px:.0f}x{px:.0f} image",
             f"  pixels. ZERO sub-pixel fine lines, ZERO texture or dithering finer than one block.",
             f"- {outline}; {shading}."]
    if low_detail:
        lines.insert(-1, "- LOW detail on purpose: every material is a few flat tones in big simple shapes (wood is plain wide planks split by\n"
                         "  1-block dark lines). ZERO wood grain, ZERO scratches, ZERO tiny nails, ZERO small ornaments, ZERO gradients.")
    if look:
        lines.append(f"- {look}")
    lines.append(f"- Each {things[:-1]} stands alone: no ground, no floor tile, no cast shadow, no background scenery.")
    lines.append(TAIL.format(n=n, things=things))
    return "\n".join(lines)


def item_sheet(sheet, style, gen, items, native=False):
    """Prompt de uma folha de objetos parados: vários numa imagem, um em cada caixa."""
    n = len(gen["boxes"])
    icon = sheet.get("kind") == "icone"
    things = "icons" if icon else "objects"
    rows = {}
    for k, b in enumerate(gen["boxes"], 1):
        rows.setdefault(b["row"], []).append((k, b))
    lines = []
    for r in sorted(rows):
        lines.append(f"Row {r}, left to right:" if len(rows) > 1 else "Left to right:")
        for k, b in rows[r]:
            it = items[b["id"]]
            lines.append(f"- Box {k} ({b['w']}x{b['h']} blocks, {shape_word(b['w'], b['h'])}): {it['what'].strip().rstrip('.')}."
                         f" Exactly {b['w']}x{b['h']} coarse chunky virtual pixel blocks.")
    if not icon:
        lines.append("\nEvery object stands upright in its normal resting position of use, straight and level, its main axis\n"
                     "lined up with the box (vertical or horizontal): never tilted, rotated or lying diagonally, unless its\n"
                     "description above says otherwise.")
    rule = _boxes_rule(gen.get("plain")).format(thing="icon" if icon else "object", things=things)
    head = (f"Create a NEW {gen['aspect']} image: a pixel-art sprite sheet of {n} separate game {things}, one inside each grey box\n"
            f"of Image 2, on a flat magenta background.")
    text = f"""{head}

ROLE OF EACH IMAGE:
{_image1(native if isinstance(native, str) else 'native' if native else 'look', gen)}
- Image 2 gives the ONLY layout: {n} grey boxes on magenta, in {len(rows)} row{'s' if len(rows) > 1 else ''}.
  {rule}

CAMERA: {camera(sheet, native is True)}

THE {n} {things.upper()}:
{chr(10).join(lines)}

{_grid_lock(sheet, style, gen, n, things, native == "grid")}"""
    return text


def anim_frames(anim):
    t = ANIMS.get(anim.get("template") or "")
    frames = anim.get("frames") or (t["frames"] if t else None)
    if not frames:
        raise SystemExit(f"a animação {anim['id']} não tem quadros: dê 'template' ({', '.join(ANIMS)}) ou 'frames'")
    moves = anim.get("what_moves") or (t["what_moves"] if t else "only what the frames describe changes")
    return frames, moves


ORDINAL = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH", "TENTH", "ELEVENTH", "TWELFTH")


def sheet_role(src, iid, n):
    """A Imagem 1 é a folha de objetos aprovada, inteira: diz qual objeto dela anima, e que os outros não se desenham.
    src: a geração da folha (as caixas dizem a fileira e a posição de cada item)."""
    boxes = src["boxes"]
    if len(boxes) == 1:
        return ("- Image 1 is the approved object sheet, with ONE object. Draw that SAME object in every frame: same shape, size,\n"
                "  colors, outline and pixel size. Only what the frames below describe changes.")
    k = next(i for i, b in enumerate(boxes) if b["id"] == iid)
    rows = sorted({b["row"] for b in boxes})
    row = [b["id"] for b in boxes if b["row"] == boxes[k]["row"]]
    pos = f"the {ORDINAL[row.index(iid)]} object from the left"
    where = pos if len(rows) == 1 else f"{pos} in row {rows.index(boxes[k]['row']) + 1} of {len(rows)}, counting rows from the top"
    return (f"- Image 1 is the approved object sheet: {len(boxes)} DIFFERENT objects, one drawing of each. Animate ONLY ONE of them:\n"
            f"  {where}. It is the object described below.\n"
            "  Draw that SAME object in every frame: same shape, size, colors, outline and pixel size. Only what the frames below\n"
            "  describe changes. The other objects of Image 1 are there ONLY as the approved sheet: do NOT draw any of them.\n"
            f"  Do NOT copy the layout of Image 1: the result is NOT an object sheet, it is {n} frames of that one object.")


def anim_sheet(sheet, style, gen, anim, what, has_item_image, native=False, role=None):
    """Prompt de uma animação curta: os quadros do mesmo objeto, um em cada caixa. role: o texto da Imagem 1 quando ela é
    a folha aprovada, inteira (sheet_role)."""
    frames, moves = anim_frames(anim)
    n = len(frames)
    b = gen["boxes"][0]
    rows = len({x["row"] for x in gen["boxes"]})
    order = "read left to right" + (", top row first" if rows > 1 else "")
    place = ("its base on the bottom edge of the box, centered left to right" if gen.get("anchor") == "chao"
             else "centered in the box")
    rule = _boxes_rule(gen.get("plain"), anim=True).format(thing="frame", things="frames")
    text = f"""Create a NEW {gen['aspect']} image: {n} frames of a short pixel-art game animation, the same object drawn once
inside each grey box of Image 2, {order}.

ROLE OF EACH IMAGE:
{role or _image1('item' if has_item_image else ('native' if native else 'look'), gen)}
- Image 2 gives the ONLY layout: {n} grey boxes of the same size ({b['w']}x{b['h']} pixel blocks each) on magenta.
  In every frame the object is exactly {b['w']}x{b['h']} coarse chunky virtual pixel blocks.
  {rule}
  The object sits at the same place in every box: {place}.

CAMERA: {camera(sheet, has_item_image or native is True)}

THE OBJECT: {what.strip().rstrip('.')}.

THE {n} FRAMES ({moves}):
{chr(10).join(f'- Frame {k}: {f.strip().rstrip(".")}.' for k, f in enumerate(frames, 1))}

{_grid_lock(sheet, style, gen, n, "frames")}"""
    return text
