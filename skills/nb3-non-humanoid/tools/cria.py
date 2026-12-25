"""Ferramentas da skill nb3-non-humanoid: criaturas não humanoides em pixel art no site grátis do Gemini (Nano Banana).

Uma criatura mora numa pasta (pixel_criaturas/<nome>/) com ficha.json, plan.json, cards/, raw/, refs/, strips/ e out/.
Primeiro sai o ref1 (a criatura parada, de cada lado); depois cada ciclo (parado, mover, atacar, dano, morte) sai
numa imagem por direção, ou numa só para as três direções quando a criatura é pequena. Cada quadro tem uma caixa
cinza do tamanho do quadro do jogo com o boneco cinza da pose dentro (tools/rig.py: os prontos em cards/bonecos, feitos por tools/quad3d.py, ou os desenhados pelo rig). O estilo do projeto
(pixel_estilo.json) dá a vista, a paleta, a luz e o contorno, iguais aos das skills nb3.

    python cria.py doctor                                       (confere o ambiente; primeiro passo numa sessão nova)
    python cria.py style    --from pixel_criaturas/x            (mostra o estilo do projeto; --new cria)
    python cria.py bodies                                       (corpos, tamanhos, ciclos)
    python cria.py new      --dir pixel_criaturas/x --body flutuante [--size grande|64x64] [--view topdown4]
    python cria.py plan     --dir pixel_criaturas/x [--redo idle_S] [--cards]
    python cria.py prompt   --dir pixel_criaturas/x --gen ref1
    python cria.py check    --dir pixel_criaturas/x --gen ref1 --extract     (confere e, se passar, já extrai)
    python cria.py approve  --dir pixel_criaturas/x [--aprovada]             (a folha final; o sim libera a animação)
    python cria.py movimento --dir pixel_criaturas/x --cycle run [--aprovado]   (o GIF dos 8 manequins vestidos; o sim libera a metade 1)
    python cria.py check    --dir pixel_criaturas/x --gen run_E_h0 --corrigir [--oque '...']   (o pedido de correção para a mesma conversa)
    python cria.py extract  --dir pixel_criaturas/x --gen idle_S [--escala desenho|1]   (pixel fino: para sem gravar, sem --escala)
    python cria.py palette  --dir pixel_criaturas/x
    python cria.py volta    --dir pixel_criaturas/x --gen idle_S --to 1   (a imagem de antes volta ao lugar; a de agora fica guardada)
    python cria.py frame    --dir pixel_criaturas/x --gen move_S --copy 2 --to 4   (quadro 4 vira a cópia do 2)
    python cria.py sheet    --dir pixel_criaturas/x [--cycle idle]
    python cria.py status   --dir pixel_criaturas/x
"""

import argparse
import json
import os
import re
import sys


