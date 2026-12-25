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

# animações sem manequim (com "frames" próprios, ou numa vista ou tamanho sem manequim): uma caixa cinza por quadro.
# As com manequim, de 8 quadros, estão no fim deste arquivo (MODELOS).
# animações prontas: 8 quadros em palavras, o que se mexe, tempo por quadro, se repete e onde o objeto se apoia; antes: os quadros de
# antes de toda animação ter 8, só para um grupo que já tem a imagem deles
ANIMS = {
    "bau": {
        "what_moves": "only the lid moves; the body of the chest stays exactly the same in every frame",
        "frames": ["the chest closed, lid shut",
                   "the lid lifted just a crack at the front: a thin dark gap between the lid and the body",
                   "the lid open a quarter of the way, tilted back; a strip of the dark inside shows",
                   "the lid half open, tilted back; the dark inside of the chest shows",
                   "the lid open three quarters of the way; more of the inside shows",
                   "the lid almost fully open, tilted back above the body",
                   "the lid fully open, tilted back above the body; the whole inside shows",
                   "the chest standing fully open, the same as Frame 7 with the lid 1 block lower, at rest"],
        "ms": 70, "loop": False, "anchor": "chao",
        "hint": "a caixa precisa de ~1,5x a altura do baú fechado, para a tampa aberta caber",
        "antes": {"ms": 120, "frames": ["the chest closed, lid shut",
                                         "the lid lifted just a crack at the front: a thin dark gap between the lid and the body",
                                         "the lid half open, tilted back; the dark inside of the chest shows",
                                         "the lid fully open, tilted back above the body; the inside shows, with a soft glow from what is in it"]},
    },
    "fogo": {
        "what_moves": "only the flame moves; the holder (torch handle, brazier or logs) stays exactly the same, and the flame's base stays on it",
        "frames": ["the flame tall and narrow, leaning slightly to the left",
                   "the flame a little shorter, its tip bending back to the middle",
                   "the flame shorter and wider, round at the top",
                   "the flame of medium height, straight up, its tip starting to lean to the right",
                   "the flame tall and narrow, leaning slightly to the right",
                   "the flame a little shorter, its tip bending back to the middle, with a single 1-pixel spark just above it",
                   "the flame of medium height, wide at the base, the spark gone",
                   "the flame rising again, its tip starting to lean to the left"],
        "ms": 90, "loop": True, "anchor": "chao",
        "hint": "tocha, fogueira, vela ou braseiro; a caixa precisa de espaço acima da chama mais alta",
        "antes": {"ms": 120, "frames": ["the flame tall and narrow, leaning slightly to the left",
                                         "the flame shorter and wider, round at the top",
                                         "the flame tall and narrow, leaning slightly to the right",
                                         "the flame of medium height, with a single 1-pixel spark just above its tip"]},
    },
    "porta": {
        "what_moves": "the door frame stays exactly the same; only the door panel turns on its left hinges",
        "frames": ["the door closed",
                   "the door opened just a crack: a thin dark line shows on its right",
                   "the door opened a little: the panel is a bit narrower and a narrow dark gap shows on its right",
                   "the door open a third of the way: the panel narrower, the dark gap wider",
                   "the door half open: the panel is half as wide and the dark doorway shows beside it",
                   "the door open three quarters of the way: the panel is a quarter as wide",
                   "the door almost fully open: a thin slice of the panel shows at the left side of the frame",
                   "the door fully open: only the edge of the panel shows at the left side of the frame; the doorway is dark"],
        "ms": 70, "loop": False, "anchor": "chao",
        "hint": "porta vista de frente (top-down ou de lado)",
        "antes": {"ms": 110, "frames": ["the door closed",
                                         "the door opened a little: the panel is a bit narrower and a narrow dark gap shows on its right",
                                         "the door half open: the panel is half as wide and the dark doorway shows beside it",
                                         "the door fully open: only the edge of the panel shows at the left side of the frame; the doorway is dark"]},
    },
    "moeda": {
        "what_moves": "the coin spins in place around its vertical axis; its center stays at the same spot in every frame",
        "frames": ["the coin seen face-on: a full round coin",
                   "the coin turned a little: an oval three quarters as wide",
                   "the coin turned more: an oval half as wide",
                   "the coin almost edge-on: an oval a quarter as wide",
                   "the coin edge-on: a thin vertical bar",
                   "the coin turning on, past the edge: an oval a quarter as wide, as in Frame 4",
                   "an oval half as wide, as in Frame 3",
                   "an oval three quarters as wide, as in Frame 2, almost face-on again"],
        "ms": 70, "loop": True, "anchor": "centro",
        "hint": "moeda, gema ou qualquer coisa que gira",
        "antes": {"ms": 100, "frames": ["the coin seen face-on: a full round coin",
                                         "the coin turned about 60 degrees: a narrower oval",
                                         "the coin edge-on: a thin vertical bar",
                                         "the coin turned about 60 degrees the other way: the same narrow oval as Frame 2"]},
    },
    "brilho": {
        "what_moves": "the object itself stays exactly the same in every frame; only the sparkle changes",
        "frames": ["the object as it is, with no sparkle",
                   "a small 1-pixel glint appears on its top-left edge",
                   "the glint grows to 3 pixels in a small cross",
                   "the glint is a small 4-point star sparkle, its brightest pixels near white",
                   "the star at its largest, its 4 points 1 pixel longer",
                   "the star shrinks back to a small cross",
                   "the sparkle fades to a single dim pixel",
                   "the object as it is, the sparkle gone"],
        "ms": 100, "loop": True, "anchor": "centro",
        "hint": "item raro, cristal, pickup; a caixa precisa de 2-3 pixels de folga para a estrela",
        "antes": {"ms": 140, "frames": ["the object as it is, with no sparkle",
                                         "a small 1-pixel glint appears on its top-left edge",
                                         "the glint grows into a small 4-point star sparkle, its brightest pixels near white",
                                         "the sparkle fades back to a single dim pixel"]},
    },
    "alavanca": {
        "what_moves": "the base stays exactly the same; only the handle turns around its pivot",
        "frames": ["the lever pushed all the way to the left",
                   "the lever just leaving the left side",
                   "the lever halfway between the left side and the middle",
                   "the lever straight up, in the middle",
                   "the lever just past the middle, leaning to the right",
                   "the lever halfway between the middle and the right side",
                   "the lever almost at the right side",
                   "the lever pushed all the way to the right"],
        "ms": 70, "loop": False, "anchor": "chao",
        "hint": "alavanca, interruptor",
        "antes": {"ms": 150, "frames": ["the lever pushed all the way to the left",
                                         "the lever straight up, in the middle",
                                         "the lever pushed all the way to the right"]},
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
    if kind == "other":
        # uma âncora de pixel mais fino que não coube na grade da carta: dizer "use o pixel dela" pedia dois pixels diferentes
        px = L.px_per_block(gen["aspect"], gen["grid"])
        return ("- Image 1 shows the project's pixel-art look. Use it ONLY for the outline, the shading, the light direction and the\n"
                "  color mood. IGNORE the pixel size of Image 1, it is too small: here every pixel block is about\n"
                f"  {px:.0f}x{px:.0f} image pixels, the size given by Image 2. Do NOT copy anything from Image 1: none of its objects or\n"
                "  characters; draw only the objects listed below.")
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


def anim_frames(anim, n=8):
    """Os quadros em palavras de uma animação sem manequim, e o que se mexe. n: quantos a imagem dela tem (menos de 8 só num grupo começado antes)."""
    t = ANIMS.get(anim.get("template") or "")
    frames = anim.get("frames") or ((t["antes"]["frames"] if n == len(t["antes"]["frames"]) else t["frames"]) if t else None)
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
    n, ini = len(gen["boxes"]), gen.get("inicio", 0)
    N = n * gen.get("partes", 1)
    frames, moves = anim_frames(anim, N)
    frames = frames[ini:ini + n]
    b = gen["boxes"][0]
    rows = len({x["row"] for x in gen["boxes"]})
    order = "read left to right" + (", top row first" if rows > 1 else "")
    place = ("its base on the bottom edge of the box, centered left to right" if gen.get("anchor") == "chao"
             else "centered in the box")
    rule = _boxes_rule(gen.get("plain"), anim=True).format(thing="frame", things="frames")
    text = f"""Create a NEW {gen['aspect']} image: {n} frames of a short pixel-art game animation, the same object drawn once
inside each grey box of Image 2, {order}.{f"""
These are ONLY frames {ini + 1} to {ini + n} of the {N}; the others go in another image. Draw exactly these {n} poses.""" if n < N else ""}

ROLE OF EACH IMAGE:
{role or _image1('item' if has_item_image else native if native == 'other' else ('native' if native else 'look'), gen)}
- Image 2 gives the ONLY layout: {n} grey boxes of the same size ({b['w']}x{b['h']} pixel blocks each) on magenta.
  In every frame the object is exactly {b['w']}x{b['h']} coarse chunky virtual pixel blocks.
  {rule}
  The object sits at the same place in every box: {place}.

CAMERA: {camera(sheet, has_item_image or native is True)}

THE OBJECT: {what.strip().rstrip('.')}.

THE {n} FRAMES ({moves}):
{chr(10).join(f'- Frame {k}: {f.strip().rstrip(".")}.' for k, f in enumerate(frames, ini + 1))}

{_grid_lock(sheet, style, gen, n, "frames")}"""
    return text


# ---------------------------------------------------------------- animações com manequim: 8 quadros
def _alturas(frames):
    out = []
    for f in frames:
        y = [i for i, l in enumerate(f) if l.any()]
        out.append(y[-1] - y[0] + 1)
    return out


def _partes(f):
    """Quantas linhas de cada parte há numa coluna do lado do manequim (fora do fecho)."""
    col = [int(v) for v in f[:, f.shape[1] // 4]]
    return {v: col.count(v) for v in set(col)}


def _m_bau(d, fr):
    from manequins import MOVE, DENTRO, FUNDO, largura_fecho
    w, h = d["w"], d["h"]
    corpo = d.get("corpo") or round(h / 2)
    A, P = _alturas(fr), [_partes(f) for f in fr]
    x, dn, mv = (lambda i: P[i].get(FUNDO, 0)), (lambda i: P[i].get(DENTRO, 0)), (lambda i: P[i].get(MOVE, 0))
    c, fecho = d["curto"], d.get("fecho", True)
    metal = d.get("metal", "")
    m = metal + " " if metal else ""
    z, lf = h / 36, largura_fecho(w, d.get("fecho", True) or True)
    pecas = d.get("pecas") or ((f"{m}clasp of the lid {lf} wide and up to {max(3, round(7 * z))} tall, {m}lock plate of the body "
                                f"{lf} wide and {max(3, round(6 * z))} tall, ").capitalize() if fecho else "") + "outline 1"
    corta = (lambda t: t if fecho else "")
    chapa = ""
    f7, f8 = d.get("friso") or (1, 1 + int(mv(7) > mv(6)))              # a beirada da tampa nos quadros 7 e 8, como está nos manequins
    beirada = d.get("beirada", "edge")
    fim = ("" if f8 == f7 else f", but now the {beirada} of the lid shows as a thin line {f8} block{'s' if f8 > 1 else ''} tall at the top" if not f7 else
           f", but the {beirada} no longer shows at the top" if not f8 else f", with the {beirada} at the top {abs(f8 - f7)} block{'s' if abs(f8 - f7) > 1 else ''} {'thicker' if f8 > f7 else 'thinner'}")
    if d.get("placa"):                  # a chapa da folha passa por cima da junta: uma peça só, presa no corpo
        y0, y1, x0, x1 = d["placa"]
        ph, pw = y1 - y0, x1 - x0
        if d.get("sobe"):               # o fecho gira com a tampa e deixa um encaixe no corpo, como o baú que o site desenhou em 25/12/2026
            v, (eh, ew) = d["sobe"]
            frente = max(i for i in range(8) if v[i] == ph) + 1
            livre = 3
            pecas = f"{m}lock plate {pw} wide and {ph} tall, {m}catch on the body {ew} wide and {eh} tall, both with their outline, ".capitalize() + pecas
            vira = [f"{v[i]} block{'s' if v[i] > 1 else ''} tall in frame {i + 1}" for i in range(frente, 8) if v[i]]
            chapa = (f"\n- The {m}LOCK PLATE is ONE whole piece fixed to the front edge of the LID, hanging over the body when the {c} is closed. It turns WITH the lid: the same shape and size in frames 1 to {frente},"
                     + (f"\n  then it tilts away and looks flatter: {', '.join(vira)}. It NEVER gets bigger and NEVER stands up on top of the lid." if vira else "")
                     + f"\n- The {m}CATCH is a small plate on the top edge of the BODY, right under the lock plate. Closed, the lock plate covers it. From frame {livre} to frame 8 it shows whole, IDENTICAL and in the same place.")
        else:
            acima = h - corpo - y0
            pecas = f"{m}lock plate {pw} wide and {ph} tall, outline included, ".capitalize() + pecas
            chapa = (f" The {m}LOCK PLATE is ONE whole piece fixed to the BODY: it is there complete in all 8 frames, in the same place, and its top\n  {acima} blocks stand up in front of"
                     f" the lid and of the dark opening. It NEVER splits, NEVER moves with the lid, and the lid has no piece of it.")
    return {
        "acao": "is opening",
        "conta": [f"the {c} is {w} wide in every frame. Front of the body {w} wide and {corpo} tall. Closed, the whole {c} is {h} tall.", pecas + "."],
        "junto": "The lid uses blocks as big as the ones of the body.",
        "lugares": "places, sizes and lid positions",
        "tons": [f"lightest grey = the BODY of the {c}, which never moves; medium grey = the OUTSIDE and the edge of the lid; dark grey = the INSIDE of the lid;",
                 "almost black = the dark opening of the body" + (f"; white = the 2 {m}pieces (the clasp is fixed to the LID and moves with it; the lock plate is fixed to the BODY)." if fecho else ".")],
        "movimento": f"the lid turns up and back on hinges at the back of the {c}, hidden behind it",
        "quadros": [
            f"CLOSED, exactly as in Image 1, {A[0]} blocks tall." + corta(" The clasp hangs over the lock plate."),
            f"the lid lifts just a crack: a thin black gap, {max(1, A[1] - A[0])} blocks tall, between the lid and the body." + corta(" The clasp starts to leave the lock plate.") + f" {A[1]} blocks tall.",
            f"the lid is up about a quarter: the dark opening of the body shows, {x(2) + 1} or {x(2) + 2} blocks tall" + corta(", and the clasp hangs in front of it. The lock plate is free") + f". {A[2]} blocks tall.",
            f"the lid is up almost halfway: the full dark opening shows, {x(3) + 1} blocks tall, and above it a thin strip of the inside of the lid, {dn(3)} blocks tall. Most of the lid\n  still shows its outside. {A[3]} blocks tall.",
            f"the lid is past halfway. From top to bottom: the outside of the lid, {mv(4)} blocks tall; the inside of the lid, {dn(4)} blocks tall; the dark opening, {x(4) + 1} blocks tall; the body. {A[4]} blocks tall.",
            f"the lid is almost upright: only {mv(5) + 1} blocks of its outside show at the top, and {dn(5) + 1} blocks of its inside." + corta(" The clasp is at the top edge.") + f" {A[5]} blocks tall.",
            f"the lid is FULLY open and leans back a little: only {f'its {beirada}' if f7 else 'a dark outline at the top'} and its inside show, {dn(6)} or {dn(6) + 1} blocks tall." + corta(f" The clasp is a small {m}tab on the top edge.") + f" {A[6]} blocks tall.",
            "the lid comes to rest: the same as frame 7" + fim + ". The final open pose."],
        "fixo": f"The FRONT OF THE BODY is IDENTICAL in every frame, block by block: {d.get('fixo', 'same shapes, same colors, same details')}, in the same place. ZERO changes.{chapa}",
        "extra": [f"HEIGHT LIMIT: ZERO frame taller than {max(A)} blocks" + (f", clasp included. The clasp turns WITH the lid and never gets bigger: in frame 5 it still hangs in front of the lid,\n  in frame 6 it lies flat at the top edge of the lid, and in frames 7 and 8 only 1 or 2 blocks of it show above that edge. It NEVER stands up on top of the lid." if fecho else ".")
                  + f"\n  The dark opening of the body is never more than {max(x(i) for i in range(8)) + 1} blocks tall.",
                  f"INSIDE OF THE LID, whenever it shows: {d.get('forro', 'the same material as the lid, 2 tones darker, plain and flat. ZERO cloth, ZERO jewels, ZERO pattern')}.",
                  f"INSIDE OF THE BODY, whenever it shows: {d.get('dentro', f'one flat, very dark tone. The {c} is EMPTY: ZERO gold, ZERO glow, ZERO light, ZERO sparkles')}."],
        "so_mexe": f"Only the lid{f' and its {m}clasp' if fecho else f' and its {m}lock plate' if d.get('sobe') else ''} move{'' if fecho or d.get('sobe') else 's'}.",
        "avanca": "opens", "avanco": f"The {c} opens little by little",
        "metades": "the top row goes from closed to almost halfway, the bottom row goes from past halfway to fully open. ZERO closed {c} in the bottom row.".format(c=c),
        "meio": ("frame 4 is NOT fully open yet", f"ZERO closed {c} in this image"),
        "volta": f"In the game the {c} closes by playing the same 8 frames backwards, from 8 to 1.", "fim": "the final open pose",
    }


def _m_fogo(d, fr):
    A = _alturas(fr)
    c = d["curto"]
    from manequins import MOVE, CLARO
    import numpy as np
    ponta, cham = [], []
    for f in fr:                      # para onde a ponta cai e a altura da chama, lidas do próprio manequim
        m = np.isin(f, (MOVE, CLARO))
        y = np.flatnonzero(m.any(1))
        ponta.append(float(np.flatnonzero(m[y[0]]).mean() - np.flatnonzero(m[y[-1] - 1]).mean()))
        cham.append(int(y[-1] - y[0] + 1))

    def cai(v):
        lado = "LEFT" if v < 0 else "RIGHT"
        return "its tip almost straight up" if abs(v) < .8 else f"its tip leaning {'a little ' if abs(v) < 2 else ''}to the {lado}"

    def porte(i):
        return ("at its TALLEST" if cham[i] == max(cham) else "at its SHORTEST and widest" if cham[i] == min(cham)
                else "growing" if cham[i] < cham[(i + 1) % 8] else "shrinking" if cham[i] < cham[i - 1] else "tall")
    return {
        "contorno": "The HOLDER has its 1-block closed dark outline; the FLAME keeps the soft edge it has in Image 1, with NO dark outline.",
        "acao": "is burning", "conta": [f"the whole {c} is {d['w']} wide and {min(A)} to {max(A)} tall, flame included. Outline 1."],
        "junto": "The flame uses blocks as big as the ones of the holder.", "lugares": "places, sizes and flame shapes",
        "tons": ["lightest grey = the HOLDER, which never moves; medium grey = the outer flame; white = the bright core of the flame."],
        "movimento": "the flame sways like a wave that climbs from its base to its tip",
        "quadros": [f"the flame is {porte(i)}, {cai(ponta[i])}. The flame alone is {cham[i]} blocks tall; the whole {c}, {A[i]}." for i in range(8)],
        "fixo": f"The HOLDER (everything that is not the flame) is IDENTICAL in every frame, block by block: {d.get('fixo', 'same shapes, same colors, same details')}, in the same place. ZERO changes.",
        "extra": ["THE FLAME keeps the same few flat colors in every frame, darker outside and brightest in the core, and its base stays on the holder. ZERO loose sparks, not even the ones of Image 1, ZERO smoke, ZERO glow on the background."],
        "so_mexe": "Only the flame moves.",
        "avanca": "sways", "avanco": "The flame sways little by little", "metades": None, "meio": None, "volta": None,
    }


def _m_porta(d, fr):
    c = d["curto"]
    return {
        "acao": "is opening", "conta": [f"the {c} with its frame is {d['w']} wide and {d['h']} tall in every frame. Outline 1."],
        "junto": "The door panel uses blocks as big as the ones of the frame.", "lugares": "places, sizes and door positions",
        "tons": ["lightest grey = the DOOR FRAME, which never moves; medium grey = the door PANEL; almost black = the dark doorway; white = the handle, fixed to the panel."],
        "movimento": "the panel turns inward, away from the viewer, on hinges at its LEFT side",
        "quadros": ["CLOSED, exactly as in Image 1.",
                    "the panel starts to turn: it looks almost the same, and its bottom right corner lifts 1 or 2 blocks.",
                    "a narrow strip of the dark doorway shows on the right of the panel.",
                    "the panel is about three quarters of its width; the doorway shows beside it.",
                    "the panel is about half its width.",
                    "the panel is about one third of its width.",
                    "only a narrow strip of the panel shows at the left; the doorway is almost all dark.",
                    "FULLY open: only the edge of the panel shows at the left. The final open pose."],
        "fixo": f"The DOOR FRAME is IDENTICAL in every frame, block by block: {d.get('fixo', 'same shapes, same colors, same details')}, in the same place. ZERO changes.",
        "extra": [f"THE DOORWAY, whenever it shows: {d.get('dentro', 'one flat, very dark tone. ZERO room, ZERO light, ZERO objects behind it')}."],
        "so_mexe": "Only the door panel and its handle move.",
        "avanca": "opens", "avanco": f"The {c} opens little by little",
        "metades": "the top row goes from closed to about three quarters, the bottom row goes from half to fully open.",
        "meio": ("frame 4 is NOT fully open yet", f"ZERO closed {c} in this image"),
        "volta": f"In the game the {c} closes by playing the same 8 frames backwards, from 8 to 1.", "fim": "the final open pose",
    }


def _m_moeda(d, fr):
    c, w = d["curto"], [int(f.any(0).sum()) for f in fr]
    face = ["face-on, exactly as in Image 1: a full round {c}", "turned a little: a thin edge shows on the right", "turned halfway: a clear oval, with its edge on the right",
            "almost edge-on: a narrow oval, with its edge on the right", "EDGE-ON: a thin vertical bar, with its edge between 2 outlines and no face", "almost edge-on from the other side: a narrow oval, with its edge on the left",
            "turned halfway back: a clear oval, with its edge on the left", "almost face-on: a thin edge shows on the left"]
    from manequins import ARO
    aro = any((f == ARO).any() for f in fr)
    marca = "star" if d.get("marca") == "estrela" else "mark"
    onde = "highlight of the rim" if aro else "highlight of the face"
    return {
        "acao": "is spinning in place", "conta": [f"the {c} is {d['h']} tall in every frame. Only its width changes. Outline 1."],
        "junto": f"The edge of the {c} uses blocks as big as the ones of its face.", "lugares": "places, sizes and turns",
        "tons": ([f"FACE of the {c}: pale grey ring = the raised RIM; darkest grey ring = the thin groove inside the rim; medium grey = the flat field;"] if aro else [f"medium grey = the FACE of the {c};"])
                + [f"white in the middle = the {marca.upper()}; white at the UPPER LEFT = the one pale {onde}. Dark grey at one side = the thin EDGE of the {c}."],
        "movimento": f"half a turn around its vertical axis; the back of the {c} looks the same as its front",
        "quadros": [f"{t.format(c=c)}. {n} blocks wide." for t, n in zip(face, w)],
        "fixo": f"The {c} has the same height, the same colors, the same outline color and the same {marca} on its face in every frame; the {marca} only gets narrower with the turn. Its center stays in the same place.",
        "extra": ([f"THE RIM is clean in every frame: one smooth ring in ONE flat color, with ONE unbroken pale highlight along the upper left, only where Image 2 marks it.\n"
                   f"  The lower half of the rim is plain: ZERO pale blocks, ZERO broken streaks, ZERO zigzag, ZERO glints, even if Image 1 has some."] if aro else [])
                 + [f"THE FIELD is ONE flat tone, and the {marca} is ONE clean shape. ZERO loose blocks around it. In the narrow frames it is very narrow but never broken into pieces.",
                    f"FRAMES 6, 7 and 8 show the BACK of the {c}: it has the same {marca} as the front, upright.",
                    f"THE LIGHT does NOT turn with the {c}: in all 8 frames, 6, 7 and 8 included, the pale {onde} is at the UPPER LEFT, and so is the bright side of the {marca}.\n"
                    f"  Frames 6, 7 and 8 are NOT frames 4, 3 and 2 mirrored: only the edge changes side. ZERO pale highlight at the upper right.",
                    f"THE EDGE of the {c}: {d.get('beirada', 'one plain darker band')}. ZERO text, ZERO tiny ornaments."],
        "so_mexe": f"The {c} only turns: it does not move up, down or sideways.",
        "avanca": "turns", "avanco": f"The {c} turns little by little", "metades": None, "meio": None, "volta": None,
    }


def _m_brilho(d, fr):
    c = d["curto"]
    maior = "7 blocks wide" if min(d["w"], d["h"]) >= 14 else "the same 5 blocks wide"
    st = ["no sparkle at all, exactly as in Image 1", "a single bright block appears at its top right", "the glint grows into a small plus sign, 3 blocks wide",
          "a 4-point star, 5 blocks wide", f"the star at its biggest, {maior}, its thin points 1 block thick", "the star shrinks back to 5 blocks wide",
          "only a single dim block is left", "no sparkle at all, the same as frame 1"]
    return {
        "acao": "sparkles", "conta": [f"the {c} is {d['w']} wide and {d['h']} tall in every frame. Outline 1."],
        "junto": f"The sparkle uses blocks as big as the ones of the {c}.", "lugares": "places, sizes and sparkle",
        "tons": [f"lightest grey = the {c.upper()}, which never moves; the white star = the SPARKLE."],
        "movimento": "a sparkle is born, grows, shrinks and fades at the same spot",
        "quadros": [t + "." for t in st],
        "fixo": f"The {c} is IDENTICAL in every frame, block by block: {d.get('fixo', 'same shapes, same colors, same details')}, in the same place. ZERO changes.",
        "extra": ["THE SPARKLE is near white with hard edges and has no outline. ZERO glow, ZERO halo, ZERO second sparkle."],
        "so_mexe": "Only the sparkle changes.",
        "avanca": "changes", "avanco": "The sparkle grows and fades little by little", "metades": None, "meio": None, "volta": None,
    }


def _m_alavanca(d, fr):
    c = d["curto"]
    p = ["pushed ALL THE WAY to the left", "almost all the way to the left", "tilted to the left", "almost upright, still a little to the left",
         "just past upright, a little to the right", "tilted to the right", "almost all the way to the right", "pushed ALL THE WAY to the right. The final pose"]
    return {
        "acao": "is being pushed", "conta": [f"the base of the {c} stays in the same place in every frame. The handle is 3 blocks thick with its outline, and its length never changes. Outline 1."],
        "junto": "The handle uses blocks as big as the ones of the base.", "lugares": "places, sizes and handle positions",
        "tons": ["lightest grey = the BASE, which never moves; medium grey = the HANDLE; white = the KNOB at the end of the handle."],
        "movimento": "the handle turns around its pivot in the middle of the base, from the left to the right",
        "quadros": [f"the handle is {t}." for t in p],
        "fixo": f"The BASE is IDENTICAL in every frame, block by block: {d.get('fixo', 'same shapes, same colors, same details')}, in the same place. ZERO changes.",
        "extra": ["THE HANDLE is one straight rod with the same length, thickness and knob in every frame. ZERO bending."],
        "so_mexe": "Only the handle and its knob move.",
        "avanca": "moves", "avanco": "The handle goes over little by little",
        "metades": "in the top row the handle leans to the left, in the bottom row it leans to the right.",
        "meio": ("frame 4 is NOT past upright yet", "ZERO handle leaning to the left in this image"),
        "volta": "In the game the lever goes back by playing the same 8 frames backwards, from 8 to 1.", "fim": "the final pose",
    }


# o que cada modelo diz no prompt, o tempo por quadro, se repete, o apoio e o aviso para a ficha
MODELOS = {
    "bau": {"texto": _m_bau, "ms": 90, "loop": False, "anchor": "chao", "hint": "corpo (a altura da frente do corpo) e fecho (true ou false) acertam o manequim"},
    "fogo": {"texto": _m_fogo, "ms": 100, "loop": True, "anchor": "chao", "hint": "chama: quantas linhas de cima são da chama; tocha, vela, fogueira ou braseiro"},
    "porta": {"texto": _m_porta, "ms": 90, "loop": False, "anchor": "chao", "hint": "porta de frente, com o batente, dobradiça à esquerda"},
    "moeda": {"texto": _m_moeda, "ms": 80, "loop": True, "anchor": "centro", "hint": "moeda ou medalha redonda; a frente e o verso iguais"},
    "brilho": {"texto": _m_brilho, "ms": 110, "loop": True, "anchor": "chao", "hint": "item raro, cristal, pickup"},
    "alavanca": {"texto": _m_alavanca, "ms": 80, "loop": False, "anchor": "chao", "hint": "alavanca de base baixa, com o cabo parado à esquerda"},
}
FILEIRA = {1: ("",), 2: ("top row, ", "bottom row, ")}


def _lista(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " and " + nomes[-1]


def _papel_folha(d, src, nomes, n):
    """A Imagem 1 é a folha aprovada, inteira: qual objeto dela anima. nomes: id -> nome curto em inglês."""
    boxes, iid, c = src["boxes"], d["item"], d["curto"]
    fica = f"The result is NOT an object sheet: it is {n} frames of one {c}."
    if len(boxes) == 1:
        return [f"- Image 1 is the approved object sheet, with ONE object: {d['como_esta']}. Copy its {d['igual']}, colors and size.", "  " + fica]
    rows = sorted({b["row"] for b in boxes})
    b = next(b for b in boxes if b["id"] == iid)
    fila = [x["id"] for x in boxes if x["row"] == b["row"]]
    onde = {1: "", 2: " of the " + ("top row" if b["row"] == rows[0] else "bottom row")}.get(len(rows), f" of row {rows.index(b['row']) + 1}, counting rows from the top")
    if len(rows) == 1:
        onde = " from the left"
    outros = [nomes[x["id"]] for x in boxes if x["id"] != iid]
    return [f"- Image 1 is the approved object sheet: {len(boxes)} DIFFERENT objects. Copy ONLY the {ORDINAL[fila.index(iid)]} object{onde}, {d['como_esta']}, with the same",
            f"  {d['igual']}, colors and size. The {_lista(outros)} {'are' if len(outros) > 1 else 'is'} NOT part of this animation: do NOT draw {'them' if len(outros) > 1 else 'it'}.",
            "  " + fica]


def anim_manequim(sheet, style, gen, an, frames, medidas, papel, nomes=None, src=None, pele=None):
    """Prompt de uma imagem da animação com manequim. frames: os 8 manequins; medidas: (largura, altura) do objeto parado na
    folha; papel: 'folha', 'item' ou 'look', o que é a Imagem 1; pele: o objeto aprovado que os manequins vestem (pele.Pele), ou None nos cinza. O do baú é o que o site seguiu em 23/12/2026, mais a linha HEIGHT LIMIT."""
    d = dict(an, w=medidas[0], h=medidas[1])
    d.setdefault("nome", "object")
    d.setdefault("curto", d["nome"].split()[-1])
    d.setdefault("como_esta", f"the {d['nome']}")
    d.setdefault("igual", "shapes, parts, details")
    t = MODELOS[an["template"]]["texto"](d, frames)
    c, n = d["curto"], len(gen["boxes"])
    ini = gen.get("inicio", 0)
    a, b = ini + 1, ini + n
    rows = len({x["row"] for x in gen["boxes"]})
    cols = n // rows
    gw, gh = gen["grid"]
    px = L.px_per_block(gen["aspect"], gen["grid"])
    pw, ph = L.SITE[gen["aspect"]]
    loop = an.get("loop", MODELOS[an["template"]]["loop"])
    if n == 8:
        forma = f"a grid of 8 frames of one animation, {rows} rows of {cols}, read left to right, top row first (frames 1 to {cols} on top, {cols + 1} to 8 below)."
    elif rows == 1:
        forma = f"a horizontal strip of {n} frames side by side in ONE row (frames {a} to {b} of 8 in one animation), read left to right."
    else:
        forma = f"{n} frames of one animation in {rows} rows of {cols}, read left to right, top row first (frames {a} to {b} of 8)."
    man = f"{n} mannequins in one row, all standing on the same floor line" if rows == 1 else f"{n} mannequins in {rows} rows of {cols}, and the {cols} of each row stand on the same floor line"
    if MODELOS[an["template"]]["anchor"] == "centro":
        man = f"{n} mannequins in " + ("one row" if rows == 1 else f"{rows} rows of {cols}")
    if papel == "folha":
        img1 = _papel_folha(d, src, nomes, n)
    elif papel == "item":
        img1 = [f"- Image 1 is the approved {d['nome']}, alone. Copy its {d['igual']}, colors and size."]
    else:
        img1 = ["- Image 1 shows the project's pixel-art look. Use it ONLY for the pixel block size, the outline, the shading and the light.",
                f"  Do NOT copy anything from it. THE OBJECT to draw: {d['what'].strip().rstrip('.')}."]
    vista = {"topdown4": "seen straight from the front and slightly from above, as in Image 1. ZERO side faces, NOT turned, NOT isometric.",
             "iso8": "the same 2:1 isometric view as in Image 1.", "side2": "seen straight from the side, as in Image 1, with no top face and no perspective."}
    cam = "seen from the front, as in Image 1." if sheet.get("kind") == "icone" else vista[sheet["view"]]
    if papel == "look":
        cam = camera(sheet)
    pos = []
    for i in range(n):
        r, k = divmod(i, cols)
        lado = "" if rows > 1 else (" from the left" if k == 0 else ", on the right" if k == cols - 1 else "")
        pos.append(f"{FILEIRA[rows][r]}{ORDINAL[k].lower()}{lado}")
    linhas = [f"- Frame {a + i} ({pos[i]}): {t['quadros'][ini + i]}" for i in range(n)]
    if papel == "look":
        linhas = [x.replace(", exactly as in Image 1", "") for x in linhas]
    ordem = []
    if n == 8:
        meio = f"so frame {cols + 1} (bottom left) {t['avanca']} only a little more than frame {cols} (top right)."
        if loop:
            ordem.append(f"- {t['avanco']}. Each frame is one small step after the one before it.")
            ordem.append("- The animation loops: after frame 8 comes frame 1 again, so frame 8 must be only one small step away from frame 1.")
        else:
            ordem.append(f"- {t['avanco']} from frame 1 to frame 8. Each frame {t['avanca']} a little more than the one before it, {meio}")
            ordem.append(f"- The bottom row is NOT a copy of the top row: {t['metades']}")
    else:
        parte, partes = ini // n + 1, 8 // n
        ordem.append(f"- This is part {parte} of {partes} of the animation. Each frame is one small step after the one before it.")
        if parte < partes:
            ordem.append(f"- The next image goes on from frame {b}" + (f", so {t['meio'][0]}." if t["meio"] and b == 4 else "."))
        if parte > 1:
            ordem.append(f"- The image before it ended with frame {a - 1}, so frame {a} is only one small step after that." + (f" {t['meio'][1]}." if t["meio"] and a == 5 else ""))
        if loop:
            ordem.append("- The animation loops: after frame 8 comes frame 1 again" + (", so frame 8 must be only one small step away from frame 1." if b == 8 else "."))
    if not loop and b == 8:
        ordem.append(f"- It does NOT loop by itself: frame 8 is {t['fim']}. {t['volta']}")
    x0, x1 = gen["boxes"][0], gen["boxes"][1]
    folga = f"about {x1['x'] - x0['x'] - x0['w']} blocks side by side"
    if rows > 1:
        folga += f" and about {gen['boxes'][cols]['y'] - x0['y'] - x0['h']} blocks between the 2 rows"
    varios = c + "es" if c.endswith(("s", "x", "ch", "sh")) else c + "s"
    aparencia = d.get("aparencia") or d["what"].strip().rstrip(".") + "."
    luz = (style or {}).get("light") or "top-left"
    luz = {"top-left": "Light from the top-left.", "top-right": "Light from the top-right.", "top": "Light from straight above.", "front": "Soft front light."}[luz]
    contorno = "1-block PURE BLACK outline" if (style or {}).get("outline") == "black" or sheet.get("view") == "side2" else "1-block closed dark outline"
    corpo = "\n".join
    veste, regua, sobra = "", ("The pale checkerboard on the mannequins of Image 2 is ONLY a ruler",), f"No grey mannequin may be left. What each tone means:"
    if pele:
        t["tons"] = pele.tons(c)
        veste = (f"\n- THE MANNEQUINS ALREADY WEAR THIS {c.upper()}, as flat colored areas. Each area is the exact place, outline and size of one part of it:\n"
                 + "\n".join(f"  * {nome} ({hexa} in Image 1): {onde}." for nome, hexa, onde, _ in pele.fatos())
                 + "\n  Fill every area with that same part of Image 1, block by block, and keep its outline. The colors only show WHERE each part is: every real color,\n"
                 "  light, shadow and detail comes from Image 1. ZERO new, missing, bigger or smaller parts.")
        regua = ("The checkerboard on the mannequins of Image 2 is ONLY a ruler",)
        sobra = "No checkerboard may be left. What each part is:"
    cores, tinta = "Use only the flat colors of Image 1.", d.get("contorno")
    if tinta and not t.get("contorno"):       # contorno claro no item: o site misturou as duas cores entre os quadros da moeda (24/12/2026)
        nome = "dark brown" if tinta[0] > tinta[1] >= tinta[2] else "dark"
        cores = "Except for the outline, use only the flat colors of Image 1."
        contorno = (f"OUTLINE: ONE single color in all 8 frames, {nome} RGB({tinta[0]}, {tinta[1]}, {tinta[2]}), 1 block wide, closed"
                    f" all the way around the {c}.\n  The outline of Image 1 is lighter: do NOT copy it. Frame 1 has the SAME {nome} outline as the other frames, and ZERO frame mixes two outline colors")
        linhas = [x.replace(", exactly as in Image 1", ", as in Image 1 but with the outline color given below") for x in linhas]
        img1[-1] += f" Do NOT copy its outline color."
        t["contorno"] = contorno + "."
    return f"""Create a NEW {gen['aspect']} pixel-art image: {forma}
The {d['nome']}{'' if papel == 'look' else ' from Image 1'} {t['acao']}. Draw the same {c} {n} times, once on each {'dressed' if pele else 'grey'} mannequin of Image 2.

PIXEL SIZE, THE MOST IMPORTANT RULE:
- The whole image is ONE grid of {gw}x{gh} square blocks. In a {pw}x{ph} image each block is {px:g} x {px:g} image pixels.
- One block is the SMALLEST thing you can draw. Everything is made of whole blocks of this one size: {d.get('materiais', 'every part, detail, highlight')} and outline.
  ZERO smaller pixels anywhere, ZERO half blocks, ZERO fine detail.
- Image 1 is drawn on this same {gw}x{gh} grid{'' if papel == 'look' else f': its {c} already has the right blocks and the right size'}. Match them.
- The {c} is small on purpose. Do NOT make it bigger and do NOT add detail.
- {regua[0]}: each little square of it is ONE block. The finished {c} has ZERO checkerboard
  and ZERO dithering: every surface is made of flat colors.
- Count the blocks: {(chr(10) + '  ').join(t['conta'])}
- {t['junto']} Do NOT mix two pixel sizes.{veste}

ROLE OF EACH IMAGE:
{corpo(img1)}
- Image 2 gives the ONLY {t['lugares']}: {man}. Replace each mannequin completely with the {c}, in the same place and with the same size.
  {sobra}
  {(chr(10) + '  ').join(t['tons'])}

CAMERA: {cam}

THE {n} FRAMES ({t['movimento']}):
{corpo(linhas)}

SAME {c.upper()} IN ALL 8 FRAMES OF THE ANIMATION:
- {aparencia}
- {t['fixo']}
{corpo('- ' + x for x in t['extra'])}
- {t['so_mexe']}
- {cores} {t.get("contorno") or contorno + " all the way around."} {luz}

ORDER:
{corpo(ordem)}

BACKGROUND:
- 100% flat solid pure magenta (#FF00FF), with a wide clean magenta gap between the {n} {varios}: {folga}.
  The {varios} NEVER touch each other or the edge of the image. ZERO floor, ZERO shadow, ZERO blur, ZERO anti-aliasing, ZERO text, ZERO numbers."""


# ---------------------------------------------------------------- a correção na mesma conversa (mesmo_chat.py)
IGUAIS_FOLHA = "Everything else stays as in the first request: same objects, same order, same colors, same places."
FIXO_FOLHA = "The rest of the object does not change."
REFAZ_FOLHA = {
    "fundo": ("the background is not one flat color", "paint the whole background with flat pure magenta (#FF00FF): ZERO floor, ZERO shadow, ZERO gradient, ZERO scenery"),
    "formato errado": ("the image has the wrong aspect ratio", "keep the aspect ratio named above"),
    "caixa vazia": ("an object is missing", "draw one object inside EVERY grey box of Image 2, none left out"),
    "caixa cinza": ("the grey boxes or the checkerboard of Image 2 are still in the drawing", "draw only the objects on pure magenta: ZERO grey boxes, ZERO lines, ZERO checkerboard"),
    "fora da caixa": ("an object goes outside its box", "every object fits inside its own grey box of Image 2, complete, with magenta all around it"),
    "grade": ("the objects have detail finer than one block", "draw every object with whole blocks of the size given below, in big simple shapes"),
    "pixel fino": ("the objects are drawn with pixels much smaller than the blocks of Image 2", "draw every object with whole blocks of the size given below, in big simple shapes: ZERO finer pixels"),
    "pequeno": ("an object is much smaller than its box", "each object is as big as its grey box of Image 2"),
    "pixel grosso": ("the pixels are bigger than the blocks of Image 2", "draw with blocks of exactly the size given below"),
}
IGUAIS = "Everything else stays as in the first request: same object, same colors, same poses, same places."
FIXO = "The rest of the object and its pose do not change."
REFAZ = dict(REFAZ_FOLHA, **{
    "caixa vazia": ("a frame is missing", "draw the object on EVERY mannequin of Image 2, none left out"),
    "caixa cinza": ("the mannequin or its checkerboard is still visible", "cover every mannequin completely with the real colors of the object, in flat clean areas: ZERO checkerboard, ZERO grey mannequin"),
    "fora da caixa": ("a frame goes outside its place", "every frame has the place and the size of its own mannequin in Image 2, with magenta all around it"),
    "quadros iguais": ("the frames show the same pose", "each frame copies the pose of its OWN mannequin in Image 2: the poses are different"),
    "ordem": ("the poses are in another order", "follow the order of the mannequins of Image 2, left to right, top row first"),
    "parte parada muda": ("the part that does not move changes from frame to frame", "draw the still part exactly the same in every frame, block by block, as in the first frame"),
    "pequeno": ("a frame is much smaller than its mannequin", "each frame is as big as its mannequin"),
})
