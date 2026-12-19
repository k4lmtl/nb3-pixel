"""Os prompts de cenário para o site grátis, montados a partir da ficha do conjunto e do estilo do projeto.

Ficam em inglês, que é como o modelo de imagem responde melhor. Quem muda um prompt muda aqui:
o SKILL.md e o PROMPTS.md só explicam a ficha e por que cada parte existe.
"""

import estilo as ES
import layout as L

NAMES = {"chao": "floor", "parede": "wall", "teto": "ceiling"}

CAMERA = {
    "chao": ("seen straight from above, perfectly flat, with no perspective and no horizon: a texture lying\n"
             "flat, not a picture of a room."),
    "teto": ("seen straight on, perfectly flat, with no perspective: a texture, not a picture of a room."),
    "parede": ("one wall face seen straight from the front, perfectly flat, with no perspective, no floor,\n"
               "no ceiling and no corner: a texture, not a picture of a room."),
}

LIGHT_ENGINE = ("LIGHT: flat, even albedo for a game whose own lights do the shading: NO light direction, NO cast\n"
                "shadows, NO darker corners or edges, NO vignette, NO glow and NO baked night darkness. Keep the colors\n"
                "in the middle of the value range, a little lighter than the final mood, because the game darkens and\n"
                "tints them with its own lights.")

TAIL = ("- 100% flat solid #FF00FF magenta background around the {what}, crisp square pixel blocks, ZERO blur,\n"
        "  ZERO anti-aliasing, ZERO text, ZERO numbers, ZERO labels.")


def surface_name(sup):
    return NAMES[sup["tipo"]]


def _look_image():
    return ("- Image 1 shows the project's pixel-art look. Use it ONLY for the pixel block size, the edge darkness,\n"
            "  the shading and the color mood. Do NOT copy anything from Image 1: none of its objects or characters;\n"
            "  draw only the texture described below.")


def _light(sheet, style):
    if sheet.get("luz", "motor") == "motor":
        return LIGHT_ENGINE
    if style and style.get("light"):
        return "LIGHT: " + ES.LIGHTS[style["light"]]
    return "LIGHT: soft light from the top-left, the same on every copy."


def _colors(sheet, style):
    parts = []
    if style and style.get("palette"):
        parts.append(style["palette"].strip().rstrip(".") + ".")
    if sheet.get("palette"):
        parts.append(sheet["palette"].strip().rstrip(".") + ".")
    return " ".join(parts)


def _tilt_line(sheet, sup):
    """A câmera do jogo inclinada (3D de cima, em diagonal) achata as linhas que correm de lado no chão."""
    if not sheet.get("camera_inclinada"):
        return None
    if sup["tipo"] == "parede":
        return ("- Vertical details (stripes, panel lines) read well in the game; avoid thin horizontal details\n"
                "  finer than 2 blocks, which the game camera squashes.")
    return ("- The game camera looks at this surface at an angle, which squashes thin lines that run left to right:\n"
            "  every gap or joint that runs left to right is at least 2 blocks thick.")


def _grid_lock(sheet, style, gen, sup, what):
    gw, gh = gen["grid"]
    px = L.px_per_block(gen["aspect"], gen["grid"])
    lines = ["STRICT GRID & STYLE LOCK:",
             f"- The whole image is a {gw}x{gh} grid of coarse virtual pixel blocks, and every box sits on it. Draw the",
             "  texture on that same grid: no detail smaller than one block, no thin lines finer than a block.",
             f"- Coarse chunky virtual pixel blocks: each block is about {px:.0f}x{px:.0f} image pixels. ZERO sub-pixel fine",
             "  lines, ZERO noise, ZERO texture or dithering finer than one block.",
             "- Lines inside the material (gaps between planks, grout, molding edges) are dark solid lines of 1 block or more;",
             f"  {ES.shading_text(style)}."]
    tilt = _tilt_line(sheet, sup)
    if tilt:
        lines.append(tilt)
    colors = _colors(sheet, style)
    if colors:
        lines.append(f"- {colors}")
    lines.append(f"- Only the {surface_name(sup)} itself: no furniture, no objects, no characters, no people, no rugs.")
    lines.append(TAIL.format(what=what))
    return "\n".join(lines)


def bands_text(sup):
    bands = sup.get("faixas") or []
    if len(bands) < 2:
        return None
    out = [f"BANDS, from top to bottom ({sup['h']} blocks in all; faint grey lines in Image 2 mark where each band ends;"
           " do not draw those lines, the change of material shows it):"]
    for b in bands:
        out.append(f"- {b['h']} blocks: {b['what'].strip().rstrip('.')}.")
    return "\n".join(out)


