"""Cena inteira e camadas de parallax da skill nb3-scene, no site grátis do Gemini (Nano Banana).

Um fundo mora numa pasta (pixel_cenario/<fundo>/) com ficha.json ("tipo": "fundo"), plan.json, cards/, raw/,
camadas/, out/ e export/. Primeiro o site pinta a cena inteira numa imagem só, do tamanho de uma tela do jogo (como o
fundo de uma fase de jogo de lado); ela já serve sozinha como fundo parado. Depois, para o parallax, cada camada sai
da cena aprovada: o site recebe a cena e devolve só uma camada (o fundo distante inteiro, completando o que as coisas
da frente escondiam; as outras com magenta em volta, que vira transparente). Cada camada pode repetir de lado sem
junta (a emenda leva a junta para o meio e o site redesenha só aquela faixa). No fim, uma prévia animada mostra as
camadas andando cada uma na sua velocidade, e o exportar grava as camadas, um JSON e uma cena do Godot com Parallax2D.

    python fundo.py doctor
    python fundo.py new       --set pixel_cenario/caverna [--tela 256x144] [--camadas 4]
    python fundo.py plan      --set pixel_cenario/caverna [--redo cena]
    python fundo.py prompt    --set pixel_cenario/caverna --gen cena
    python fundo.py check     --set pixel_cenario/caverna --gen cena --extract
    python fundo.py costura   --set pixel_cenario/caverna --camada meio      (tira a junta sem gerar de novo, com o sim do usuário)
    python fundo.py volta     --set pixel_cenario/caverna --gen meio --to 1  (a imagem de antes volta ao lugar)
    python fundo.py emenda    --set pixel_cenario/caverna --camada meio      (o site redesenha a faixa da junta)
    python fundo.py pick      --set pixel_cenario/caverna --gen meio --from 2
    python fundo.py parallax  --set pixel_cenario/caverna [--boneco folha.png]
    python fundo.py exportar  --set pixel_cenario/caverna [--res res://arte/fundos/caverna]
    python fundo.py status    --set pixel_cenario/caverna
"""

import argparse
import json
import os
import re
import shutil
import sys


