"""Ferramentas da skill nb3-scene: chão, parede e teto em pixel art no site grátis do Gemini (Nano Banana).

Um conjunto de cenário mora numa pasta (pixel_cenario/<conjunto>/) com ficha.json, plan.json, cards/, raw/, tiles/ e
out/. Cada superfície (chão, parede, teto) sai primeiro como amostra: uma caixa com 3x3 cópias do tile (3 lado a lado
na parede), que o site enche com a textura; a ferramenta acha o recorte do tamanho do tile em que a textura mais se
repete sem junta. Depois vêm a emenda (se a junta aparecer), as variações (mancha, nó, rachadura) e as peças (porta,
janela), que guardam a borda do tile aprovado e por isso se encaixam nele. O estilo do projeto (pixel_estilo.json),
quando existe, dá o tile, a paleta e o contorno, iguais aos dos personagens e objetos.

    python cena.py doctor                                        (confere o ambiente; primeiro passo numa sessão nova)
    python cena.py style     --from pixel_cenario/x              (mostra o estilo do projeto; --new cria)
    python cena.py new       --set pixel_cenario/x [--tile 32]
    python cena.py plan      --set pixel_cenario/x [--redo chao] [--plain]
    python cena.py prompt    --set pixel_cenario/x --gen chao
    python cena.py check     --set pixel_cenario/x --gen chao --extract     (confere e, se passar, já extrai)
    python cena.py extract   --set pixel_cenario/x --gen chao
    python cena.py emenda    --set pixel_cenario/x --sup chao              (prepara a geração que tira a junta)
    python cena.py pick      --set pixel_cenario/x --gen chao_v1 --item mancha --from 2
    python cena.py palette   --set pixel_cenario/x [--add]
    python cena.py bordas    --set pixel_cenario/x --sup teto           (16 tiles de borda, para tilemap 2D)
    python cena.py montar    --set pixel_cenario/x [--boneco folha.png]  (um cômodo de prova com tudo junto)
    python cena.py exportar  --set pixel_cenario/x
    python cena.py status    --set pixel_cenario/x
"""

import argparse
import json
import os
import re
import shutil
import sys