def _doctor():
    """cria.py doctor: roda antes de importar numpy e pillow, para mostrar o que falta mesmo sem eles."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def style_images():
        from PIL import Image
        folder = os.path.join(os.path.dirname(here), "cards", "style")
        want = ("chibi_32", "cozy_48", "studio_64", "lado")
        gone = [w for w in want if not os.path.exists(os.path.join(folder, f"{w}.png"))]
        if gone:
            return False, "faltam " + ", ".join(f"{w}.png" for w in gone), "baixe a skill de novo"
        for w in want:
            with Image.open(os.path.join(folder, f"{w}.png")) as im:
                im.verify()
        ex = sorted(f for f in os.listdir(os.path.join(folder, "criaturas")) if f.endswith(".png")) \
            if os.path.isdir(os.path.join(folder, "criaturas")) else []
        for f in ex:     # as folhas de 4 poses aprovadas no site (a Imagem 1 do ref1 dos voadores)
            with Image.open(os.path.join(folder, "criaturas", f)) as im:
                im.verify()
        tail = f"; {len(ex)} folhas de criatura em cards/style/criaturas" if ex else ""
        extra = os.path.join(folder, "criatura_poses.png")   # a folha de acabamento no pixel do desenho (opcional)
        if os.path.exists(extra):
            with Image.open(extra) as im:
                im.verify()
            return True, f"{len(want) + 1} em cards/style (com criatura_poses.png){tail}", ""
        return True, f"{len(want)} em cards/style{tail}", ""

    def sets():
        import rig
        extra = ["flutuante_chao"] + [f"{b}_{t}" for b, ts in rig.TIPOS.items() for t in ts[1:]]
        have = [b for b in list(rig.BODIES) + extra if rig.has_set(b)]
        for b in have:
            rig.load_set(b)
        rest = [b for b in rig.BODIES if b not in have]   # sem conjunto: desenhados pelo rig
        return True, ((", ".join(have) or "nenhum")
                      + (f"; desenhados por código: {', '.join(rest)}" if rest else "")), ""

    def tools():
        import aceite  # noqa: F401
        import mesmo_chat  # noqa: F401
        import pele  # noqa: F401
        import previa  # noqa: F401
        import grade  # noqa: F401
        import layout  # noqa: F401
        import palette  # noqa: F401
        import prompts  # noqa: F401
        import snap  # noqa: F401
        import rig
        n = 0
        for body in rig.BODIES:
            w, h = rig.BODIES[body]["tamanhos"]["medio"]
            for cyc in [c for c in rig.CYCLE_ORDER if c in rig.POSES[body]]:   # o correr só onde existe
                for d in "SEN":
                    for p, _ in rig.frames(body, cyc):
                        if not (rig.draw(body, d, w, h, p) > 0).any():
                            return False, f"boneco vazio: {body} {cyc} {d}", "baixe a skill de novo"
                        n += 1
        return True, f"grade, layout, palette, prompts, snap, rig ({n} bonecos)", ""

    doctor.run("nb3-non-humanoid", [("imagens de acabamento", style_images), ("ferramentas e bonecos", tools),
                                     ("bonecos prontos (cards/bonecos)", sets),
                                     ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aceite as AC  # noqa: E402
import estilo as ES  # noqa: E402
import grade as G  # noqa: E402
import layout as L  # noqa: E402
import mesmo_chat as MC  # noqa: E402
import palette as PAL  # noqa: E402
import pele as PE  # noqa: E402
import previa as PV  # noqa: E402
import prompts as P  # noqa: E402
import rig as R  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEW_DIRS = {"topdown4": ["S", "E", "N"], "side2": ["R"]}
SHEET_ROWS = {"topdown4": ["S", "E", "N", "W"], "side2": ["R", "L"]}
MIRROR = {"W": "E", "L": "R"}
DIR_NAME = {"S": "frente", "E": "direita", "N": "costas", "W": "esquerda", "R": "direita", "L": "esquerda", "SE": "diagonal"}
# a folha de poses do top-down: 1 diagonal, 2 frente, 3 costas, 4 lado, numa grade 2x2 igual à dos ciclos
POSE_ORDER = {"topdown4": ["SE", "S", "N", "E"], "side2": ["R"]}
OUTLINE = (34, 30, 38, 255)
REQUIRED = ("what",)
GROUP_MAX = 12          # caixas numa imagem só, com as três direções juntas
FINE_MAX = 20           # % do miolo com detalhe menor que o pixel lido acima do qual avisa
ESCALAS = ("auto", "desenho", "1")


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()


class Creature:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: cria.py new --dir {path} --body <corpo>")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        s = self.sheet
        self.name = s.get("name") or os.path.basename(self.dir)
        self.style = ES.find_and_load(self.dir, s.get("style"))
        self.body = s.get("body")
        R.use_frames(s.get("quadros", 4))   # 8 quadros por ciclo, como a nb3-humanoid; fichas antigas sem a chave: 4
        R.use_tipo(s.get("tipo"))           # o tipo de boneco (quadrúpede: cao, gato, porco, raposa; voador: morcego, passaro, gaviao)
        if self.body not in R.BODIES:
            raise SystemExit(f"body '{self.body}' não existe: {', '.join(R.BODIES)}")
        self.view = s.get("view") or (self.style or {}).get("view") or "topdown4"
        if self.view not in VIEW_DIRS:
            raise SystemExit(f"vista '{self.view}' não tem bonecos nesta skill (só topdown4 e side2); o iso8 fica de fora")
        self.sheet["view"] = self.view
        self.w, self.h = (int(v) for v in s.get("size") or R.BODIES[self.body]["tamanhos"]["medio"])
        self.areas = {}
        self.apoio = s.get("apoio") or R.BODIES[self.body]["apoio"]
        self.sheet["apoio"] = self.apoio
        self.cycles = s.get("cycles") or R.default_cycles(self.body, self.apoio)
        bad = [c for c in self.cycles if c not in R.CYCLES]
        if bad:
            raise SystemExit(f"ciclo que não existe: {', '.join(bad)} (há {', '.join(R.CYCLES)})")
        self.dirs = VIEW_DIRS[self.view]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def palette(self):
        own = self.sheet.get("palette_hex")
        return (own, "da ficha") if own else (None, None)

    def outline(self):
        return ES.outline_rgba(self.style, (0, 0, 0, 255) if self.view == "side2" else OUTLINE, self.sheet.get("palette_hex"))

    def save_sheet(self):
        data = {k: v for k, v in self.sheet.items() if not k.startswith("_")}
        json.dump(data, open(self.p("ficha.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def load_plan(self):
        fp = self.p("plan.json")
        return json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"gens": []}

    def save_plan(self, plan):
        json.dump(plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def poses(self, gen):
        if gen["type"] == "ref1":
            return [dict(R.frames(self.body, "idle")[0][0], _cyc="pose", _k=0)]
        return [p for p, _ in R.frames(self.body, gen["cycle"])]

    # ---- os manequins com a criatura aprovada
    def pele(self):
        """A pele da folha aprovada (tools/pele.py), ou None quando não dá para vestir: folha não aprovada, antiga ou corpo sem boneco por código."""
        if not hasattr(self, "_pele"):
            self._pele = None
            ref = next((g for g in self.load_plan()["gens"] if g["id"] == "ref1"), None)
            pronta = ref and ref.get("extracted") and os.path.exists(self.raw("ref1")) and (self.sheet.get("folha_aprovada") or self.started())
            if pronta and R.has_set(R.set_name(self.body, self.apoio)):
                rs, _ = read_scaled(self, ref, self.raw("ref1"))
                if all(x["n"] for x in rs) and {x["box"]["dir"] for x in rs} >= set(self.dirs):
                    self._pele = PE.Pele(self.body, self.apoio, {x["box"]["dir"]: finish(place(self, x)[0], self.outline(), None)[0] for x in rs},
                                         self.w, self.h)
        return self._pele

    def vestido(self, gen):
        return bool(gen.get("vestido")) and self.pele() is not None

    def padrao(self, gen):
        """O boneco desta geração é o padrão (cinza, em xadrez): dá só a pose, e a aparência toda vem da folha."""
        return gen.get("boneco") == "padrao"

    def codigos(self, gen, b, params):
        """O manequim vestido de uma caixa, em números de pele.py."""
        return self.pele().quadro(b["dir"], params)

    def man(self, gen, b, params):
        """A silhueta que se espera em cada caixa: a da criatura aprovada naquela pose ou, sem ela, a do boneco."""
        return (self.codigos(gen, b, params) if self.vestido(gen) else L.mannequin(self.body, b, params, self.apoio)) > 0

    def carta(self, gen):
        """Desenha a carta da geração, com o boneco padrão, cinza e em xadrez, ou com o manequim vestido de uma geração pedida antes."""
        path = self.p("cards", f"{gen['id']}.png")
        veste = None
        if self.vestido(gen) and not self.padrao(gen):
            def veste(b, params, X, Y):
                c = self.codigos(gen, b, params)
                return self.pele().pinta(c, X, Y), c > 0
        return L.draw_card(gen, self.body, self.apoio, self.poses(gen), path, veste)

    def check_sheet(self):
        missing = [k for k in REQUIRED if not str(self.sheet.get(k, "")).strip()]
        if missing:
            raise SystemExit("a ficha não tem: " + ", ".join(missing) + " (veja PROMPTS.md)")

    def look_image(self, gen=None):
        """A Imagem 1 do ref1: a imagem de visual da ficha, a âncora do estilo, a folha de acabamento de criatura (no
        mesmo pixel das cartas) ou a imagem de acabamento do tamanho.
        Devolve (caminho, legenda, tipo)."""
        p, why = self._look_image(gen)
        return p, why, ("poses" if why.startswith("a folha de acabamento") else "look")

    # Folhas de 4 poses aprovadas no site (cards/style/criaturas/<conjunto>.png), no mesmo recorte e grade das cartas.
    # Nos voadores pequenos o site só desenhou do tamanho do boneco com a folha de outra ave como Imagem 1 (com a
    # menina ele desenhava a ave 2 vezes maior, 21/12): o voador usa a de outra ave.
    EXEMPLOS = {"voador": {None: "voador_gaviao", "morcego": "voador_gaviao", "passaro": "voador_gaviao",
                           "gaviao": "voador_passaro"}}

    # Nos outros corpos, a folha de outro bicho do mesmo corpo; onde só há um conjunto, a dele mesmo. Só quando a
    # grade da carta é a mesma da folha, para o pixel bater.
    REFERENCIA = {"quadrupede": {None: "quadrupede_raposa", "cao": "quadrupede_raposa", "gato": "quadrupede_cao",
                                 "porco": "quadrupede_cao", "raposa": "quadrupede_cao"},
                  "patas": {None: "patas"}, "flutuante": {None: "fantasma", "fantasma": "fantasma", "grande": "fantasma_grande"}}

    def set_name(self):
        """O conjunto de bonecos desta criatura, que dá nome à folha de exemplo dela em cards/style/criaturas/."""
        tipo = self.sheet.get("tipo")
        if self.body == "flutuante":
            return "fantasma_grande" if tipo == "grande" else "slime" if self.apoio == "chao" else "fantasma"
        if self.body == "patas":
            return "patas"
        return f"{self.body}_{tipo or R.TIPOS[self.body][0]}"

    @staticmethod
    def sheet_path(name):
        p = os.path.join(SKILL, "cards", "style", "criaturas", f"{name}.png")
        return p if os.path.exists(p) else None

    def example_sheet(self, gen=None):
        tipo = self.sheet.get("tipo")
        name = self.EXEMPLOS.get(self.body, {}).get(tipo)
        if not name and gen is not None:
            name = "slime" if self.body == "flutuante" and self.apoio == "chao" and tipo != "grande" else \
                self.REFERENCIA.get(self.body, {}).get(tipo)
            grid = [160, 90] if name == "fantasma_grande" else [256, 144]
            if list(gen.get("grid", [])) != grid:
                return None
        return self.sheet_path(name) if name else None

    # ---- a folha de poses final, de onde parte toda animação
    def final_sheet(self):
        return self.p("entrega", "folha_4_poses.png")

    def sheet_sides(self):
        """As direções da folha aprovada, da esquerda para a direita, ou None quando ela não é uma fileira de lados
        (de lado há uma figura só; uma folha antiga em 2x2 segue com o recorte)."""
        ref = next((g for g in self.load_plan()["gens"] if g["id"] == "ref1"), None)
        if not ref or (len({b["row"] for b in ref["boxes"]}) != 1 and not ref.get("recorte")) or len(ref["boxes"]) not in (3, 4):
            return None
        return [b["dir"] for b in sorted(ref["boxes"], key=lambda b: (b["row"], b["x"]))]

    def started(self):
        """A criatura já tem algum ciclo gerado: a folha dela foi aprovada antes de existir a trava."""
        return any(g["type"] == "cycle" and (g.get("extracted") or os.path.exists(self.raw(g["id"])))
                   for g in self.load_plan()["gens"])

    def _look_image(self, gen=None):
        look = self.sheet.get("look")
        if look:
            pth = look if os.path.isabs(look) else os.path.normpath(os.path.join(self.dir, look))
            if not os.path.exists(pth):
                raise SystemExit(f"a ficha aponta um look que não existe: {pth}")
            return pth, "o visual do projeto (look da ficha)"
        if self.style and self.style.get("anchor"):
            return ES.anchor_path(self.style), "a imagem âncora do projeto"
        ex = self.example_sheet(gen)
        if gen is not None and self.view != "side2" and ex:
            return ex, "a folha de acabamento de outra criatura do mesmo corpo (aprovada no site, nas 4 poses)"
        sheet = os.path.join(SKILL, "cards", "style", "criatura_poses.png")
        if gen is not None and self.view != "side2" and os.path.exists(sheet):
            return sheet, "a folha de acabamento (outra criatura nas 4 poses, como o site desenhou)"
        if self.view == "side2":
            arch = "lado"
        else:
            arch = (self.style or {}).get("arch") or ("chibi_32" if max(self.w, self.h) <= 32 else
                                                       "cozy_48" if max(self.w, self.h) <= 48 else "studio_64")
            if arch == "side_chibi_64" or not os.path.exists(os.path.join(SKILL, "cards", "style", f"{arch}.png")):
                arch = "studio_64"
        return os.path.join(SKILL, "cards", "style", f"{arch}.png"), "a imagem de acabamento (" + ("um personagem de perfil" if arch == "lado" else arch) + ")"


# ---------------------------------------------------------------- new / bodies
def parse_size(body, s):
    if not s:
        return list(R.BODIES[body]["tamanhos"]["medio"])
    if s in R.BODIES[body]["tamanhos"]:
        return list(R.BODIES[body]["tamanhos"][s])
    m = re.fullmatch(r"(\d+)x(\d+)", s)
    if not m:
        raise SystemExit(f"--size é {', '.join(R.BODIES[body]['tamanhos'])} ou LxA em pixels (ex.: 48x40)")
    w, h = int(m.group(1)), int(m.group(2))
    if not (16 <= w <= 128 and 16 <= h <= 128):
        raise SystemExit("o quadro vai de 16 a 128 px de cada lado")
    return [w, h]


def cmd_bodies(a):
    print("corpos (body) e tamanhos do quadro (size, em pixels do jogo):")
    for k, b in R.BODIES.items():
        sizes = ", ".join(f"{n} {w}x{h}" for n, (w, h) in b["tamanhos"].items())
        print(f"  {k:<11} {b['nome']}; apoio {b['apoio']}; {sizes}")
    R.use_frames(8)                                     # as criaturas novas
    print("ciclos (cycles), na ordem de geração:")
    for c in [x for x in R.CYCLE_ORDER if x in R.CYCLES]:
        n = {len(R.frames(b, c)) for b in R.BODIES if c in R.POSES[b]}
        cy = R.CYCLES[c]
        print(f"  {c:<7} {cy['nome']}: {'/'.join(map(str, sorted(n)))} quadros, {cy['ms']} ms, {'repete' if cy['loop'] else 'uma vez'}")
    print("vistas: topdown4 (gera frente S, direita E e costas N; a esquerda W é o espelho de E) e side2 (gera R; L é o espelho)")


def cmd_new(a):
    folder = os.path.abspath(a.dir)
    fp = os.path.join(folder, "ficha.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    if a.body not in R.BODIES:
        raise SystemExit(f"--body é um de: {', '.join(R.BODIES)}")
    if a.tipo and a.tipo not in R.TIPOS.get(a.body, ()):
        raise SystemExit(f"--tipo de {a.body}: " + (", ".join(R.TIPOS[a.body]) if a.body in R.TIPOS else "este corpo não tem tipos"))
    if a.tipo == "grande" and not a.size:     # o fantasma grande tem o tamanho de um humanoide da nb3-humanoid
        a.size = "40x64"
    if not a.size and a.body != "flutuante":
        # quadrúpedes, aves e bichos de patas: o quadro em que o boneco por código cabe em escala 1, para a carta
        # levar o desenho pixel por pixel (reduzido, ele perde o contorno, as orelhas e as pernas)
        R.use_tipo(a.tipo)
        ns = R.native_size(a.body, R.BODIES[a.body]["apoio"])
        if ns:
            a.size = f"{ns[0]}x{ns[1]}"
    for sub in ("cards", "raw", "refs", "strips", "out"):
        os.makedirs(os.path.join(folder, sub), exist_ok=True)
    style = ES.find_and_load(folder)
    view = a.view or (style or {}).get("view") or "topdown4"
    if view not in VIEW_DIRS:
        raise SystemExit(f"vista '{view}' não tem bonecos nesta skill (só topdown4 e side2); use --view")
    sheet = {
        "name": os.path.basename(folder),
        "body": a.body,
        "size": parse_size(a.body, a.size),
        "view": view,
        "apoio": R.BODIES[a.body]["apoio"],
        "what": "",
        "front": "",
        "side": "",
        "back": "",
        "colors": "",
        "cycles": (R.use_frames(8), [c for c in R.CYCLE_ORDER if c in R.POSES[a.body]] if a.tipo == "grande"
                   else R.default_cycles(a.body, R.BODIES[a.body]["apoio"]))[1],   # o fantasma grande anda e corre
        "quadros": 8,
        **({"tipo": a.tipo} if a.tipo else {}),
    }
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("criado:", fp)
    print(f"corpo {a.body}, quadro {sheet['size'][0]}x{sheet['size'][1]}, vista {view}, apoio {sheet['apoio']}")
    print("ciclos: " + ", ".join(R.CYCLES[x]["nome"] for x in sheet["cycles"]))
    if "move" not in sheet["cycles"]:
        print("sem mover: flutua no ar e desliza, então o jogo move a animação de parado (o meta dela diz isso);"
              " para gerar o mover mesmo assim, ponha \"move\" em cycles na ficha")
    if view != "side2":
        c = Creature(folder)
        ref = c.sheet_path(c.set_name())
        if ref:
            print(f"REFERÊNCIA (outra criatura pronta deste corpo, nas 4 poses; mostre ao usuário antes de desenhar a dele): {ref}")
    if style:
        print(f"estilo: {style['_path']} (tile {style.get('tile') or '?'} px)")
    else:
        print("sem estilo do projeto (cria.py style --new <pasta do jogo>), segue com os padrões")
    print("preencha 'what' (obrigatório) e, se quiser, 'front', 'side', 'back' e 'colors' (PROMPTS.md); depois: cria.py plan")


# ---------------------------------------------------------------- plano
def ref_gen(c, cycle_gens):
    """O ref1: a folha de poses parada. No top-down, 4 caixas lado a lado (diagonal, frente, costas, lado), numa imagem
    só, como as metades da nb3-humanoid: na grade mais grossa em que as 4 cabem no tamanho do quadro; se não cabem, as
    caixas diminuem (mesma proporção) até caberem na grade 16:9 de 5,25 px por bloco. De lado, uma caixa só."""
    w, h = c.w, c.h
    order = POSE_ORDER[c.view]
    recorte = recorte_of(c)
    if len(order) == 4 and recorte:
        got = L.plan_quarters(4, w, h, c.apoio, c.body)
        if got:
            aspect, grid, pos = got
        else:                                           # uma criatura grande: 2 em cima e 2 embaixo; se nem assim cabe, um pouco menor
            for k in range(50, 14, -1):
                w, h = c.w * k // 50, c.h * k // 50
                area = area_parada(c, w, h)
                grande = L.plan_partes(area, [(1, 4), (2, 2)], L.FOLHA_GRIDS, 3)
                if grande:
                    break
            aspect, grid, filas, cols = grande
            pos = L.vagas(4, area, grid, filas, cols, 3)
    elif len(order) == 4:
        got = L.plan_boxes(1, 4, w, h, False)
        if got and got[3] == [4]:
            aspect, grid, pos, _ = got
        else:
            aspect, grid = "16:9", (256, 144)
            room = (grid[0] - 2 * L.MARGIN - 3 * L.GAP) // 4
            k = min(room / w, (grid[1] - 2 * L.MARGIN) / h)
            w, h = int(w * k), int(h * k)
            pos = L._rows_fit([4], w, h, grid)
    elif recorte:                                       # de lado: um boneco só, no meio da imagem, no mesmo bloco da animação
        got = L.plan_quarters(1, w, h, c.apoio, c.body)
        if got:
            aspect, grid, pos = got
        else:
            area = area_parada(c, w, h)
            aspect, grid, _, _ = L.plan_partes(area, [(1, 1)])
            pos = L.vagas(1, area, grid, 1, 1)
    else:
        aspect, grid, pos, _ = L.plan_boxes(1, 1, w, h, False)
    boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": 0, "row": row} for (x, y, row), d in zip(pos, order)]
    g = {"id": "ref1", "type": "ref1", "dirs": list(order), "aspect": aspect, "grid": list(grid), "boxes": boxes,
         "layout": "poses4" if len(order) == 4 else "um"}
    if recorte:
        g["recorte"] = True
    return g


def recorte_of(c):
    """O corpo tem bonecos gerados no Gemini nos tons da nb3-humanoid: as gerações novas seguem o recorte dela (sem
    caixa, cada quadro no seu quarto da largura, os pés na mesma linha)."""
    return R.palette_of(c.body) is R.HUMANO


SAME = re.compile(r"\(the same as Frame (\d+)\)")


def same_as(body, cycle, k):
    """O quadro que este repete (pela frase "(the same as Frame N)"), ou None: esse não é gerado, é copiado."""
    m = SAME.search(R.POSES[body][cycle][k][1])
    return int(m.group(1)) - 1 if m else None


def area_do_ciclo(c, cyc):
    """A área que a criatura ocupa dentro do quadro no ciclo inteiro, em todas as direções: (x0, y0, x1, y1), com o contorno."""
    chave = (cyc, c.w, c.h)
    if chave not in c.areas:
        m = np.zeros((c.h, c.w), bool)
        p = c.pele() if os.path.exists(c.p("plan.json")) else None
        for d in c.dirs:
            for params, _ in R.frames(c.body, cyc):
                m |= L.mannequin(c.body, {"dir": d, "w": c.w, "h": c.h}, params, c.apoio) > 0
                if p:
                    m |= p.quadro(d, params) > 0
        ys, xs = np.nonzero(m)
        c.areas[chave] = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return c.areas[chave]


def area_parada(c, w, h):
    """A área da criatura parada dentro do quadro, nos lados da folha de poses, com o quadro em w x h."""
    m = np.zeros((h, w), bool)
    for d in POSE_ORDER[c.view]:
        m |= L.mannequin(c.body, {"dir": d, "w": w, "h": h}, R.frames(c.body, "idle")[0][0], c.apoio) > 0
    ys, xs = np.nonzero(m)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def build_gens(c):
    """As gerações dos ciclos: numa criatura pequena, as três direções numa imagem (uma fileira por direção); senão
    uma direção por imagem, com os 8 quadros em 2 fileiras de 4. Quando os 8 não cabem, ou quando uma metade já tem
    imagem, sai em metades de 4 lado a lado (_h0, _h1), como na nb3-humanoid; um quadro que só repete outro (a frase diz "the same as Frame N") não é
    gerado, o extract copia."""
    w, h = c.w, c.h
    gens = []
    metades = {}
    for g in c.load_plan()["gens"]:
        if re.search(r"_h\d+$", g["id"]) and g.get("cycle") and (g.get("extracted") or os.path.exists(c.raw(g["id"]))):
            metades.setdefault(g["cycle"], set()).update(g["dirs"])
    nd = len(c.dirs)
    for cyc in R.CYCLE_ORDER:
        if cyc not in c.cycles:
            continue
        n = R.n_frames(c.body, cyc)
        r = None
        recorte = recorte_of(c)
        if nd > 1 and n * nd <= GROUP_MAX and not recorte:
            r = L.plan_boxes(nd, n, w, h, True)
        if r:
            aspect, grid, pos, _ = r
            boxes = []
            for k, (x, y, row) in enumerate(pos):
                boxes.append({"x": x, "y": y, "w": w, "h": h, "dir": c.dirs[k // n], "frame": k % n, "row": row})
            gens.append({"id": cyc, "type": "cycle", "cycle": cyc, "dirs": list(c.dirs), "aspect": aspect,
                         "grid": list(grid), "boxes": boxes})
            continue
        inteira = L.plan_inteira(n, w, h, area_do_ciclo(c, cyc), c.apoio, c.body) if recorte and n > L.ROW_MAX else None
        if inteira:                                     # os 8 numa imagem só; metades, só quando eles não cabem
            aspect, grid, pos = inteira
            for d in c.dirs:
                if d in metades.get(cyc, ()):           # a outra metade já tem imagem: esta direção acaba como começou
                    continue
                gens.append({"id": cyc if nd == 1 else f"{cyc}_{d}", "type": "cycle", "cycle": cyc, "dirs": [d], "aspect": aspect, "grid": list(grid),
                             "boxes": [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row} for k, (x, y, row) in enumerate(pos)],
                             "recorte": True})
        ks = [k for k in range(n) if not (k >= L.ROW_MAX and same_as(c.body, cyc, k) is not None)]
        chunks = [ks[i:i + L.ROW_MAX] for i in range(0, len(ks), L.ROW_MAX)]
        # uma criatura grande demais para 4 nos quartos: em quantas partes for preciso, com o bloco de sempre
        partes = L.plan_partes(area_do_ciclo(c, cyc)) if recorte and not inteira and not L.plan_quarters(4, w, h, c.apoio, c.body) else None
        for d in c.dirs:
            if inteira and d not in metades.get(cyc, ()):
                continue
            if partes and d not in metades.get(cyc, ()):
                aspect, grid, filas, cols = partes
                por = filas * cols
                feitos = [ks[i:i + por] for i in range(0, len(ks), por)]
                for ci, part in enumerate(feitos):
                    pos = L.vagas(len(part), area_do_ciclo(c, cyc), grid, filas, cols)
                    gens.append({"id": (cyc if nd == 1 else f"{cyc}_{d}") + (f"_h{ci}" if len(feitos) > 1 else ""), "type": "cycle", "cycle": cyc,
                                 "dirs": [d], "aspect": aspect, "grid": list(grid), "recorte": True,
                                 "boxes": [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row} for (x, y, row), k in zip(pos, part)]})
                continue
            for ci, part in enumerate(chunks):
                got = L.plan_quarters(len(part), w, h, c.apoio, c.body) if recorte else L.plan_row(len(part), w, h)
                if got:
                    aspect, grid, pos = got
                    boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row}
                             for (x, y, row), k in zip(pos, part)]
                else:                                   # não cabe numa fileira: quebra em fileiras, como antes
                    r = L.plan_boxes(1, len(part), w, h, False)
                    if not r:
                        raise SystemExit(f"{len(part)} quadros de {w}x{h} não cabem numa imagem do site; diminua o size")
                    aspect, grid, pos, _ = r
                    boxes = [{"x": x, "y": y, "w": w, "h": h, "dir": d, "frame": k, "row": row}
                             for (x, y, row), k in zip(pos, part)]
                gid = (cyc if nd == 1 else f"{cyc}_{d}") + (f"_h{ci}" if len(chunks) > 1 else "")
                gens.append({"id": gid, "type": "cycle", "cycle": cyc, "dirs": [d], "aspect": aspect, "grid": list(grid),
                             "boxes": boxes})
                if recorte and got:
                    gens[-1]["recorte"] = True
    return [ref_gen(c, gens)] + gens


def covers(g):
    return {(g.get("cycle", "ref1"), d) for d in g["dirs"]}


def layout_key(g):
    return json.dumps({k: g[k] for k in ("type", "dirs", "aspect", "grid", "boxes")}, sort_keys=True)


def veste_plano(c, gens, cinza=False):
    """Os ciclos ainda sem imagem saem com o boneco padrão, e a silhueta da folha aprovada ("vestido") serve só para o texto e a conferência; o que já
    tem imagem fica como foi pedido."""
    for g in gens:
        if g["type"] != "cycle" or not g.get("recorte") or g.get("extracted") or os.path.exists(c.raw(g["id"])):
            continue
        for k in ("vestido", "boneco"):
            g.pop(k, None)
        if not cinza:
            g["boneco"] = "padrao"
            if c.pele() is not None:
                g["vestido"] = True


def cmd_plan(a):
    c = Creature(a.dir)
    old = {g["id"]: g for g in c.load_plan()["gens"]}
    gens = build_gens(c)
    os.makedirs(c.p("cards"), exist_ok=True)
    os.makedirs(c.p("raw"), exist_ok=True)
    # uma geração já feita (extraída ou com imagem em raw/) num layout antigo continua valendo, com o layout dela;
    # --redo <geração> passa para o layout novo
    for gid, prev in old.items():
        made = prev.get("extracted") or os.path.exists(c.raw(gid))
        if not made or gid in (a.redo or []):
            continue
        same = next((g for g in gens if g["id"] == gid), None)
        if same is not None and layout_key(same) == layout_key(prev):
            continue
        cov = covers(prev)
        gens = [g for g in gens if not (covers(g) & cov)]
        gens.append(prev)
        print(f"{gid}: fica a geração já feita, no layout anterior (cria.py plan --redo {gid} passa para o novo)")
    order = {g["id"]: i for i, g in enumerate(build_gens(c))}
    oldpos = {gid: i for i, gid in enumerate(old)}
    gens.sort(key=lambda g: (g["id"] != "ref1", R.CYCLE_ORDER.index(g["cycle"]) if g.get("cycle") else -1,
                             order.get(g["id"], 1000 + oldpos.get(g["id"], 0))))
    for g in gens:
        prev = old.get(g["id"])
        if prev and layout_key(prev) == layout_key(g):
            for k in ("extracted", "picked", "pixel_fino"):
                if k in prev:
                    g[k] = prev[k]
        elif prev and prev.get("extracted"):
            print(f"AVISO: {g['id']} mudou de layout (size, vista ou ciclo); a imagem antiga não serve mais")
        if g["id"] in (a.redo or []):
            src = c.raw(g["id"])
            if os.path.exists(src):
                n = AC.guarda(c.p("raw"), g["id"], prev or g)
                print(f"{g['id']}: a imagem anterior ficou guardada como {g['id']}_tentativa{n}.png; volta com: cria.py volta --gen {g['id']} --to {n}")
            g.pop("extracted", None)
            g.pop("pixel_fino", None)
        if prev and layout_key(prev) == layout_key(g) and prev.get("vestido") and g["id"] not in (a.redo or []):
            g["vestido"] = True
            if prev.get("boneco"):
                g["boneco"] = prev["boneco"]
    veste_plano(c, gens, a.sem_pele)
    for g in gens:
        c.carta(g)
    c.save_plan({"gens": gens})
    print(f"plano de {c.name}: corpo {c.body}, quadro {c.w}x{c.h}, vista {c.view}, apoio {c.apoio}")
    for g in gens:
        px = L.px_per_block(g["aspect"], g["grid"])
        rows = len({b["row"] for b in g["boxes"]})
        what = "modelo parado" if g["type"] == "ref1" else f"{R.CYCLES[g['cycle']]['nome']}"
        dirs = "+".join(g["dirs"])
        state = "extraída" if g.get("extracted") else ("imagem em raw/" if os.path.exists(c.raw(g["id"])) else "a gerar")
        print(f"  {g['id']:<10} {what:<14} {dirs:<6} {len(g['boxes']):>2} caixas, {rows} fileira(s), {g['aspect']} "
              f"{g['grid'][0]}x{g['grid'][1]} ({px:.1f} px/pixel) -> cards/{g['id']}.png   [{state}]")
    print(f"PLANO OK: {len(gens)} gerações")


def get_gen(c, gid):
    for g in c.load_plan()["gens"]:
        if g["id"] == gid:
            return g
    raise SystemExit(f"geração '{gid}' não está no plano (rode cria.py plan; status lista as gerações)")


# ---------------------------------------------------------------- prompt
def ref_image(c, dirs):
    """A Imagem 1 de um ciclo: o ref1 como o site desenhou (com todo o detalhe), recortado nas direções da geração
    e posto lado a lado sobre magenta."""
    plan = c.load_plan()
    ref = next((g for g in plan["gens"] if g["id"] == "ref1"), None)
    if not ref or not ref.get("extracted") or not os.path.exists(c.raw("ref1")):
        raise SystemExit("o ref1 ainda não foi extraído: entregue e confira o ref1 primeiro (cria.py prompt --gen ref1)")
    src = Image.open(c.raw("ref1")).convert("RGB")
    rs, _ = read_scaled(c, ref, c.raw("ref1"))
    crops = []
    for d in dirs:
        r = next(x for x in rs if x["box"]["dir"] == d)
        gh, gw = r["mask"].shape
        sx, sy = src.width / gw, src.height / gh
        x0, y0, x1, y1 = r["bbox"]
        m = 2
        box = (max(0, int((x0 - m) * sx)), max(0, int((y0 - m) * sy)), min(src.width, int((x1 + m) * sx)),
               min(src.height, int((y1 + m) * sy)))
        crops.append(src.crop(box))
    gap = 24
    H = max(cr.height for cr in crops) + 2 * gap
    W = sum(cr.width for cr in crops) + gap * (len(crops) + 1)
    canvas = Image.new("RGB", (W, H), (255, 0, 255))
    x = gap
    for cr in crops:
        canvas.paste(cr, (x, gap + (H - 2 * gap - cr.height) // 2))
        x += cr.width + gap
    out = c.p("cards", f"ref1_{''.join(dirs)}.png")
    canvas.save(out)
    return out


def same_image(a, b):
    x, y = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    return x.size == y.size and x.tobytes() == y.tobytes()


def approved_sheet(c):
    """A folha de poses aprovada, inteira, para a Imagem 1 de um ciclo. Para se ainda não foi aprovada."""
    src, final = c.raw("ref1"), c.final_sheet()
    if "folha_aprovada" not in c.sheet and c.started():
        os.makedirs(c.p("entrega"), exist_ok=True)      # criatura começada antes da trava: a folha dela já valia
        Image.open(src).convert("RGB").save(final)
        c.sheet["folha_aprovada"] = True
        c.save_sheet()
        print("criatura começada antes da folha inteira: a folha dela já estava aprovada e passa a ir inteira")
    if not c.sheet.get("folha_aprovada") or not os.path.exists(final):
        raise SystemExit("a animação parte da folha de poses final, e ela ainda não foi aprovada.\n"
                         "  1. cria.py approve --dir <pasta> monta entrega/folha_4_poses.png: entregue essa imagem pronta ao usuário\n"
                         "  2. com o sim dele, cria.py approve --dir <pasta> --aprovada libera a animação")
    if not same_image(src, final):
        raise SystemExit("raw/ref1.png mudou depois da aprovação: rode cria.py approve --dir <pasta>, entregue a folha nova ao "
                         "usuário e, com o sim dele, approve --aprovada")
    return final


def cmd_approve(a):
    """Monta a folha de poses final em entrega/; só com --aprovada libera a animação."""
    c = Creature(a.dir)
    ref = get_gen(c, "ref1")
    src = c.raw("ref1")
    if not ref.get("extracted") or not os.path.exists(src):
        raise SystemExit("o ref1 ainda não foi conferido e extraído: cria.py check --gen ref1 --extract")
    os.makedirs(c.p("entrega"), exist_ok=True)
    same = os.path.exists(c.final_sheet()) and same_image(src, c.final_sheet())
    Image.open(src).convert("RGB").save(c.final_sheet())
    if a.aprovada:
        c.sheet["folha_aprovada"] = True
        c.save_sheet()
        plan = c.load_plan()
        veste_plano(c, plan["gens"])
        for g in plan["gens"]:
            if g.get("vestido"):
                c.carta(g)
        c.save_plan(plan)
        print("folha aprovada:", c.final_sheet(), "- agora a animação pode começar")
        if any(g.get("boneco") for g in plan["gens"]):
            print("as animações saem com o boneco padrão, no tamanho desta criatura; o próximo passo é cria.py movimento --cycle <ciclo>: o GIF dos 8 manequins, para o"
                  " usuário aprovar o movimento")
    else:
        if not same or "folha_aprovada" not in c.sheet:
            c.sheet["folha_aprovada"] = False
        print("folha montada:", c.final_sheet(), "- entregue como imagem pronta e espere o sim; depois rode de novo com --aprovada")
    c.save_sheet()


def folha_recortada(c, gen):
    """A folha aprovada no bloco da animação: as figuras no tamanho dos quadros, lado a lado (ou 2 em cima e 2 embaixo, numa criatura grande), sobre
    magenta liso. Quando nem assim as 4 cabem, só a figura desta direção. Devolve (imagem, as direções dela em ordem, se são 2 fileiras)."""
    approved_sheet(c)
    grid = gen["grid"]
    ref = get_gen(c, "ref1")
    rs, _ = read_scaled(c, ref, c.raw("ref1"))
    figs = {}
    for r in rs:
        f = finish(place(c, r)[0], c.outline(), None)[0]
        yy = ((np.arange(c.h) + 0.5) * f.shape[0] / c.h).astype(int)
        xx = ((np.arange(c.w) + 0.5) * f.shape[1] / c.w).astype(int)
        figs[r["box"]["dir"]] = f[yy][:, xx]
    lados = [r["box"]["dir"] for r in rs]
    ys, xs = np.nonzero(np.any([f[..., 3] > 0 for f in figs.values()], axis=0))
    caixa = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    if c.w <= grid[0] / L.SLOTS and c.h <= grid[1]:
        pos = L.quarters(len(lados), c.w, c.h, grid, c.apoio, c.body)
    else:
        pos = L.vagas(len(lados), caixa, grid, 1, 4) or L.vagas(len(lados), caixa, grid, 2, 2)
        if not pos:
            lados = [gen["dirs"][0]]
            pos = L.vagas(1, caixa, grid, 1, 1)
            if not pos:
                raise SystemExit(f"a criatura não cabe na grade {grid[0]}x{grid[1]}; diminua o size")
    out = c.p("entrega", f"folha_recortada_{grid[0]}x{grid[1]}{'' if len(lados) == len(rs) else '_' + lados[0]}.png")
    a = np.zeros((grid[1], grid[0], 3), np.uint8)
    a[:] = L.MAGENTA
    for d, (x, y, _) in zip(lados, pos):
        f = figs[d]
        fy, fx = np.nonzero(f[..., 3] > 0)
        ok = (fy + y >= 0) & (fy + y < grid[1]) & (fx + x >= 0) & (fx + x < grid[0])
        a[fy[ok] + y, fx[ok] + x] = f[fy[ok], fx[ok], :3]
    Image.fromarray(a).resize(L.CARD_SIZE.get(tuple(grid), L.SITE[gen["aspect"]]), Image.NEAREST).save(out)
    return out, lados, len({f for _, _, f in pos}) > 1


def man_sizes(c, g):
    """Largura e altura do boneco de cada caixa, para o prompt dizer o tamanho da criatura."""
    out = []
    poses = c.poses(g)
    for b in g["boxes"]:
        m = c.man(g, b, poses[b["frame"]])
        ys, xs = np.nonzero(m)
        if len(ys):
            out.append((int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)))
    return out or [(g["boxes"][0]["w"], g["boxes"][0]["h"])]


def prev_half(c, g):
    """A metade 1 já extraída (com a imagem do site) da metade 2 desta geração, ou None: a metade 2 leva a 1 junto, para
    continuar o movimento em vez de repetir um ciclo inteiro em 4 quadros."""
    if g["type"] != "cycle" or not g["id"].endswith("_h1"):
        return None
    p = next((x for x in c.load_plan()["gens"] if x["id"] == g["id"][:-1] + "0"), None)
    return p if p and p.get("extracted") and os.path.exists(c.raw(p["id"])) else None


def comecado(c, g):
    """O ciclo já tem alguma imagem feita: foi começado antes de a skill mostrar o movimento."""
    return any(x.get("cycle") == g["cycle"] and (x.get("extracted") or os.path.exists(c.raw(x["id"]))) for x in c.load_plan()["gens"])


def libera(c, g):
    """Antes da metade 1, o usuário aprova o movimento; antes da metade 2, a metade 1."""
    if g["cycle"] not in (c.sheet.get("movimento_aprovado") or []) and not comecado(c, g):
        raise SystemExit(f"antes de gerar, o usuário aprova o movimento: cria.py movimento --dir <pasta> --cycle {g['cycle']} monta o GIF dos manequins;"
                         " mostre a ele e pergunte. Com o sim, o mesmo comando com --aprovado")
    m = re.fullmatch(r"(.+_h)(\d+)", g["id"])
    if m and int(m.group(2)) and not os.path.exists(c.raw(g["id"])) and not g.get("extracted"):
        antes = next((x for x in c.load_plan()["gens"] if x["id"] == f"{m.group(1)}{int(m.group(2)) - 1}"), None)
        if antes and not antes.get("extracted"):
            raise SystemExit(f"a parte {int(m.group(2)) + 1} só vai depois de a parte {m.group(2)} ser aprovada: cria.py check --gen {antes['id']} --extract"
                             " na imagem que o usuário mandar")


def parte(c, g):
    """Que pedaço da animação esta imagem é, em português."""
    n, ks = R.n_frames(c.body, g["cycle"]), [b["frame"] + 1 for b in g["boxes"]]
    irmas = [x["id"] for x in c.load_plan()["gens"] if x.get("cycle") == g["cycle"] and x["dirs"] == g["dirs"]]
    if len(irmas) < 2:
        return f"a animação inteira, {n} quadros"
    k = irmas.index(g["id"])
    nome = "metade" if len(irmas) == 2 else "parte"
    return f"{nome} {k + 1} de {len(irmas)}, quadros {ks[0]} a {ks[-1]} de {n}" + (
        "" if k == len(irmas) - 1 else f"; a {nome} {k + 2} vai depois de esta ser aprovada")


def cmd_movimento(a):
    """O GIF e a fila dos manequins de um ciclo, para o usuário aprovar o movimento antes da metade 1."""
    c = Creature(a.dir)
    approved_sheet(c)
    if a.cycle not in c.cycles:
        raise SystemExit(f"{a.cycle} não está em cycles na ficha ({', '.join(c.cycles)})")
    if a.aprovado:
        c.sheet["movimento_aprovado"] = sorted(set(c.sheet.get("movimento_aprovado") or []) | {a.cycle})
        c.save_sheet()
        print(f"movimento de {R.CYCLES[a.cycle]['nome']} aprovado: agora cria.py prompt --gen da animação (cria.py status diz qual)")
        return
    p = None                                            # o boneco padrão: só o movimento
    Y, X = np.mgrid[:c.h, :c.w]
    filas = []
    for d in c.dirs:
        fila = []
        for params, _ in R.frames(c.body, a.cycle):
            if p:
                fila.append(p.pinta(p.quadro(d, params), X, Y))
            else:
                m = L.mannequin(c.body, {"dir": d, "w": c.w, "h": c.h}, params, c.apoio)
                rgb = L.xadrez(R.to_rgb(m, R.palette_of(c.body)), X, Y)
                rgb[m == 0] = L.MAGENTA
                fila.append(rgb)
        filas.append(fila)
    cy = R.CYCLES[a.cycle]
    gif, png = PV.grava(filas, c.p("out", "manequins"), f"{c.name}_{a.cycle}", cy["ms"], cy["loop"])
    print(f"GIF DOS MANEQUINS: {gif} ({', '.join(DIR_NAME[d] for d in c.dirs)}; {len(filas[0])} quadros de {cy['ms']} ms)")
    print(f"OS QUADROS EM FILA: {png}")
    print("mostre o GIF ao usuário e pergunte se o movimento está bom. Mudar agora não gasta geração. Com o sim: cria.py movimento --dir <pasta>"
          f" --cycle {a.cycle} --aprovado")


def cmd_prompt(a):
    c = Creature(a.dir)
    c.check_sheet()
    g = get_gen(c, a.gen)
    if g["type"] == "cycle":
        approved_sheet(c)
        libera(c, g)
    card = c.p("cards", f"{g['id']}.png")
    if not os.path.exists(card):
        c.carta(g)
    if g["type"] == "ref1":
        img1, why, kind = c.look_image(g)
        text = P.ref1(c.sheet, c.style, g, man_sizes(c, g), kind)
        cap1 = f"Imagem 1: {why}; só o pixel, o contorno, a luz e as cores, nada dela é copiado"
        sides = ", ".join(DIR_NAME[d] for d in g["dirs"])
        cap2 = f"Imagem 2: as caixas com o boneco cinza de cada lado ({sides})" if len(g["dirs"]) > 1 else \
            "Imagem 2: a caixa com o boneco cinza, de lado"
    elif (c.vestido(g) or c.padrao(g)) and a.imagem1 == "folha":
        img1, lados, em_duas = folha_recortada(c, g)
        text = P.cycle_vestido(c, g, lados, em_duas)
        ks = [b["frame"] + 1 for b in g["boxes"]]
        cap1 = "Imagem 1: o recorte da folha aprovada, no bloco da animação"
        cap2 = ("Imagem 2: os bonecos cinza, só a pose, " if c.padrao(g) else "Imagem 2: os manequins desta criatura, ") + ("" + (f"os {len(ks)} quadros" if len(ks) == R.n_frames(c.body, g["cycle"]) else f"quadros {ks[0]} a {ks[-1]} de {R.n_frames(c.body, g['cycle'])}")
                + f" ({R.CYCLES[g['cycle']]['nome']}, {DIR_NAME[g['dirs'][0]]})")
    else:
        sides = c.sheet_sides()
        whole = bool(sides) and a.imagem1 == "folha"
        if not whole:
            sides = None
        img1 = ref_image(c, g["dirs"])                 # confere que o ref1 existe e deixa o recorte pronto
        if whole:
            img1 = approved_sheet(c)
        allf = R.frames(c.body, g["cycle"])
        ks = sorted({b["frame"] for b in g["boxes"]})
        text = P.cycle(c.sheet, c.style, g, [allf[k] for k in ks], man_sizes(c, g), sides)
        cap1 = "Imagem 1: a criatura aprovada (ref1, como o site desenhou)" + (f", {DIR_NAME[g['dirs'][0]]}" if len(g["dirs"]) == 1 else "")
        if whole:
            cap1 = f"Imagem 1: a folha aprovada da criatura, inteira (o prompt usa {', '.join(DIR_NAME[d] for d in g['dirs'])})"
        cap2 = f"Imagem 2: as caixas com o boneco cinza de cada quadro ({R.CYCLES[g['cycle']]['nome']})"
    if g.get("recorte"):
        cap2 = cap2.replace("as caixas com o boneco cinza", "o boneco cinza").replace("a caixa com o boneco cinza", "o boneco cinza")
    prev = None if c.vestido(g) or c.padrao(g) else prev_half(c, g)
    if prev:
        text = text.replace("\n\nROLE OF EACH IMAGE:", "\n\n" + P.prev_half_note(3) + "\n\nROLE OF EACH IMAGE:", 1)
    print(f"IMAGEM 1: {img1}")
    print(f"  legenda: {cap1}")
    print(f"IMAGEM 2: {card}")
    print(f"  legenda: {cap2}")
    if prev:
        print(f"IMAGEM 3: {c.raw(prev['id'])}")
        print("  legenda: Imagem 3: a metade 1 aprovada desta animação (quadros 1 a 4)")
    if g["type"] == "cycle":
        print(f"DIGA AO USUÁRIO: {parte(c, g)}")
    print("CONVERSA: uma nova")
    print(f"FORMATO: {g['aspect']}")
    print(f"SALVAR COMO: {c.raw(g['id'])}")
    print("PROMPT:")
    print(text)


# ---------------------------------------------------------------- leitura de uma imagem gerada
MANCHA = 5.0            # duas cores lidas mais perto que isto são a mesma mancha
ACENTO = 16.0           # uma cor mais longe que isto de toda a paleta é um detalhe que faltou nela
SCALE_TOL = 0.05        # desenho até 5% maior ou menor que o boneco conta como no tamanho da carta; acima disso,
                        # cada figura vai ao tamanho do boneco, para a criatura ter a mesma altura em todos os ciclos


def regions(gen, k=1.0):
    """A área de cada caixa para achar a figura: da metade do vão até a caixa vizinha (ou a borda), na fileira dela.
    O site às vezes desenha maior que a caixa; a figura ainda fica na coluna e na fileira dela."""
    gw, gh = gen["grid"]
    W, H = gw / k, gh / k
    rows = sorted({b["row"] for b in gen["boxes"]})
    band = {}
    for i, r in enumerate(rows):
        bs = [b for b in gen["boxes"] if b["row"] == r]
        top, bot = min(b["y"] for b in bs) / k, max(b["y"] + b["h"] for b in bs) / k
        prev = [b for b in gen["boxes"] if b["row"] == rows[i - 1]] if i else None
        nxt = [b for b in gen["boxes"] if b["row"] == rows[i + 1]] if i + 1 < len(rows) else None
        y0 = (max(x["y"] + x["h"] for x in prev) / k + top) / 2 if prev else 0
        y1 = (min(x["y"] for x in nxt) / k + bot) / 2 if nxt else H
        band[r] = (y0, y1)
    out = []
    for b in gen["boxes"]:
        row = sorted((x for x in gen["boxes"] if x["row"] == b["row"]), key=lambda x: x["x"])
        j = row.index(b)
        x0 = (row[j - 1]["x"] + row[j - 1]["w"] + b["x"]) / 2 / k if j else 0
        x1 = (b["x"] + b["w"] + row[j + 1]["x"]) / 2 / k if j + 1 < len(row) else W
        out.append((x0, band[b["row"]][0], x1, band[b["row"]][1]))
    return out


def read_gen(c, gen, image, k=1.0):
    """Acha a figura de cada caixa na imagem lida numa grade k vezes mais grossa que a da carta (k > 1 quando o site
    desenhou maior que as caixas). Cada figura são os pedaços cujo centro cai na área da caixa."""
    gw, gh = gen["grid"]
    gw2, gh2 = max(8, round(gw / k)), max(8, round(gh / k))
    grid_rgb, _ = G.sample(image, gw2, gh2)
    a = G.remove_magenta(grid_rgb)
    fg = a[..., 3] > 0
    grey = L.box_grey(grid_rgb)
    mgrey = L.mannequin_grey(grid_rgb)
    poses, vestido = c.poses(gen), c.vestido(gen)
    regs = regions(gen, gw / gw2)
    lab, sizes = G.components(fg)
    owner = {}
    merged = set()
    for comp in range(1, len(sizes)):
        if sizes[comp] < 2:
            continue
        ys, xs = np.nonzero(lab == comp)
        cy, cx = ys.mean(), xs.mean()
        for i, (x0, y0, x1, y1) in enumerate(regs):
            if x0 <= cx < x1 and y0 <= cy < y1:
                owner[comp] = i
                out = ((xs < x0 - 1) | (xs >= x1 + 1) | (ys < y0 - 1) | (ys >= y1 + 1)).mean()
                if out > 0.2 and sizes[comp] > 20:
                    merged.add(i)
                break
    res = []
    for i, b in enumerate(gen["boxes"]):
        m = np.zeros_like(fg)
        for comp, o in owner.items():
            if o == i:
                m |= lab == comp
        n = int(m.sum())
        bbox = None
        cut = False
        if n:
            ys, xs = np.nonzero(m)
            bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            cut = bbox[0] == 0 or bbox[1] == 0 or bbox[2] == gw2 or bbox[3] == gh2
        kk = gw / gw2
        bx0, by0 = b["x"] / kk, b["y"] / kk
        inbox = np.zeros_like(fg)
        inbox[max(0, int(by0) - 1):int(by0 + b["h"] / kk) + 1, max(0, int(bx0) - 1):int(bx0 + b["w"] / kk) + 1] = True
        man = c.man(gen, b, poses[b["frame"]])
        gsub = grey & inbox
        res.append({"box": b, "mask": m, "n": n, "bbox": bbox, "cut": cut, "merged": i in merged,
                    "outside": int((m & ~inbox).sum()), "grey": float(gsub.sum()) / max(1, inbox.sum()) * 2,
                    "man_left": 0.0 if vestido and not c.padrao(gen) else float((mgrey & m).sum()) / max(1, n),
                    "xadrez": L.xadrez_deixado(grid_rgb, m), "man": man, "pixels": a, "k": kk})
    return res


def man_bbox(man):
    ys, xs = np.nonzero(man)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(ys) else None


def est_scale(rs):
    """Quantas vezes o site desenhou maior que o boneco: a mediana da altura da figura sobre a do boneco."""
    rat = []
    for r in rs:
        mb = man_bbox(r["man"])
        if r["n"] and mb and (mb[3] - mb[1]) >= 6:
            rat.append((r["bbox"][3] - r["bbox"][1]) / (mb[3] - mb[1]))
    return float(np.median(rat)) if rat else 1.0


def place(c, r):
    """A figura de uma caixa num quadro do tamanho da caixa. Na escala da carta, fica onde o site desenhou na caixa
    (com apoio no chão, o pé vai para a linha do pé do boneco). Desenhada maior e reduzida, a figura vai para o lugar do
    boneco daquele quadro: centro com centro, e no chão o pé com o pé. Devolve (quadro, pixels cortados, deslocamento)."""
    b = r["box"]
    w, h = b["w"], b["h"]
    ys, xs = np.nonzero(r["mask"])
    f = np.zeros((h, w, 4), np.uint8)
    if not len(ys):
        return f, 0, 0
    mb = man_bbox(r["man"])
    if abs(r["k"] - 1) < SCALE_TOL:
        yy, xx = ys - round(b["y"] / r["k"]), xs - round(b["x"] / r["k"])
        dy = int(mb[3] - 1 - yy.max()) if (c.apoio == "chao" and mb) else 0
        yy = yy + dy
    else:
        fx0, fy0, fx1, fy1 = r["bbox"]
        mx = (mb[0] + mb[2]) / 2 if mb else w / 2
        xx = xs - fx0 + round(mx - (fx1 - fx0) / 2)
        if c.apoio == "chao" and mb:
            yy = ys - fy1 + mb[3]
        else:
            my = (mb[1] + mb[3]) / 2 if mb else h / 2
            yy = ys - fy0 + round(my - (fy1 - fy0) / 2)
        dy = 0
    ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
    f[yy[ok], xx[ok]] = r["pixels"][ys[ok], xs[ok]]
    return f, int((~ok).sum()), dy


def iou(x, y):
    u = (x | y).sum()
    return float((x & y).sum()) / u if u else 0.0


def read_scaled(c, gen, image):
    """Lê na escala da carta; se o site desenhou maior ou menor que os bonecos, lê de novo na escala dele."""
    rs = read_gen(c, gen, image)
    k = est_scale(rs)
    if abs(k - 1) >= SCALE_TOL:
        rs = read_gen(c, gen, image, k)
    for r in rs:
        r["draw"] = place(c, r)[0][..., 3] > 0
    return rs, k


# ---------------------------------------------------------------- pixel fino
def fine_at(gen, image, k, measure=G.fine_detail):
    """% do miolo com detalhe menor que o bloco em que a extração lê: o da carta vezes a escala da figura."""
    grid = [max(8, round(v / k)) for v in gen["grid"]]
    return measure(image, *grid, G.remove_magenta(G.sample(image, *grid)[0])[..., 3] > 0)


def fine_pixel(gen, image, k):
    """O extract juntaria vários pixels do desenho em cada pixel do quadro? None se não, ou o que G.finer_pixel mediu, com
    "k", quantas vezes a figura é maior que o boneco. O pixel do desenho é comparado com o que o extract lê, que é o da carta
    vezes k: uma criatura desenhada 2x maior perde o mesmo detalhe que uma de pixel 2x mais fino."""
    k = k if abs(k - 1) >= SCALE_TOL else 1.0
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    ys, xs = np.nonzero(~PAL.is_magenta(arr))
    if not len(ys):
        return None
    f = G.finer_pixel(arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1], arr.shape[1] / gen["grid"][0] * k, fine_at(gen, image, k),
                      edge=fine_at(gen, image, k, G.edge_detail))
    return dict(f, k=k, carta=arr.shape[1] / gen["grid"][0]) if f else None


def times(f):
    """Quantas vezes o quadro cresce para guardar 1 pixel do desenho por pixel (2 quando o ritmo não é claro)."""
    return f["pede"] / f["px"] if f["px"] else 2.0


def say_fine(f):
    """A linha GRADE (pixel fino) do check e do extract."""
    big = f" (a carta pede {G.num(f['carta'])}, e a criatura veio {G.num(f['k'])}x maior que o boneco)" if f["k"] > 1 else ""
    if not f["px"]:
        return (f"GRADE (pixel fino): {f['pct']:.0f}% do miolo tem detalhe menor que o pixel do quadro, de {G.num(f['pede'])} px na imagem"
                f"{big}, e os pixels do desenho não seguem uma grade regular")
    return (f"GRADE (pixel fino): cada pixel do desenho tem {G.num(f['px'])} px na imagem, e cada pixel do quadro tem {G.num(f['pede'])}{big}:"
            f" uns {G.num(times(f) ** 2)} pixels do desenho virariam 1, e o detalhe se perde")


def fine_ways(gen, f):
    """O que fazer com uma imagem de pixel fino."""
    gid = gen["id"]
    return ("Os jeitos de seguir, para o usuário escolher:\n"
            f"  1. pedir a correção na mesma conversa: cria.py check --gen {gid} --corrigir. É o que deixa a criatura nítida e no tamanho da ficha\n"
            f"  2. extract --gen {gid} --escala desenho: todo o detalhe, em quadros uns {G.num(times(f))}x maiores, num arquivo à parte"
            f" (out/{gid}_desenho.png), que não entra na folha\n"
            f"  3. extract --gen {gid} --escala 1: no tamanho da ficha, com o detalhe borrado")


def accepted(gen, image):
    """O usuário já aceitou esta mesma imagem borrada (--escala 1)? Então um extract refeito, como o da paleta, não para."""
    return bool(gen.get("pixel_fino")) and gen["pixel_fino"] == G.image_key(image)


def bigger(gen, r):
    """A carta com cada bloco dividido em r: os quadros saem r vezes maiores, no pixel do desenho."""
    return dict(gen, grid=[round(v * r) for v in gen["grid"]],
                boxes=[dict(b, **{key: round(b[key] * r) for key in "xywh"}) for b in gen["boxes"]])


def extract_drawn(c, gen, image, a, f):
    """--escala desenho: os quadros como o site desenhou, 1 pixel do desenho por pixel, em out/, sem tocar nas tiras."""
    r = times(f)
    g = bigger(gen, r)
    src = image if a.sem_snap else clean_for_extract(c, g, image, a, f["k"], colors=40, name=f"{gen['id']}_desenho_limpa.png")
    rs = read_gen(c, g, src, f["k"])
    if any(not x["n"] for x in rs):
        raise SystemExit("há quadro vazio, e sem ele não dá para montar: avise o usuário e pergunte se ele quer corrigir (cria.py check diz qual)")
    outline = c.outline()
    frames, lost = [], 0
    for x in rs:
        fr, cut, _ = place(c, x)
        frames.append(finish(fr, outline, None, fiel(a))[0])
        lost += cut
    os.makedirs(c.p("out"), exist_ok=True)
    path = c.p("out", f"{gen['id']}_desenho.png")
    Image.fromarray(np.concatenate(frames, 1)).save(path)
    h, w = frames[0].shape[:2]
    print(f"no pixel do desenho: {path} ({len(frames)} quadros de {w}x{h}; na ficha, {gen['boxes'][0]['w']}x{gen['boxes'][0]['h']})"
          + (f"; {lost} px passam do quadro e foram cortados" if lost else ""))
    print("  a geração segue sem extrair: as tiras e a folha pedem todos os ciclos no mesmo tamanho")
    print("EXTRACT OK (só o arquivo à parte)")


# ---------------------------------------------------------------- check
def cmd_check(a):
    c = Creature(a.dir)
    gen = get_gen(c, a.gen)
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
        print("FUNDO: a borda não é magenta liso (chão, cenário, degradê ou outra cor)   <- a extração precisa de #FF00FF chapado")
        problems.append("fundo")
    block = W / gen["grid"][0]
    fig = ~PAL.is_magenta(arr)
    ys, xs = np.nonzero(fig)
    rs, k = read_scaled(c, gen, image)
    if len(ys):
        fine = fine_at(gen, image, 1)
        fino = fine_pixel(gen, image, k)
        print(f"detalhe menor que o pixel da carta ({block:.1f} px na imagem): {fine:.0f}% do miolo")
        if k >= 1 + SCALE_TOL:
            print(f"GRANDE: o site desenhou {k:.1f}x maior que os bonecos   <- o extract reduz cada figura ao tamanho do boneco,"
                  f" com o pixel de {block * k:.1f} px da imagem; olhe a prévia")
            notes.append(f"desenho {k:.1f}x maior")
        elif k <= 1 - SCALE_TOL:
            print(f"MENOR: o site desenhou {k:.1f}x o tamanho dos bonecos   <- o extract leva cada figura ao tamanho do boneco;"
                  " olhe a prévia")
            notes.append(f"desenho {k:.1f}x menor")
        if fino:
            print(say_fine(fino))
            if a.escala == "desenho":
                print("  --escala desenho: sai com todo o detalhe, num arquivo à parte")
                notes.append("pixel fino: arquivo à parte")
            elif a.escala == "auto" and accepted(gen, image):
                print("  esta imagem já foi aceita com --escala 1: segue no tamanho da ficha, com o detalhe borrado")
            else:
                if not AC.decidido(c.p("ficha.json"), gen["id"], image, AC.FINO, a):
                    print(fine_ways(gen, fino))
                problems.append(AC.FINO)
        elif max(fine, fine_at(gen, image, k if abs(k - 1) >= SCALE_TOL else 1)) > FINE_MAX:
            print("PIXEL FINO: parte do detalhe é menor que o pixel do quadro   <- a extração junta os pixels pela cor que mais"
                  " aparece; olhe a prévia, e se o detalhe sumir, avise o usuário e pergunte")
            notes.append("pixel fino")
    poses = c.poses(gen)
    nper = len({b["frame"] for b in gen["boxes"]})
    by_dir = {}
    for i, r in enumerate(rs, 1):
        b = r["box"]
        label = f"caixa {i} ({DIR_NAME[b['dir']]}, quadro {b['frame'] + 1})"
        if r["draw"].sum() < max(3, 0.25 * r["man"].sum()):
            print(f"{label}: VAZIO")
            problems.append("caixa vazia")
            continue
        x0, y0, x1, y1 = r["bbox"]
        msg = f"{label}: figura de {x1 - x0}x{y1 - y0}" + (f" (no tamanho do boneco)" if abs(k - 1) >= SCALE_TOL else "")
        bad = []
        if r["grey"] > 0.25:
            bad.append("CAIXA CINZA: o site deixou a caixa ou o xadrez da carta no desenho")
            problems.append("caixa cinza")
        if r["man_left"] > 0.35:
            bad.append("BONECO CINZA: o site deixou o boneco cinza da carta no lugar da criatura")
            problems.append("boneco cinza")
        if r["xadrez"] > 0.3:
            bad.append("XADREZ: o site deixou no desenho o xadrez do manequim")
            problems.append("xadrez")
        if r["cut"]:
            bad.append("CORTADA: a figura encosta na borda da imagem")
            problems.append("cortada")
        if r["merged"]:
            bad.append("JUNTAS: a figura encosta na da caixa vizinha")
            problems.append("juntas")
        lost = place(c, r)[1]
        if lost > 0.05 * r["n"]:
            bad.append(f"passa do quadro: {lost} px ficam de fora")
            notes.append("passa do quadro")
        print(msg + ("   <- " + "; ".join(bad) if bad else ""))
        by_dir.setdefault(b["dir"], []).append(r)
    for d, lst in by_dir.items():
        lst.sort(key=lambda r: r["box"]["frame"])
        if gen["type"] == "cycle" and len(lst) == nper and len(lst) > 1:
            same = man_same = 0
            for x, y in zip(lst, lst[1:]):
                same += (x["draw"] != y["draw"]).mean() < 0.01
                man_same += (x["man"] != y["man"]).mean() < 0.01
            # só reprova se os bonecos mudam: num movimento sutil (o parado de costas, o fim do dano) os próprios
            # bonecos quase não mudam e o desenho certo também não
            if same == len(lst) - 1 and man_same < len(lst) - 1:
                print(f"{DIR_NAME[d]}: QUADROS IGUAIS: os quadros não mudam   <- o site repetiu o mesmo desenho")
                problems.append("quadros iguais")
        direct = float(np.mean([iou(r["draw"], r["man"]) for r in lst]))
        line = f"{DIR_NAME[d]}: bate com os bonecos {direct:.2f}"
        if R.VIEW_OF[d] == "side":
            mir = float(np.mean([iou(r["draw"], r["man"][:, ::-1]) for r in lst]))
            line += f", com o espelho {mir:.2f}"
            if mir > direct + 0.06:
                print(line + "   <- ESPELHADO: a criatura olha para o lado oposto")
                problems.append("espelhado")
                continue
        if gen["type"] == "cycle" and len(lst) >= 3 and len(lst) == nper:
            n = len(lst)
            M = np.array([[iou(lst[i]["draw"], lst[j]["man"]) for j in range(n)] for i in range(n)])
            diag = np.trace(M)
            best = max(sum(M[i, (i + s) % n] for i in range(n)) for s in range(1, n))
            if best > diag + 0.08 * n:
                line += "   <- olhe a ordem dos quadros: outra ordem bate melhor com os bonecos"
                notes.append("ordem")
        if direct < 0.25:
            line += "   <- FRACO: o desenho bate pouco com os bonecos; olhe as poses"
            notes.append("fraco")
        print(line)
    if gen["type"] == "cycle" and all(r["n"] for r in rs):
        own = float(np.mean([iou(r["draw"], r["man"]) for r in rs]))
        for cyc in [x for x in R.CYCLE_ORDER if x in R.POSES[c.body]]:
            if cyc == gen["cycle"] or R.n_frames(c.body, cyc) != len(poses):
                continue
            ps = [p for p, _ in R.frames(c.body, cyc)]
            other = float(np.mean([iou(r["draw"], c.man(gen, r["box"], ps[r["box"]["frame"]]))
                                   for r in rs]))
            if other > own + 0.08:
                print(f"ERRADO: as poses batem mais com o ciclo {R.CYCLES[cyc]['nome']} ({other:.2f}) que com"
                      f" {R.CYCLES[gen['cycle']]['nome']} ({own:.2f})   <- imagem de outra geração, ou o site não seguiu os bonecos")
                problems.append("errado")
                break
            if other > own + 0.03:
                print(f"poses: batem quase igual com o ciclo {R.CYCLES[cyc]['nome']} ({other:.2f}) e com"
                      f" {R.CYCLES[gen['cycle']]['nome']} ({own:.2f})   <- olhe se as poses são as pedidas")
                notes.append("poses")
    for other in os.listdir(c.p("raw")):
        op = c.p("raw", other)
        if not other.endswith(".png") or os.path.abspath(op) == os.path.abspath(image):
            continue
        try:
            o = Image.open(op).convert("RGB")
        except OSError:
            continue
        if o.size == im.size and (np.abs(np.asarray(o).astype(int) - arr).sum(-1) > 60).mean() < 0.005:
            print(f"CÓPIA: a imagem repete {other}; o site devolveu a anterior"
                  + ("; se ele repetir a folha parada, prompt --imagem1 recorte" if other == "ref1.png" else ""))
            problems.append("cópia")
    return fecha(c, gen, image, problems, notes, a)


def fecha(c, gen, image, problems, notes, a):
    """O fim do check: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele."""
    gid = gen["id"]
    if a.corrigir:
        abertos = [e for e in dict.fromkeys(problems + notes) if not AC.aceito(c.p("ficha.json"), gid, image, e)]
        abertos = [e.split()[-1] if e.startswith("desenho ") else e for e in abertos]
        return MC.corrige(a, folha_mc(gen), abertos, P.REFAZ, P.IGUAIS, lambda: tira(c, gen), c.raw(gid), f"cria.py check --dir <pasta> --gen {gid} --extract",
                          f"cria.py plan --dir <pasta> --redo {gid}, e cria.py prompt --gen {gid} numa conversa nova", P.FIXO)
    return AC.fecha(c.p("ficha.json"), gid, image, problems, notes, a,
                    f"cria.py check --gen {gid} --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)",
                    f"cria.py check --gen {gid} --extract" + (f" --escala {a.escala}" if a.escala != "auto" else ""), c.sheet,
                    impede=("formato errado", "cópia", "caixa vazia"))


def folha_mc(gen):
    """A imagem como mesmo_chat.py fala dela."""
    rows = sorted({b["row"] for b in gen["boxes"]})
    return MC.Folha(gen["grid"], gen["aspect"], [sum(b["row"] == r for b in gen["boxes"]) for r in rows],
                    igual="as the first request describes it" if gen["type"] == "ref1" else "exactly as in Image 1")


def tira(c, gen):
    """Guarda a imagem de agora para a corrigida entrar no lugar dela."""
    plan = c.load_plan()
    n = AC.guarda(c.p("raw"), gen["id"], gen)
    for g in plan["gens"]:
        if g["id"] == gen["id"]:
            for k in ("extracted", "pixel_fino"):
                g.pop(k, None)
    c.save_plan(plan)
    return f"a imagem de agora ficou guardada como {gen['id']}_tentativa{n}.png; volta com: cria.py volta --gen {gen['id']} --to {n}"


def cmd_check_cmd(a):
    ok = cmd_check(a)
    if a.corrigir:
        return
    if a.extract:
        if ok:
            print("---- extract")
            cmd_extract(a)
        else:
            print(AC.NAO_MONTOU)


# ---------------------------------------------------------------- extract
def purple_fringe(a):
    """O arroxeado que o fundo magenta deixa no contorno: só o pixel que encosta no transparente ou no fim do quadro. O de
    dentro, como uma cor vinho ou rosada, é cor do desenho e fica como o site desenhou."""
    x = a.astype(int)
    out = np.pad(x[..., 3] == 0, 1, constant_values=True)
    edge = out[:-2, 1:-1] | out[2:, 1:-1] | out[1:-1, :-2] | out[1:-1, 2:]
    return edge & (x[..., 3] > 0) & (x[..., 0] - x[..., 1] > 25) & (x[..., 2] - x[..., 1] > 25)


def finish(img, outline, pal, fiel=False):
    img = img.copy()
    if fiel:                                            # as cores já são as que o site desenhou (snap.como_desenhado)
        pal = None
    else:
        img[purple_fringe(img)] = outline
    img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
    img[img[..., 3] == 0] = 0
    info = None
    if pal:
        img, info = PAL.snap(img, pal)
    return img, info


def tabela_de_cores(blocos, pal):
    """Para onde vai cada cor lida, quando há paleta: as cores quase iguais (a mesma mancha, com o ruído do site) vão juntas para a mesma cor.
    Bloco a bloco, uma cor lisa entre dois tons da paleta saía salpicada dos dois. Devolve uma função RGBA -> RGBA."""
    px = np.concatenate([f[f[..., 3] > 0][:, :3] for f in blocos]).astype(int)
    tons, inv, n = np.unique(px, axis=0, return_inverse=True, return_counts=True)
    cores, solto, para = PAL.from_hex(pal), np.ones(len(tons), bool), np.zeros((len(tons), 3), int)
    while solto.any():
        i = int(np.where(solto, n, 0).argmax())
        turma = solto & (PAL.dist(tons, tons[i:i + 1])[:, 0] <= MANCHA)
        meio = np.average(tons[turma], axis=0, weights=n[turma])
        para[turma] = cores[PAL.dist(meio[None], cores)[0].argmin()]
        solto &= ~turma
    chave = {tuple(int(v) for v in t): p for t, p in zip(tons, para)}

    def troca(f):
        f = f.copy()
        m = f[..., 3] > 0
        if m.any():
            f[..., :3][m] = np.array([chave.get(tuple(int(v) for v in t), t) for t in f[..., :3][m]])
        return f
    return troca


def acentos(c, hexes, image):
    """As cores pequenas da folha que a paleta deixou de fora (a medalha, o branco do olho): blocos inteiros, lidos no pixel do desenho, com uma
    cor longe de todas as outras. PAL.build conta pixels da imagem, e um detalhe de 2 a 5 blocos não chega à conta dele."""
    rs, _ = read_scaled(c, get_gen(c, "ref1"), image)
    px = []
    for r in rs:
        f = place(c, r)[0]
        m = (f[..., 3] > 0) & ~purple_fringe(f)
        m &= ~(PAL.is_magenta(f[..., :3]))
        px.append(f[..., :3][m].astype(int))
    px = np.concatenate(px)
    novas = []
    while True:
        cores = PAL.from_hex(hexes + novas)
        longe = px[PAL.dist(px, cores).min(1) > ACENTO]
        if len(longe) < 2 or len(novas) >= 4:
            return novas
        d = np.stack([PAL.dist(longe, p[None])[:, 0] for p in longe])
        i = int((d <= ACENTO * .8).sum(1).argmax())
        turma = longe[d[i] <= ACENTO * .8]
        if len(turma) < 2:
            return novas
        novas.append(PAL.to_hex(np.round(np.median(turma, 0))))


def auto_colors(c):
    m = max(c.w, c.h)
    return 16 if m <= 32 else 20 if m <= 48 else 24


def resolve_palette(c, image, no_palette):
    if no_palette:
        return None, "nenhuma (--no-palette)"
    own, how = c.palette()
    if own:
        return own, how
    hexes, _ = PAL.build(image, auto_colors(c))
    project = (c.style or {}).get("palette_hex")
    if project:
        hexes, k = ES.merge_palette(hexes, project)
        return hexes, f"automática desta imagem ({len(hexes)} cores, {k} da paleta do projeto); trave com cria.py palette"
    return hexes, f"automática desta imagem ({len(hexes)} cores); trave com cria.py palette"


def fiel(a):
    """As cores saem como o Gemini as desenhou (o padrão), e não trocadas pela mais próxima da paleta."""
    return not getattr(a, "sem_snap", False) and not getattr(a, "cores_da_paleta", False)


def clean_for_extract(c, gen, image, a, k=1.0, colors=None, name=None):
    import snap as SN
    src = rgba(image)
    own, _ = c.palette() if colors is None else (None, None)
    # com paleta travada, aqui só limpa: quem leva cada cor à paleta é tabela_de_cores, por mancha, e não bloco a bloco
    os.makedirs(c.p("out"), exist_ok=True)
    path = c.p("out", name or f"{gen['id']}_limpa.png")
    partes = [c.p("out", os.path.basename(path).replace(gen["id"], x["id"], 1)) for x in c.load_plan()["gens"]
              if x["id"] != gen["id"] and gen.get("cycle") and x.get("cycle") == gen["cycle"] and x.get("dirs") == gen.get("dirs")]
    img, info = SN.clean_image(src, k=colors or (128 if own else auto_colors(c)), palette=PAL.from_hex(own) if own and fiel(a) else None,
                               dark=SN.DARK["nenhuma"], outline=c.outline(), pixel=src.shape[1] / gen["grid"][0] * k, fiel=fiel(a),
                               outra=SN.tons_guardados(*partes) if fiel(a) else None)
    if fiel(a):
        SN.guarda_tons(info["tons_do_desenho"], path)
    Image.fromarray(img).save(path)
    if SN.edge_note(info):
        print(SN.edge_note(info))
    print(f"snapper: imagem limpa no pixel do desenho ({info['pixel']:.1f} px, {info['colors']} cores) -> {path};"
          " --sem-snap usa a imagem como veio")
    return path


def preview(imgs, path, cols=None, scale=None, gap=2):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols = cols or len(imgs)
    rows = (len(imgs) + cols - 1) // cols
    h = max(i.shape[0] for i in imgs)
    w = max(i.shape[1] for i in imgs)
    scale = scale or max(2, 256 // max(w, h))
    canvas = Image.new("RGBA", (cols * (w + gap) + gap, rows * (h + gap) + gap), (30, 30, 36, 255))
    for k, i in enumerate(imgs):
        x, y = gap + (k % cols) * (w + gap), gap + (k // cols) * (h + gap)
        canvas.alpha_composite(Image.fromarray(i), (x, y))
    canvas.resize((canvas.width * scale, canvas.height * scale), Image.NEAREST).save(path)
    return path


def cmd_extract(a):
    c = Creature(a.dir)
    gen = get_gen(c, a.gen)
    image = a.image or c.raw(gen["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    src = image
    rs0 = read_gen(c, gen, image)
    k = est_scale(rs0)
    fino = fine_pixel(gen, image, k)
    if fino:
        print(say_fine(fino))
        if a.escala == "desenho":
            extract_drawn(c, gen, image, a, fino)
            return
        if a.escala == "auto" and not accepted(gen, image):
            print(fine_ways(gen, fino))
            raise SystemExit("EXTRACT: NADA GRAVADO (pixel fino). Avise o usuário e pergunte qual dos jeitos ele quer")
        print("  no tamanho da ficha, com o detalhe borrado" + ("" if a.escala == "1" else ": esta imagem já foi aceita com --escala 1"))
    elif a.escala == "desenho":
        print("--escala desenho: esta imagem não veio com pixel fino; sai como sempre")
    pal, how = (None, "as que o Gemini desenhou; --cores-da-paleta troca cada uma pela mais próxima da paleta") if fiel(a) else resolve_palette(c, image, a.no_palette)
    if abs(k - 1) < SCALE_TOL:
        k = 1.0
    else:
        print(f"escala: o site desenhou {k:.2f}x o tamanho dos bonecos; cada figura vai ao tamanho do boneco")
    if not a.sem_snap:
        src = clean_for_extract(c, gen, image, a, k)
    rs = read_gen(c, gen, src, k)
    if any(not r["n"] for r in rs):
        raise SystemExit("há quadro vazio, e sem ele não dá para montar: avise o usuário e pergunte se ele quer corrigir (cria.py check diz qual)")
    outline = c.outline()
    print(f"cores: {how}" if fiel(a) else f"paleta: {how}")
    stats = []
    frames = {}
    lidos = [place(c, r) for r in rs]
    troca = tabela_de_cores([l[0] for l in lidos], pal) if pal and c.palette()[0] and not a.no_palette else (lambda f: f)
    for r, (f, lost, dy) in zip(rs, lidos):
        b = r["box"]
        borda = purple_fringe(f)
        cru, f = f, troca(f)
        f[borda] = cru[borda]
        f, info = finish(f, outline, pal, fiel(a))
        if info:
            stats.append(info)
        frames.setdefault(b["dir"], {})[b["frame"]] = f
        notes = []
        if dy:
            notes.append(f"pé alinhado {dy:+d}")
        if lost:
            notes.append(f"{lost} px fora do quadro, cortados")
        if notes:
            print(f"{DIR_NAME[b['dir']]} quadro {b['frame'] + 1}: " + ", ".join(notes))
    allf = []
    if gen["type"] == "ref1":
        os.makedirs(c.p("refs"), exist_ok=True)
        for d, fr in frames.items():
            pth = c.p("refs", f"ref1_{d}.png")
            Image.fromarray(fr[0]).save(pth)
            print(f"ref1 {DIR_NAME[d]}: {pth}")
            allf.append(fr[0])
        cols = len(allf)
    else:
        os.makedirs(c.p("strips"), exist_ok=True)
        n = R.n_frames(c.body, gen["cycle"])
        for d in gen["dirs"]:
            pth = c.p("strips", f"{gen['cycle']}_{d}.png")
            # a tira tem todos os quadros do ciclo; uma metade só troca os dela e mantém os da outra metade
            strip = np.zeros((c.h, c.w * n, 4), np.uint8)
            if os.path.exists(pth):
                old = rgba(pth)
                if old.shape == strip.shape:
                    strip = old
            for k, f in frames[d].items():
                strip[:, k * c.w:(k + 1) * c.w] = f
            for k in range(n):
                src = same_as(c.body, gen["cycle"], k)
                if src is not None and k not in frames[d] and (k >= L.ROW_MAX or src in frames[d]):
                    strip[:, k * c.w:(k + 1) * c.w] = strip[:, src * c.w:(src + 1) * c.w]
            Image.fromarray(strip).save(pth)
            print(f"tira {R.CYCLES[gen['cycle']]['nome']} {DIR_NAME[d]}: {pth} (quadros {', '.join(str(k + 1) for k in sorted(frames[d]))}"
                  f" de {n}, {c.w}x{c.h})")
            allf += [frames[d][k] for k in sorted(frames[d])]
        cols = len(frames[gen["dirs"][0]])
    print("prévia:", preview(allf, c.p("out", f"{gen['id']}_preview.png"), cols=cols))
    plan = c.load_plan()
    for g in plan["gens"]:
        if g["id"] == gen["id"]:
            g["extracted"] = True
            g.pop("pixel_fino", None)
            if fino:
                g["pixel_fino"] = G.image_key(image)
            if g.pop("frames_copied", None):
                print("AVISO: os quadros trocados com o comando frame voltaram a ser os desta imagem")
    c.save_plan(plan)
    if stats:
        far = max(s["far_pct"] for s in stats)
        print(f"PALETA: até {max(s['before'] for s in stats)} cores por quadro viraram até {max(s['after'] for s in stats)}"
              + (f"   <- até {far}% dos pixels têm cor longe da paleta: veja se a cor da criatura mudou" if far > PAL.FAR_WARN_PCT else ""))
    print("EXTRACT OK")


# ---------------------------------------------------------------- paleta
def cmd_palette(a):
    c = Creature(a.dir)
    src = a.image or c.raw("ref1")
    if not os.path.exists(src):
        raise SystemExit(f"sem imagem do ref1: {src}")
    n = a.colors or auto_colors(c)
    hexes, used = PAL.build(src, n)
    project = (c.style or {}).get("palette_hex")
    how = f"{len(hexes)} cores de {used} px lisos do ref1"
    if project and not a.own:
        hexes, k = ES.merge_palette(hexes, project)
        how += f"; {k} viraram as da paleta do projeto"
    novas = acentos(c, hexes, src) if not a.image else []
    if novas:
        hexes += novas
        how += f"; mais {len(novas)} de detalhes pequenos ({', '.join(novas)})"
    c.sheet["palette_hex"] = hexes
    c.save_sheet()
    os.makedirs(c.p("out"), exist_ok=True)
    sw = c.p("out", "palette.png")
    PAL.swatch(hexes, sw)
    print(f"paleta: {how}; gravada em palette_hex na ficha")
    print("amostra:", sw)
    print("refaça o extract das gerações já extraídas (o ref1 também) para levar tudo à paleta travada")


# ---------------------------------------------------------------- folha e GIFs
def save_gif_uma_tabela(frames, path, dur, scale):
    """GIF com uma tabela de cores só para todos os quadros: sem isso, o fundo de um quadro pode sair magenta."""
    flat = np.concatenate([f.reshape(-1, 4) for f in frames])
    solid = flat[flat[:, 3] > 0][:, :3]
    cols = np.unique(solid, axis=0)
    if len(cols) > 255:
        q = Image.fromarray(solid[None]).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        cols = np.unique(np.array(q.getpalette()[:765], np.uint8).reshape(-1, 3), axis=0)[:255]
    key = len(cols)
    pal = np.vstack([cols, [[255, 0, 255]]]).astype(np.uint8)
    qs = []
    for f in frames:
        idx = np.full(f.shape[:2], key, np.uint8)
        m = f[..., 3] > 0
        px, inv = np.unique(f[m][:, :3].astype(int), axis=0, return_inverse=True)
        if len(px):
            near = ((px[:, None] - cols[None].astype(int)) ** 2).sum(-1).argmin(1)
            idx[m] = near[inv.reshape(-1)]
        im = Image.fromarray(np.repeat(np.repeat(idx, scale, 0), scale, 1), "P")
        im.putpalette(pal.tobytes())
        qs.append(im)
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=dur, loop=0, disposal=2, transparency=key, optimize=False)
    leak = 0
    for fr in ImageSequence.Iterator(Image.open(path)):
        x = np.asarray(fr.convert("RGBA")).astype(int)
        leak += int(((x[..., 3] > 0) & (x[..., 0] > 240) & (x[..., 1] < 20) & (x[..., 2] > 240)).sum())
    return leak


def save_gif(frames, path, ms, loop, scale):
    qs = []
    for f in frames:
        im = Image.fromarray(f).resize((f.shape[1] * scale, f.shape[0] * scale), Image.NEAREST)
        bg = Image.new("RGBA", im.size, (255, 0, 255, 255))
        bg.alpha_composite(im)
        qs.append(bg.convert("RGB").quantize(colors=255, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE))
    pal = qs[0].getpalette()
    key = next((i for i in range(len(pal) // 3) if pal[i * 3:i * 3 + 3] == [255, 0, 255]), None)
    kw = {"transparency": key} if key is not None else {}
    durations = [ms] * len(qs)
    if not loop:
        durations[-1] = max(ms, 900)   # a última pose fica um pouco na tela antes de repetir no GIF
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=durations, loop=0, disposal=2, **kw)
    leak = 0
    for fr in ImageSequence.Iterator(Image.open(path)):
        x = np.asarray(fr.convert("RGBA")).astype(int)
        leak += int(((x[..., 3] > 0) & (x[..., 0] > 240) & (x[..., 1] < 20) & (x[..., 2] > 240)).sum())
    return save_gif_uma_tabela(frames, path, durations, scale) if leak else leak     # cores que mudam entre os quadros trocam o índice do fundo


def load_strip(c, cyc, d):
    n = R.n_frames(c.body, cyc)
    src = MIRROR.get(d, d)
    pth = c.p("strips", f"{cyc}_{src}.png")
    if not os.path.exists(pth):
        return None
    s = rgba(pth)
    fr = [s[:, k * c.w:(k + 1) * c.w] for k in range(n)]
    if d in MIRROR:
        fr = [f[:, ::-1].copy() for f in fr]
    return fr


def cmd_sheet(a):
    c = Creature(a.dir)
    rows = SHEET_ROWS[c.view]
    cycles = [a.cycle] if a.cycle else [x for x in R.CYCLE_ORDER if x in c.cycles]
    os.makedirs(c.p("out", "gif"), exist_ok=True)
    done = 0
    plan = c.load_plan()
    for cyc in cycles:
        open_gens = [g["id"] for g in plan["gens"] if g.get("cycle") == cyc and not g.get("extracted")]
        if open_gens:
            print(f"{cyc}: faltam extrair {', '.join(open_gens)}; pulado")
            continue
        strips = {d: load_strip(c, cyc, d) for d in rows}
        missing = [d for d in rows if strips[d] is None and d not in MIRROR]
        if missing:
            print(f"{cyc}: faltam as tiras {', '.join(DIR_NAME[d] for d in missing)}; pulado")
            continue
        n = R.n_frames(c.body, cyc)
        sheet = np.zeros((c.h * len(rows), c.w * n, 4), np.uint8)
        for r, d in enumerate(rows):
            for k, f in enumerate(strips[d]):
                sheet[r * c.h:(r + 1) * c.h, k * c.w:(k + 1) * c.w] = f
        base = f"{c.name}_{cyc}"
        sp = c.p("out", f"{base}.png")
        Image.fromarray(sheet).save(sp)
        cy = R.CYCLES[cyc]
        meta = {"image": os.path.basename(sp), "frameWidth": c.w, "frameHeight": c.h, "framesPerRow": n,
                "rows": rows, "rowNames": [DIR_NAME[d] for d in rows], "frameDurationMs": cy["ms"], "loop": cy["loop"],
                "anchor": "bottom" if c.apoio == "chao" else "center", "body": c.body, "cycle": cyc}
        if cyc == "idle" and "move" not in c.cycles:
            meta["useFor"] = ["idle", "move"]
            meta["note"] = "sem animação de mover: a criatura desliza, então o jogo usa esta folha também ao se mover"
        json.dump(meta, open(c.p("out", f"{base}.meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        scale = max(2, 192 // max(c.w, c.h))
        together = []
        for k in range(n):
            row = np.zeros((c.h, (c.w + 4) * len(rows), 4), np.uint8)
            for r, d in enumerate(rows):
                row[:, r * (c.w + 4):r * (c.w + 4) + c.w] = strips[d][k]
            together.append(row)
        leak = save_gif(together, c.p("out", "gif", f"{base}_all.gif"), cy["ms"], cy["loop"], scale)
        for d in rows:
            leak += save_gif(strips[d], c.p("out", "gif", f"{base}_{d}.gif"), cy["ms"], cy["loop"], scale)
        if meta.get("useFor"):
            print(f"{cyc}: também serve para mover (useFor no meta), porque a criatura desliza")
        print(f"{cyc}: folha {sp} ({len(rows)} linhas {'/'.join(rows)}, {n} quadros de {c.w}x{c.h}, {cy['ms']} ms);"
              f" gif {c.p('out', 'gif', base + '_all.gif')} (magenta visível: {leak})")
        done += 1
    print(f"SHEET OK: {done} folha(s)" if done else "SHEET: nenhuma folha completa ainda")


# ---------------------------------------------------------------- trocar um quadro
def cmd_frame(a):
    """Põe numa tira a cópia de outro quadro da mesma tira (um quadro que saiu errado, num ciclo que repete)."""
    c = Creature(a.dir)
    gen = get_gen(c, a.gen)
    if gen["type"] != "cycle":
        raise SystemExit("frame é para as tiras de um ciclo")
    d = a.direction or (gen["dirs"][0] if len(gen["dirs"]) == 1 else None)
    if d not in gen["dirs"]:
        raise SystemExit(f"--direction é uma de: {', '.join(gen['dirs'])}")
    n = R.n_frames(c.body, gen["cycle"])
    if not (1 <= a.copy <= n and 1 <= a.to <= n) or a.copy == a.to:
        raise SystemExit(f"--copy e --to são quadros diferentes, de 1 a {n}")
    pth = c.p("strips", f"{gen['cycle']}_{d}.png")
    if not os.path.exists(pth):
        raise SystemExit(f"sem tira: {pth} (extraia a geração primeiro)")
    s = rgba(pth)
    k = 1
    while os.path.exists(keep := c.p("strips", f"{gen['cycle']}_{d}_antes_frame{'' if k == 1 else k}.png")):
        k += 1
    Image.fromarray(s).save(keep)
    w = c.w
    s[:, (a.to - 1) * w:a.to * w] = s[:, (a.copy - 1) * w:a.copy * w]
    Image.fromarray(s).save(pth)
    plan = c.load_plan()
    for g in plan["gens"]:
        if g["id"] == gen["id"]:
            g.setdefault("frames_copied", {})[f"{d}{a.to}"] = a.copy
    c.save_plan(plan)
    print(f"tira {R.CYCLES[gen['cycle']]['nome']} {DIR_NAME[d]}: quadro {a.to} agora é a cópia do quadro {a.copy} -> {pth}")
    print(f"a tira de antes ficou em {keep}; um novo extract desta geração volta a imagem toda e desfaz a troca")
    print("FRAME OK")


def cmd_volta(a):
    """A imagem de antes de uma correção volta a ser a atual; a de agora fica guardada no lugar dela."""
    c = Creature(a.dir)
    gen = get_gen(c, a.gen)
    r = AC.troca(c.p("raw"), gen["id"], a.to, gen)
    if not r:
        return
    if r[1]:
        plan = c.load_plan()
        plan["gens"] = [r[1] if x["id"] == gen["id"] else x for x in plan["gens"]]
        c.save_plan(plan)
        c.carta(r[1])
    print(f"VOLTA OK: agora cria.py check --gen {gen['id']} --extract monta tudo com ela")


# ---------------------------------------------------------------- status
def cmd_status(a):
    c = Creature(a.dir)
    plan = c.load_plan()
    if not plan["gens"]:
        print("sem plano: rode cria.py plan")
        return
    print(f"{c.name}: corpo {c.body}, quadro {c.w}x{c.h}, vista {c.view}, apoio {c.apoio}, "
          f"paleta {'travada (' + str(len(c.sheet['palette_hex'])) + ' cores)' if c.sheet.get('palette_hex') else 'ainda não travada'}")
    nxt = None
    for g in plan["gens"]:
        state = "extraída" if g.get("extracted") else ("imagem em raw/, falta conferir" if os.path.exists(c.raw(g["id"])) else "a gerar")
        if not g.get("extracted") and nxt is None:
            nxt = g["id"]
        print(f"  {g['id']:<10} {'+'.join(g['dirs']):<6} {state}")
    if nxt and nxt != "ref1" and c.sheet_sides() and not c.sheet.get("folha_aprovada") and not c.started():
        print("antes da animação: cria.py approve (a folha de 4 poses final, entregue pronta, e o sim do usuário)")
    AC.mostra(c.p("ficha.json"))
    if nxt:
        if nxt != "ref1" and not c.sheet.get("palette_hex"):
            print("antes do próximo ciclo: cria.py palette (paleta do ref1)")
        g = get_gen(c, nxt)
        if g["type"] == "cycle" and g["cycle"] not in (c.sheet.get("movimento_aprovado") or []) and not comecado(c, g):
            print(f"antes da metade 1: cria.py movimento --cycle {g['cycle']} (o GIF dos manequins, e o sim do usuário)")
        print(f"próxima: cria.py prompt --gen {nxt}")
    else:
        print("todas extraídas: cria.py sheet")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="confere Python, pillow, numpy, as imagens de acabamento e os bonecos")
    ES.add_command(sub, ES.cmd_style)
    p = sub.add_parser("bodies", help="lista os corpos, os tamanhos e os ciclos")
    p.set_defaults(fn=cmd_bodies)
    p = sub.add_parser("new", help="cria a pasta e a ficha de uma criatura")
    p.add_argument("--dir", required=True)
    p.add_argument("--body", required=True, choices=list(R.BODIES))
    p.add_argument("--size", help="pequeno, medio, grande ou LxA em pixels do jogo")
    p.add_argument("--view", choices=list(VIEW_DIRS))
    p.add_argument("--tipo", help="o tipo de boneco do corpo (quadrupede: cao, gato, porco ou raposa; voador: morcego, passaro ou gaviao;"
                   " flutuante: fantasma ou grande)")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("plan", help="divide os ciclos em gerações e desenha as cartas com os bonecos")
    p.add_argument("--dir", required=True)
    p.add_argument("--redo", action="append", help="o pedido inteiro de novo, numa conversa nova (guarda a imagem como tentativa); só quando o Gemini repete a mesma imagem")
    p.add_argument("--sem-pele", action="store_true", help="os manequins das animações em cinza, sem a criatura aprovada")
    p.set_defaults(fn=cmd_plan)
    for name, fn, hlp in (("prompt", cmd_prompt, "imprime as imagens, o formato e o prompt de uma geração"),
                          ("check", cmd_check_cmd, "confere a imagem que voltou do site"),
                          ("extract", cmd_extract, "extrai os quadros da imagem")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("--dir", required=True)
        p.add_argument("--gen", required=True)
        if name == "prompt":
            p.add_argument("--imagem1", choices=["folha", "recorte"], default="folha",
                           help="num ciclo: a folha de poses aprovada, inteira (padrão), ou só o recorte da direção (plano B)")
        if name != "prompt":
            p.add_argument("--image", help="outra imagem em vez de raw/<geração>.png")
            p.add_argument("--no-palette", action="store_true", help="não leva as cores à paleta")
            p.add_argument("--sem-snap", action="store_true", help="extrai a imagem como veio, sem o snapper")
            p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")
            p.add_argument("--escala", choices=ESCALAS, default="auto",
                           help="auto: para se o pixel do desenho for fino demais; desenho: todo o detalhe, num arquivo à parte;"
                                " 1: força o tamanho da ficha, com borrão")
        if name == "check":
            p.add_argument("--extract", action="store_true", help="se passar, já extrai")
            AC.opcao(p)
            MC.opcoes(p)
        p.set_defaults(fn=fn)
    p = sub.add_parser("volta", help="a imagem de antes de uma correção volta ao lugar; a de agora fica guardada")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.add_argument("--to", type=int, help="o número da imagem guardada; sem --to, lista")
    p.set_defaults(fn=cmd_volta)
    p = sub.add_parser("approve", help="monta a folha de poses final em entrega/; --aprovada libera a animação")
    p.add_argument("--dir", required=True)
    p.add_argument("--aprovada", action="store_true", help="o usuário já viu a folha pronta e disse sim")
    p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("movimento", help="o GIF dos manequins de um ciclo, para aprovar antes de gerar; --aprovado libera a metade 1")
    p.add_argument("--dir", required=True)
    p.add_argument("--cycle", required=True, choices=list(R.CYCLE_ORDER))
    p.add_argument("--aprovado", action="store_true", help="o usuário já viu o movimento e disse sim")
    p.set_defaults(fn=cmd_movimento)
    p = sub.add_parser("palette", help="trava a paleta da criatura a partir do ref1")
    p.add_argument("--dir", required=True)
    p.add_argument("--image", help="outra imagem em vez de raw/ref1.png")
    p.add_argument("--colors", type=int)
    p.add_argument("--own", action="store_true", help="não junta com a paleta do projeto")
    p.set_defaults(fn=cmd_palette)
    p = sub.add_parser("sheet", help="monta a folha e os GIFs de cada ciclo pronto")
    p.add_argument("--dir", required=True)
    p.add_argument("--cycle", choices=list(R.CYCLE_ORDER))
    p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("frame", help="troca um quadro de uma tira pela cópia de outro quadro da mesma tira")
    p.add_argument("--dir", required=True)
    p.add_argument("--gen", required=True)
    p.add_argument("--direction", help="a direção da tira, quando a geração tem mais de uma (S, E ou N)")
    p.add_argument("--copy", type=int, required=True, help="o quadro que vai ser copiado (1, 2...)")
    p.add_argument("--to", type=int, required=True, help="o quadro que vai ser trocado")
    p.set_defaults(fn=cmd_frame)
    p = sub.add_parser("status", help="o que já foi gerado e o que falta")
    p.add_argument("--dir", required=True)
    p.set_defaults(fn=cmd_status)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    a.fn(a)


if __name__ == "__main__":
    main()