def _doctor():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def tools():
        need = ["aceite.py", "cena.py", "estilo.py", "grade.py", "layout.py", "palette.py", "prompts.py", "snap.py"]
        miss = [f for f in need if not os.path.exists(os.path.join(here, f))]
        return (not miss), ("todas" if not miss else "faltam " + ", ".join(miss)), "copie a pasta tools/ inteira da skill"

    doctor.run("nb3-scene (fundo)", [("ferramentas", tools), ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aceite as AC  # noqa: E402
import cena as CN  # noqa: E402
import estilo as ES  # noqa: E402
import grade as G  # noqa: E402
import layout as L  # noqa: E402
import mesmo_chat as MC  # noqa: E402
import palette as PAL  # noqa: E402
import prompts as P  # noqa: E402
import snap as SN  # noqa: E402

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
RESERVED = {"cena"}
SCENE_COLORS = 32       # cores da paleta tirada da cena, quando a ficha ainda não tem
MAX_LAYERS = 6
PX_MIN, PX_MAX = 5.0, 10.5   # pixels da imagem do site por pixel do desenho que a tela pode ter
FINE_NOTE, FINE_BAD = 20, 50
FINE_WEAK = 10          # % que barra quando o ritmo dos pixels é fino, mas fraco
SEAM_JUMP = 2.5         # a junta lado a lado salta mais que isso vezes o salto médio entre colunas: aparece
CUT_OK = 30             # custo médio por linha do corte da costura (soma da diferença RGB) até o qual ela fica boa
TONE_SCENE = ((200, 204, 210), (187, 191, 197))
TONE_FLOOR = ((168, 172, 180), (156, 160, 168))
TONE_FIGURE = (118, 122, 130)
FLOOR_LINE = (96, 100, 108)

FICHA_MODELO = {
    "tipo": "fundo",
    "name": "",
    "view": "side2",
    "tela": [256, 144],
    "luz": "estilo",
    "look": "",
    "palette": "",
    "cena": "",
    "atmosfera": "",
    "repete": True,
    "escala_boneco": 0,
    "chao": {"altura": 0, "what": ""},
    "camadas": [],
}

LAYERS_MODELO = {
    1: [],
    2: [("fundo", 0.3), ("chao", 1.0)],
    3: [("fundo", 0.2), ("meio", 0.5), ("chao", 1.0)],
    4: [("fundo", 0.15), ("meio", 0.45), ("chao", 1.0), ("frente", 1.35)],
    5: [("fundo", 0.1), ("longe", 0.3), ("meio", 0.55), ("chao", 1.0), ("frente", 1.35)],
    6: [("ceu", 0.05), ("fundo", 0.15), ("longe", 0.3), ("meio", 0.55), ("chao", 1.0), ("frente", 1.35)],
}


# ---------------------------------------------------------------- fundo
class Fundo:
    """O mesmo jeito do Conjunto da cena.py (dir, sheet, style, p, raw, card, palette), para usar as funções dela."""

    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: fundo.py new --set {path}")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        if self.sheet.get("tipo") != "fundo":
            raise SystemExit(f"{fp} não é ficha de fundo (\"tipo\": \"fundo\"); as superfícies que repetem são da cena.py")
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))
        tela = self.sheet.get("tela") or [256, 144]
        self.w, self.h = int(tela[0]), int(tela[1])
        self.aspect, self.grid = screen_grid(self.w, self.h)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def card(self, gid):
        return self.p("cards", f"{gid}.png")

    def layer_path(self, lid):
        return self.p("camadas", f"{lid}.png")

    def palette(self):
        return self.sheet.get("palette_hex") or None

    def outline(self):
        return ES.outline_rgba(self.style, CN.OUTLINE, self.sheet.get("palette_hex"))

    def look_image(self):
        return CN.Conjunto.look_image(self)

    def load_plan(self):
        fp = self.p("plan.json")
        return json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"gens": []}

    def save_plan(self, plan):
        json.dump(plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def floor(self):
        ch = self.sheet.get("chao") or {}
        hgt = int(ch.get("altura") or 0)
        if hgt < 0 or hgt >= self.h:
            raise SystemExit(f"chao.altura {hgt}: de 0 (sem faixa de chão) a {self.h - 1}")
        pe = int(ch.get("pe") or (self.h - hgt // 2 if hgt else self.h - 2))
        return hgt, str(ch.get("what", "")).strip(), pe

    def layers(self):
        """As camadas, da mais longe (fator menor) para a mais perto; a primeira é opaca e enche a tela."""
        out = []
        seen = set()
        for k in self.sheet.get("camadas", []):
            lid = str(k.get("id", "")).strip()
            if not lid and not str(k.get("what", "")).strip():
                continue
            if not ID_RE.match(lid) or lid in RESERVED:
                raise SystemExit(f"camada '{lid}': letras minúsculas, números e - (e não 'cena')")
            if lid in seen:
                raise SystemExit(f"camada repetida: {lid}")
            seen.add(lid)
            if not str(k.get("what", "")).strip():
                raise SystemExit(f"a camada {lid} não tem 'what' (o que fica nela)")
            f = k.get("fator")
            if not isinstance(f, (int, float)) or not 0 <= f <= 3:
                raise SystemExit(f"a camada {lid} precisa de fator de 0 a 3 (0 parada, 1 anda com o jogo, >1 na frente)")
            out.append(dict(k, id=lid, fator=float(f), repete=k.get("repete", self.sheet.get("repete", True)) is not False))
        if len(out) > MAX_LAYERS:
            raise SystemExit(f"{len(out)} camadas; até {MAX_LAYERS}")
        out.sort(key=lambda x: x["fator"])
        for i, k in enumerate(out):
            k["longe"] = i == 0
        jogo = [k for k in out if k.get("jogo")] or [k for k in out if abs(k["fator"] - 1) < 1e-6]
        for k in out:
            k["jogo"] = bool(jogo) and k is jogo[0]
        return out


def screen_grid(w, h):
    """A tela vira a grade da imagem do site: um pixel do jogo por bloco, sem margem."""
    for aspect, (sw, sh) in L.SITE.items():
        if abs(w / h - sw / sh) <= 0.02:
            px = sw / w
            if not PX_MIN <= px <= PX_MAX:
                lo, hi = round(sw / PX_MAX), int(sw / PX_MIN)
                raise SystemExit(f"tela {w}x{h}: em {aspect} cada pixel do jogo teria {px:.1f} px da imagem do site;"
                                 f" a largura vai de {lo} a {hi}. Num jogo de resolução maior, pinte na metade e amplie 2x no jogo")
            return aspect, [w, h]
    raise SystemExit(f"tela {w}x{h}: a proporção tem de ser 16:9 (256x144, 192x108, 240x135) ou 4:3 (192x144, 160x120)")


def layer_map(c):
    """As camadas pelo id, mais a cena (opaca), que também pode levar emenda quando o fundo parado repete."""
    m = {k["id"]: k for k in c.layers()}
    m["cena"] = {"id": "cena", "what": str(c.sheet.get("cena", "")), "fator": 1.0, "longe": True, "jogo": False,
                 "repete": c.sheet.get("repete", True) is not False}
    return m


def cena_ready(c):
    return os.path.exists(c.layer_path("cena"))


# ---------------------------------------------------------------- new
def cmd_new(a):
    os.makedirs(a.set, exist_ok=True)
    fp = os.path.join(a.set, "ficha.json")
    if os.path.exists(fp) and not a.force:
        raise SystemExit(f"já existe: {fp} (--force para sobrescrever)")
    sheet = json.loads(json.dumps(FICHA_MODELO))
    sheet["name"] = os.path.basename(os.path.abspath(a.set))
    if a.tela:
        m = re.fullmatch(r"(\d+)x(\d+)", a.tela)
        if not m:
            raise SystemExit("--tela: largura x altura, como 256x144")
        sheet["tela"] = [int(m.group(1)), int(m.group(2))]
    screen_grid(*sheet["tela"])
    n = a.camadas
    if not 1 <= n <= MAX_LAYERS:
        raise SystemExit(f"--camadas de 1 a {MAX_LAYERS}")
    sheet["camadas"] = [{"id": lid, "what": "", "fator": f} for lid, f in LAYERS_MODELO[n]]
    for k in sheet["camadas"]:
        if k["id"] == "chao":
            k["jogo"] = True
    sheet["chao"]["altura"] = sheet["tela"][1] // 4
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    st = ES.find_and_load(a.set)
    print(f"ficha criada: {fp}")
    print("estilo do projeto: " + (st["_path"] if st else "nenhum (o look vem da imagem de acabamento)"))
    print("preencha cena, atmosfera, chao.what e o what de cada camada (PROMPTS.md, \"Ficha do fundo\"); depois: fundo.py plan")


# ---------------------------------------------------------------- plano e cartas
def attempts(c, gid):
    return CN.attempts(c, gid)


def draw_scene_card(c, path):
    """A carta da cena: a tela inteira em xadrez cinza de um pixel do jogo, a faixa do chão num cinza mais escuro com
    a linha de cima marcada e, com escala_boneco, um vulto do tamanho do personagem em pé no meio."""
    gw, gh = c.grid
    a = np.zeros((gh, gw, 3), np.uint8)
    yy, xx = np.mgrid[0:gh, 0:gw]
    chk = ((yy + xx) % 2 == 0)[..., None]
    a[:] = np.where(chk, np.array(TONE_SCENE[0], np.uint8), np.array(TONE_SCENE[1], np.uint8))
    hgt, _, pe = c.floor()
    if hgt:
        y0 = gh - hgt
        a[y0:] = np.where(chk[y0:], np.array(TONE_FLOOR[0], np.uint8), np.array(TONE_FLOOR[1], np.uint8))
        a[y0] = FLOOR_LINE
    bh = int(c.sheet.get("escala_boneco") or 0)
    if bh:
        bw = max(3, round(bh * 0.4))
        x0 = gw // 2 - bw // 2
        top = max(0, pe - bh)
        head = max(2, round(bh * 0.28))
        a[top:top + head, x0 + bw // 6:x0 + bw - bw // 6] = TONE_FIGURE
        a[top + head:pe, x0:x0 + bw] = TONE_FIGURE
    scale = max(4, round(L.SITE[c.aspect][0] / gw))
    Image.fromarray(a).resize((gw * scale, gh * scale), Image.NEAREST).save(path)
    return path


def scene_ref(c):
    """A cena aprovada ampliada, para as gerações das camadas (Imagem 1)."""
    path = c.card("cena_ref")
    img = CN.rgba(c.layer_path("cena"))
    k = max(4, round(L.SITE[c.aspect][0] / img.shape[1]))
    Image.fromarray(img).convert("RGB").resize((img.shape[1] * k, img.shape[0] * k), Image.NEAREST).save(path)
    return path


def solta_cores(c, gen):
    """As cores que uma camada recusada pôs na paleta da ficha saem dela, menos as que outra camada já usa."""
    usa = set()
    for k in c.layers():
        if k["id"] != gen["camada"] and os.path.exists(c.layer_path(k["id"])):
            px = CN.rgba(c.layer_path(k["id"]))
            usa |= {tuple(x) for x in np.unique(px[px[..., 3] > 0][:, :3], axis=0).tolist()}
    fora = [h for h in gen.pop("cores_novas") if tuple(PAL.from_hex([h])[0].astype(int).tolist()) not in usa]
    fp = c.p("ficha.json")
    d = json.load(open(fp, encoding="utf-8"))
    d["palette_hex"] = c.sheet["palette_hex"] = [h for h in d.get("palette_hex") or [] if h not in fora]
    json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return fora


def update_plan(c, redo=(), quiet=False):
    layers = c.layers()
    old = c.load_plan()
    keep, msgs = [], []
    for gen in old["gens"]:
        generated = os.path.exists(c.raw(gen["id"]))
        if gen["id"] in redo and generated:
            n = AC.guarda(c.p("raw"), gen["id"], gen)
            msgs.append(f"{gen['id']}: a imagem gerada foi guardada como {gen['id']}_tentativa{n}.png; a geração será refeita"
                        f" (para voltar a ela: volta --gen {gen['id']} --to {n})")
            if gen["type"] == "camada" and gen.get("cores_novas"):
                fora = solta_cores(c, gen)
                msgs += [f"{gen['id']}: {len(fora)} cores que só ela usava saíram da paleta da ficha"] if fora else []
        if gen["type"] == "emenda":
            if gen["id"] in redo:
                msg = CN.undo_seam(gen, old["gens"], "camada", c.layer_path(gen["camada"]), c.p("out"))
                msgs += [msg] if msg else []
            keep.append(gen)
            continue
        if gen["type"] == "camada" and gen["camada"] not in {k["id"] for k in layers}:
            if generated:
                msgs.append(f"{gen['id']}: a camada saiu da ficha, mas a geração já foi feita")
                keep.append(gen)
            continue
        if generated and gen["id"] not in redo:
            if gen.get("grid") != c.grid:
                msgs.append(f"{gen['id']}: a tela mudou depois da imagem; para refazer, com o sim do usuário: plan --redo {gen['id']}")
            keep.append(gen)
    have = {g["id"] for g in keep}
    new = []
    if "cena" not in have:
        new.append({"id": "cena", "type": "cena", "aspect": c.aspect, "grid": c.grid})
    if len(layers) > 1:
        for k in layers:
            if k["id"] not in have:
                new.append({"id": k["id"], "type": "camada", "camada": k["id"], "aspect": c.aspect, "grid": c.grid})
    order = {"cena": 0, "camada": 1, "emenda": 2}
    lo = {k["id"]: i for i, k in enumerate(layers)}
    gens = keep + new
    gens.sort(key=lambda g: (order[g["type"]] if g["type"] != "emenda" else 1,
                             lo.get(g.get("camada"), -1), 0 if g["type"] != "emenda" else 1, g["id"]))
    os.makedirs(c.p("cards"), exist_ok=True)
    for g in gens:
        if g["type"] == "cena" and not os.path.exists(c.raw("cena")):
            draw_scene_card(c, c.card("cena"))
    plan = {"gens": gens}
    c.save_plan(plan)
    if not quiet:
        for m in msgs:
            print("AVISO:", m)
    return plan


def get_gen(c, gid, plan=None):
    plan = plan or update_plan(c, quiet=True)
    for g in plan["gens"]:
        if g["id"] == gid:
            return g
    raise SystemExit(f"geração {gid} não está no plano: " + ", ".join(g["id"] for g in plan["gens"]))


def cmd_plan(a):
    c = Fundo(a.set)
    plan = update_plan(c, redo=set(a.redo or []))
    layers = {k["id"]: k for k in c.layers()}
    px = L.px_per_block(c.aspect, c.grid)
    print(f"tela {c.w}x{c.h}: {c.aspect}, grade {c.grid[0]}x{c.grid[1]}, ~{px:.2f} px da imagem por pixel do jogo")
    for g in plan["gens"]:
        state = "gerada" if os.path.exists(c.raw(g["id"])) else "a gerar"
        if g["type"] == "cena":
            what = "a cena inteira (serve sozinha como fundo parado)"
        elif g["type"] == "camada":
            k = layers.get(g["camada"], {})
            what = (f"camada {g['camada']} (fator {k.get('fator', '?')}"
                    + (", opaca, a mais longe" if k.get("longe") else "") + (", a do jogo" if k.get("jogo") else "") + ")")
        else:
            what = f"emenda da camada {g['camada']}" if g["camada"] != "cena" else "emenda da cena (o fundo parado repetindo)"
        wait = "" if g["type"] == "cena" or cena_ready(c) else "   <- sai depois que a cena for extraída"
        print(f"{g['id']} ({state}): {what}{wait}")
    if len(layers) <= 1:
        print("sem camadas: o fundo é a cena inteira, parada (sem parallax)")


# ---------------------------------------------------------------- prompts
def _look(c):
    path, what = c.look_image()
    return path, what


def _light(c):
    if c.sheet.get("luz", "estilo") == "motor":
        return P.LIGHT_ENGINE
    if c.style and c.style.get("light"):
        return "LIGHT: " + ES.LIGHTS[c.style["light"]]
    return "LIGHT: soft light from above, the same over the whole scene; no glow, no lens effects."


def _grid_lock(c, empty_ok):
    gw, gh = c.grid
    px = L.px_per_block(c.aspect, c.grid)
    lines = ["STRICT GRID & STYLE LOCK:",
             f"- The whole image is a {gw}x{gh} grid of coarse virtual pixel blocks. Draw everything on that grid:",
             "  no detail smaller than one block, no line thinner than a block.",
             f"- Coarse chunky virtual pixel blocks: each block is about {px:.1f}x{px:.1f} image pixels. ZERO sub-pixel fine",
             "  lines, ZERO noise, ZERO dithering, ZERO gradients finer than one block: shading in flat bands of color.",
             f"- {ES.shading_text(c.style)}; edges of shapes are crisp, dark where they meet a lighter shape."]
    cols = P._colors(c.sheet, c.style)
    if cols:
        lines.append(f"- {cols}")
    lines.append("- No pure magenta or hot pink anywhere in the art.")
    lines.append("- ZERO characters, people, animals, text, numbers, letters, UI, icons, frames or borders.")
    if empty_ok:
        lines.append("- Empty parts are 100% flat solid #FF00FF magenta. Crisp square pixel blocks, ZERO blur, ZERO anti-aliasing.")
    else:
        lines.append("- Crisp square pixel blocks, ZERO blur, ZERO anti-aliasing.")
    return "\n".join(lines)


def _depth_lines(c, layers):
    out = []
    for k in layers:
        tag = "far background" if k["longe"] else ("the ground the characters walk on" if k["jogo"] else
                                                     ("foreground, in front of the characters" if k["fator"] > 1 else "middle distance"))
        out.append(f"- {tag}: {k['what'].strip().rstrip('.')}.")
    return out


def prompt_scene(c):
    gw, gh = c.grid
    layers = c.layers()
    hgt, fwhat, pe = c.floor()
    bh = int(c.sheet.get("escala_boneco") or 0)
    atm = str(c.sheet.get("atmosfera", "")).strip().rstrip(".")
    lay = ["- Image 2 gives the ONLY layout: the whole image is the scene, a grid of "
           f"{gw}x{gh} coarse pixel blocks (the faint checker marks one block)."]
    if hgt:
        lay.append(f"  The darker grey band at the bottom, {hgt} blocks tall, is the walkable ground; its top edge (the line) is"
                   " where the ground meets the background.")
    if bh:
        lay.append(f"  The dark grey figure in the middle shows the size of a standing character ({bh} blocks tall), with its feet"
                   f" {gh - pe} blocks above the bottom: size rocks, doors and plants to it. Do NOT draw the figure.")
    lay.append("  Do NOT draw the grey, the checker, the line or the figure: paint the scene over all of it, edge to edge.")
    depth = []
    if len(layers) > 1:
        depth = ["DEPTH, from far to near (the game will later split the scene into these layers and move each one at its",
                 "own speed, so each must read as a separate plane with a clear gap of value from the next):"]
        depth += _depth_lines(c, layers)
        depth.append("- The farther a plane, the lower its contrast" + (f" and the more it leans toward the {atm}" if atm else "")
                     + "; the nearest planes have the strongest contrast and the darkest darks.")
        if any(k["fator"] > 1 for k in layers):
            depth.append("- The foreground is sparse: only at the very bottom and the sides, never over the middle of the ground.")
    elif atm:
        depth = [f"ATMOSPHERE: farther things lean toward the {atm}, with lower contrast."]
    ground = []
    if hgt:
        ground = [f"THE GROUND ({hgt} blocks at the bottom): {fwhat.rstrip('.') or 'a flat walkable floor'}."
                  " Keep its middle open and clean: it is the play area, no big objects on it."]
    loop = []
    if c.sheet.get("repete", True):
        loop = EDGE_LINES
    text = f"""Create a NEW {c.aspect} image: ONE complete pixel-art background scene for a side-view 2D game, filling the WHOLE
image edge to edge.

ROLE OF EACH IMAGE:
{P._look_image().replace('draw only the texture described below', 'draw only the scene described below')}
{chr(10).join(lay)}

THE SCENE: {str(c.sheet.get('cena', '')).strip().rstrip('.')}.
{chr(10).join(depth)}
{chr(10).join(ground)}
{chr(10).join(loop)}

CAMERA: side view, straight on, like the background of a 2D platformer or side-scrolling game: no top-down view,
no isometric angle, no tilted horizon, no fish-eye.

{_light(c)}

{_grid_lock(c, False)}"""
    return re.sub(r"\n{3,}", "\n\n", text)


EDGE_LINES = [
    "- The scene loops from left to right: what leaves the right edge comes back on the left. Keep both edges quiet:",
    "  what crosses them (the ground line, the ceiling, a row of rocks) is at the same height and in the same colors",
    "  on both sides, and the big one-off shapes (a tall rock, an opening, a column) stand away from the edges.",
    "- NO vignette: the left and right edges are exactly as light as the middle, never darker or faded."]


def prompt_layer(c, k, layers):
    gw, gh = c.grid
    near = [x for x in layers if x["fator"] > k["fator"]]
    others = "; ".join(x["what"].strip().rstrip(".") for x in layers if x["id"] != k["id"])
    if k["longe"]:
        body = f"""- Keep ONLY the farthest plane: {k['what'].strip().rstrip('.')}.
- Remove everything nearer ({others}) and paint the far plane where it was, continuing its shapes and colors
  behind them, so the WHOLE image is filled edge to edge. No magenta anywhere, no empty area."""
    else:
        hid = (" Where nearer things in Image 1 hid part of it, complete it: continue its shapes behind them, in the same style."
               if near else "")
        body = f"""- Keep ONLY this plane: {k['what'].strip().rstrip('.')}.{hid}
- Everything else ({others}) is removed: where it was, the image is 100% flat solid #FF00FF magenta, see-through.
- Keep its shapes at the same place, size, colors and pixel grid as in Image 1. No new objects."""
    if k["fator"] > 1:
        body += "\n- It is the foreground: keep it sparse, at the bottom and the sides; the middle of the image stays magenta."
    loop = ""
    if k["repete"]:
        loop = ("\n- The layer loops from left to right: what is cut by the right edge continues at the left edge, at the"
                " same height and in the same colors. NO vignette: the edges are exactly as light as the middle.")
    text = f"""Edit Image 1: it is a {gw}x{gh}-block pixel-art background for a side-view 2D game. Split out ONE depth layer of it
for parallax scrolling, as a NEW {c.aspect} image with the same framing.

{body}{loop}

{_light(c)}

{_grid_lock(c, not k['longe'])}"""
    return text


def prompt_seam(c, g, k):
    gw, gh = c.grid
    band = g["band"]
    fill = ("Fill the band completely: no magenta." if k["longe"] else
            "Empty parts stay 100% flat solid #FF00FF magenta, also inside the band.")
    return f"""Edit the image attached to THIS message, not the earlier images of this conversation: it shows one {gw}x{gh}-block pixel-art background layer for a side-view 2D game, which repeats from
left to right. It has a visible seam (a break in the shapes) along its vertical center line.

- Repaint ONLY a band about {band} blocks wide on each side of that line, so the rocks, plants and shapes run on across it
  with no visible break, as if the layer had been drawn in one piece. {fill}
- Keep EVERY other pixel EXACTLY as it is: same colors, same pixel grid ({gw}x{gh} coarse chunky virtual pixel blocks),
  same framing. Do not add anything new, do not move anything.

{_light(c)}

{_grid_lock(c, not k['longe'])}"""


def cmd_prompt(a):
    c = Fundo(a.set)
    g = get_gen(c, a.gen)
    layers = c.layers()
    lmap = layer_map(c)
    if c.style:
        print("ESTILO DO PROJETO:", c.style["_path"])
    if g["type"] == "cena":
        text = prompt_scene(c)
        imgs = [_look(c), (c.card("cena"), "o tamanho da cena, a faixa do chão" +
                           (" e o tamanho do personagem" if c.sheet.get("escala_boneco") else ""))]
    else:
        if not cena_ready(c):
            raise SystemExit("a cena ainda não foi extraída: gere e extraia a cena antes das camadas")
        k = lmap[g["camada"]]
        if g["type"] == "camada":
            text = prompt_layer(c, k, layers)
            imgs = [(scene_ref(c), "a cena aprovada")]
        else:
            text = prompt_seam(c, g, k)
            imgs = [(c.card(g["id"]), f"a camada {k['id']} deslocada meia tela, com a junta no meio")]
    for i, (path, what) in enumerate(imgs, 1):
        flag = "" if os.path.exists(path) else "   <- NÃO EXISTE AINDA"
        print(f"IMAGEM {i}: {path}{flag}\n  legenda: Imagem {i}: {what}")
    print("CONVERSA: " + (f"a MESMA em que {g['camada']} saiu; anexe só esta imagem" if g["type"] == "emenda" else "uma nova"))
    print(f"FORMATO: {g['aspect']}")
    print(f"SALVAR COMO: {c.raw(g['id'])}")
    print("PROMPT:")
    print(text)


# ---------------------------------------------------------------- leitura
def clean(c, image, opaque, a):
    """A imagem limpa pelo snapper no pixel da tela, no mesmo tamanho (como snap.clean_image), e a grade lida dela.
    Numa camada opaca (a cena, a mais longe) o magenta não é tirado, para um roxo perto da borda não virar buraco."""
    src = CN.rgba(image)
    W = src.shape[1]
    out, info = SN.snap(src, k=a.cores, dark=SN.DARK[a.escuros], outline=c.outline(),
                        pixel=W / c.grid[0], background=not opaque, fiel=SN.CENARIO if CN.fiel(a) else False)
    print(SN.nota_cores(SN.confere_cores(out, src, info["cols"], info["rows"], True), CN.fiel(a)))
    H = src.shape[0]
    xi = np.clip(np.searchsorted(info["cols"], np.arange(W), side="right") - 1, 0, out.shape[1] - 1)
    yi = np.clip(np.searchsorted(info["rows"], np.arange(H), side="right") - 1, 0, out.shape[0] - 1)
    img = out[yi][:, xi].copy()
    img[img[..., 3] == 0] = SN.MAGENTA
    img[..., 3] = 255
    os.makedirs(c.p("out"), exist_ok=True)
    base = os.path.splitext(os.path.basename(image))[0]
    path = c.p("out", f"{base}_limpa.png")
    Image.fromarray(img).save(path)
    gw, gh = c.grid
    grid_rgb, _ = G.sample(path, gw, gh)
    if opaque:
        px = np.dstack([grid_rgb, np.full(grid_rgb.shape[:2], 255, np.uint8)])
    else:
        px = G.remove_magenta(grid_rgb)
    return px, path


def magenta_share(arr):
    strong, _ = G.is_magenta_bg(arr)
    return float(strong.mean())


def wrap_jump(img):
    """Quanto a junta lado a lado (última coluna -> primeira) salta, em vezes o salto médio entre colunas vizinhas."""
    a = img.astype(int)
    opa = a[..., 3] > 0

    def jump(x0, x1):
        both = opa[:, x0] & opa[:, x1]
        col = np.abs(a[:, x0, :3] - a[:, x1, :3]).sum(-1)
        d = np.where(both, col, 0).astype(float)
        d[opa[:, x0] != opa[:, x1]] = 300.0
        return d.mean()

    w = img.shape[1]
    inner = np.array([jump(x, x + 1) for x in range(w - 1)])
    base = max(4.0, float(np.median(inner)))
    return jump(w - 1, 0) / base


# ---------------------------------------------------------------- pixel fino
def fine_pixel(c, g, image, opaque):
    """O site desenhou com pixel mais fino que o da tela? None se não, ou o que G.finer_pixel mediu."""
    gw, gh = c.grid
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    block = arr.shape[1] / gw
    if opaque:
        fig, fg = arr, np.ones((gh, gw), bool)
    else:
        ys, xs = np.nonzero(~PAL.is_magenta(arr))
        if not len(ys):
            return None
        fig = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        fg = G.remove_magenta(G.sample(image, gw, gh)[0])[..., 3] > 0
    # com a borda na conta, porque a camada da frente costuma ser uma silhueta lisa
    lost = max(G.fine_detail(image, gw, gh, fg), G.edge_detail(image, gw, gh, fg))
    f = G.finer_pixel(fig, block, lost, FINE_WEAK, FINE_BAD)
    if f or g["type"] != "emenda":
        return f
    band = seam_band(gw, g["band"])         # da emenda só se usa a faixa da junta
    x0, x1 = np.flatnonzero(band)[[0, -1]]
    lost = float((G.block_spread(image, gw, gh)[:, band] > 45).mean()) * 100
    return G.finer_pixel(arr[:, round(x0 * block):round((x1 + 1) * block)], block, lost, FINE_WEAK, FINE_BAD)


def say_fine(f):
    if not f["px"]:
        return (f"GRADE (pixel fino): {f['pct']:.0f}% do desenho tem detalhe menor que o pixel da tela ({G.num(f['pede'])} px na imagem),"
                " e os pixels do desenho não seguem uma grade regular")
    return (f"GRADE (pixel fino): cada pixel do desenho tem {G.num(f['px'])} px na imagem, e a tela pede {G.num(f['pede'])}: uns"
            f" {G.num((f['pede'] / f['px']) ** 2)} pixels do desenho virariam 1, e o detalhe se perde")


def fine_ways(g):
    return ("Os jeitos de seguir, para o usuário escolher:\n"
            f"  1. pedir a correção no mesmo chat: fundo.py check --gen {g['id']} --corrigir. É o que deixa o desenho nítido no tamanho da tela\n"
            f"  2. extract --gen {g['id']} --escala 1: no tamanho da tela, com o detalhe borrado")


def cmd_check(a):
    c = Fundo(a.set)
    g = get_gen(c, a.gen)
    lmap = layer_map(c)
    k = lmap.get(g.get("camada"))
    opaque = g["type"] == "cena" or (k is not None and k["longe"])
    image = a.image or c.raw(g["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    im = Image.open(image).convert("RGB")
    W, H = im.size
    want = L.SITE[g["aspect"]]
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o site grátis dá {want[0]}x{want[1]} em {g['aspect']})")
    if abs(W / H - want[0] / want[1]) > 0.03:
        print(f"TAMANHO: a proporção não é {g['aspect']}   <- o formato escolhido no site não foi o {g['aspect']}")
        return fecha(c, g, image, ["formato errado"], [], a)
    if abs(W - want[0]) / want[0] > 0.05:
        print("TAMANHO: largura diferente da do site   <- se for print de tela ou imagem reduzida, o usuário tem a imagem baixada?")
        notes.append("tamanho")
    arr = np.asarray(im)
    gw, gh = c.grid
    fine = G.fine_detail(image, gw, gh, np.ones((gh, gw), bool))
    print(f"detalhe menor que um pixel do jogo ({W / gw:.1f} px na imagem): {fine:.0f}% do desenho")
    fino = fine_pixel(c, g, image, opaque)
    if fino:
        print(say_fine(fino))
        if a.escala == "auto" and CN.accepted(g, image):
            print("  esta imagem já foi aceita com --escala 1: segue no tamanho da tela, com o detalhe borrado")
        else:
            if not AC.decidido(c.p("ficha.json"), g["id"], image, AC.FINO, a):
                print(fine_ways(g))
            problems.append(AC.FINO)
    elif fine > FINE_NOTE:
        print("GRADE: parte do detalhe é mais fina que o pixel da tela; o extract leva ao pixel e esse detalhe some")
        notes.append("detalhe fino")
    mag = magenta_share(arr) * 100
    grey = 0.0
    if g["type"] == "cena":
        # só a geração da cena recebe a carta; um piso cinza-claro bate com os tons dela, então conta só o xadrez
        # (dois tons da carta lado a lado) e o vulto
        small = np.asarray(im.resize((gw, gh), Image.NEAREST))
        grey = min(100.0, CN.checker_left(small, False) * 100)
        bh = int(c.sheet.get("escala_boneco") or 0)
        if bh:
            _, _, pe = c.floor()
            bw = max(3, round(bh * 0.4))
            x0 = gw // 2 - bw // 2
            fig = small[max(0, pe - bh):pe, x0:x0 + bw].astype(int)
            if fig.size and (np.abs(fig - np.array(TONE_FIGURE)).max(-1) <= 10).mean() > 0.5:
                print("VULTO: o vulto cinza da carta ficou na cena   <- corrigir é gerar de novo; se repetir, com escala_boneco 0")
                problems.append("vulto da carta")
    if opaque:
        print(f"magenta: {mag:.1f}% da imagem")
        if mag > 1.0:
            print("FUNDO: sobrou magenta numa camada que tem de encher a tela")
            problems.append("magenta")
    if grey > 3:
        print(f"CAIXA CINZA: {grey:.0f}% da imagem tem os cinzas da carta   <- o site deixou a carta no desenho")
        problems.append("carta no desenho")
    if g["type"] == "camada" and not k["longe"]:
        px, _ = clean(c, image, False, a)
        cover = float((px[..., 3] > 0).mean()) * 100
        print(f"camada {k['id']}: cobre {cover:.0f}% da tela")
        if cover < 2:
            print("VAZIO: a camada quase não tem nada")
            problems.append("vazio")
        elif cover > 92:
            print("CENA INTEIRA: a camada cobre a tela toda; o site não separou a camada")
            problems.append("não separou")
        elif k["fator"] > 1 and cover > 45:
            print("FRENTE CHEIA: a camada da frente cobre muito e vai esconder o jogo   <- olhe a prévia do parallax; se esconder, avise o usuário e pergunte")
            notes.append("frente cheia")
    if g["type"] == "emenda":
        card = CN.rgba(c.card(g["id"]))
        ref = np.asarray(Image.fromarray(card).resize((gw, gh), Image.NEAREST).convert("RGB")).astype(int)
        got = np.asarray(im.resize((gw, gh), Image.NEAREST)).astype(int)
        d = np.abs(ref - got).sum(-1) > 60
        band = seam_band(gw, g["band"])
        print(f"emenda: {d[:, band].mean() * 100:.0f}% da faixa mudou, {d[:, ~band].mean() * 100:.0f}% fora dela (o extract só usa a faixa)")
        if d[:, band].mean() < 0.01:
            print("IGUAL: o site não mexeu na junta")
            problems.append("emenda igual")
    if os.path.isdir(c.p("raw")):
        for other in os.listdir(c.p("raw")):
            op = c.p("raw", other)
            if not other.endswith(".png") or os.path.abspath(op) == os.path.abspath(image):
                continue
            try:
                o = Image.open(op).convert("RGB")
            except OSError:
                continue
            if o.size == im.size and (np.abs(np.asarray(o).astype(int) - arr.astype(int)).sum(-1) > 60).mean() < 0.005:
                print(f"CÓPIA: a imagem repete {other}; o site devolveu a anterior (use uma conversa nova)")
                problems.append("cópia")
    return fecha(c, g, image, problems, notes, a)


def folha_mc(c, g):
    """A imagem como mesmo_chat.py fala dela. Só uma camada da frente tem magenta; a cena e a camada mais longe enchem a imagem."""
    k = layer_map(c).get(g.get("camada"))
    cheia = g["type"] == "cena" or (k is not None and k["longe"])
    return MC.Folha(c.grid, g["aspect"], [1], "scene" if g["type"] == "cena" else "layer", igual="as the first request describes it",
                    fundo="The picture still fills the whole image edge to edge: ZERO magenta, ZERO margin." if cheia else
                    "The empty parts of the layer stay 100% flat pure magenta (#FF00FF).")


def tira(c, g):
    """Guarda a imagem de agora para a corrigida entrar no lugar dela."""
    gid, plan = g["id"], c.load_plan()
    n = AC.guarda(c.p("raw"), gid, g)
    msg = f"a imagem de agora ficou guardada como {gid}_tentativa{n}.png; volta com: fundo.py volta --gen {gid} --to {n}"
    for x in plan["gens"]:
        if x["id"] != gid:
            continue
        if x["type"] == "emenda":
            m = CN.undo_seam(x, plan["gens"], "camada", c.layer_path(x["camada"]), c.p("out"))
            msg += "\n" + m if m else ""
        elif x["type"] == "camada" and x.get("cores_novas"):
            fora = solta_cores(c, x)
            msg += f"\n{len(fora)} cores que só ela usava saíram da paleta da ficha" if fora else ""
        for k in ("extract", "extracted", "picked", "pixel_fino"):
            x.pop(k, None)
    c.save_plan(plan)
    return msg


def fecha(c, g, image, problems, notes, a):
    """O fim do check: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele."""
    gid = g["id"]
    if a.corrigir:
        abertos = [e for e in dict.fromkeys(problems + notes) if not AC.aceito(c.p("ficha.json"), gid, image, e)]
        return MC.corrige(a, folha_mc(c, g), abertos, P.REFAZ_FUNDO, P.IGUAIS, lambda: tira(c, g), c.raw(gid), f"fundo.py check --gen {gid} --extract",
                          f"fundo.py plan --redo {gid}, e fundo.py prompt --gen {gid} numa conversa nova", P.FIXO)
    return AC.fecha(c.p("ficha.json"), gid, image, problems, notes, a,
                    f"fundo.py check --gen {gid} --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)",
                    f"fundo.py check --gen {gid} --extract" + (f" --escala {a.escala}" if a.escala != "auto" else ""), c.sheet,
                    impede=("formato errado", "cópia", "vazio"),
                    explica={"não separou": "esta camada cobre a tela e esconde as que estão atrás dela", "emenda igual": "a junta fica como está"})


def cmd_check_cmd(a):
    ok = cmd_check(a)
    if a.extract and not a.corrigir:
        if ok:
            print("---- extract")
            cmd_extract(a)
        else:
            print(AC.NAO_MONTOU)


# ---------------------------------------------------------------- extração
def scene_palette(c, img, a):
    own = c.palette()
    if own:
        return own, "da ficha"
    hexes = CN.native_palette([img], a.paleta_cores)
    project = (c.style or {}).get("palette_hex")
    how = f"tirada da cena ({len(hexes)} cores)"
    if project:
        hexes, kk = ES.merge_palette(hexes, project)
        how = f"tirada da cena ({len(hexes)} cores, {kk} trocadas pelas do projeto)"
    fp = c.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    sheet["palette_hex"] = hexes
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    c.sheet["palette_hex"] = hexes
    PAL.swatch(hexes, c.p("out", "palette.png"))
    return hexes, how + "; gravada na ficha, as camadas usam a mesma"


def save_view(img, path, zoom=3):
    return CN.save_scaled(img, path, zoom)


def preview_loop(img, path):
    """A camada duas vezes lado a lado, com a junta no meio, onde ela aparece se existir."""
    two = np.concatenate([img, img], 1)
    canvas = np.zeros_like(two)
    canvas[..., :3] = (40, 40, 48)
    canvas[..., 3] = 255
    yy, xx = np.mgrid[0:two.shape[0], 0:two.shape[1]]
    canvas[((yy // 4 + xx // 4) % 2 == 0)] = (52, 52, 62, 255)
    m = two[..., 3] > 0
    canvas[m] = two[m]
    return CN.save_scaled(canvas, path, max(2, 1280 // two.shape[1]))


def report_loop(img, lid, repeats, aceita=False):
    j = wrap_jump(img)
    print(f"junta lado a lado: salta {j:.1f}x o salto médio entre colunas" + ("" if repeats else " (a camada não repete)"))
    if repeats and j > SEAM_JUMP:
        if aceita:
            print("junta: já aceita pelo usuário nesta imagem, não pergunte de novo")
            return j
        ways = [f"emenda, 1 geração: só a faixa da junta é redesenhada: fundo.py emenda --camada {lid}",
                f"aceitar como está: fundo.py check --gen {lid} --aceitar junta"]
        if lid != "cena":
            t, cost, o = costura(img)
            ways.insert(0, f"costura, nenhuma geração: um corte junta as duas pontas, e a camada fica com {t.shape[1]} px em vez de {img.shape[1]}"
                           + (" (aqui o corte fica visível, porque as pontas diferem muito)" if cost > CUT_OK else "") + f": fundo.py costura --camada {lid}")
        print("JUNTA: deve aparecer quando a camada repetir   <- olhe a prévia da repetição; se aparece, avise o usuário e pergunte. Os jeitos, para ele escolher:")
        for n, x in enumerate(ways, 1):
            print(f"  {n}. {x}")
    return j


def costura(img, omin=8, omax=None, step=2):
    """Faz a camada repetir sem junta sem gerar de novo: a ponta direita (as últimas o colunas) passa por cima da
    ponta esquerda, e um corte de custo mínimo de cima a baixo (como na colagem de texturas) escolhe, linha a linha,
    onde termina uma e começa a outra, por onde as duas mais se parecem (ou estão as duas vazias). A camada fica o
    colunas mais estreita e repete a cada largura - o. Devolve (camada, custo médio por linha, o)."""
    h, w = img.shape[:2]
    a = img.astype(int)
    omax = omax or max(omin, w // 5)
    best = None
    for o in range(omin, omax + 1, step):
        A, B = a[:, w - o:], a[:, :o]
        d = np.abs(A[..., :3] - B[..., :3]).sum(-1).astype(float)
        oa, ob = A[..., 3] > 0, B[..., 3] > 0
        d[oa != ob] = 400.0
        d[~oa & ~ob] = 0.0
        d[:, 0] = d[:, -1] = np.inf
        cost = d.copy()
        back = np.zeros((h, o), int)
        for y in range(1, h):
            prev = cost[y - 1]
            st = np.stack([np.r_[np.inf, prev[:-1]], prev, np.r_[prev[1:], np.inf]])
            k = st.argmin(0)
            cost[y] += st[k, np.arange(o)]
            back[y] = k - 1
        x = int(cost[-1].argmin())
        mean = float(cost[-1, x]) / h
        if best is None or mean < best[0] - 0.5:
            path = [x]
            for y in range(h - 1, 0, -1):
                x += back[y, x]
                path.append(x)
            best = (mean, o, path[::-1])
    mean, o, path = best
    t = img[:, :w - o].copy()
    for y, cx in enumerate(path):
        t[y, :cx] = img[y, w - o:w - o + cx]
    return t, mean, o


def loop_layer(c, k, img, g, aceita=False):
    """A junta lado a lado: por padrão só mede e avisa. Com a costura que o usuário escolheu (fundo.py costura, lembrada no plano),
    devolve a camada costurada, mais estreita."""
    if not g.get("costura"):
        report_loop(img, k["id"], k["repete"], aceita)
        return img
    t, cost, o = costura(img)
    whole = c.p("out", f"{k['id']}_inteira.png")
    Image.fromarray(img).save(whole)
    print(f"costura, escolhida pelo usuário: a ponta direita passa por cima da esquerda num corte de {o} px (custo {cost:.0f} por linha);"
          f" a camada fica com {t.shape[1]} px e repete a cada {t.shape[1]} px (a inteira ficou em {whole})")
    if cost > CUT_OK:
        print("o corte ainda difere muito e deve aparecer: olhe a prévia, avise o usuário e pergunte (fundo.py costura --desfazer volta à camada inteira)")
    return t


def junta_aceita(c, gid, image):
    return bool(os.path.exists(image) and AC.aceito(c.p("ficha.json"), gid, image, "junta"))


def do_scene(c, g, image, a):
    px, limpa = clean(c, image, True, a)
    pal, how = scene_palette(c, px, a)                  # a paleta fica na ficha, para os pedidos das camadas e o --cores-da-paleta
    img = CN.finish(px, None if CN.fiel(a) else pal)
    os.makedirs(c.p("camadas"), exist_ok=True)
    Image.fromarray(img).save(c.layer_path("cena"))
    print(f"snapper: {limpa}")
    print(f"paleta: {how}")
    print(f"cena: {img.shape[1]}x{img.shape[0]} -> {c.layer_path('cena')}")
    view = save_view(img, c.p("out", "cena_preview.png"), max(2, 1024 // img.shape[1]))
    print(f"prévia: {view}")
    if c.sheet.get("repete", True):
        report_loop(img, "cena", True, junta_aceita(c, "cena", image))
        print(f"prévia da repetição: {preview_loop(img, c.p('out', 'cena_repete.png'))}")
    g["extract"] = {"cores": len(np.unique(img.reshape(-1, 4), axis=0))}
    if len(c.layers()) > 1:
        print("próximo: as camadas, uma geração para cada (fundo.py plan mostra a ordem)")


def do_layer(c, g, k, image, a):
    px, limpa = clean(c, image, k["longe"], a)
    pal = c.palette()
    if not pal:
        raise SystemExit("a ficha não tem paleta: extraia a cena antes das camadas")
    antes, pal = pal, CN.extend_palette(c, pal, [px])
    if novas := [h for h in pal if h not in antes]:
        g["cores_novas"] = novas
    img = CN.finish(px, None if CN.fiel(a) else pal)
    if k["longe"]:
        img[..., 3] = 255
    os.makedirs(c.p("camadas"), exist_ok=True)
    cover = float((img[..., 3] > 0).mean()) * 100
    print(f"snapper: {limpa}")
    print(f"camada {k['id']}: {img.shape[1]}x{img.shape[0]}, cobre {cover:.0f}%")
    img = loop_layer(c, k, img, g, junta_aceita(c, g["id"], image))
    Image.fromarray(img).save(c.layer_path(k["id"]))
    print(f"camada: {c.layer_path(k['id'])}")
    print(f"prévia (duas vezes lado a lado, a junta no meio): {preview_loop(img, c.p('out', k['id'] + '_repete.png'))}")
    g["extract"] = {"cobre": round(cover, 1)}
    done = [x for x in c.layers() if os.path.exists(c.layer_path(x["id"]))]
    if len(done) == len(c.layers()):
        print("todas as camadas extraídas: fundo.py parallax mostra o parallax andando")


def seam_band(w, band):
    x = np.arange(w)
    return np.abs(x - w // 2 + 0.5) <= band


def do_seam(c, g, k, image, a):
    old = CN.rgba(c.p(g["base"]) if g.get("base") else c.layer_path(k["id"]))
    rolled = np.roll(old, old.shape[1] // 2, 1)
    px, _ = clean(c, image, k["longe"], a)
    band = seam_band(old.shape[1], g["band"])
    out = rolled.copy()
    out[:, band] = px[:, band]
    if k["longe"]:
        gap = out[..., 3] == 0
        out[gap] = rolled[gap]
    t = np.roll(out, -old.shape[1] // 2, 1)
    pal = c.palette()
    if pal:
        pal = CN.extend_palette(c, pal, [px[:, band]])
    t = CN.finish(t, None if CN.fiel(a) else pal)
    hist = c.p("out", f"{k['id']}_antes_{g['id'].split('_')[-1]}.png")
    Image.fromarray(old).save(hist)
    Image.fromarray(t).save(c.layer_path(k["id"]))
    print(f"emenda: {int(band.sum())} colunas do meio vieram da imagem nova; o resto da camada ficou como estava")
    print(f"camada nova: {c.layer_path(k['id'])} (a anterior ficou em {hist})")
    report_loop(t, k["id"], True, junta_aceita(c, k["id"], c.raw(k["id"])))
    print(f"prévia: {preview_loop(t, c.p('out', k['id'] + '_repete.png'))}")
    g["feita"] = True


def cmd_extract(a):
    c = Fundo(a.set)
    plan = c.load_plan()
    if a.gen not in {g["id"] for g in plan["gens"]}:
        plan = update_plan(c, quiet=True)
    g = get_gen(c, a.gen, plan)
    image = a.image or c.raw(g["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    lmap = layer_map(c)
    k = lmap.get(g.get("camada"))
    fino = fine_pixel(c, g, image, g["type"] == "cena" or (k is not None and k["longe"]))
    if fino:
        print(say_fine(fino))
        if a.escala == "auto" and not CN.accepted(g, image):
            print(fine_ways(g))
            raise SystemExit("EXTRACT: NADA GRAVADO (pixel fino). Avise o usuário e pergunte qual dos jeitos ele quer")
        print("  no tamanho da tela, com o detalhe borrado")
    plan = update_plan(c, quiet=True)
    g = get_gen(c, a.gen, plan)
    if g["type"] == "cena":
        do_scene(c, g, image, a)
    elif g["type"] == "camada":
        lp = c.layer_path(g["camada"])
        if g.get("extract") and "costura" not in g and os.path.exists(lp) and Image.open(lp).size[0] < c.w:
            g["costura"] = True         # um fundo de antes, que o usuário já viu costurado: continua assim
        do_layer(c, g, lmap[g["camada"]], image, a)
    else:
        do_seam(c, g, lmap[g["camada"]], image, a)
        for x in plan["gens"]:          # a emenda partiu da camada inteira
            if x["id"] == g["camada"]:
                x.pop("costura", None)
    if fino:
        g["pixel_fino"] = sorted({*g.get("pixel_fino", ()), G.image_key(image)})
    if image != c.raw(g["id"]):
        g["picked"] = os.path.basename(image)
    else:
        g.pop("picked", None)
    c.save_plan(plan)
    print("EXTRACT OK")


# ---------------------------------------------------------------- emenda e pick
def cmd_emenda(a):
    c = Fundo(a.set)
    lmap = layer_map(c)
    if a.camada not in lmap:
        raise SystemExit(f"camada {a.camada} não está na ficha: " + ", ".join(lmap))
    path = c.layer_path(a.camada)
    if not os.path.exists(path):
        raise SystemExit(f"falta a camada {a.camada}: extraia antes")
    t = CN.rgba(path)
    base = path
    if t.shape[1] != c.w:
        whole = c.p("out", f"{a.camada}_inteira.png")
        if not os.path.exists(whole):
            raise SystemExit(f"a camada {a.camada} tem {t.shape[1]} px e a tela {c.w}; extraia de novo antes da emenda")
        base, t = whole, CN.rgba(whole)
        print(f"a emenda parte da camada inteira, de {c.w} px, sem a costura")
    plan = c.load_plan()
    used = {g["id"] for g in plan["gens"]}
    gid = next(f"{a.camada}_e{n}" for n in range(1, 1000) if f"{a.camada}_e{n}" not in used)
    band = max(4, t.shape[1] // 10)
    rolled = np.roll(t, t.shape[1] // 2, 1)
    rgb = rolled[..., :3].copy()
    rgb[rolled[..., 3] == 0] = L.MAGENTA
    scale = max(4, round(L.SITE[c.aspect][0] / t.shape[1]))
    os.makedirs(c.p("cards"), exist_ok=True)
    Image.fromarray(rgb).resize((t.shape[1] * scale, t.shape[0] * scale), Image.NEAREST).save(c.card(gid))
    plan["gens"].append({"id": gid, "type": "emenda", "camada": a.camada, "aspect": c.aspect, "grid": c.grid, "band": band,
                         "base": os.path.relpath(base, c.dir)})
    c.save_plan(plan)
    print(f"emenda preparada: {gid} (a junta de {a.camada} vai para o meio; o site redesenha {band} px de cada lado dela)")
    print(f"entregue com: fundo.py prompt --gen {gid}; na volta: fundo.py check --gen {gid} --extract")


def cmd_costura(a):
    """Junta as duas pontas da camada por código. Só com o sim do usuário; --desfazer volta à camada inteira."""
    c = Fundo(a.set)
    lmap = {k["id"]: k for k in c.layers()}
    if a.camada not in lmap:
        raise SystemExit("a costura é para as camadas que repetem: " + ", ".join(lmap)
                         + " (a cena parada fica com a largura da tela; para ela, fundo.py emenda --camada cena)")
    path = c.layer_path(a.camada)
    if not os.path.exists(path):
        raise SystemExit(f"falta a camada {a.camada}: extraia antes")
    plan = update_plan(c, quiet=True)
    g = get_gen(c, a.camada, plan)
    whole = c.p("out", f"{a.camada}_inteira.png")
    if a.desfazer:
        if not g.pop("costura", None) or not os.path.exists(whole):
            raise SystemExit(f"a camada {a.camada} não está costurada")
        shutil.copyfile(whole, path)
        print(f"a camada voltou a ser inteira: {path}")
    elif g.get("costura"):
        raise SystemExit(f"a camada {a.camada} já está costurada; --desfazer volta à inteira")
    else:
        g["costura"] = True
        Image.fromarray(loop_layer(c, lmap[a.camada], CN.rgba(path), g)).save(path)
        print(f"camada: {path}")
    c.save_plan(plan)
    print(f"prévia: {preview_loop(CN.rgba(path), c.p('out', a.camada + '_repete.png'))}")


def cmd_volta(a):
    """A imagem de antes de uma correção volta a ser a atual; a de agora fica guardada no lugar dela."""
    c = Fundo(a.set)
    g = get_gen(c, a.gen)
    r = AC.troca(c.p("raw"), g["id"], a.to, g)
    if not r:
        return
    if r[1]:
        plan = c.load_plan()
        plan["gens"] = [r[1] if x["id"] == g["id"] else x for x in plan["gens"]]
        c.save_plan(plan)
    print(f"VOLTA OK: agora fundo.py check --gen {g['id']} --extract monta tudo com ela")


def cmd_pick(a):
    c = Fundo(a.set)
    g = get_gen(c, a.gen)
    if not a.from_:
        print(f"tentativas de {g['id']}:")
        for n, p in attempts(c, g["id"]):
            print(f"  {'atual' if n is None else n}: {os.path.basename(p)}")
        if g.get("picked"):
            print(f"  em uso: {g['picked']}")
        return
    img = CN.resolve_attempt(c, g["id"], a.from_)
    if not os.path.exists(img):
        raise SystemExit(f"sem imagem: {img}")
    a.image = img
    cmd_extract(a)


# ---------------------------------------------------------------- parallax
def ready_layers(c):
    layers = c.layers()
    if len(layers) <= 1:
        return []
    miss = [k["id"] for k in layers if not os.path.exists(c.layer_path(k["id"]))]
    if miss:
        raise SystemExit("faltam camadas: " + ", ".join(miss))
    for k in layers:
        k["img"] = CN.rgba(c.layer_path(k["id"]))
    return layers


def compose(c, layers, cam, sprite=None, feet=None):
    H, W = c.h, c.w
    canvas = np.zeros((H, W, 4), np.uint8)
    canvas[..., 3] = 255
    for k in layers:
        img = k["img"]
        off = int(round(cam * k["fator"]))
        if k["repete"]:
            x = -(off % img.shape[1])
            while x < W:
                CN.paste(canvas, img, x, 0)
                x += img.shape[1]
        else:
            CN.paste(canvas, img, -off, 0)
        if sprite is not None and k["jogo"]:
            CN.paste(canvas, sprite, W // 2 - sprite.shape[1] // 2, feet - sprite.shape[0])
    if sprite is not None and not any(k["jogo"] for k in layers):
        CN.paste(canvas, sprite, W // 2 - sprite.shape[1] // 2, feet - sprite.shape[0])
    return canvas


def cmd_parallax(a):
    c = Fundo(a.set)
    layers = ready_layers(c)
    if not layers:
        raise SystemExit("o fundo tem uma camada só (a cena parada); parallax precisa de 2 ou mais camadas na ficha")
    sprite = CN.load_sprite(a.boneco, a.meta) if a.boneco else None
    _, _, pe = c.floor()
    still = compose(c, layers, 0, sprite, pe)
    p1 = CN.save_scaled(still, c.p("out", "parallax_parado.png"), a.zoom)
    # as camadas abertas lado a lado, da mais longe para a mais perto
    gap = 4
    strip = np.zeros((c.h, len(layers) * (c.w + gap) - gap, 4), np.uint8)
    strip[..., :3] = (40, 40, 48)
    strip[..., 3] = 255
    for i, k in enumerate(layers):
        x0 = i * (c.w + gap)
        sub = strip[:, x0:x0 + c.w]
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        sub[((yy // 4 + xx // 4) % 2 == 0)] = (52, 52, 62, 255)
        im = k["img"]
        if im.shape[1] < c.w:      # camada costurada, mais estreita que a tela: repete até encher
            im = np.tile(im, (1, -(-c.w // im.shape[1]), 1))[:, :c.w]
        m = im[..., 3] > 0
        sub[m] = im[m]
    p2 = CN.save_scaled(strip, c.p("out", "camadas.png"), max(1, min(a.zoom, 1600 // strip.shape[1])))
    fast = max(k["fator"] for k in layers) or 1
    total = a.distancia or 2 * c.w / max(1.0, fast) * max(1.0, fast)
    n = max(24, int(total / a.passo))
    frames = []
    for i in range(n):
        cam = i * total / n
        fr = compose(c, layers, cam, sprite, pe)
        frames.append(Image.fromarray(fr).convert("RGB").resize((c.w * a.zoom, c.h * a.zoom), Image.NEAREST))
    gif = c.p("out", "parallax.gif")
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=a.ms, loop=0, optimize=True)
    print(f"camadas juntas, paradas: {p1}")
    print(f"camadas abertas, da mais longe para a mais perto: {p2}")
    print(f"parallax andando ({n} quadros, a câmera anda {total:.0f} px do jogo): {gif}")
    for k in layers:
        print(f"  {k['id']}: fator {k['fator']}" + (" (a do jogo)" if k["jogo"] else "") +
              (" (na frente do personagem)" if k["fator"] > 1 else "") + ("" if k["repete"] else " (não repete)"))


# ---------------------------------------------------------------- exportar
def tscn(c, layers, files, res):
    name = re.sub(r"[^A-Za-z0-9_]", "_", c.sheet.get("name") or "Fundo").title().replace("_", "") or "Fundo"
    out = [f"[gd_scene load_steps={len(layers) + 1} format=3]", ""]
    for i, (k, f) in enumerate(zip(layers, files), 1):
        path = (res.rstrip("/") + "/" + f) if res else f
        out.append(f'[ext_resource type="Texture2D" path="{path}" id="{i}_{k["id"]}"]')
    out += ["", f'[node name="{name}" type="Node2D"]', "texture_filter = 1", ""]
    for i, (k, f) in enumerate(zip(layers, files), 1):
        f_ = k["fator"]
        out.append(f'[node name="{k["id"]}" type="Parallax2D" parent="."]')
        if k["fator"] > 1:
            out.append("z_index = 10")
        out.append(f"scroll_scale = Vector2({f_:g}, {f_:g})")
        if k["repete"]:
            out.append(f"repeat_size = Vector2({k['img'].shape[1]}, 0)")
            out.append("repeat_times = 3")
        out += ["", f'[node name="Sprite2D" type="Sprite2D" parent="{k["id"]}"]',
                f'texture = ExtResource("{i}_{k["id"]}")', "centered = false", ""]
    return "\n".join(out)


def cmd_exportar(a):
    c = Fundo(a.set)
    if not cena_ready(c):
        raise SystemExit("a cena ainda não foi extraída")
    name = c.sheet.get("name") or "fundo"
    os.makedirs(c.p("export"), exist_ok=True)
    shutil.copy(c.layer_path("cena"), c.p("export", f"{name}_cena.png"))
    print(f"cena parada: {c.p('export', name + '_cena.png')}")
    layers = c.layers()
    info = {"tela": [c.w, c.h], "cena": f"{name}_cena.png", "pe": c.floor()[2], "camadas": []}
    if len(layers) > 1:
        layers = ready_layers(c)
        files = []
        for i, k in enumerate(layers, 1):
            f = f"{name}_{i}_{k['id']}.png"
            shutil.copy(c.layer_path(k["id"]), c.p("export", f))
            files.append(f)
            info["camadas"].append({"id": k["id"], "arquivo": f, "largura": int(k["img"].shape[1]),
                                    "fator": k["fator"], "repete": k["repete"],
                                    "opaca": k["longe"], "jogo": k["jogo"], "na_frente": k["fator"] > 1})
            print(f"camada {i}: {f} (fator {k['fator']})")
        tp = c.p("export", f"{name}_parallax.tscn")
        open(tp, "w", encoding="utf-8").write(tscn(c, layers, files, a.res))
        print(f"cena do Godot (Parallax2D, Godot 4.3 ou mais novo): {tp}")
    jp = c.p("export", f"{name}_parallax.json")
    json.dump(info, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"JSON (ordem, fator, repetição): {jp}")
    print("EXPORTAR OK")


def cmd_status(a):
    c = Fundo(a.set)
    plan = update_plan(c, quiet=True)
    for g in plan["gens"]:
        gen_ok = os.path.exists(c.raw(g["id"]))
        if g["type"] == "cena":
            ex = cena_ready(c)
        elif g["type"] == "camada":
            ex = os.path.exists(c.layer_path(g["camada"]))
        else:
            ex = bool(gen_ok)
        print(f"{g['id']}: {'gerada' if gen_ok else 'a gerar'}, {'extraída' if ex and gen_ok else 'não extraída'}")
    AC.mostra(c.p("ficha.json"))
    if os.path.exists(c.p("out", "parallax.gif")):
        print("prévia do parallax: out/parallax.gif")


# ---------------------------------------------------------------- main
def snap_args(p):
    p.add_argument("--cores", type=int, default=24, help="quantas cores o snapper usa (padrão 24)")
    p.add_argument("--escuros", choices=["nenhuma", "media", "forte"], default="media")
    p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")
    p.add_argument("--escala", choices=["auto", "1"], default="auto",
                   help="auto: para se o pixel do desenho for mais fino que o da tela; 1: extrai mesmo assim, com borrão")
    p.add_argument("--paleta-cores", type=int, default=SCENE_COLORS, help="cores da paleta tirada da cena (padrão 32)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, gen=False):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--set", required=True, help="pasta do fundo, com ficha.json")
        if gen:
            p.add_argument("--gen", required=True, help="a geração: cena, o id de uma camada, <camada>_e1")
        return p

    sub.add_parser("doctor", help="confere Python, pillow, numpy e as ferramentas")
    p = add("new", cmd_new)
    p.add_argument("--tela", help="largura x altura da tela em pixels do jogo (padrão 256x144)")
    p.add_argument("--camadas", type=int, default=4, help="quantas camadas de parallax (1 = só a cena parada; padrão 4)")
    p.add_argument("--force", action="store_true")
    p = add("plan", cmd_plan)
    p.add_argument("--redo", action="append", help="refaz esta geração (a imagem vira <id>_tentativa<N>.png)")
    add("prompt", cmd_prompt, gen=True)
    for name, fn in (("check", cmd_check_cmd), ("extract", cmd_extract)):
        p = add(name, fn, gen=True)
        p.add_argument("--image", help="padrão: raw/<gen>.png")
        snap_args(p)
        p.add_argument("--sem-costura", action="store_true", help=argparse.SUPPRESS)     # de antes; agora a costura só sai pelo comando dela
        if name == "check":
            p.add_argument("--extract", action="store_true", help="se a conferência passar, já extrai")
            AC.opcao(p)
            MC.opcoes(p)
    p = add("emenda", cmd_emenda)
    p.add_argument("--camada", required=True)
    p = add("costura", cmd_costura)
    p.add_argument("--camada", required=True)
    p.add_argument("--desfazer", action="store_true", help="volta à camada inteira")
    p = add("volta", cmd_volta, gen=True)
    p.add_argument("--to", type=int, help="o número da imagem guardada; sem --to, lista")
    p = add("pick", cmd_pick, gen=True)
    p.add_argument("--from", dest="from_", help="a tentativa: número, atual, arquivo em raw/ ou caminho; sem --from, lista")
    p.add_argument("--sem-costura", action="store_true", help=argparse.SUPPRESS)
    snap_args(p)
    p = add("parallax", cmd_parallax)
    p.add_argument("--boneco", help="um sprite ou uma folha da nb3-humanoid, em pé na linha do chão")
    p.add_argument("--meta")
    p.add_argument("--zoom", type=int, default=2, help="ampliação das prévias (padrão 2; o GIF cresce rápido)")
    p.add_argument("--passo", type=float, default=4.0, help="px do jogo que a câmera anda por quadro (padrão 4)")
    p.add_argument("--distancia", type=float, help="quanto a câmera anda no total (padrão: duas telas)")
    p.add_argument("--ms", type=int, default=50, help="ms por quadro (padrão 50)")
    p = add("exportar", cmd_exportar)
    p.add_argument("--res", help="pasta do projeto Godot onde as camadas vão ficar (res://...); sem ela, caminhos relativos")
    add("status", cmd_status)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