def sample(sheet, style, gen, sup):
    """Prompt da amostra: uma caixa com rx x ry cópias do mesmo tile, que o site enche com a textura."""
    b = gen["boxes"][0]
    rx, ry = b["rx"], b["ry"]
    w, h = b["w"] // rx, b["h"] // ry
    name = surface_name(sup)
    wall = sup["tipo"] == "parede"
    copies = f"{rx} copies side by side" if wall else f"{rx}x{ry} copies"
    tone = ("" if gen.get("plain") else "\n  The faint checker marks the size of ONE pixel block.")
    repeat = ("It repeats only from left to right: the top and bottom of the box are the top and bottom of the wall,\n"
              "  and every copy has the same bands at the same heights." if wall else
              "It repeats in both directions: what leaves the box on the right comes back on the left, and the same\n"
              "  from top to bottom.")
    bands = bands_text(sup) if wall else None
    edges = "left and right edges" if wall else "edges"
    text = f"""Create a NEW {gen['aspect']} image: ONE seamless, repeating pixel-art {name} texture for a game, filling the grey box
of Image 2 edge to edge, on a flat magenta background.

ROLE OF EACH IMAGE:
{_look_image()}
- Image 2 gives the ONLY layout: one grey box on magenta, {b['w']}x{b['h']} pixel blocks. The box holds {copies} of
  ONE {w}x{h}-block tile; the two grey tones only mark where each copy starts.{tone}
  Do NOT draw the grey box, the tones, the checker or any frame line: around the box the background stays pure magenta.

THE TEXTURE: {sup['what'].strip().rstrip('.')}.
- It is ONE {w}x{h}-block tile repeated: every copy is IDENTICAL, pixel for pixel, and the pattern runs on across the
  joins between copies with no visible seam, as a tiling game texture does. Exactly {w}x{h} coarse chunky virtual
  pixel blocks per copy.
- {repeat}
- Fill the WHOLE box, edge to edge, corner to corner: no border, no frame, no empty margin. Planks, tiles, stripes
  and stains run on past the {edges} of the box as if the texture went on.
- Small irregular wear (scuffs, faded spots) is welcome, but the same in every copy.
{(chr(10) + bands + chr(10)) if bands else ''}
CAMERA: {CAMERA[sup['tipo']]}

{_light(sheet, style)}

{_grid_lock(sheet, style, gen, sup, 'box')}"""
    return text


def variations(sheet, style, gen, sup, variants):
    """Prompt das variações: o tile aprovado em cada caixa, e o site muda só o miolo de cada um."""
    n = len(gen["boxes"])
    name = surface_name(sup)
    wall = sup["tipo"] == "parede"
    ring = gen["ring"]
    keep = (f"the leftmost and rightmost {ring} blocks of every copy, and its bands (the same materials at the same heights)"
            if wall else f"the outer {ring} blocks all around every copy")
    cut = ("\n  (an opening listed below may cut through the bands; everything around it stays as it is)"
           if any(variants[b["id"]].get("furo") for b in gen["boxes"]) else "")
    rows = len({b["y"] for b in gen["boxes"]})
    order = "left to right" + (", top row first" if rows > 1 else "")
    lines = []
    for k, b in enumerate(gen["boxes"], 1):
        v = variants[b["id"]]
        extra = ""
        if v.get("furo"):
            extra = " Any opening (where you can see through) is pure flat #FF00FF magenta."
        span = f", {v['largura']} tiles wide" if v["largura"] > 1 else ""
        lines.append(f"- Box {k} ({b['w']}x{b['h']} blocks{span}): {v['what'].strip().rstrip('.')}.{extra}")
    if n == 1:
        head = (f"Create a NEW {gen['aspect']} image: 1 variation of the pixel-art {name} tile for a game, inside the box of\n"
                f"Image 2, on a flat magenta background.")
        copies = "Image 2 shows the tile on magenta, inside one box (a wide box holds the tile repeated). Edit it"
        every = "the copy"
        listing = "THE VARIATION"
    else:
        head = (f"Create a NEW {gen['aspect']} image: {n} variations of the same pixel-art {name} tile for a game, one inside each box of\n"
                f"Image 2, read {order}, on a flat magenta background.")
        copies = f"Image 2 shows {n} copies of that tile on magenta, one per box (a wide box holds the tile repeated). Edit each copy"
        every = "every copy"
        listing = f"THE {n} VARIATIONS"
    keep = keep.replace("every copy", every)
    text = f"""{head}

ROLE OF EACH IMAGE:
- Image 1 shows the approved {name} tile, repeated 2x2 so you can see that it tiles. Keep its exact pixel block size,
  colors, edge darkness and pattern.
- {copies}
  as listed below, drawn over the tile where it is.
- KEEP {keep} EXACTLY as they are, pixel for pixel,
  so the variation still tiles with the original tile. Change only the inside. Each box keeps its size and place,
  on the same pixel grid.{cut}

{listing}:
{chr(10).join(lines)}

CAMERA: {CAMERA[sup['tipo']]}

{_light(sheet, style)}

{_grid_lock(sheet, style, gen, sup, 'boxes')}"""
    return text


def seam(sheet, style, gen, sup):
    """Prompt da emenda: o tile deslocado meio tile, com a junta no meio; o site redesenha só a faixa da junta."""
    b = gen["boxes"][0]
    name = surface_name(sup)
    lines = "its vertical center line" if gen["axis"] == "x" else "its vertical and horizontal center lines"
    band = gen["band"]
    text = f"""Edit Image 1: it shows one {b['w']}x{b['h']}-block pixel-art {name} tile for a game, inside a box on a flat magenta
background. The tile repeats as a tiling texture, but it has a visible seam (a break in the pattern) along {lines}.

- Repaint ONLY a band about {band} blocks wide on each side of {('that line' if gen['axis'] == 'x' else 'those lines')}, so the
  planks, tiles, stripes and stains run on across it with no visible break, as if the texture had been drawn in one piece.
- Keep EVERY other pixel EXACTLY as it is: same colors, same pixel grid ({b['w']}x{b['h']} coarse chunky virtual pixel
  blocks), the box at the same size and place. Do not add anything new, do not move anything.

{_light(sheet, style)}

{_grid_lock(sheet, style, gen, sup, 'box')}"""
    return text