def _doctor():
    """cena.py doctor: roda antes de importar numpy e pillow, para mostrar o que falta mesmo sem eles."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def style_images():
        from PIL import Image
        folder = os.path.join(os.path.dirname(here), "cards", "style")
        want = ("chibi_32", "cozy_48", "studio_64", "heroic_128", "lado")
        gone = [w for w in want if not os.path.exists(os.path.join(folder, f"{w}.png"))]
        if gone:
            return False, "faltam " + ", ".join(f"{w}.png" for w in gone), "baixe a skill de novo"
        for w in want:
            with Image.open(os.path.join(folder, f"{w}.png")) as im:
                im.verify()
        return True, f"{len(want)} em cards/style", ""

    def tools():
        import aceite  # noqa: F401
        import grade  # noqa: F401
        import layout  # noqa: F401
        import mesmo_chat  # noqa: F401
        import palette  # noqa: F401
        import prompts  # noqa: F401
        import snap  # noqa: F401
        return True, "aceite, grade, layout, palette, prompts, snap", ""

    doctor.run("nb3-scene", [("imagens de acabamento", style_images), ("ferramentas", tools),
                              ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aceite as AC  # noqa: E402
import estilo as ES  # noqa: E402
import grade as G  # noqa: E402
import layout as L  # noqa: E402
import mesmo_chat as MC  # noqa: E402
import palette as PAL  # noqa: E402
import prompts as P  # noqa: E402

SKILL = os.path.dirname(HERE)
STYLE_CARDS = os.path.join(SKILL, "cards", "style")
OUTLINE = (26, 24, 32, 255)
TIPOS = ("chao", "parede", "teto")
VIEWS = ("topdown4", "side2")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")     # sem _, que separa superfície e variação no nome do arquivo
AUTO_COLORS = 24
FINE_MAX = 20          # % do miolo com detalhe menor que o pixel acima do qual a grade da carta não serve
FINE_NEAR = 1.2        # com mais de FINE_MAX % de detalhe perdido, basta o pixel do desenho ser estas vezes menor
FINE_ITEM = 8          # o mesmo numa caixa ou faixa sozinha, contando a borda
ESCALAS = ("auto", "desenho", "1", "2")
SEAM_WARN = 0.25       # fração dos pixels da junta que não seguem o padrão: acima disso, a junta aparece
RING = 2               # pixels da borda que as variações guardam do tile aprovado
GROSSO = "pixel grosso"
COARSE_RATIO = 1.05    # a partir de quantas vezes o pixel da carta o pixel do desenho é grosso demais
MAX_SIDE = 192         # maior lado de uma superfície, em pixels do jogo


# ---------------------------------------------------------------- conjunto
class Conjunto:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: cena.py new --set {path}")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))
        self.view = self.sheet.get("view") or (self.style or {}).get("view") or "topdown4"
        if self.view == "iso8":
            raise SystemExit("a vista iso8 (isométrica) ainda não está nesta skill: ela faz texturas planas (chão visto de cima,"
                             " parede de frente), que servem para top-down, para paredes e chão de um jogo 3D e para"
                             " fundos de jogo de lado. Para cenário isométrico, use a vista do jogo na ficha só se ele for 3D"
                             " (\"view\": \"topdown4\").")
        if self.view not in VIEWS:
            raise SystemExit(f"view '{self.view}' não existe: {', '.join(VIEWS)}")
        self.tile = int(self.sheet.get("tile") or (self.style or {}).get("tile") or 32)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def surfaces(self):
        out = {}
        for s in self.sheet.get("superficies", []):
            sid = str(s.get("id", "")).strip()
            if not sid and not str(s.get("what", "")).strip():
                continue    # linha vazia do modelo
            if not ID_RE.match(sid):
                raise SystemExit(f"id '{sid}': use só letras minúsculas, números e - (vira o nome do arquivo)")
            if sid in out:
                raise SystemExit(f"id repetido: {sid}")
            tipo = s.get("tipo")
            if tipo not in TIPOS:
                raise SystemExit(f"a superfície {sid} precisa de tipo: {', '.join(TIPOS)}")
            s = dict(s, id=sid)
            liso = s.get("liso")
            if liso and not re.match(r"^#[0-9A-Fa-f]{6}$", str(liso)):
                raise SystemExit(f"a superfície {sid} tem liso '{liso}'; use uma cor como #16141A")
            if not liso and not str(s.get("what", "")).strip():
                raise SystemExit(f"a superfície {sid} não tem 'what' (a descrição) nem 'liso' (uma cor só)")
            s["w"] = int(s.get("w") or self.tile)
            s["h"] = int(s.get("altura") or s.get("h") or (3 * self.tile if tipo == "parede" else s["w"]))
            if not (8 <= s["w"] <= MAX_SIDE and 8 <= s["h"] <= MAX_SIDE):
                raise SystemExit(f"a superfície {sid} tem {s['w']}x{s['h']}; cada lado vai de 8 a {MAX_SIDE} pixels do jogo")
            bands = s.get("faixas") or []
            if bands:
                if tipo != "parede":
                    raise SystemExit(f"a superfície {sid}: faixas só em parede")
                if any(not str(b.get("what", "")).strip() or not isinstance(b.get("h"), int) for b in bands):
                    raise SystemExit(f"a superfície {sid}: cada faixa precisa de what e h (inteiro, em pixels do jogo)")
                if sum(b["h"] for b in bands) != s["h"]:
                    raise SystemExit(f"a superfície {sid}: as faixas somam {sum(b['h'] for b in bands)} px e a parede tem {s['h']}")
            if not liso and not L.sample_size(tipo, s["w"], s["h"]):
                raise SystemExit(f"a superfície {sid} ({s['w']}x{s['h']}) não cabe numa imagem do site nem com 2 cópias")
            vs = {}
            for v in s.get("variantes", []):
                vid = str(v.get("id", "")).strip()
                if not vid and not str(v.get("what", "")).strip():
                    continue
                if not ID_RE.match(vid):
                    raise SystemExit(f"variação '{vid}' de {sid}: letras minúsculas, números e -")
                if vid in vs:
                    raise SystemExit(f"variação repetida em {sid}: {vid}")
                if not str(v.get("what", "")).strip():
                    raise SystemExit(f"a variação {vid} de {sid} não tem 'what'")
                larg = int(v.get("largura") or 1)
                if not 1 <= larg <= 3:
                    raise SystemExit(f"a variação {vid} de {sid}: largura de 1 a 3 tiles")
                vs[vid] = dict(v, id=vid, largura=larg, furo=bool(v.get("furo")))
            if vs and liso:
                raise SystemExit(f"a superfície {sid} é lisa (uma cor só) e não tem variações")
            s["variantes"] = vs
            out[sid] = s
        return out

    def look_image(self):
        own = self.sheet.get("look")
        if own:
            p = own if os.path.isabs(own) else os.path.normpath(os.path.join(self.dir, own))
            if not os.path.exists(p):
                raise SystemExit(f"a imagem 'look' da ficha não existe: {p}")
            return p, "uma imagem aprovada do projeto (só o visual: tamanho do pixel, contorno, sombra e cores; nada dela vai para o cenário)"
        a = ES.anchor_path(self.style) if self.style else None
        if a:
            return a, "a imagem âncora do projeto (só o visual: pixel, contorno, sombra e cores)"
        arch = self.sheet.get("arch") or (self.style or {}).get("arch") or "cozy_48"
        p = os.path.join(STYLE_CARDS, "lado.png" if arch == "side_chibi_64" else f"{arch}.png")
        if not os.path.exists(p):
            p = os.path.join(STYLE_CARDS, "cozy_48.png")
        return p, ("a imagem de acabamento, com objetos de exemplo (só o tamanho do pixel, o contorno e o sombreado;"
                   " nada dela vai para o cenário)")

    def palette(self):
        return self.sheet.get("palette_hex") or None

    def outline(self):
        return ES.outline_rgba(self.style, OUTLINE, self.sheet.get("palette_hex"))

    def load_plan(self):
        fp = self.p("plan.json")
        return json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"gens": []}

    def save_plan(self, plan):
        json.dump(plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def card(self, gid):
        return self.p("cards", f"{gid}.png")

    def tile_path(self, sid, vid=None):
        return self.p("tiles", f"{sid}.png" if not vid else f"{sid}_{vid}.png")


def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


def load_tile(c, sup, vid=None):
    """O tile já extraído (ou a cor lisa). None se ainda não existe."""
    if sup.get("liso") and not vid:
        col = PAL.from_hex([sup["liso"]])[0]
        t = np.zeros((sup["h"], sup["w"], 4), np.uint8)
        t[..., :3] = col
        t[..., 3] = 255
        return t
    p = c.tile_path(sup["id"], vid)
    return rgba(p) if os.path.exists(p) else None


def tiled(t, nx, ny):
    return np.tile(t, (ny, nx, 1))


def save_scaled(img, path, scale, bg=(30, 30, 36, 255)):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray(img)
    base = Image.new("RGBA", im.size, bg)
    base.alpha_composite(im)
    base.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)
    return path


# ---------------------------------------------------------------- new
FICHA_MODELO = {
    "name": "",
    "view": "",
    "tile": 0,
    "luz": "motor",
    "camera_inclinada": 0,
    "palette": "",
    "look": "",
    "superficies": [
        {"id": "chao", "tipo": "chao", "what": "",
         "variantes": [{"id": "mancha", "what": ""}]},
        {"id": "parede", "tipo": "parede", "what": "", "altura": 0,
         "faixas": [{"what": "", "h": 0}],
         "variantes": [{"id": "porta", "what": "", "largura": 2, "furo": True}]},
        {"id": "topo", "tipo": "teto", "liso": "#16141A"},
    ],
}


def cmd_new(a):
    d = os.path.abspath(a.set)
    fp = os.path.join(d, "ficha.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    os.makedirs(d, exist_ok=True)
    st = ES.find_and_load(d)
    sheet = json.loads(json.dumps(FICHA_MODELO))
    sheet["name"] = os.path.basename(d)
    sheet["view"] = a.view or (st or {}).get("view") or "topdown4"
    tile = a.tile or (st or {}).get("tile") or 32
    sheet["tile"] = tile
    sheet["superficies"][1]["altura"] = 3 * tile
    sheet["superficies"][1]["faixas"][0]["h"] = 3 * tile
    if sheet["view"] == "side2":
        sheet["luz"] = "estilo"
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for sub in ("cards", "raw", "tiles", "out"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    print(f"ficha criada: {fp}")
    print(f"vista {sheet['view']}, tile {tile} px" + (f" (do estilo {st['_path']})" if st else ""))
    print("preencha as superfícies seguindo o PROMPTS.md (what em inglês; faixas da parede somando a altura)")


# ---------------------------------------------------------------- plano
def attempt_number(path):
    m = re.search(r"_tentativa(\d+)\.png$", path)
    return int(m.group(1)) if m else 0


def attempts(c, gid):
    out = []
    if os.path.isdir(c.p("raw")):
        for f in sorted(os.listdir(c.p("raw"))):
            if re.fullmatch(re.escape(gid) + r"_tentativa\d+\.png", f):
                out.append((attempt_number(f), c.p("raw", f)))
    out.sort()
    cur = c.raw(gid)
    if os.path.exists(cur):
        out.append((None, cur))
    return out


def sample_gen(sup, plain):
    rx, ry, aspect, grid, (x, y) = L.sample_size(sup["tipo"], sup["w"], sup["h"])
    box = {"id": sup["id"], "x": x, "y": y, "w": sup["w"] * rx, "h": sup["h"] * ry, "rx": rx, "ry": ry}
    if sup["tipo"] == "parede" and sup.get("faixas"):
        box["bands"] = [b["h"] for b in sup["faixas"]]
    return {"id": sup["id"], "type": "amostra", "sup": sup["id"], "aspect": aspect, "grid": list(grid),
            "boxes": [box], "plain": plain}


def tile_size(c, sup):
    """O tamanho do tile aprovado (pode ser 2x o da ficha, se a amostra saiu no pixel fino); sem tile, o da ficha."""
    p = c.tile_path(sup["id"])
    if os.path.exists(p):
        with Image.open(p) as im:
            return im.size
    return sup["w"], sup["h"]


def variant_groups(sup, size):
    """As variações em gerações de até 6 caixas, na ordem da ficha, enquanto couberem numa imagem."""
    groups, cur = [], []
    for v in sup["variantes"].values():
        trial = cur + [v]
        sizes = [(x["largura"] * size[0], size[1]) for x in trial]
        if cur and (len(trial) > L.MAX_VARIANTS or not L.best_grid(sizes)):
            groups.append(cur)
            cur = [v]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    return groups


def variant_gen(gid, sup, vs, size):
    sizes = [(v["largura"] * size[0], size[1]) for v in vs]
    r = L.best_grid(sizes) or L.best_grid(sizes, allow_big=True)
    if not r:
        raise SystemExit(f"a variação {vs[0]['id']} de {sup['id']} não cabe numa imagem do site")
    aspect, grid, pos = r
    boxes = [{"id": v["id"], "x": x, "y": y, "w": w, "h": h} for v, (x, y), (w, h) in zip(vs, pos, sizes)]
    return {"id": gid, "type": "variacoes", "sup": sup["id"], "aspect": aspect, "grid": list(grid), "boxes": boxes,
            "ring": RING * max(1, round(size[0] / sup["w"]))}


def variant_card_tiles(c, sup, gen):
    base = load_tile(c, sup)
    if base is None:
        return None
    return {b["id"]: tiled(base, b["w"] // base.shape[1], 1) for b in gen["boxes"]}


def draw_gen_card(c, gen, sups):
    sup = sups.get(gen["sup"])
    os.makedirs(c.p("cards"), exist_ok=True)
    if gen["type"] == "amostra":
        L.draw_card(gen, c.card(gen["id"]))
        return True
    if gen["type"] == "variacoes":
        tiles = variant_card_tiles(c, sup, gen) if sup else None
        if tiles is None:
            return False
        L.draw_card(gen, c.card(gen["id"]), tiles)
        base = load_tile(c, sup)
        save_scaled(tiled(base, 2, 2), c.p("cards", f"{gen['id']}_base.png"), max(4, 384 // max(base.shape[:2]) // 2))
        return True
    return os.path.exists(c.card(gen["id"]))    # emenda: a carta é feita pelo comando emenda


def undo_seam(gen, gens, key, dest, out):
    """Uma emenda que vai ser refeita: o tile (ou a camada) volta ao que era antes dela, e o de agora fica em out/. Só a última
    emenda se desfaz, porque as de depois partiram dela."""
    if not gen.get("feita"):
        return None
    sid, e = gen[key], gen["id"].split("_")[-1]
    later = [g["id"] for g in gens if g["type"] == "emenda" and g[key] == sid and g.get("feita") and int(g["id"].split("_e")[-1]) > int(e[1:])]
    before = os.path.join(out, f"{sid}_antes_{e}.png")
    if later or not os.path.exists(before):
        return f"{gen['id']}: a emenda será refeita por cima do que há hoje" + (f", porque {', '.join(later)} veio depois" if later else "")
    now = os.path.join(out, f"{sid}_com_{e}.png")
    shutil.copyfile(dest, now)
    shutil.copyfile(before, dest)
    gen.pop("feita")
    return f"{gen['id']}: {sid} voltou ao que era antes da emenda; com ela, ficou guardado em {now}"


def update_plan(c, redo=(), plain=None, quiet=False):
    sups = c.surfaces()
    old = c.load_plan()
    keep, msgs = [], []
    for gen in old["gens"]:
        generated = os.path.exists(c.raw(gen["id"]))
        if gen["id"] in redo:
            if generated:
                n = AC.guarda(c.p("raw"), gen["id"], gen)
                msgs.append(f"{gen['id']}: a imagem gerada foi guardada como {gen['id']}_tentativa{n}.png; a geração será refeita"
                            f" (para voltar a ela: volta --gen {gen['id']} --to {n})")
            if gen["type"] == "emenda":
                msg = undo_seam(gen, old["gens"], "sup", c.tile_path(gen["sup"]), c.p("out"))
                msgs += [msg] if msg else []
                keep.append(gen)
                continue
        if gen["type"] == "emenda":
            keep.append(gen)
            continue
        if not generated or gen["id"] in redo:
            continue
        sup = sups.get(gen["sup"])
        if sup is None:
            msgs.append(f"{gen['id']}: a superfície {gen['sup']} saiu da ficha, mas a geração já foi feita")
        elif gen["type"] == "amostra" and (sup["w"], sup["h"]) != (gen["boxes"][0]["w"] // gen["boxes"][0]["rx"],
                                                                     gen["boxes"][0]["h"] // gen["boxes"][0]["ry"]):
            msgs.append(f"{gen['id']}: {sup['id']} mudou de tamanho depois da imagem; para refazer, com o sim do usuário: plan --redo {gen['id']}")
        keep.append(gen)
    use_plain = plain if plain is not None else old.get("plain", False)
    have = {gen["id"] for gen in keep}
    placed_vars = {(gen["sup"], b["id"]) for gen in keep if gen["type"] == "variacoes" for b in gen["boxes"]}
    new = []
    for sid, sup in sups.items():
        if sup.get("liso"):
            continue
        if sid not in have:
            new.append(sample_gen(sup, use_plain))
        pending = dict(sup, variantes={k: v for k, v in sup["variantes"].items() if (sid, k) not in placed_vars})
        used = {gen["id"] for gen in keep + new}
        nums = (f"{sid}_v{k}" for k in range(1, 1000) if f"{sid}_v{k}" not in used)
        size = tile_size(c, sup)
        for grp in variant_groups(pending, size):
            new.append(variant_gen(next(nums), sup, grp, size))
    order = {"amostra": 0, "emenda": 1, "variacoes": 2}
    sid_order = {sid: i for i, sid in enumerate(sups)}
    gens = keep + new
    gens.sort(key=lambda x: (sid_order.get(x["sup"], 99), order[x["type"]], x["id"]))
    plan = {"plain": use_plain, "gens": gens}
    for gen in gens:
        if gen["type"] == "amostra":
            gen["plain"] = use_plain if not os.path.exists(c.raw(gen["id"])) else gen.get("plain", use_plain)
        if not os.path.exists(c.raw(gen["id"])):
            draw_gen_card(c, gen, sups)
    c.save_plan(plan)
    if not quiet:
        for m in msgs:
            print("AVISO:", m)
    return plan


def describe(gen):
    if gen["type"] == "amostra":
        b = gen["boxes"][0]
        return f"amostra de {gen['sup']}: {b['rx']}x{b['ry']} cópias de {b['w'] // b['rx']}x{b['h'] // b['ry']}"
    if gen["type"] == "variacoes":
        return f"variações de {gen['sup']}: " + ", ".join(b["id"] for b in gen["boxes"])
    return f"emenda de {gen['sup']}"


def print_plan(c, plan):
    sups = c.surfaces()
    for sid, sup in sups.items():
        if sup.get("liso"):
            print(f"{sid}: lisa ({sup['liso']}), sem geração")
    for gen in plan["gens"]:
        state = "gerada" if os.path.exists(c.raw(gen["id"])) else "a gerar"
        card = c.card(gen["id"])
        wait = "" if os.path.exists(card) else "   <- a carta sai depois que a amostra for extraída"
        print(f"{gen['id']} ({state}): {gen['aspect']}, grade {gen['grid'][0]}x{gen['grid'][1]}, "
              f"~{L.px_per_block(gen['aspect'], gen['grid']):.1f} px por pixel do desenho; {describe(gen)}")
        print(f"  carta: {card}{wait}")


def cmd_plan(a):
    c = Conjunto(a.set)
    plan = update_plan(c, redo=set(a.redo or []), plain=True if a.plain else (False if a.checker else None))
    print_plan(c, plan)


def get_gen(c, gid, plan=None):
    plan = plan or update_plan(c, quiet=True)
    for gen in plan["gens"]:
        if gen["id"] == gid:
            return gen
    raise SystemExit(f"geração {gid} não está no plano: " + ", ".join(g["id"] for g in plan["gens"]))


# ---------------------------------------------------------------- prompt
def cmd_prompt(a):
    c = Conjunto(a.set)
    sups = c.surfaces()
    gen = get_gen(c, a.gen)
    sup = sups[gen["sup"]]
    if c.style:
        print("ESTILO DO PROJETO:", c.style["_path"])
    if gen["type"] == "amostra":
        text = P.sample(c.sheet, c.style, gen, sup)
        imgs = [c.look_image(), (c.card(gen["id"]), "a caixa cinza (o tamanho da textura e onde começa cada cópia do tile)")]
    elif gen["type"] == "variacoes":
        if not draw_gen_card(c, gen, sups):
            raise SystemExit(f"a amostra de {sup['id']} ainda não foi extraída: gere e extraia {sup['id']} antes das variações")
        text = P.variations(c.sheet, c.style, gen, sup, sup["variantes"])
        imgs = [(c.p("cards", f"{gen['id']}_base.png"), f"o tile de {sup['id']} aprovado, repetido 2x2"),
                (c.card(gen["id"]), f"as {len(gen['boxes'])} cópias do tile, uma para cada variação"
                                    if len(gen["boxes"]) > 1 else "o tile, para a variação ser desenhada por cima")]
    else:
        text = P.seam(c.sheet, c.style, gen, sup)
        imgs = [(c.card(gen["id"]), f"o tile de {sup['id']} deslocado meio tile, com a junta no meio")]
    for i, (path, what) in enumerate(imgs, 1):
        flag = "" if os.path.exists(path) else "   <- NÃO EXISTE AINDA"
        print(f"IMAGEM {i}: {path}{flag}\n  legenda: Imagem {i}: {what}")
    print("CONVERSA: " + (f"a MESMA em que {gen['sup']} saiu; anexe só esta imagem" if gen["type"] == "emenda" else "uma nova"))
    print(f"FORMATO: {gen['aspect']}")
    print(f"SALVAR COMO: {c.raw(gen['id'])}")
    print("PROMPT:")
    print(text)


# ---------------------------------------------------------------- leitura de uma imagem gerada
def scale_gen(gen, k):
    if k == 1:
        return gen
    s = dict(gen, grid=[gen["grid"][0] * k, gen["grid"][1] * k], _k=k)
    s["boxes"] = [dict(b, x=b["x"] * k, y=b["y"] * k, w=b["w"] * k, h=b["h"] * k) for b in gen["boxes"]]
    return s


def fg_of(gen):
    gw, gh = gen["grid"]
    m = np.zeros((gh, gw), bool)
    for b in gen["boxes"]:
        m[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]] = True
    return m


def fine_at(gen, image, k=1):
    g = scale_gen(gen, k)
    return G.fine_detail(image, g["grid"][0], g["grid"][1], fg_of(g))


def fine_pixel(gen, image, only=None):
    """O site desenhou com pixel mais fino que o da carta? None se não, ou o que G.finer_pixel mediu, com "itens": as caixas
    finas, quando não é a imagem inteira. Quem decide é o ritmo das bordas; a % de detalhe, sozinha, já deixou passar uma folha
    com 4 ou 5 pixels do desenho em cada pixel. only: só estas caixas (pick --item)."""
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    block = arr.shape[1] / gen["grid"][0]
    boxes = [b for b in gen["boxes"] if not only or b["id"] in only]

    def cut(x, y, w, h):
        return arr[round(y * block):round((y + h) * block), round(x * block):round((x + w) * block)]

    spread = G.block_spread(image, *gen["grid"]) > 45

    def lost(x, y, w, h):
        return float(spread[y:y + h, x:x + w].mean()) * 100

    if gen["type"] != "variacoes":
        b = boxes[0]
        f = G.finer_pixel(cut(b["x"], b["y"], b["w"], b["h"]), block, fine_at(gen, image), FINE_MAX, FINE_MAX, FINE_NEAR)
        if f:
            return dict(f, itens=[])
        if gen["type"] != "emenda":
            return None
        # numa emenda só a faixa da junta é usada: ela pode vir fina no meio de um tile certo
        n = 2 * gen["band"]
        strips = [(b["x"] + b["w"] // 2 - gen["band"], b["y"], n, b["h"])]
        if gen["axis"] == "xy":
            strips.append((b["x"], b["y"] + b["h"] // 2 - gen["band"], b["w"], n))
        for q in strips:
            f = G.finer_pixel(cut(*q), block, lost(*q), FINE_MAX, FINE_MAX, FINE_NEAR) if lost(*q) > FINE_ITEM else None
            if f:
                return dict(f, itens=[])
        return None
    found = []
    for b in boxes:
        q = (b["x"], b["y"], b["w"], b["h"])
        f = G.finer_pixel(cut(*q), block, lost(*q), FINE_MAX, FINE_MAX, FINE_NEAR) if lost(*q) > FINE_ITEM else None
        if f:
            found.append((b["id"], f))
    if not found:
        return None
    worst = max((f for _, f in found), key=lambda f: f["pct"])
    return dict(worst, itens=[i for i, _ in found] if len(found) < len(boxes) else [])


def measure_fine(gen, image, only=None):
    f = fine_pixel(gen, image, only)
    return dict(f, image=image) if f else None


def coarse_pixel(gen, image):
    """O site desenhou com pixel maior que o da carta? None se não, ou (px do desenho, px da carta). Lida na grade da carta, uma imagem assim perde e
    dobra linhas do desenho: a madeira aguenta, uma flor ou um rebite sai torto. Quem decide é o ritmo das bordas; quando ele é fraco, as bordas têm
    de bater bem melhor na grade medida que na da carta."""
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    block = arr.shape[1] / gen["grid"][0]

    def bate(a, p):
        som = 0.0
        for axis in (1, 0):
            prof = np.minimum(np.abs(np.diff(a.astype(float), axis=axis)).sum(2), 200).sum(1 - axis)
            pos = np.arange(len(prof)) + 1.0
            som += max(np.interp(np.arange(f, len(prof), p), pos, prof).mean() for f in np.arange(0, p, 0.25)) / max(prof.mean(), 1e-9)
        return som

    achados = []
    for b in gen["boxes"]:
        a = arr[round(b["y"] * block):round((b["y"] + b["h"]) * block), round(b["x"] * block):round((b["x"] + b["w"]) * block)]
        if min(a.shape[:2]) < 8:
            continue
        p, claro = G.pixel_rhythm(a, G.FINEST, block * 1.6)
        if p >= COARSE_RATIO * block and (claro or bate(a, p) > 1.3 * bate(a, block)):
            achados.append(p)
    return (float(np.median(achados)), block) if len(achados) * 2 > len(gen["boxes"]) else None


def say_coarse(f):
    return (f"GRADE (pixel grosso): cada pixel do desenho tem {G.num(f[0])} px na imagem, e a carta pede {G.num(f[1])}: cabem {100 * (1 - f[1] / f[0]):.0f}% menos pixels"
            " do que a ficha pede. No extract, umas linhas do desenho saem dobradas: um motivo pequeno (uma flor, um rebite, um furo) fica torto")


def fine_scale(f):
    """Quantas vezes o tile cresce no pixel do desenho: um número inteiro, para ele seguir cabendo na grade do jogo."""
    return 3 if f["px"] and f["pede"] / f["px"] >= 2.5 else 2


def say_fine(f):
    """A linha GRADE (pixel fino) do check, do extract e do pick."""
    who = f"só em {', '.join(f['itens'])}, " if f["itens"] else ""
    if not f["px"]:
        return (f"GRADE (pixel fino): {who}{f['pct']:.0f}% do desenho tem detalhe menor que o pixel da carta ({G.num(f['pede'])} px na"
                " imagem), e os pixels do desenho não seguem uma grade regular")
    return (f"GRADE (pixel fino): {who}cada pixel do desenho tem {G.num(f['px'])} px na imagem, e a carta pede {G.num(f['pede'])}: no tamanho"
            f" da ficha, uns {G.num((f['pede'] / f['px']) ** 2)} pixels do desenho virariam 1, e o detalhe se perde")


def fine_ways(gen, f):
    """O que fazer com uma imagem de pixel fino."""
    gid = gen["id"]
    if gen["type"] == "emenda":
        return ("Os jeitos de seguir, para o usuário escolher:\n"
                f"  1. pedir a correção no mesmo chat: cena.py check --gen {gid} --corrigir\n"
                f"  2. extract --gen {gid} --escala 1: no pixel do tile, com a faixa da junta borrada")
    out = ["Os jeitos de seguir, para o usuário escolher:",
           f"  1. pedir a correção no mesmo chat: cena.py check --gen {gid} --corrigir. É o que deixa o tile nítido e no tamanho da ficha"]
    if gen["type"] == "amostra":
        k = fine_scale(f)
        out.append(f"  2. extract --gen {gid} --escala desenho: todo o detalhe, mas o tile sai {k}x maior que a ficha e com pixel mais fino que o resto do jogo")
    elif f["itens"]:
        out.append(f"     para trocar só as finas: extract --gen {gid} --escala 1 nesta imagem e, com a nova, pick --gen {gid} --item <id> --from <n>")
    out.append(f"  {len([x for x in out if x[2].isdigit()]) + 1}. extract --gen {gid} --escala 1: no tamanho da ficha, com o detalhe borrado")
    return "\n".join(out)


def keeps_fine(gen, plan):
    """Uma amostra já extraída no pixel do desenho, ou um conjunto todo nele, segue assim, para os tiles combinarem."""
    if gen["type"] != "amostra":
        return False
    done = [g["extract"].get("k", 1) > 1 for g in plan["gens"] if g["type"] == "amostra" and g.get("extract")]
    return (gen.get("extract") or {}).get("k", 1) > 1 or bool(done) and all(done)


def accepted(gen, image):
    """O usuário já aceitou esta mesma imagem borrada (--escala 1)? Então um extract refeito, como o da paleta, não para."""
    return bool(gen.get("pixel_fino")) and G.image_key(image) in gen["pixel_fino"]


def choose_scale(gen, asked, fino, plan):
    """Em que grade ler: a da carta (1) ou uma 2 ou 3 vezes mais fina, só a pedido ou num conjunto que já está nela.
    Devolve (k, se a imagem é barrada)."""
    if asked in ("1", "2"):
        return int(asked), False
    if not fino:
        return 1, False
    if gen["type"] == "amostra" and (asked == "desenho" or keeps_fine(gen, plan)):
        return fine_scale(fino), False
    return 1, not accepted(gen, image=fino["image"])


def read_boxes(gen, image):
    """A imagem reduzida à grade e o pedaço de cada caixa (RGBA, magenta vira transparente)."""
    gw, gh = gen["grid"]
    grid_rgb, _ = G.sample(image, gw, gh, centered=gen.get("_k", 1) != 1)
    a = G.remove_magenta(grid_rgb)
    out = []
    for b in gen["boxes"]:
        sub = a[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
        m = 2 * gen.get("_k", 1)
        y0, y1 = max(0, b["y"] - m), min(gh, b["y"] + b["h"] + m)
        x0, x1 = max(0, b["x"] - m), min(gw, b["x"] + b["w"] + m)
        ring = a[y0:y1, x0:x1, 3] > 0
        inside = np.zeros_like(ring)
        inside[b["y"] - y0:b["y"] - y0 + b["h"], b["x"] - x0:b["x"] - x0 + b["w"]] = True
        out.append({"box": b, "px": sub, "rgb": grid_rgb[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]],
                    "cover": float((sub[..., 3] > 0).mean()), "outside": int((ring & ~inside).sum())})
    return a, grid_rgb, out


def checker_left(rgb, plain):
    hit = L.card_greys(rgb)
    if plain:
        return float(hit.mean())
    alt = hit[:, :-1] & hit[:, 1:] & (np.abs(rgb[:, :-1].astype(int) - rgb[:, 1:].astype(int)).max(-1) >= 8)
    return float(alt.mean()) * 2


def diff_mask(x, y, tol=40):
    return (np.abs(x[..., :3].astype(int) - y[..., :3].astype(int)).sum(-1) > tol) | ((x[..., 3] > 0) != (y[..., 3] > 0))


def ring_mask(h, w, r, sides):
    m = np.zeros((h, w), bool)
    if "x" in sides:
        m[:, :r] = True
        m[:, w - r:] = True
    if "y" in sides:
        m[:r] = True
        m[h - r:] = True
    return m


def axes_of(sup):
    return "x" if sup["tipo"] == "parede" else "xy"


# ---------------------------------------------------------------- check
def cmd_check(a):
    c = Conjunto(a.set)
    sups = c.surfaces()
    gen = get_gen(c, a.gen)
    sup = sups[gen["sup"]]
    image = a.image or c.raw(gen["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    im = Image.open(image).convert("RGB")
    W, H = im.size
    asp = gen["aspect"]
    want = L.SITE[asp]
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o site grátis dá {want[0]}x{want[1]} em {asp})")
    if abs(W / H - want[0] / want[1]) > 0.03:
        print(f"TAMANHO: a proporção não é {asp}   <- o formato escolhido no site não foi o {asp}")
        return fecha(c, gen, image, ["formato errado"], [], a)
    if abs(W - want[0]) / want[0] > 0.05:
        print("TAMANHO: largura diferente da do site   <- se for print de tela ou imagem reduzida, o usuário tem a imagem baixada?")
        notes.append("tamanho")
    arr = np.asarray(im).astype(int)
    border = np.concatenate([arr[:4].reshape(-1, 3), arr[-4:].reshape(-1, 3), arr[:, :4].reshape(-1, 3), arr[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso   <- o site desenhou fora da caixa (um cômodo, uma cena) ou mudou o fundo")
        problems.append("fundo")
    block = W / gen["grid"][0]
    fino = measure_fine(gen, image)
    k, stop = choose_scale(gen, a.escala, fino, c.load_plan())
    pct = fine_at(gen, image)
    print(f"detalhe menor que o pixel da carta ({block:.1f} px na imagem): {pct:.0f}% do miolo"
          + (f"; no pixel {k}x mais fino ({block / k:.1f} px): {fine_at(gen, image, k):.0f}%" if k != 1 else ""))
    if fino:
        print(say_fine(fino))
        if stop or a.escala == "1":
            if not AC.decidido(c.p("ficha.json"), gen["id"], image, AC.FINO, a):
                print(fine_ways(gen, fino))
            problems.append(AC.FINO)
        elif k == 1:
            print("  esta imagem já foi aceita com --escala 1: segue no tamanho da ficha, com o detalhe borrado")
    elif pct > FINE_MAX:
        print("GRADE: parte do detalhe não bate com o pixel da carta   <- o extract leva tudo ao pixel do tile; olhe a prévia")
        notes.append("detalhe fino")
    grosso = None if fino or k != 1 else coarse_pixel(gen, image)
    if grosso:
        print(say_coarse(grosso))
        problems.append(GROSSO)
    if k != 1:
        print(f"  o tile sai com {sup['w'] * k}x{sup['h'] * k} px em vez de {sup['w']}x{sup['h']}, {k}x mais denso que personagem e objetos")
        notes.append(f"pixel fino: tile {k}x maior")
    s = scale_gen(gen, k)
    _, _, rs = read_boxes(s, image)
    for i, r in enumerate(rs, 1):
        b = r["box"]
        label = f"caixa {i} ({b['id']}, {b['w'] // k}x{b['h'] // k})"
        bad = []
        cover_min = 0.97
        if gen["type"] == "variacoes" and sup["variantes"][b["id"]].get("furo"):
            cover_min = 0.4
        if r["cover"] < 0.05:
            print(f"{label}: VAZIO")
            problems.append("caixa vazia")
            continue
        if r["cover"] < cover_min:
            bad.append(f"INCOMPLETO: a textura cobre {r['cover'] * 100:.0f}% da caixa (precisa encher até a borda)")
            problems.append("caixa incompleta")
        if r["outside"] > 0.15 * b["w"] * b["h"]:
            bad.append("SAIU DA CAIXA: o site desenhou bastante fora da caixa")
            problems.append("fora da caixa")
        if gen["type"] == "amostra":
            g = checker_left(r["rgb"], gen.get("plain"))
            if g > 0.25:
                bad.append("CAIXA CINZA: o site deixou a caixa ou o xadrez da carta no desenho")
                problems.append("caixa cinza")
        print(f"{label}: cobre {r['cover'] * 100:.0f}%" + ("   <- " + "; ".join(bad) if bad else ""))
    if gen["type"] in ("variacoes", "emenda") and k == 1:
        card = rgba(c.card(gen["id"]))
        cs = Image.fromarray(card).resize(tuple(gen["grid"]), Image.NEAREST)
        cg = G.remove_magenta(np.asarray(cs.convert("RGB")))
        for r in rs:
            b = r["box"]
            ref = cg[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
            d = diff_mask(r["px"], ref)
            if gen["type"] == "variacoes":
                ringm = ring_mask(b["h"], b["w"], gen["ring"], axes_of(sup))
                inner = d[~ringm].mean() * 100
                kept = 100 - d[ringm].mean() * 100
                print(f"  {b['id']}: {inner:.0f}% do miolo mudou; a borda guardou {kept:.0f}% (o extract devolve a borda do tile)")
                if inner < 1.0:
                    print(f"  IGUAL: {b['id']} saiu igual ao tile   <- o site não fez a variação")
                    problems.append("variação igual")
            else:
                band = seam_band(b["w"], b["h"], gen["band"], gen["axis"])
                inb, outb = d[band].mean() * 100, d[~band].mean() * 100
                print(f"  emenda: {inb:.0f}% da faixa mudou, {outb:.0f}% fora dela (o extract só usa a faixa)")
                if inb < 1.0:
                    print("  IGUAL: o site não mexeu na junta")
                    problems.append("emenda igual")
    for other in os.listdir(c.p("raw")):
        op = c.p("raw", other)
        if not other.endswith(".png") or os.path.abspath(op) == os.path.abspath(image):
            continue
        try:
            o = Image.open(op).convert("RGB")
        except OSError:
            continue
        if o.size == im.size and (np.abs(np.asarray(o).astype(int) - arr).sum(-1) > 60).mean() < 0.005:
            print(f"CÓPIA: a imagem repete {other}; o site devolveu a anterior (use uma conversa nova)")
            problems.append("cópia")
    return fecha(c, gen, image, problems, notes, a)


def folha_mc(gen):
    """A imagem como mesmo_chat.py fala dela."""
    ys = sorted({b["y"] for b in gen["boxes"]})
    return MC.Folha(gen["grid"], gen["aspect"], [sum(b["y"] == y for b in gen["boxes"]) for y in ys], "variation" if gen["type"] == "variacoes" else "texture",
                    igual="exactly as in Image 1" if gen["type"] == "variacoes" else "as the first request describes it")


def tira(c, gen):
    """Guarda a imagem de agora para a corrigida entrar no lugar dela."""
    gid, plan = gen["id"], c.load_plan()
    n = AC.guarda(c.p("raw"), gid, gen)
    msg = f"a imagem de agora ficou guardada como {gid}_tentativa{n}.png; volta com: cena.py volta --gen {gid} --to {n}"
    for g in plan["gens"]:
        if g["id"] == gid and g["type"] == "emenda":
            msg += "\n" + m if (m := undo_seam(g, plan["gens"], "sup", c.tile_path(g["sup"]), c.p("out"))) else ""
        elif g["id"] == gid:
            for k in ("extract", "picked", "pixel_fino"):
                g.pop(k, None)
    c.save_plan(plan)
    return msg


def fecha(c, gen, image, problems, notes, a):
    """O fim do check: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele."""
    gid, var = gen["id"], gen["type"] == "variacoes"
    if a.corrigir:
        abertos = [e for e in dict.fromkeys(problems + notes) if not AC.aceito(c.p("ficha.json"), gid, image, e)]
        return MC.corrige(a, folha_mc(gen), abertos, P.REFAZ, P.IGUAIS, lambda: tira(c, gen), c.raw(gid), f"cena.py check --gen {gid} --extract",
                          f"cena.py plan --redo {gid}, e cena.py prompt --gen {gid} numa conversa nova", P.FIXO)
    return AC.fecha(c.p("ficha.json"), gid, image, problems, notes, a,
                    f"cena.py check --gen {gid} --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)",
                    f"cena.py check --gen {gid} --extract" + (f" --escala {a.escala}" if a.escala != "auto" else ""), c.sheet,
                    impede=("formato errado", "cópia") + (() if var else ("caixa vazia",)),
                    explica={"caixa vazia": "o conjunto segue sem essa variação", "variação igual": "essa variação fica igual ao tile",
                             "emenda igual": "a junta fica como está",
                             GROSSO: "os motivos pequenos saem tortos, e o carimbo pode copiar um que saiu limpo por cima dos outros"})


def cmd_check_cmd(a):
    ok = cmd_check(a)
    if a.extract and not a.corrigir:
        if ok:
            print("---- extract")
            cmd_extract(a)
        else:
            print(AC.NAO_MONTOU)


# ---------------------------------------------------------------- recorte que repete
def mismatch(x, y, tol=36):
    return (np.abs(x.astype(int) - y.astype(int)).sum(-1) > tol).astype(np.float32)


def best_crop(patch, tw, th, axes, antes=None):
    """O recorte tw x th da amostra em que a textura mais se repete: o que o site desenhou logo depois da última coluna
    (e da última linha) do recorte é igual à primeira? Devolve (ox, oy, erro_x, erro_y), erro = fração de pixels
    da junta que não seguem o padrão. antes: o recorte da extração anterior desta amostra, que fica quando já há variação ou emenda desenhada em
    cima do tile: com outro recorte, elas deixariam de encaixar nele."""
    rgb = patch[..., :3]
    H, W = rgb.shape[:2]
    best = velho = None
    if "x" in axes and W >= tw + 2:
        Dx = mismatch(rgb[:, tw:], rgb[:, :W - tw])          # Dx[r, c] = col c+tw vs col c
        cx = np.vstack([np.zeros((1, Dx.shape[1]), np.float32), np.cumsum(Dx, 0)])
    else:
        Dx = None
    if "y" in axes and H >= th + 2:
        Dy = mismatch(rgb[th:], rgb[:H - th])                # Dy[r, c] = row r+th vs row r
        cy = np.hstack([np.zeros((Dy.shape[0], 1), np.float32), np.cumsum(Dy, 1)])
    else:
        Dy = None
    oys = range(1, H - th) if Dy is not None else [0]
    oxs = range(1, W - tw) if Dx is not None else [0]
    for oy in oys:
        for ox in oxs:
            ex = ey = 0.0
            if Dx is not None:
                ex = ((cx[oy + th, ox] - cx[oy, ox]) + (cx[oy + th, ox - 1] - cx[oy, ox - 1])) / (2 * th)
            if Dy is not None:
                ey = ((cy[oy, ox + tw] - cy[oy, ox]) + (cy[oy - 1, ox + tw] - cy[oy - 1, ox])) / (2 * tw)
            sc = ex + ey + 1e-4 * (abs(ox - (W - tw) / 2) + abs(oy - (H - th) / 2))   # no empate, o recorte do meio
            if best is None or sc < best[0]:
                best = (sc, ox, oy, float(ex), float(ey))
            if antes and (ox, oy) == tuple(antes):
                velho = (sc, ox, oy, float(ex), float(ey))
    best = velho or best
    _, ox, oy, ex, ey = best
    return ox, oy, ex, ey


def measure_bands(t, sup):
    """As alturas das faixas da parede no tile: perto de cada divisa pedida (até 6 px para cima ou para baixo), a linha
    onde a cor média da linha muda mais. Devolve as alturas em px, ou None sem faixas."""
    bands = sup.get("faixas") or []
    if len(bands) < 2:
        return None
    H = t.shape[0]
    k = H / sup["h"]
    rows = t[..., :3].astype(float).mean(1)
    step = np.abs(np.diff(rows, axis=0)).sum(-1)      # step[y] = mudança entre a linha y e a y+1
    cuts, y = [], 0
    for b in bands[:-1]:
        y += b["h"] * k
        lo, hi = int(max(0, y - 1 - 6 * k)), int(min(H - 1, y - 1 + 6 * k + 1))
        cuts.append(lo + int(np.argmax(step[lo:hi])) + 1)
    edges = [0] + cuts + [H]
    return [int(edges[i + 1] - edges[i]) for i in range(len(bands))]


def seam_band(w, h, half, axis):
    m = np.zeros((h, w), bool)
    m[:, max(0, w // 2 - half):w // 2 + half] = True
    if axis == "xy":
        m[max(0, h // 2 - half):h // 2 + half] = True
    return m


# ---------------------------------------------------------------- extract
def fiel(a):
    """As cores saem como o Gemini as desenhou (o padrão), e não trocadas pela mais próxima da paleta."""
    return not getattr(a, "sem_snap", False) and not getattr(a, "cores_da_paleta", False)


CORES_DO_GEMINI = "as que o Gemini desenhou; --cores-da-paleta troca cada uma pela mais próxima da paleta"


def tons_do_tile(c, gen):
    """As cores do tile aprovado, para o mesmo tom sair igual na variação ou na emenda que se encaixa nele."""
    p = c.tile_path(gen["sup"]) if gen["type"] != "amostra" else ""
    if not os.path.exists(p):
        return None
    t = rgba(p)
    return np.unique(t[t[..., 3] > 0][:, :3], axis=0)


def clean_for_extract(c, gen, image, k, a):
    """A imagem limpa pelo snapper (snap.clean_image) no mesmo tamanho, com a célula no pixel da grade que a extração lê."""
    import snap as SN
    src = rgba(image)
    W = src.shape[1]
    own = c.palette() if gen["type"] != "variacoes" else None
    cents = PAL.from_hex(own) if own else None
    img, info = SN.clean_image(src, k=getattr(a, "cores", 16), palette=cents, dark=SN.DARK[getattr(a, "escuros", "media")],
                               outline=c.outline(), pixel=W / gen["grid"][0] / k, fiel=SN.CENARIO if fiel(a) else False, outra=tons_do_tile(c, gen) if fiel(a) else None, cenario=True)
    os.makedirs(c.p("out"), exist_ok=True)
    base = os.path.splitext(os.path.basename(image))[0]
    path = c.p("out", f"{gen['id']}_limpa.png" if base == gen["id"] else f"{gen['id']}_limpa_{base}.png")
    Image.fromarray(img).save(path)
    if SN.edge_note(info):
        print(SN.edge_note(info))
    print(f"snapper: imagem limpa no pixel da grade ({info['pixel']:.1f} px, {info['colors']} cores) -> {path}")
    return path


def native_palette(imgs, n):
    """A paleta de tiles no tamanho do jogo (um pixel = uma cor): as cores mais usadas, juntando as quase iguais,
    até n cores, da mais escura para a mais clara."""
    px = np.concatenate([i[i[..., 3] > 0][:, :3] for i in imgs]).astype(int)
    if not len(px):
        return []
    uniq, counts = np.unique(px, axis=0, return_counts=True)
    order = np.argsort(-counts)
    cols, weight = [], []
    for i in order:
        cc = uniq[i]
        if cols:
            d = PAL.dist(cc, np.array(cols))
            j = int(d.argmin())
            if d[j] < PAL.MERGE_DIST:
                weight[j] += counts[i]
                continue
        cols.append(cc)
        weight.append(counts[i])
    if len(cols) > n:
        cols = PAL._tones(px, n)        # cores demais: ficam as que mais errariam sem cor própria, e não a média das vizinhas
    cols = np.array(cols)
    cols = cols[np.argsort(cols @ np.array([0.299, 0.587, 0.114]))]
    return [PAL.to_hex(cc) for cc in cols]


def resolve_palette(c, img, no_palette):
    if no_palette:
        return None, "nenhuma (--no-palette)"
    own = c.palette()
    if own:
        return own, "da ficha"
    hexes = native_palette([img], AUTO_COLORS)
    if not hexes:
        return None, "nenhuma"
    project = (c.style or {}).get("palette_hex")
    if project:
        hexes, kk = ES.merge_palette(hexes, project)
        return hexes, f"automática desta imagem ({len(hexes)} cores, {kk} da paleta do projeto); trave com cena.py palette"
    return hexes, f"automática desta imagem ({len(hexes)} cores); trave com cena.py palette"


NEW_COLOR_DIST = 14    # cor de uma variação mais longe que isso da paleta travada: cor nova (a mancha, a madeira gasta)
NEW_TINT_DIST = 12     # ... ou com matiz diferente da mais próxima (diferença do desvio de cada canal para a média)
MAX_NEW_COLORS = 6


def extend_palette(c, pal, imgs):
    """Variações trazem cores que o tile não tem (a mancha escura, a madeira gasta): as que ficam longe da paleta travada
    entram nela, até 6, e vão para a ficha, para as próximas extrações usarem as mesmas."""
    cands = native_palette(imgs, 24)
    cur = PAL.from_hex(pal)
    new = []
    for h in cands:
        cc = PAL.from_hex([h])[0]
        d = PAL.dist(cc, cur)
        i = int(d.argmin())
        # a mais próxima pode ter outro matiz (cinza do reboco virando o marrom da madeira): conta como cor nova
        tint = np.linalg.norm((cc - cc.mean()) - (cur[i] - cur[i].mean()))
        far = d[i] > NEW_COLOR_DIST or (d[i] > 5 and tint > NEW_TINT_DIST)
        if far and (not new or PAL.dist(cc, PAL.from_hex(new)).min() > PAL.MERGE_DIST):
            new.append(h)
    new = new[:MAX_NEW_COLORS]
    if not new:
        print(f"paleta: da ficha ({len(pal)} cores; nenhuma cor nova nesta geração)")
        return pal
    out = pal + new
    fp = c.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    sheet["palette_hex"] = out
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    c.sheet["palette_hex"] = out
    PAL.swatch(out, c.p("out", "palette.png"))
    print(f"paleta: da ficha + {len(new)} cores novas desta geração ({' '.join(new)}), gravadas na ficha ({len(out)} cores)")
    return out


def finish(img, pal):
    img = img.copy()
    img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
    img[img[..., 3] == 0] = 0
    if pal:
        img, _ = PAL.snap(img, pal)
    return img


def extract_boxes(c, gen, image, a, k=1):
    """Lê as caixas de uma geração no pixel certo (snapper + grade), k vezes mais fino que a carta. Devolve (caixas, k)."""
    s = scale_gen(gen, k)
    src = image if getattr(a, "sem_snap", False) else clean_for_extract(c, s, image, 1, a)
    _, _, rs = read_boxes(s, src)
    return rs, k


def preview_tiling(t, path, n=3, ny=None):
    """O tile repetido n x n (a parede, n lado a lado), ampliado: a junta aparece aqui se existir."""
    big = tiled(t, n, n if ny is None else ny)
    return save_scaled(big, path, max(2, 768 // max(big.shape[:2])))


def do_sample(c, gen, sup, image, a, k=1):
    b = gen["boxes"][0]
    axes = axes_of(sup)
    rs, k = extract_boxes(c, gen, image, a, k)
    patch = rs[0]["px"]
    tw, th = b["w"] // b["rx"] * k, b["h"] // b["ry"] * k
    velho = gen.get("extract") or {}
    em_cima = [g["id"] for g in c.load_plan()["gens"] if g["type"] != "amostra" and g["sup"] == sup["id"] and os.path.exists(c.raw(g["id"]))]
    antes = velho.get("crop") if em_cima and velho.get("k") == k else None
    if antes:
        print(f"o recorte continua o de antes, porque {', '.join(em_cima)} foi desenhada em cima dele")
    ox, oy, ex, ey = best_crop(patch, tw, th, axes, antes)
    t = patch[oy:oy + th, ox:ox + tw].copy()
    holes = float((t[..., 3] == 0).mean())
    if holes:
        fill = patch[..., 3] > 0
        if fill.any():
            mean = patch[fill][:, :3].mean(0)
            t[t[..., 3] == 0] = (*mean.astype(np.uint8), 255)
    pal, how = (None, CORES_DO_GEMINI) if fiel(a) else resolve_palette(c, patch, getattr(a, "no_palette", False))
    t = finish(t, pal)
    os.makedirs(c.p("tiles"), exist_ok=True)
    Image.fromarray(t).save(c.tile_path(sup["id"]))
    prev = preview_tiling(t, c.p("out", f"{sup['id']}_preview.png"), *((3,) if sup["tipo"] != "parede" else (4, 1)))
    save_scaled(patch, c.p("out", f"{gen['id']}_amostra.png"), max(2, 512 // max(patch.shape[:2])))
    err = max(ex, ey)
    print(f"{'cores' if how == CORES_DO_GEMINI else 'paleta'}: {how}")
    print(f"recorte {tw}x{th} na posição ({ox}, {oy}) da amostra de {patch.shape[1]}x{patch.shape[0]};"
          f" a junta segue o padrão em {100 - ex * 100:.0f}%" + (f" (lado a lado) e {100 - ey * 100:.0f}% (em cima e embaixo)" if "y" in axes else ""))
    bands = measure_bands(t, sup) if sup["tipo"] == "parede" else None
    if bands:
        want = [round(fx["h"] * t.shape[0] / sup["h"]) for fx in sup["faixas"]]
        print(f"faixas medidas no tile: {'/'.join(map(str, bands))} px (pedidas {'/'.join(map(str, want))})")
        if any(abs(x - y) > 3 * max(1, t.shape[0] / sup["h"]) for x, y in zip(bands, want)):
            print("faixas: a diferença já foi aceita pelo usuário" if AC.aceito(c.p("ficha.json"), gen["id"], image, "faixas") else
                  "FAIXAS: uma faixa saiu com mais de 3 px de diferença   <- olhe a prévia; se aparece no jogo, avise o usuário e pergunte:"
                  f" gerar de novo (1 geração), ou aceitar (cena.py check --gen {gen['id']} --aceitar faixas)")
    if holes > 0.02:
        print(f"AVISO: {holes * 100:.0f}% do tile veio vazio e foi preenchido com a cor média")
    if err > SEAM_WARN:
        if AC.aceito(c.p("ficha.json"), gen["id"], image, "junta"):
            print("junta: já aceita pelo usuário nesta imagem, não pergunte de novo")
        else:
            print(f"EMENDA: {err * 100:.0f}% da junta não segue o padrão; a junta deve aparecer no jogo   <- olhe {os.path.basename(prev)};"
                  " se aparece, avise o usuário e pergunte. Os jeitos, para ele escolher:")
            print(f"  1. emenda, 1 geração: só a faixa da junta é redesenhada: cena.py emenda --sup {sup['id']}")
            print(f"  2. a amostra inteira de novo, 1 geração: cena.py plan --redo {gen['id']}")
            print(f"  3. aceitar como está: cena.py check --gen {gen['id']} --aceitar junta")
    print(f"tile: {c.tile_path(sup['id'])}")
    print(f"prévia (o tile repetido): {prev}")
    gen["extract"] = {"k": k, "crop": [ox, oy], "erro_junta": round(err, 3)}
    gen.pop("carimbos", None)
    if bands:
        gen["extract"]["faixas"] = bands
    return t


def do_variants(c, gen, sup, image, a, only=None):
    base = load_tile(c, sup)
    if base is None:
        raise SystemExit(f"falta o tile de {sup['id']}: extraia a amostra antes")
    rs, _ = extract_boxes(c, gen, image, a)
    pal, how = (None, CORES_DO_GEMINI) if fiel(a) else resolve_palette(c, base, getattr(a, "no_palette", False))
    if pal and c.palette():
        pal = extend_palette(c, pal, [r["px"] for r in rs if not only or r["box"]["id"] in only])
    else:
        print(f"{'cores' if how == CORES_DO_GEMINI else 'paleta'}: {how}")
    axes = axes_of(sup)
    shown = []
    for r in rs:
        b = r["box"]
        v = sup["variantes"][b["id"]]
        if only and b["id"] not in only:
            continue
        if r["cover"] < 0.05:
            print(f"{b['id']}: VAZIO, pulado")
            continue
        ref = tiled(base, b["w"] // base.shape[1], 1)
        t = r["px"].copy()
        if t.shape[:2] != ref.shape[:2]:
            t = np.array(Image.fromarray(t).resize((ref.shape[1], ref.shape[0]), Image.NEAREST))
        if not v["furo"]:
            gap = t[..., 3] == 0
            t[gap] = ref[gap]
        ringm = ring_mask(ref.shape[0], ref.shape[1], gen["ring"], axes)
        t[ringm] = ref[ringm]
        t = finish(t, pal)
        Image.fromarray(t).save(c.tile_path(sup["id"], b["id"]))
        changed = diff_mask(t, ref)[~ringm].mean() * 100
        print(f"{b['id']}: {t.shape[1]}x{t.shape[0]}, {changed:.0f}% do miolo diferente do tile -> {c.tile_path(sup['id'], b['id'])}")
        # prévia: a variação no meio, cercada pelo tile
        nx = b["w"] // base.shape[1]
        ctx = tiled(base, nx + 2, 3 if "y" in axes else 1)
        y = base.shape[0] if "y" in axes else 0
        hole = t[..., 3] == 0
        area = ctx[y:y + t.shape[0], base.shape[1]:base.shape[1] + t.shape[1]]
        area[~hole] = t[~hole]
        area[hole] = (12, 12, 16, 255)
        shown.append(ctx)
    if shown:
        Hh = max(s.shape[0] for s in shown)
        Ww = sum(s.shape[1] for s in shown) + 4 * (len(shown) - 1)
        canvas = np.zeros((Hh, Ww, 4), np.uint8)
        x = 0
        for s in shown:
            canvas[Hh - s.shape[0]:, x:x + s.shape[1]] = s
            x += s.shape[1] + 4
        p = save_scaled(canvas, c.p("out", f"{gen['id']}_preview.png"), max(2, min(1280 // canvas.shape[1], 512 // canvas.shape[0])))
        print(f"prévia (cada variação cercada pelo tile): {p}")


def do_seam(c, gen, sup, image, a):
    base = load_tile(c, sup)
    rs, _ = extract_boxes(c, gen, image, a)
    new = rs[0]["px"].copy()
    old_rolled = gen_rolled(base, gen["axis"])
    if new.shape[:2] != old_rolled.shape[:2]:
        new = np.array(Image.fromarray(new).resize((old_rolled.shape[1], old_rolled.shape[0]), Image.NEAREST))
    band = seam_band(old_rolled.shape[1], old_rolled.shape[0], gen["band"], gen["axis"])
    out = old_rolled.copy()
    use = band & (new[..., 3] > 0)
    out[use] = new[use]
    dy = old_rolled.shape[0] // 2 if gen["axis"] == "xy" else 0
    t = np.roll(np.roll(out, -old_rolled.shape[1] // 2, 1), -dy, 0)
    pal, how = (None, CORES_DO_GEMINI) if fiel(a) else resolve_palette(c, base, getattr(a, "no_palette", False))
    t = finish(t, pal)
    hist = c.p("out", f"{sup['id']}_antes_{gen['id'].split('_')[-1]}.png")
    Image.fromarray(base).save(hist)
    Image.fromarray(t).save(c.tile_path(sup["id"]))
    prev = preview_tiling(t, c.p("out", f"{sup['id']}_preview.png"), *((3,) if sup["tipo"] != "parede" else (4, 1)))
    print(f"{'cores' if how == CORES_DO_GEMINI else 'paleta'}: {how}")
    print(f"emenda: {int(band.sum())} px da faixa da junta vieram da imagem nova; o resto do tile ficou como estava")
    print(f"tile novo: {c.tile_path(sup['id'])} (o anterior ficou em {hist})")
    print(f"prévia: {prev}")
    done = [g["id"] for g in c.load_plan()["gens"] if g["type"] == "variacoes" and g["sup"] == sup["id"] and os.path.exists(c.raw(g["id"]))]
    if done:
        print("AVISO: as variações já extraídas guardam a borda do tile antigo; refaça: "
              + "; ".join(f"cena.py extract --gen {x}" for x in done))


def cmd_extract(a, only=None):
    c = Conjunto(a.set)
    sups = c.surfaces()
    plan = c.load_plan()
    if a.gen not in {g["id"] for g in plan["gens"]}:
        plan = update_plan(c, quiet=True)
    gen = get_gen(c, a.gen, plan)
    image = a.image or c.raw(gen["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    fino = measure_fine(gen, image, only)
    k, stop = choose_scale(gen, a.escala, fino, plan)
    if gen["type"] != "amostra":
        k = 1                           # uma variação ou emenda sai sempre no pixel do tile aprovado
    if fino:
        print(say_fine(fino))
        if stop:
            print(fine_ways(gen, fino))
            raise SystemExit("EXTRACT: NADA GRAVADO (pixel fino). Avise o usuário e pergunte qual dos jeitos ele quer")
        print("  no tamanho da ficha, com o detalhe borrado" if k == 1 else f"  no pixel do desenho: o tile sai {k}x maior que a ficha")
    elif a.escala == "desenho":
        print("--escala desenho: esta imagem não veio com pixel fino; sai como sempre")
    grosso = None if fino or only or k != 1 else coarse_pixel(gen, image)
    if grosso:
        print(say_coarse(grosso))
        ja = gen.get("extract") if gen["type"] != "variacoes" else all(os.path.exists(c.p("tiles", f"{gen['sup']}_{b['id']}.png")) for b in gen["boxes"])
        if not ja and not AC.aceito(c.p("ficha.json"), gen["id"], image, GROSSO):
            raise SystemExit("EXTRACT: NADA GRAVADO (pixel grosso). Avise o usuário e pergunte se ele quer corrigir ou aceitar:\n"
                             f"  corrigir, na mesma conversa: cena.py check --gen {gen['id']} --corrigir\n"
                             f"  aceitar como está: cena.py check --gen {gen['id']} --extract --aceitar \"{GROSSO}\"")
    plan = update_plan(c, quiet=True)
    gen = get_gen(c, a.gen, plan)
    sup = sups[gen["sup"]]
    if gen["type"] == "amostra":
        do_sample(c, gen, sup, image, a, k)
        for g in plan["gens"]:          # o tile é novo: as emendas de antes não estão nele
            if g["type"] == "emenda" and g["sup"] == gen["sup"] and g.pop("feita", None):
                print(f"AVISO: a emenda {g['id']} saiu do tile; para pôr de volta: cena.py extract --gen {g['id']}")
    elif gen["type"] == "variacoes":
        do_variants(c, gen, sup, image, a, only)
    else:
        do_seam(c, gen, sup, image, a)
        gen["feita"] = True
    if fino and k == 1:
        gen["pixel_fino"] = sorted({*gen.get("pixel_fino", ()), G.image_key(image)})
    if image != c.raw(gen["id"]):
        gen.setdefault("picked", {})
        for key in (only or ["*"]):
            gen["picked"][key] = os.path.basename(image)
    elif only is None:
        gen.pop("picked", None)
    c.save_plan(plan)
    print("EXTRACT OK")


# ---------------------------------------------------------------- emenda
def gen_rolled(t, axis):
    dy = t.shape[0] // 2 if axis == "xy" else 0
    return np.roll(np.roll(t, t.shape[1] // 2, 1), dy, 0)


def cmd_emenda(a):
    c = Conjunto(a.set)
    sups = c.surfaces()
    if a.sup not in sups:
        raise SystemExit(f"superfície {a.sup} não está na ficha")
    sup = sups[a.sup]
    t = load_tile(c, sup)
    if t is None or sup.get("liso"):
        raise SystemExit(f"falta o tile de {a.sup}: extraia a amostra antes")
    axis = axes_of(sup)
    plan = c.load_plan()
    used = {g["id"] for g in plan["gens"]}
    gid = next(f"{a.sup}_e{k}" for k in range(1, 1000) if f"{a.sup}_e{k}" not in used)
    r = L.best_grid([(t.shape[1], t.shape[0])])
    if not r:
        r = L.best_grid([(t.shape[1], t.shape[0])], allow_big=True)
    aspect, grid, ((x, y),) = r
    rolled = gen_rolled(t, axis)
    band = max(2, min(t.shape[1], t.shape[0]) // 8)
    gen = {"id": gid, "type": "emenda", "sup": a.sup, "aspect": aspect, "grid": list(grid), "axis": axis, "band": band,
           "boxes": [{"id": a.sup, "x": x, "y": y, "w": t.shape[1], "h": t.shape[0]}]}
    os.makedirs(c.p("cards"), exist_ok=True)
    L.draw_card(gen, c.card(gid), {a.sup: rolled})
    plan["gens"].append(gen)
    c.save_plan(plan)
    print(f"emenda preparada: {gid} (a junta de {a.sup} vai para o meio; o site redesenha só {band} px de cada lado dela)")
    print(f"entregue com: cena.py prompt --gen {gid}; na volta: cena.py check --gen {gid} --extract")


# ---------------------------------------------------------------- pick
def resolve_attempt(c, gid, src):
    if src == "atual":
        return c.raw(gid)
    if re.fullmatch(r"\d+", src):
        return c.p("raw", f"{gid}_tentativa{src}.png")
    p = src if os.path.isabs(src) else c.p("raw", src)
    return p if os.path.exists(p) else src


def cmd_volta(a):
    """A imagem de antes de uma correção volta a ser a atual; a de agora fica guardada no lugar dela."""
    c = Conjunto(a.set)
    gen = get_gen(c, a.gen)
    r = AC.troca(c.p("raw"), gen["id"], a.to, gen)
    if not r:
        return
    if r[1]:
        plan = c.load_plan()
        plan["gens"] = [r[1] if x["id"] == gen["id"] else x for x in plan["gens"]]
        c.save_plan(plan)
    print(f"VOLTA OK: agora cena.py check --gen {gen['id']} --extract monta tudo com ela")


def cmd_pick(a):
    c = Conjunto(a.set)
    gen = get_gen(c, a.gen)
    if not a.from_:
        print(f"tentativas de {gen['id']}:")
        for n, p in attempts(c, gen["id"]):
            print(f"  {'atual' if n is None else n}: {os.path.basename(p)}")
        for key, src in (gen.get("picked") or {}).items():
            print(f"  {key if key != '*' else 'tudo'} veio de {src}")
        return
    img = resolve_attempt(c, gen["id"], a.from_)
    if not os.path.exists(img):
        raise SystemExit(f"sem imagem: {img}")
    if gen["type"] != "variacoes" and a.item:
        raise SystemExit("--item é só para variações; numa amostra ou emenda, pick troca o tile inteiro")
    a.image = img
    cmd_extract(a, only=set(a.item) if a.item else None)


# ---------------------------------------------------------------- carimbo
def parse_xy(v, n):
    try:
        out = [int(x) for x in v.split(",")]
    except ValueError:
        out = []
    if len(out) != n:
        raise SystemExit(f"'{v}': use {n} números separados por vírgula")
    return out


def cmd_carimbo(a):
    """Copia um retângulo do tile (um motivo que saiu limpo) para outros lugares do mesmo tile, onde o site desenhou o
    motivo torto. O tile de antes fica em out/; um extract novo da amostra desfaz o carimbo."""
    c = Conjunto(a.set)
    sups = c.surfaces()
    if a.sup not in sups:
        raise SystemExit(f"superfície {a.sup} não está na ficha")
    sup = sups[a.sup]
    t = load_tile(c, sup, a.variacao)
    if t is None or (sup.get("liso") and not a.variacao):
        raise SystemExit(f"falta o tile de {a.sup}")
    x, y, w, h = parse_xy(a.de, 4)
    H, W = t.shape[:2]
    if not (0 <= x and 0 <= y and x + w <= W and y + h <= H and w > 0 and h > 0):
        raise SystemExit(f"--de {a.de} sai do tile ({W}x{H})")
    stamp = t[y:y + h, x:x + w].copy()
    before = t.copy()
    fill = None
    if a.limpar:
        fill = PAL.from_hex([a.limpar])[0]
    for v in a.em:
        px, py = parse_xy(v, 2)
        if not (0 <= px and 0 <= py and px + w <= W and py + h <= H):
            raise SystemExit(f"--em {v} sai do tile ({W}x{H})")
        if fill is not None:
            m = a.margem
            t[max(0, py - m):py + h + m, max(0, px - m):px + w + m, :3] = fill
        t[py:py + h, px:px + w] = stamp
    os.makedirs(c.p("out"), exist_ok=True)
    k = 1
    while os.path.exists(hist := c.p("out", f"{os.path.basename(c.tile_path(a.sup, a.variacao))[:-4]}_antes_carimbo{'' if k == 1 else k}.png")):
        k += 1
    Image.fromarray(before).save(hist)
    Image.fromarray(t).save(c.tile_path(a.sup, a.variacao))
    prev = preview_tiling(t, c.p("out", f"{a.sup}_preview.png"), *((3,) if sup["tipo"] != "parede" else (4, 1)))
    changed = int(diff_mask(t, before).sum())
    print(f"carimbo de {w}x{h} em {len(a.em)} lugar(es), {changed} px mudados -> {c.tile_path(a.sup, a.variacao)}"
          f" (antes: {hist}); prévia: {prev}")
    print("um extract novo da amostra volta ao tile sem carimbo")


# ---------------------------------------------------------------- paleta
def cmd_palette(a):
    c = Conjunto(a.set)
    sups = c.surfaces()
    srcs = []
    for sid, sup in sups.items():
        if sup.get("liso"):
            continue
        p = c.tile_path(sid)
        if os.path.exists(p):
            srcs.append(p)
    if a.image:
        srcs = [a.image]
    if not srcs:
        raise SystemExit("nenhum tile extraído ainda: extraia as amostras antes da paleta")
    tiles = [rgba(p) for p in srcs]
    hexes = native_palette(tiles, a.colors)
    used = sum(int((t[..., 3] > 0).sum()) for t in tiles)
    old = c.sheet.get("palette_hex") or []
    if a.add and old:
        merged, _ = ES.merge_palette(hexes, old, tol=PAL.MERGE_DIST + 4)
        new = [h for h in merged if h not in old]
        hexes = old + new
        print(f"{len(new)} cores novas somadas às {len(old)} da ficha")
    project = (c.style or {}).get("palette_hex") or []
    if project and not a.own:
        hexes, kk = ES.merge_palette(hexes, project)
        print(f"{kk} das {len(hexes)} cores são da paleta do projeto")
    fp = c.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    sheet["palette_hex"] = hexes
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sw = c.p("out", "palette.png")
    PAL.swatch(hexes, sw)
    print(f"{len(hexes)} cores (de {used} px de {len(srcs)} tile(s)):")
    print(" ".join(hexes))
    print("refaça o extract das gerações já extraídas para levar os tiles à paleta travada")
    print("amostra:", sw)


# ---------------------------------------------------------------- bordas (tilemap 2D)
def cmd_bordas(a):
    """16 tiles do teto (ou de qualquer superfície que repete nos dois sentidos) com borda nos lados que dão para fora.
    Índice = soma dos lados com borda: 1 = cima, 2 = direita, 4 = baixo, 8 = esquerda."""
    c = Conjunto(a.set)
    sups = c.surfaces()
    if a.sup not in sups:
        raise SystemExit(f"superfície {a.sup} não está na ficha")
    sup = sups[a.sup]
    if sup["tipo"] == "parede":
        raise SystemExit("bordas é para chão ou teto (que repetem nos dois sentidos), não para parede")
    t = load_tile(c, sup)
    if t is None:
        raise SystemExit(f"falta o tile de {a.sup}")
    edge = PAL.from_hex([a.cor])[0] if a.cor else np.array(c.outline()[:3])
    light = None
    if a.luz:
        light = PAL.from_hex([a.luz])[0]
    th, tw = t.shape[:2]
    w = a.largura
    sheet = np.zeros((th * 4, tw * 4, 4), np.uint8)
    for idx in range(16):
        x = t.copy()
        sides = [(1, "top"), (2, "right"), (4, "bottom"), (8, "left")]
        for bit, side in sides:
            if not idx & bit:
                continue
            sl = {"top": (slice(0, w), slice(None)), "bottom": (slice(th - w, th), slice(None)),
                  "left": (slice(None), slice(0, w)), "right": (slice(None), slice(tw - w, tw))}[side]
            x[sl[0], sl[1], :3] = edge
            if light is not None:
                il = {"top": (slice(w, w + 1), slice(None)), "bottom": (slice(th - w - 1, th - w), slice(None)),
                      "left": (slice(None), slice(w, w + 1)), "right": (slice(None), slice(tw - w - 1, tw - w))}[side]
                x[il[0], il[1], :3] = light
        r, col = divmod(idx, 4)
        sheet[r * th:(r + 1) * th, col * tw:(col + 1) * tw] = x
    out = c.p("tiles", f"{a.sup}_bordas.png")
    Image.fromarray(sheet).save(out)
    json.dump({"tile": [tw, th], "ordem": "índice = 1 cima + 2 direita + 4 baixo + 8 esquerda; o tile do índice i fica na"
               " linha i // 4 e coluna i % 4", "largura_borda": w},
              open(c.p("tiles", f"{a.sup}_bordas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    p = save_scaled(sheet, c.p("out", f"{a.sup}_bordas_preview.png"), max(2, 512 // sheet.shape[1]))
    print(f"16 tiles de borda: {out} (prévia {p})")


# ---------------------------------------------------------------- montar
def load_sprite(path, meta=None):
    img = rgba(path)
    mp = meta or (os.path.splitext(path)[0] + ".meta.json")
    if os.path.exists(mp):
        m = json.load(open(mp, encoding="utf-8"))
        cw, ch = m.get("cellSize", [img.shape[1], img.shape[0]])
        img = img[:ch, :cw]
    ys, xs = np.nonzero(img[..., 3] > 0)
    if not len(ys):
        return img
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def paste(canvas, img, x, y):
    h, w = img.shape[:2]
    H, W = canvas.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sub = img[y0 - y:y1 - y, x0 - x:x1 - x]
    m = sub[..., 3] > 0
    canvas[y0:y1, x0:x1][m] = sub[m]


def squash(img, f):
    if f >= 0.999:
        return img
    h = max(1, round(img.shape[0] * f))
    return np.array(Image.fromarray(img).resize((img.shape[1], h), Image.NEAREST))


def pick_kind(sups, tipo, want):
    if want:
        if want not in sups:
            raise SystemExit(f"superfície {want} não está na ficha")
        return sups[want]
    return next((s for s in sups.values() if s["tipo"] == tipo), None)


def cmd_montar(a):
    """Um cômodo de prova: o teto (topo das paredes) em volta, a parede do fundo com as peças e o chão com as variações
    sorteadas, e um personagem por cima para conferir a escala. Com camera_inclinada na ficha, o chão e a parede
    encolhem como na câmera do jogo (sen e cos do ângulo)."""
    c = Conjunto(a.set)
    sups = c.surfaces()
    rng = np.random.default_rng(a.semente)
    floor, wall, top = pick_kind(sups, "chao", a.chao), pick_kind(sups, "parede", a.parede), pick_kind(sups, "teto", a.teto)
    T = c.tile
    nx, ny = a.largura, a.fundo
    ft = load_tile(c, floor) if floor else None
    wt = load_tile(c, wall) if wall else None
    tt = load_tile(c, top) if top else None
    if ft is None and wt is None:
        raise SystemExit("nenhum tile de chão nem de parede extraído ainda")

    def variants(sup):
        out = []
        for vid, v in sup["variantes"].items():
            t = load_tile(c, sup, vid)
            if t is not None:
                out.append((vid, v, t))
        return out

    tw = ft.shape[1] if ft is not None else T
    topo = a.topo or max(4, T // 5)
    tilt = float(c.sheet.get("camera_inclinada") or 0) if not a.plano else 0.0
    fs = np.sin(np.radians(tilt)) if tilt else 1.0
    ws = np.cos(np.radians(tilt)) if tilt else 1.0
    # chão
    floor_img = None
    if ft is not None:
        fh, fw = ft.shape[:2]
        floor_img = tiled(ft, nx, ny)
        small = [(vid, t) for vid, v, t in variants(floor) if v["largura"] == 1]
        if small and not a.sem_variacoes:
            for yy in range(ny):
                for xx in range(nx):
                    if rng.random() < a.peso_variacao:
                        vid, t = small[rng.integers(len(small))]
                        floor_img[yy * fh:(yy + 1) * fh, xx * fw:(xx + 1) * fw] = t
    # parede do fundo
    wall_img = None
    used_pieces = []
    if wt is not None:
        wwid = wt.shape[1]
        wall_img = tiled(wt, nx, 1)
        vs = variants(wall) if not a.sem_variacoes else []
        pieces = [(vid, t) for vid, v, t in vs if v["largura"] > 1 or v["furo"]]
        smallw = [(vid, t) for vid, v, t in vs if not (v["largura"] > 1 or v["furo"])]
        x = 1
        covered = set()
        for vid, t in pieces:
            n = t.shape[1] // wwid
            if x + n > nx - 1:
                break
            area = wall_img[:, x * wwid:(x + n) * wwid]
            hole = t[..., 3] == 0
            area[~hole] = t[~hole]
            area[hole] = (12, 12, 16, 255)
            used_pieces.append(vid)
            covered.update(range(x, x + n))
            x += n + 1
        free = [xx for xx in range(nx) if xx not in covered]
        if smallw and free and not a.sem_variacoes:
            # pelo menos uma de cada variação pequena, se couber, e o resto pelo sorteio
            rng.shuffle(free)
            for (vid, t), xx in zip(smallw, free):
                wall_img[:, xx * wwid:(xx + 1) * wwid] = t
                covered.add(xx)
        for xx in range(nx):
            if smallw and rng.random() < a.peso_variacao and xx not in covered:
                vid, t = smallw[rng.integers(len(smallw))]
                wall_img[:, xx * wwid:(xx + 1) * wwid] = t
    fimg = squash(floor_img, fs) if floor_img is not None else None
    wimg = squash(wall_img, ws) if wall_img is not None else None
    W = nx * tw + 2 * topo
    Hh = topo + (wimg.shape[0] if wimg is not None else 0) + (fimg.shape[0] if fimg is not None else 0) + topo
    canvas = np.zeros((Hh, W, 4), np.uint8)
    canvas[..., 3] = 255
    canvas[..., :3] = (7, 8, 12)
    if tt is not None:
        canvas[:] = tiled(tt, W // tt.shape[1] + 1, Hh // tt.shape[0] + 1)[:Hh, :W]
    y = topo
    if wimg is not None:
        paste(canvas, wimg, topo, y)
        y += wimg.shape[0]
    floor_y = y
    if fimg is not None:
        paste(canvas, fimg, topo, y)
    if a.boneco:
        spr = load_sprite(a.boneco, a.meta)
        fy = floor_y + (fimg.shape[0] if fimg is not None else 0) // 2
        paste(canvas, spr, topo + (nx * tw) // 2 - spr.shape[1] // 2, fy - spr.shape[0])
    out = c.p("out", "montagem.png")
    save_scaled(canvas, out, a.zoom)
    print(f"cômodo de prova {nx}x{ny} tiles" + (f", câmera inclinada {tilt:.0f}° (chão x{fs:.2f}, parede x{ws:.2f})" if tilt else "")
          + (f"; peças na parede: {', '.join(used_pieces)}" if used_pieces else "") + f": {out}")


# ---------------------------------------------------------------- exportar
def cmd_exportar(a):
    """Um atlas com todos os tiles (uma linha por superfície: o tile e as variações) e um JSON com o retângulo de cada um,
    para o TileSet do Godot (2D) ou para conferir; as texturas soltas, para paredes e chão 3D, já estão em tiles/."""
    c = Conjunto(a.set)
    sups = c.surfaces()
    rows = []
    for sid, sup in sups.items():
        t = load_tile(c, sup)
        if t is None:
            print(f"{sid}: sem tile ainda, fica de fora")
            continue
        row = [(sid, t)]
        for vid in sup["variantes"]:
            v = load_tile(c, sup, vid)
            if v is not None:
                row.append((f"{sid}_{vid}", v))
        rows.append(row)
    if not rows:
        raise SystemExit("nenhum tile extraído")
    gap = a.espaco
    W = max(sum(t.shape[1] for _, t in r) + gap * (len(r) - 1) for r in rows)
    Hh = sum(max(t.shape[0] for _, t in r) for r in rows) + gap * (len(rows) - 1)
    atlas = np.zeros((Hh, W, 4), np.uint8)
    rects = {}
    y = 0
    for r in rows:
        x = 0
        for name, t in r:
            atlas[y:y + t.shape[0], x:x + t.shape[1]] = t
            rects[name] = {"x": x, "y": y, "w": int(t.shape[1]), "h": int(t.shape[0]), "arquivo": f"tiles/{name}.png"}
            x += t.shape[1] + gap
        y += max(t.shape[0] for _, t in r) + gap
    name = c.sheet.get("name") or os.path.basename(c.dir)
    os.makedirs(c.p("export"), exist_ok=True)
    ap = c.p("export", f"{name}_atlas.png")
    Image.fromarray(atlas).save(ap)
    for sid, sup in sups.items():
        if sup.get("liso"):
            Image.fromarray(load_tile(c, sup)).save(c.tile_path(sid))
    json.dump({"tile": c.tile, "atlas": os.path.basename(ap), "tiles": rects}, open(c.p("export", f"{name}_atlas.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"atlas {W}x{Hh}: {ap} ({len(rects)} tiles; retângulos em {name}_atlas.json)")
    print(f"texturas soltas: {c.p('tiles')}")


# ---------------------------------------------------------------- status
def cmd_status(a):
    c = Conjunto(a.set)
    sups = c.surfaces()
    print("estilo do projeto:", c.style["_path"] if c.style else "nenhum")
    print(f"vista {c.view}, tile {c.tile} px, luz {c.sheet.get('luz', 'motor')}"
          + (f", câmera inclinada {c.sheet['camera_inclinada']}°" if c.sheet.get("camera_inclinada") else ""))
    print("paleta:", f"{len(c.sheet['palette_hex'])} cores" if c.sheet.get("palette_hex") else "falta (cena.py palette depois das amostras aprovadas)")
    plan = update_plan(c, quiet=True)
    for sid, sup in sups.items():
        t = load_tile(c, sup)
        state = "lisa" if sup.get("liso") else ("tile ok" if t is not None else "tile falta")
        vs = [vid for vid in sup["variantes"] if load_tile(c, sup, vid) is not None]
        print(f"{sid} ({sup['tipo']}, {sup['w']}x{sup['h']}): {state}"
              + (f"; variações {len(vs)} de {len(sup['variantes'])}" if sup["variantes"] else ""))
    for gen in plan["gens"]:
        raw = "imagem ok" if os.path.exists(c.raw(gen["id"])) else "imagem falta"
        print(f"  {gen['id']}: {raw} ({describe(gen)})")
    AC.mostra(c.p("ficha.json"))


# ---------------------------------------------------------------- main
def snap_args(p):
    p.add_argument("--cores", type=int, default=16, help="quantas cores o snapper usa (padrão 16)")
    p.add_argument("--escuros", choices=["nenhuma", "media", "forte"], default="media",
                   help="prioridade dos pixels escuros no voto do snapper (padrão media)")
    p.add_argument("--sem-snap", action="store_true", help="lê a imagem como veio, sem o snapper")
    p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, gen=False):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--set", required=True, help="pasta do conjunto de cenário, com ficha.json")
        if gen:
            p.add_argument("--gen", required=True, help="o id da geração (veja plan): a superfície, <sup>_v1, <sup>_e1")
        return p

    sub.add_parser("doctor", help="confere Python, pillow, numpy e as imagens de acabamento; primeiro passo numa sessão nova")
    ES.add_command(sub, ES.cmd_style)
    p = add("new", cmd_new)
    p.add_argument("--view", choices=VIEWS, help="padrão: a do estilo do projeto")
    p.add_argument("--tile", type=int, help="pixels do jogo por tile (padrão: o do estilo, ou 32)")
    p = add("plan", cmd_plan)
    p.add_argument("--redo", action="append", help="refaz esta geração mesmo já gerada (a imagem vira <id>_tentativa<N>.png)")
    p.add_argument("--plain", action="store_true", help="caixa lisa, sem o xadrez (se o site desenhar o xadrez)")
    p.add_argument("--checker", action="store_true", help="volta à caixa com xadrez")
    add("prompt", cmd_prompt, gen=True)
    for name, fn in (("check", cmd_check_cmd), ("extract", cmd_extract)):
        p = add(name, fn, gen=True)
        p.add_argument("--image", help="padrão: raw/<gen>.png")
        p.add_argument("--no-palette", action="store_true", help="não leva as cores à paleta")
        p.add_argument("--escala", choices=ESCALAS, default="auto",
                       help="auto: para se o pixel do desenho for fino demais; desenho: lê no pixel dele, com o tile maior;"
                            " 1: força a grade da carta, com borrão")
        snap_args(p)
        if name == "check":
            p.add_argument("--extract", action="store_true", help="se a conferência passar, já extrai")
            AC.opcao(p)
            MC.opcoes(p)
    p = add("emenda", cmd_emenda)
    p.add_argument("--sup", required=True, help="a superfície cuja junta aparece")
    p = add("volta", cmd_volta, gen=True)
    p.add_argument("--to", type=int, help="o número da imagem guardada; sem --to, lista")
    p = add("pick", cmd_pick, gen=True)
    p.add_argument("--item", action="append", help="a variação a trocar (repita para mais de uma)")
    p.add_argument("--from", dest="from_", help="a tentativa: número (2), atual, arquivo em raw/ ou caminho; sem --from, lista")
    p.add_argument("--no-palette", action="store_true")
    p.add_argument("--escala", choices=ESCALAS, default="auto")
    snap_args(p)
    p = add("carimbo", cmd_carimbo)
    p.add_argument("--sup", required=True)
    p.add_argument("--variacao", help="numa variação em vez do tile")
    p.add_argument("--de", required=True, help="x,y,largura,altura do retângulo limpo, em pixels do tile")
    p.add_argument("--em", required=True, action="append", help="x,y de cada lugar para onde copiar (repita)")
    p.add_argument("--limpar", help="cor (#RRGGBB) para apagar antes o motivo torto em volta de cada lugar")
    p.add_argument("--margem", type=int, default=1, help="px apagados em volta de cada lugar com --limpar (padrão 1)")
    p = add("palette", cmd_palette)
    p.add_argument("--image", help="tirar de outra imagem em vez dos tiles")
    p.add_argument("--colors", type=int, default=AUTO_COLORS)
    p.add_argument("--add", action="store_true", help="soma as cores às da ficha")
    p.add_argument("--own", action="store_true", help="não junta com a paleta do projeto")
    p = add("bordas", cmd_bordas)
    p.add_argument("--sup", required=True)
    p.add_argument("--cor", help="cor da borda (padrão: a do contorno)")
    p.add_argument("--luz", help="cor de uma linha clara logo dentro da borda (opcional)")
    p.add_argument("--largura", type=int, default=2, help="largura da borda em px (padrão 2)")
    p = add("montar", cmd_montar)
    p.add_argument("--chao"); p.add_argument("--parede"); p.add_argument("--teto")
    p.add_argument("--largura", type=int, default=7, help="tiles de largura (padrão 7)")
    p.add_argument("--fundo", type=int, default=4, help="tiles de chão de profundidade (padrão 4)")
    p.add_argument("--topo", type=int, help="espessura do topo das paredes em px (padrão tile/5)")
    p.add_argument("--boneco", help="um sprite ou uma folha da nb3-humanoid (usa o primeiro quadro pelo .meta.json)")
    p.add_argument("--meta", help="o .meta.json da folha, se não estiver ao lado")
    p.add_argument("--sem-variacoes", action="store_true")
    p.add_argument("--peso-variacao", type=float, default=0.3, help="chance de cada tile sair como variação (padrão 0.3)")
    p.add_argument("--plano", action="store_true", help="ignora camera_inclinada (vista plana)")
    p.add_argument("--semente", type=int, default=7)
    p.add_argument("--zoom", type=int, default=3)
    p = add("exportar", cmd_exportar)
    p.add_argument("--espaco", type=int, default=0, help="pixels entre os tiles no atlas (padrão 0)")
    add("status", cmd_status)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
