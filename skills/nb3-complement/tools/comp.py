"""Ferramentas da skill nb3-complement: o manequim em qualquer ação e, depois, a mesma ação com o personagem.

Uma AÇÃO mora numa pasta (pixel_acoes/<ação>/) com acao.json e manequim/ (a folha, a prévia e os GIFs do boneco). Um
PERSONAGEM mora na mesma pasta que a nb3-humanoid usa (pixel_chars/<nome>/, com ficha.json, raw/poses.png e
refs/pose_*.png); a ação dele fica em acoes/<ação>/ dentro dela, com plan.json, cards/, raw/, strips/ e out/.

    python comp.py doctor                                              (confere o ambiente; primeiro passo da sessão)
    python comp.py actions                                             (as ações prontas da biblioteca)
    python comp.py action    --action pixel_acoes/x [--from brindar_cha]   (cria a ação, vazia ou a partir de uma pronta)
    python comp.py mannequin --action pixel_acoes/x [--arch studio_64] [--view iso8] [--dirs SE,NE]   (desenha e confere)
    python comp.py style     --from pixel_chars/x                      (o estilo do projeto; --new cria)
    python comp.py new       --char pixel_chars/x --arch studio_64 --view iso8   (só se o personagem ainda não existe)
    python comp.py refs      --char pixel_chars/x --sheet art/x.png --frames 3 --names S,N,E
    python comp.py prompt    --char pixel_chars/x --poses C            (a folha de 4 poses do personagem)
    python comp.py check     --char pixel_chars/x --poses
    python comp.py approve   --char pixel_chars/x [--aprovada]         (a folha de 4 poses final; o sim libera a animação)
    python comp.py palette   --char pixel_chars/x
    python comp.py plan      --char pixel_chars/x --action pixel_acoes/x [--dirs SE] [--redo SE_h0]
    python comp.py movimento --char pixel_chars/x --action x [--aprovado]   (o GIF dos 8 manequins; o sim libera a primeira imagem)
    python comp.py prompt    --char pixel_chars/x --action x --gen SE_h0
    python comp.py check     --char pixel_chars/x --action x --gen SE_h0 --extract   (confere e, se passar, já extrai)
    python comp.py check     --char pixel_chars/x --action x --gen SE_h0 --corrigir [--oque '...']   (o pedido de correção para a mesma conversa)
    python comp.py guarda    --char pixel_chars/x --poses | --action x --gen SE_h0     (antes de corrigir: a imagem de agora fica guardada)
    python comp.py volta     --char pixel_chars/x --poses | --action x --gen SE_h0 --to 1
    python comp.py frame     --char pixel_chars/x --action x --dir SE --copy 3 --to 4
    python comp.py sheet     --char pixel_chars/x --action x
    python comp.py status    --char pixel_chars/x [--action x]
"""

import argparse
import json
import os
import re
import shutil
import sys


def _doctor():
    """Roda antes de importar numpy e pillow, para mostrar o que falta mesmo sem eles."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def body():
        import hashlib
        import formats as F
        import manequim as M
        got = []
        for arch in F.FORMATS:
            h = hashlib.sha256()
            for d in F.DIRS:
                im, _ = M.render(M.BODIES[arch], M.solve(M.BODIES[arch], {}), d, "iso8")
                h.update(im.tobytes())
            if h.hexdigest()[:12] != STANDING[arch]:
                return False, f"o manequim parado de {arch} mudou", ("ele tem de sair igual ao da nb3-humanoid; se a mudança"
                                                                     " foi de propósito, atualize STANDING em comp.py")
            got.append(arch)
        return True, ", ".join(got) + " (parado, igual ao da nb3-humanoid)", ""

    def lib():
        import acoes as A
        import manequim as M
        n = 0
        for name in A.library():
            a = A.load(os.path.join(A.LIB, name + ".json"))
            if a["nome"] != name:
                return False, f"{name}.json tem o nome {a['nome']}", "o nome da ação é o do arquivo"
            for p in A.solve_all(a, M.BODIES["studio_64"]):
                M.render(M.BODIES["studio_64"], p, "SE")
            n += 1
        return True, f"{n} ações prontas", ""

    def style_images():
        import formats as F
        from PIL import Image
        n = 0
        for arch in F.FORMATS:
            for path in (F.style_image(arch), F.style_poses_image(arch)):
                if os.path.exists(path):
                    with Image.open(path) as im:
                        im.verify()
                    n += 1
                elif path == F.style_image(arch):
                    return False, f"falta {path}", "baixe a skill de novo"
        return True, f"{n} em cards/style", ""

    def tools():
        import aceite, conserto, emenda, grade, mesmo_chat, palette, previa, prompts, roupa, snap  # noqa: F401,E401
        return True, "aceite, conserto, emenda, grade, mesmo_chat, palette, previa, prompts, roupa, snap", ""

    doctor.run("nb3-complement", [("manequim", body), ("biblioteca de ações", lib), ("imagens de acabamento", style_images),
                                    ("ferramentas", tools), ("estilo do projeto", doctor.style_check)])


# a assinatura do manequim parado de cada formato (conferido pixel por pixel com o da nb3-humanoid)
STANDING = {"chibi_32": "f1a1af226c71", "cozy_48": "7ed2688bf0a6", "studio_64": "c6d7a4a0fda9", "heroic_128": "052d2b464369"}


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageSequence  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aceite as AC  # noqa: E402
import acoes as A  # noqa: E402
import conserto as CO  # noqa: E402
import emenda as E  # noqa: E402
import estilo as ES  # noqa: E402
import formats as F  # noqa: E402
import grade as G  # noqa: E402
import manequim as M  # noqa: E402
import mesmo_chat as MC  # noqa: E402
import palette as PAL  # noqa: E402
import previa as PV  # noqa: E402
import prompts as P  # noqa: E402
import roupa as RP  # noqa: E402

OUTLINE = (26, 24, 32, 255)
ROWS = ["S", "SE", "E", "NE", "N", "NW", "W", "SW"]
POSE_TOL = 0.15         # altura da figura na folha de poses até 15% fora da do formato ainda passa
SCALE_TOL = 0.10        # o site desenhou até 10% maior ou menor que o manequim (o cabelo já muda isso): fica como está
FINE = 0.80             # pixel do desenho abaixo de 80% do da grade: sai também a tira no pixel do desenho
PANEL = (232, 226, 210)
BIG = (176, 136)        # a tela em que os quadros são medidos, folgada, e quanto o chão sobe nela
BIG_UP = 24
QUADROS = 8             # toda animação tem 8 quadros; uma ação começada antes com 4 segue com os dela (plan.json, frames)
TEMPLATE = {
    "nome": "", "titulo": "", "en": "", "quadros": 8, "ms": 150, "repete": True, "direcoes": ["SE"],
    "base": {"postura": "em_pe"},
    "chaves": [{"quadro": 1, "texto": ""}, {"quadro": 5, "texto": ""}],
}


# ---------------------------------------------------------------- personagem e ação
def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()


def same_image(a, b):
    x, y = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    return x.size == y.size and x.tobytes() == y.tobytes()


class Char:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Um personagem da nb3-humanoid já tem uma; para começar um aqui: comp.py new"
                             f" --char {path} --arch <formato> --view <vista>")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        self.name = self.sheet.get("name") or os.path.basename(self.dir)
        self.base = self.sheet["arch"]
        self.arch = self._grid_arch()
        self.view = self.sheet["view"]
        self.f = F.fmt(self.arch)
        if self.view not in F.VIEWS:
            raise SystemExit(f"a vista {self.view} não tem manequim nesta skill. Há: {', '.join(F.VIEWS)}")
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))

    def _grid_arch(self):
        """O cozy_48 pede a grade de 128x96, em que o site o desenha. Um personagem começado antes dela, sem "grade" na ficha, continua na de
        140x105, para as imagens novas combinarem com as que ele já tem (a mesma conta da nb3-humanoid)."""
        grade = self.sheet.get("grade")
        if self.base != "cozy_48" or grade == "128x96":
            return self.base
        if grade not in (None, "140x105"):
            raise SystemExit(f'a grade da ficha é "128x96" ou "140x105", não {grade!r}')
        raw = os.path.join(self.dir, "raw")
        started = os.path.isdir(raw) and any(n.lower().endswith(".png") for n in os.listdir(raw))
        return "cozy_48_140" if grade or started else self.base

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def outline(self):
        return ES.outline_rgba(self.style, OUTLINE, self.sheet.get("palette_hex"))

    def has_poses(self):
        return all(os.path.exists(self.p("refs", f"pose_{d}.png")) for d in F.POSE_ORDER)

    def final_sheet(self):
        """A folha de 4 poses final, a mesma da nb3-humanoid: o usuário a recebe pronta e dela parte toda animação."""
        return self.p("entrega", "folha_4_poses.png")

    def save_sheet_choice(self, key, value):
        fp = self.p("ficha.json")
        sheet = json.load(open(fp, encoding="utf-8"))
        sheet[key] = value
        json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        self.sheet[key] = value

    def started(self):
        """Já tem tira extraída, de uma ação daqui ou de um ciclo da nb3-humanoid: a folha dele já tinha sido aprovada."""
        where = [self.p("strips")]
        if os.path.isdir(self.p("acoes")):
            where += [self.p("acoes", n, "strips") for n in os.listdir(self.p("acoes"))]
        return any(f.endswith(".png") for w in where if os.path.isdir(w) for f in os.listdir(w))

    def pose_ref(self, d, crop=False):
        """A Imagem 1 de uma direção: a folha de 4 poses aprovada, inteira. Com crop, só o recorte da pose (o plano B).
        Devolve (caminho, folha inteira?)."""
        pose = F.POSE_FOR[d]
        src, part, final = self.p("raw", "poses.png"), self.p("refs", f"pose_{pose}.png"), self.final_sheet()
        if not (os.path.exists(part) or os.path.exists(src)):
            raise SystemExit(f"falta {part}: o personagem precisa da folha de 4 poses aprovada (comp.py prompt --char ... --poses"
                             " A|B|C, depois comp.py check --char ... --poses)")
        if crop or not os.path.exists(src):      # sem a imagem da folha só há os recortes
            if not os.path.exists(part):
                raise SystemExit(f"sem o recorte {part}: rode comp.py check --char <pasta> --poses")
            return part, False
        if "folha_aprovada" not in self.sheet and self.started():
            os.makedirs(self.p("entrega"), exist_ok=True)
            Image.open(src).convert("RGB").save(final)
            self.save_sheet_choice("folha_aprovada", True)
            print("personagem começado antes da folha inteira: a folha dele já estava aprovada e passa a ir inteira")
        if not self.sheet.get("folha_aprovada") or not os.path.exists(final):
            raise SystemExit("a animação parte da folha de 4 poses final, e ela ainda não foi aprovada.\n"
                             "  1. comp.py approve --char <pasta> monta entrega/folha_4_poses.png: entregue essa imagem pronta ao usuário\n"
                             "  2. com o sim dele, comp.py approve --char <pasta> --aprovada libera a animação")
        if not same_image(src, final):
            raise SystemExit("raw/poses.png mudou depois da aprovação: rode comp.py approve --char <pasta>, entregue a folha nova "
                             "ao usuário e, com o sim dele, approve --aprovada")
        return final, True


    def nativa(self):
        """A folha aprovada com 1 pixel por bloco."""
        if not hasattr(self, "_nativa"):
            self._nativa = RP.R.nativa(self.final_sheet(), self.f["poses_grid"])
        return self._nativa

    def recorte(self, grid, aspect):
        """A Imagem 1 da animação: as 4 poses aprovadas, sem o fundo do site, no mesmo bloco dos manequins desta grade."""
        a = RP.recorte(self.nativa(), grid, F.chao(self.arch, grid))
        path = self.p("entrega", f"folha_recortada_{grid[0]}x{grid[1]}.png")
        k = F.escala(grid, aspect)
        Image.fromarray(a).resize((grid[0] * k, grid[1] * k), Image.NEAREST).save(path)
        return path

    def pode_vestir(self):
        return bool(self.sheet.get("folha_aprovada")) and os.path.exists(self.final_sheet())


def tons_do_objeto(sheet, act):
    """As cores que a ficha dá ao objeto da mão, para o manequim o mostrar com elas: {tom: rgb}."""
    out = {}
    for _, k in A.keys_of(act):
        for s in ("objeto_d", "objeto_e"):
            if isinstance(k.get(s), str):
                for tom, h in P.objeto(sheet, k[s])[1].items():
                    if tom not in RP.OBJETO or not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(h)):
                        raise SystemExit(f"objetos.{k[s]}.cores: use claro, medio e escuro, cada um com um hex como #AEB9CB")
                    out[tom] = tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return out


def action_path(where, char=None):
    """A ação por pasta (pixel_acoes/x), por arquivo ou pelo nome de uma da biblioteca."""
    for p in (where, os.path.join(where, "acao.json"), os.path.join(A.LIB, where + ".json")):
        if os.path.isfile(p):
            return p
    raise SystemExit(f"não achei a ação '{where}'. Crie com: comp.py action --action pixel_acoes/<nome>, ou use uma pronta"
                     " (comp.py actions)")


class Dressed:
    """Uma ação vestida num personagem: a cópia da ação, o plano e as pastas dela."""

    def __init__(self, c, name):
        self.c = c
        self.name = os.path.basename(os.path.normpath(name))
        self.dir = c.p("acoes", self.name)
        if not os.path.exists(self.p("plan.json")):     # só a versão de 4 (ou de 8) foi planejada: é ela
            alt = [x for x in (f"{self.name}_4q", f"{self.name}_8q") if os.path.exists(c.p("acoes", x, "plan.json"))]
            if len(alt) == 1:
                self.name = alt[0]
                self.dir = c.p("acoes", self.name)
        fp = self.p("plan.json")
        if not os.path.exists(fp):
            raise SystemExit(f"a ação {self.name} ainda não tem plano neste personagem: comp.py plan --char {c.dir} --action {name}")
        self.plan = json.load(open(fp, encoding="utf-8"))
        self.act = A.as_frames(A.load(self.p("acao.json")), self.plan.get("frames"))
        self.body = M.BODIES[c.arch]
        self.poses = A.solve_all(self.act, self.body)
        self.cell = tuple(self.plan["cell"])
        self.foot = self.plan["foot"]
        self.n = self.act["quadros"]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def save(self):
        json.dump(self.plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def gen(self, gid):
        for g in self.plan["gens"]:
            if g["id"] == gid:
                return g
        raise SystemExit(f"a geração {gid} não está no plano. Há: {', '.join(g['id'] for g in self.plan['gens'])}")

    def roupa(self, d):
        """O personagem vestido nesta direção (roupa.Acao)."""
        if not hasattr(self, "_roupas"):
            self._roupas = {}
        if d not in self._roupas:
            c = self.c
            self._roupas[d] = RP.Acao(c.arch, c.view, c.nativa(), c.sheet, d, tons_do_objeto(c.sheet, self.act))
        return self._roupas[d]

    def man(self, d, k):
        """O manequim do quadro k no quadro do jogo: vestido, se o plano é de manequim vestido."""
        w, h = self.cell
        if self.plan.get("vestido"):
            if not hasattr(self, "_mans"):
                self._mans = {}
            if (d, k) not in self._mans:
                self._mans[d, k] = vestido(self.roupa(d), self.poses[k], w, h, self.foot - (self.body["foot_y"] + h - self.body["cell"]))
            return self._mans[d, k]
        im, _ = M.render(self.body, self.poses[k], d, F.cam(self.c.view, d), w, h, dy=self.foot - (self.body["foot_y"] + h - self.body["cell"]))
        return np.array(im)


def vestido(ac, pose, w, h, dy):
    """Um quadro vestido, em RGBA, com o xadrez."""
    o = ac.quadro(pose, w, h, dy)
    Y, X = np.mgrid[:h, :w]
    out = np.dstack([ac.pinta(o, X, Y), np.where(o > 0, 255, 0).astype(np.uint8)])
    out[o == 0] = 0
    return out


# ---------------------------------------------------------------- o manequim
def big_size(body):
    """A tela de medir de cada formato: (largura, altura, quanto o chão sobe)."""
    return (360, 290, 54) if body["cell"] > 64 else BIG + (BIG_UP,)


def big_frames(body, poses, d, view):
    w, h, up = big_size(body)
    out, cut = [], []
    for i, p in enumerate(poses, 1):
        im, c = M.render(body, p, d, F.cam(view, d), w, h, dy=-up)
        out.append(im)
        if c:
            cut.append(i)
    if cut:
        raise SystemExit(f"o corpo sai da tela nos quadros {', '.join(map(str, cut))}; confira os números da pose")
    return out


def big_origin(body):
    w, h, up = big_size(body)
    return w // 2, int(round(body["foot_y"])) + h - body["cell"] - up


def frame_size(body, boxes):
    """O quadro do jogo: o do formato, ou maior quando a ação passa dele. O chão fica à mesma distância da base."""
    cell = body["cell"]
    under = cell - int(round(body["foot_y"]))
    half = max(max(-b[0], b[2]) for b in boxes) + 3
    up = max(-b[1] for b in boxes) + 4
    down = max(max(b[3] for b in boxes) + 2, under)
    w = max(cell, 2 * half)
    w += w % 2
    h = max(cell, up + down)
    h += h % 2
    return (w, h), h - down


def split(frames, cap):
    """Os quadros de uma direção divididos em imagens de até cap. Uma imagem em que todos os quadros são iguais a outros já
    pedidos não precisa ser gerada: a animação passa duas vezes pelo mesmo gesto. Devolve (partes, {quadro: de qual copia})."""
    n = len(frames)
    parts, copies = [], {}
    raw = [im.tobytes() for im in frames]
    for i in range(0, n, cap):
        ks = list(range(i, min(n, i + cap)))
        have = [k for p in parts for k in p]
        src = {k: min((j for j in have if raw[j] == raw[k]), key=lambda j: ((k - j) % cap != 0, j), default=None) for k in ks}
        if None in src.values():
            parts.append(ks)
        else:
            copies.update(src)
    return parts, copies


def check_dirs(text, default):
    dirs = [d.strip().upper() for d in text.split(",")] if text else list(default)
    bad = [d for d in dirs if d not in F.DIRS]
    if bad:
        raise SystemExit(f"direção {', '.join(bad)}: gere {', '.join(F.DIRS)}; as da esquerda são espelhos e saem sozinhas")
    return [d for d in F.DIRS if d in dirs]


def panel(frames, k, scale, bg=PANEL):
    f = frames[k]
    im = Image.new("RGBA", f.size, bg + (255,))
    im.alpha_composite(f)
    return im.resize((f.width * scale, f.height * scale), Image.NEAREST).convert("RGB")


def save_flat_gif(images, path, ms, loop=True):
    """GIF de imagens opacas (com fundo), sem transparência, com uma paleta só. ms é um número, ou um por imagem."""
    W, H = images[0].size
    tall = Image.new("RGB", (W, H * len(images)))
    for i, im in enumerate(images):
        tall.paste(im, (0, i * H))
    pal = tall.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    qs = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in images]
    dur = list(ms) if isinstance(ms, list) else [ms] * len(qs)
    if not loop:
        dur[-1] = max(ms, 900)
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=dur, loop=0, disposal=1, optimize=False)


def zoom(body, k):
    """Quantas vezes ampliar: no quadro de 128, metade do que se amplia nos outros."""
    return k if body["cell"] <= 64 else (k + 1) // 2


def contact(rows, labels, path, scale=4, cols=None):
    """Todos os quadros lado a lado, numerados, ampliados: é a imagem para olhar quadro a quadro."""
    w, h = rows[0][0].size
    n = len(rows[0])
    cols = cols or min(n, 8)
    lines = (n + cols - 1) // cols
    top = 14
    out = Image.new("RGB", (cols * w * scale, len(rows) * lines * (h * scale + top)), PANEL)
    dr = ImageDraw.Draw(out)
    y = 0
    for r, frames in enumerate(rows):
        for k, f in enumerate(frames):
            x = (k % cols) * w * scale
            yy = y + (k // cols) * (h * scale + top)
            big = f.resize((w * scale, h * scale), Image.NEAREST)
            out.paste(big, (x, yy + top), big)
            dr.text((x + 3, yy + 2), f"{labels[r]} {k + 1}", fill=(120, 40, 30))
        y += lines * (h * scale + top)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    return path


def cmd_actions(a):
    print("ações prontas (comp.py action --from <nome> copia uma para mudar; --action aceita o nome direto):")
    for n in A.library():
        x = A.load(os.path.join(A.LIB, n + ".json"))
        props = ", ".join(sorted({str(k.get(s)) for _, k in A.keys_of(x) for s in ("objeto_d", "objeto_e")
                                  if isinstance(k.get(s), str)}))
        print(f"  {n:<16} {x.get('titulo', '')} ({x['ms']} ms, {'repete' if x['repete'] else 'uma vez'}"
              + (f", na mão: {props}" if props else "") + ")")
    print("toda animação sai com 8 quadros")
    print("posturas:", ", ".join(A.POSTURAS))
    print("lugares da mão: lado, " + ", ".join(M.HANDS) + ", outra, cabo")
    print("objetos de mão:", ", ".join(M.PROPS))


def cmd_action(a):
    folder = os.path.abspath(a.action)
    fp = os.path.join(folder, "acao.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    os.makedirs(folder, exist_ok=True)
    name = os.path.basename(folder)
    if a.source:
        src = action_path(a.source)
        text = open(src, encoding="utf-8").read()
        old = json.loads(text)["nome"]
        open(fp, "w", encoding="utf-8").write(text.replace(f'"nome": "{old}"', f'"nome": "{name}"', 1))
    else:
        t = dict(TEMPLATE, nome=name)
        json.dump(t, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(fp)
    print("escreva \"en\" (a ação numa frase, em inglês) e as chaves (ACOES.md); depois: comp.py mannequin --action " + a.action)


def cmd_mannequin(a):
    fp = action_path(a.action)
    draw_mannequin(a, fp, A.load(fp), QUADROS)


def draw_mannequin(a, fp, act, n):
    native = act["quadros"]
    act = A.as_frames(act, n)
    F.fmt(a.arch)
    body = M.BODIES[a.arch]
    dirs = check_dirs(a.dirs, act["direcoes"])
    poses = A.solve_all(act, body)
    ox, oy = big_origin(body)
    raw = {d: big_frames(body, poses, d, a.view) for d in dirs}
    boxes = {d: F.limits(raw[d], (ox, oy)) for d in dirs}
    (w, h), foot = frame_size(body, list(boxes.values()))
    fr = {d: [im.crop((ox - w // 2, oy - foot, ox - w // 2 + w, oy - foot + h)) for im in raw[d]] for d in dirs}
    if a.out:
        out = os.path.abspath(a.out)
    elif os.path.dirname(os.path.abspath(fp)) == os.path.abspath(A.LIB):
        out = os.path.abspath(os.path.join("pixel_acoes", act["nome"], "manequim"))
    else:
        out = os.path.join(os.path.dirname(os.path.abspath(fp)), "manequim")
    os.makedirs(out, exist_ok=True)
    allrows = [d for d in ROWS if d in dirs or F.MIRROR.get(d) in dirs]
    get = lambda d: fr[d] if d in fr else [im.transpose(Image.FLIP_LEFT_RIGHT) for im in fr[F.MIRROR[d]]]
    n = len(poses)
    sheet = Image.new("RGBA", (w * n, h * len(allrows)))
    for r, d in enumerate(allrows):
        for k, im in enumerate(get(d)):
            sheet.paste(im, (k * w, r * h))
    base = f"{act['nome']}_{a.arch}"
    sp = os.path.join(out, f"{base}.png")
    sheet.save(sp)
    json.dump({"image": os.path.basename(sp), "frameWidth": w, "frameHeight": h, "framesPerRow": n, "rows": allrows,
               "frameDurationMs": act["ms"], "loop": act["repete"], "groundLine": foot, "action": act["nome"], "arch": a.arch},
              open(os.path.join(out, f"{base}.meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{act['nome']}: {act.get('titulo') or act['en']}")
    if "_quais" in act:
        print(f"a ação inteira em {n} quadros: ficam os quadros {', '.join(str(k + 1) for k in act['_quais'])} dos {native}")
    print(f"{n} quadros de {w}x{h}, {act['ms']} ms, {'repete' if act['repete'] else 'uma vez'}; direções {', '.join(dirs)}"
          + (f" (espelhos {', '.join(d for d in allrows if d not in dirs)})" if len(allrows) > len(dirs) else ""))
    for k, p in enumerate(poses, 1):
        print(A.describe(act, body, p, k))
    warn, info = A.report(act, body, poses)
    for x in info:
        print(x)
    for x in warn:
        print("OLHE:", x)
    print("quadro a quadro:", contact([fr[d] for d in dirs], dirs, os.path.join(out, "quadros.png"), scale=zoom(body, 4)))
    gap = 6
    ims = []
    for k in range(n):
        im = Image.new("RGB", ((w + gap) * len(dirs) - gap, h), PANEL)
        for i, d in enumerate(dirs):
            im.paste(fr[d][k], (i * (w + gap), 0), fr[d][k])
        ims.append(im.resize((im.width * zoom(body, 5), im.height * zoom(body, 5)), Image.NEAREST))
    gp = os.path.join(out, "previa.gif")
    save_flat_gif(ims, gp, act["ms"], act["repete"])
    print("prévia:", gp)
    print("folha:", sp)
    imgs, twice = {}, False
    for d in dirs:
        x0, y0, x1, y1 = boxes[d]
        asp, grid, per, rows = F.plan_grid(a.arch, x1 - x0, y1 - y0, n)
        parts, copies = split(raw[d], per * rows)
        imgs[d] = len(parts)
        twice |= bool(copies)
    tot = sum(imgs.values())
    print(f"para vestir um personagem: {tot} {'imagem' if tot == 1 else 'imagens'} no site ("
          + ", ".join(f"{d} {v}" for d, v in imgs.items()) + ")" + ("; a segunda metade repete a primeira e sai por cópia" if twice else ""))
    print("MANEQUIM OK" + (f", com {len(warn)} coisa(s) para olhar" if warn else ""))
    return ims, act, out


# ---------------------------------------------------------------- personagem: ficha, folha de poses, paleta
def cmd_new(a):
    st = ES.find_and_load(os.path.dirname(os.path.abspath(a.char)))
    if st:
        print("estilo do projeto:", st["_path"])
        for key in ("arch", "view"):
            if getattr(a, key) is None:
                setattr(a, key, st.get(key) or None)
    if not (a.arch and a.view):
        raise SystemExit("diga --arch e --view (ou crie o estilo do projeto com comp.py style --new)")
    F.fmt(a.arch)
    fp = os.path.join(a.char, "ficha.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    for sub in ("refs", "raw", "strips", "out"):
        os.makedirs(os.path.join(a.char, sub), exist_ok=True)
    sheet = {"name": os.path.basename(os.path.abspath(a.char)), "arch": a.arch, "view": a.view,
             "role": "", "hair": "", "outfit": "", "accent": "", "skin": "", "face_front": "", "palette": "",
             "face_side": "", "outfit_side": "", "outfit_back": ""}
    if a.arch == "cozy_48":
        sheet["grade"] = "128x96"
    if st and ES.has_palette_text(st):
        print("palette: opcional, porque o estilo do projeto já diz a paleta e a luz; escreva só o que é deste personagem")
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(fp)
    for what, path in F.reference_images(a.arch):
        print(f"REFERÊNCIA do {a.arch} ({what}; mostre ao usuário antes de desenhar o dele): {path}")


def cmd_refs(a):
    c = Char(a.char)
    src = Image.open(a.sheet).convert("RGBA")
    names = a.names.split(",")
    if len(names) != a.frames * a.rows:
        raise SystemExit(f"--names tem {len(names)} nomes; a folha tem {a.frames} x {a.rows} = {a.frames * a.rows} desenhos "
                         "(nomes linha por linha, da esquerda para a direita; use - para pular um desenho)")
    fw, fh = src.width // a.frames, src.height // a.rows
    for i, name in enumerate(names):
        if name in ("-", ""):
            continue
        r, k = divmod(i, a.frames)
        f = src.crop((k * fw, r * fh, (k + 1) * fw, (r + 1) * fh))
        if f.getchannel("A").getextrema()[1] == 0:
            print(f"{name}: vazio, pulado")
            continue
        k2 = max(1, min(900 // f.height, 900 // f.width))
        f = f.resize((f.width * k2, f.height * k2), Image.NEAREST)
        canvas = Image.new("RGBA", (1024, 1024), (255, 0, 255, 255))
        canvas.alpha_composite(f, ((1024 - f.width) // 2, (1024 - f.height) // 2))
        path = c.p("refs", f"current_{name}.png")
        canvas.convert("RGB").save(path)
        print(path, f"(x{k2})")


def show_generation(images, aspect, text, save_as, passo=""):
    for i, (path, what) in enumerate(images, 1):
        flag = "" if os.path.exists(path) else "   <- NÃO EXISTE AINDA"
        print(f"IMAGEM {i}: {path}{flag}\n  legenda: Imagem {i}: {what}")
    if passo:
        print(f"DIGA AO USUÁRIO: {passo}")
    print("CONVERSA: uma nova")
    print(f"FORMATO: {aspect}")
    print(f"SALVAR COMO: {save_as}")
    print("PROMPT:")
    print(text)


def cmd_approve(a):
    """Fecha a folha de 4 poses: confere, monta a imagem final em entrega/ e só com --aprovada libera a animação."""
    c = Char(a.char)
    src = c.p("raw", "poses.png")
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses: {src}")
    if not cmd_check_poses(c, src, a):
        raise SystemExit("a folha não passou na conferência")
    os.makedirs(c.p("entrega"), exist_ok=True)
    same = os.path.exists(c.final_sheet()) and same_image(src, c.final_sheet())
    Image.open(src).convert("RGB").save(c.final_sheet())
    if a.aprovada:
        c.save_sheet_choice("folha_aprovada", True)
        print("folha aprovada:", c.final_sheet(), "- agora a animação pode começar")
    else:
        if not same:
            c.save_sheet_choice("folha_aprovada", False)
        print("folha montada:", c.final_sheet(), "- entregue como imagem pronta e espere o sim; depois rode de novo com --aprovada")


def cmd_palette(a):
    c = Char(a.char)
    src = a.image or c.p("raw", "poses.png")
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses: {src}")
    n = a.colors or PAL.DEFAULT_COLORS.get(c.base, 20)
    project = (c.style or {}).get("palette_hex") or []
    if a.only_style:
        if not project:
            raise SystemExit("o estilo do projeto não tem palette_hex")
        hexes, used = list(project), 0
    else:
        hexes, used = PAL.build(src, n)
    fp = c.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    old = sheet.get("palette_hex")
    if project and not a.only_style and not a.own:
        hexes, from_proj = ES.merge_palette(hexes, project)
        print(f"todas as {len(hexes)} cores são da paleta do projeto" if from_proj == len(hexes) else
              f"{from_proj} das {len(hexes)} cores agora são as da paleta do projeto; as outras são só deste personagem")
    elif c.style and not project and not a.only_style:
        print("o estilo do projeto ainda não tem paleta; para esta ser a do projeto: comp.py style --from "
              f"{a.char} --palette-from {src}")
    sheet["palette_hex"] = hexes
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sw = c.p("out", "palette.png")
    os.makedirs(os.path.dirname(sw), exist_ok=True)
    PAL.swatch(hexes, sw)
    if a.only_style:
        print(f"{len(hexes)} cores, todas da paleta do projeto ({c.style['_path']}):")
    else:
        print(f"{len(hexes)} cores (pedidas {n}), tiradas de {used} px lisos de {os.path.basename(src)}:")
    print(" ".join(hexes))
    if old and old != hexes:
        print("a paleta anterior foi trocada: refaça o extract das gerações já extraídas")
    print("amostra:", sw)


def figure_in(a, box):
    """A figura (não magenta) dentro de uma caixa, sem os pontinhos soltos: (máscara da caixa, bbox) ou (None, None)."""
    x0, y0, x1, y1 = box
    m = ~PAL.is_magenta(a[y0:y1, x0:x1])
    rows, cols = m.sum(1), m.sum(0)
    ys = np.where(rows >= 2)[0]
    xs = np.where(cols >= 2)[0]
    if not len(ys) or m.sum() < 50:
        return None, None
    return m, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def cmd_check_poses(c, image, a_, crop=True):
    """Confere a folha de poses e, se passar, recorta cada pose em refs/pose_<D>.png (a caixa inteira da pose, como o
    site desenhou, no pixel da grade) e grava a prévia no pixel do desenho em out/."""
    import snap as SN
    im = Image.open(image).convert("RGB")
    a = np.asarray(im).astype(int)
    H, W = a.shape[:2]
    aspect, rows, cols = F.poses_layout(c.arch)
    gw, gh = c.f["poses_grid"]
    block = W / gw
    lo, hi = c.f["height"]
    want = 3 / 4 if aspect == "4:3" else 9 / 16
    problems, notes, fix = [], [], []
    print(f"tamanho {W}x{H} (a folha sai em {aspect}, grade {gw}x{gh}, ~{block:.1f} px por pixel do desenho)")
    if abs(H / W - want) > 0.03:
        print(f"TAMANHO: a imagem não é {aspect}   <- o formato escolhido no site foi outro")
        return fecha_poses(c, image, ["formato errado"], [], a_, [("formato", None, 0)])
    if abs(W - F.SITE_WIDTH[aspect]) > 40:
        notes.append(f"largura {W}, o site entrega {F.SITE_WIDTH[aspect]}")
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso   <- a extração precisa de #FF00FF chapado")
        problems.append("fundo")
        fix.append(("fundo", None, 0))
    grey = np.zeros(a.shape[:2], bool)
    for col in F.MANNEQUIN_GREYS:               # os dois tons do xadrez e o do meio
        for step in (-12, 0, 12):
            grey |= np.abs(a - np.array(col) - step).max(2) <= 8
    heights, periods = [], []
    boxes = F.pose_boxes(c.arch, W, H)
    for d, box in zip(F.POSE_ORDER, boxes):
        name = F.POSE_NAME[d]
        m, bb = figure_in(a, box)
        if m is None:
            print(f"{name}: VAZIO   <- não há personagem na caixa {F.POSE_ORDER.index(d) + 1}")
            problems.append(f"{name} vazio")
            fix.append(("vazio", d, 0))
            continue
        x0, y0, x1, y1 = bb
        bw, bh = box[2] - box[0], box[3] - box[1]
        hb = (y1 - y0 + 1) / block
        heights.append(hb)
        line = f"{name}: {hb:.0f} pixels do desenho de altura"
        if y0 <= 2 or y1 >= bh - 3:
            line += "   <- CORTADO: encosta na borda de cima ou de baixo"
            problems.append(f"{name} cortado")
            fix.append(("cortado", d, 0))
        elif x0 <= 1 or x1 >= bw - 2:
            line += "   <- JUNTAS: encosta na caixa da pose vizinha"
            problems.append(f"{name} encosta na vizinha")
            fix.append(("junto", d, 0))
        mid = 0.5 * (lo + hi)
        if abs(hb / mid - 1) > POSE_TOL and not lo - 3 <= hb <= hi + 3:
            line += f"   <- ALTURA: o formato pede {lo} a {hi}; o site desenhou {'maior' if hb > mid else 'menor'}"
            problems.append(f"{name} {'grande' if hb > mid else 'pequeno'}")
            fix.append(("altura", d, round(hb)))
        g = (grey[box[1]:box[3], box[0]:box[2]] & m).sum() / max(1, int(m.sum()))
        if g > 0.25:
            line += f"   <- BONECO CINZA: {g * 100:.0f}% da figura tem o cinza do boneco"
            problems.append(f"{name} boneco cinza")
            fix.append(("boneco", d, 0))
        sub = a[box[1] + y0:box[1] + y1 + 1, box[0]:box[2]]
        per = G.native_period(sub, block * 0.5, block * 2.0)
        periods.append(per)
        line += f", pixel ~{per:.1f} px"
        print(line)
    if heights and max(heights) - min(heights) > 0.1 * max(heights):
        notes.append(f"alturas diferentes entre as poses ({min(heights):.0f} a {max(heights):.0f})")
    if periods:
        med = float(np.median(periods))
        print(f"pixel do desenho: ~{med:.1f} px na imagem (a grade pede {block:.1f})")
        if med < block * 0.8:       # não reprova: o site costuma desenhar mais fino, e a referência vai sem mexer nos pixels
            notes.append("pixel mais fino que o da grade")
        elif med > block * 1.25:
            notes.append("pixel mais grosso que o da grade")
    flat = np.ones(a.shape[:2], bool)
    for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        flat &= np.abs(a - np.roll(np.roll(a, dy, 0), dx, 1)).max(2) <= 12
    fig = ~PAL.is_magenta(a)
    pinkish = PAL.is_magenta(a) & (np.abs(a - [255, 0, 255]).max(2) > 60) & flat
    inner = np.zeros_like(fig)
    inner[6:-6, 6:-6] = True
    pink = (pinkish & inner).sum() / max(1, int(fig.sum())) * 100
    if pink > 0.5 and "fundo" not in problems:
        print(f"ROSA: {pink:.1f}% tem rosa ou lilás parecido com o fundo   <- a extração apaga essas cores; corrigir é trocar a cor na ficha e gerar de novo")
        problems.append("rosa na roupa")
        fix.append(("rosa", None, 0))
    if "boneco cinza" not in " ".join(problems) and not any(k in ("vazio", "junto", "cortado") for k, _, _ in fix):
        low = RP.R.nativa(image, c.f["poses_grid"])[..., 3] > 0         # os pés, no pixel do desenho: 1 bloco de diferença para o boneco passa
        w = low.shape[1] // 4
        ups = {d: RP.R.pes_da_pose(low[:, k * w:(k + 1) * w], d) for k, d in enumerate(F.POSE_ORDER)}
        print("pés, em blocos acima da sola mais baixa: " + ", ".join(
            f"{F.POSE_NAME[d]} {'só um aparece' if n is None else n} (boneco {F.pe_de_tras(c.arch, d)})" for d, n in ups.items()))
        for d, n in ups.items():
            if n is not None and n > F.pe_de_tras(c.arch, d) + 1:
                print(f"PÉ NO AR: na pose de {F.POSE_NAME[d]}, o outro pé está {n} blocos acima, e o boneco pede {F.pe_de_tras(c.arch, d)}")
                if not c.sheet.get("folha_aprovada"):       # numa folha que o usuário já aprovou, só avisa
                    problems.append(f"pé no ar na pose de {F.POSE_NAME[d]}")
                    fix.append(("pé", d, n))
    if not fecha_poses(c, image, problems, notes, a_, fix):
        return False
    print("a mesma pessoa nas 4 poses, a diagonal virada para baixo e para a direita, o lado olhando para a "
          "direita e as costas sem rosto ficam para o olho")
    if not crop:
        return True
    os.makedirs(c.p("refs"), exist_ok=True)
    for d, box in zip(F.POSE_ORDER, boxes):
        path = c.p("refs", f"pose_{d}.png")
        im.crop(box).save(path)
        print(f"pose {F.POSE_NAME[d]} ({d}): {path}")
    pal = c.sheet.get("palette_hex")
    low, info = SN.snap(np.asarray(im.convert("RGBA")), k=PAL.DEFAULT_COLORS.get(c.base, 20),
                        palette=PAL.from_hex(pal) if pal else None, pixel=block, outline=c.outline())
    os.makedirs(c.p("out"), exist_ok=True)
    nat = c.p("out", "poses_nativo.png")
    Image.fromarray(low).save(nat)
    k = 4
    bg = Image.new("RGBA", (low.shape[1] * k, low.shape[0] * k), (40, 38, 46, 255))
    bg.alpha_composite(Image.fromarray(low).resize(bg.size, Image.NEAREST))
    prev = c.p("out", "poses_preview.png")
    bg.convert("RGB").save(prev)
    print(f"no pixel do desenho: {nat} ({low.shape[1]}x{low.shape[0]}); prévia: {prev}")
    return True


def fecha_poses(c, image, problems, notes, a, fix=()):
    """O fim do check da folha de poses: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele; com o sim dele (--corrigir), sai o
    pedido de correção, para a mesma conversa. fix: um item por problema, como prompts.sheet_fix os quer."""
    if getattr(a, "corrigir", False):
        depois = "comp.py check --char <pasta> --poses"

        def guarda():
            n = AC.guarda(c.p("raw"), "poses")
            return f"a folha de agora ficou guardada como poses_tentativa{n}.png; volta com: comp.py volta --char <pasta> --poses --to {n}"
        novos = [k for k, e in enumerate(problems) if not AC.aceito(c.p("ficha.json"), "poses", image, e)]
        if a.oque or not novos:
            f = c.f
            folha = MC.Folha(f["poses_grid"], f["aspect"], [4], igual="as the first request describes it")
            return MC.corrige(a, folha, [], P.REFAZ, P.IGUAIS, guarda, c.p("raw", "poses.png"), depois, "comp.py prompt --poses, numa conversa nova", P.FIXO)
        MC.mostra(P.sheet_fix(c.sheet, c.arch, [fix[k] for k in novos]), c.p("raw", "poses.png"), guarda(), depois)
        return False
    return AC.fecha(c.p("ficha.json"), "poses", image, problems, notes, a,
                    "comp.py check --poses --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)", "comp.py check --char <pasta> --poses", c.sheet,
                    impede=["formato errado"] + [x for x in problems if x.endswith(" vazio")], rotulo="POSES")


def poses_style_image(c, only_front=False):
    """A imagem de acabamento da folha de poses: a âncora do estilo; senão a folha de 4 poses do formato, como o site
    desenhou; senão a imagem de sempre. only_front: só a pose de frente (quando o site copia a folha inteira)."""
    anchor = ES.anchor_path(c.style) if c.style else None
    if anchor:
        return anchor, "style"
    sheet = F.style_poses_image(c.arch)
    if os.path.exists(sheet) and not only_front:
        return sheet, "poses"
    return F.style_image(c.arch), "style"


def prompt_poses(c, a):
    st_path, st_kind = poses_style_image(c, a.acabamento == "frente")
    imgs, aspect, text = P.poses(c.sheet, c.arch, c.view, a.poses, c.style, st_kind)
    paths = []
    for kind, what in imgs:
        if kind == "source":
            if not a.source:
                raise SystemExit("--source <imagem do usuário> é obrigatório em A e B")
            paths.append((os.path.abspath(a.source), what))
        elif kind == "poses":
            paths.append((F.poses_card(c.arch, c.view, c.p("refs", "manequim_poses.png")), what))
        else:
            paths.append((st_path, what))
    show_generation(paths, aspect, text, c.p("raw", "poses.png"))


# ---------------------------------------------------------------- plano
def cmd_plan(a):
    c = Char(a.char)
    src = None
    name = os.path.basename(os.path.normpath(a.action))
    if name == "acao.json":
        name = os.path.basename(os.path.dirname(os.path.abspath(a.action)))
    dest = c.p("acoes", name)
    kept = os.path.join(dest, "acao.json")
    was = json.load(open(os.path.join(dest, "plan.json"), encoding="utf-8")) if os.path.exists(os.path.join(dest, "plan.json")) else {}
    if os.path.exists(kept) and not any(os.path.isfile(x) for x in (a.action, os.path.join(a.action, "acao.json"))):
        src = kept
    else:
        src = action_path(a.action)
    act = A.load(src)
    # 8 quadros sempre; uma ação que já tem imagem do site com outro número acaba como começou
    feitas = os.path.isdir(os.path.join(dest, "raw")) and any(f.endswith(".png") for f in os.listdir(os.path.join(dest, "raw")))
    n = was.get("frames", act["quadros"]) if feitas and was else QUADROS
    first = was.get("base", name)
    if name != first and not feitas:                    # uma versão de 4 quadros planejada antes e ainda sem imagem: passa para a de 8, com o nome da ação
        name, was = first, {}
        dest, kept = c.p("acoes", name), c.p("acoes", name, "acao.json")
        if os.path.exists(os.path.join(dest, "plan.json")):
            was = json.load(open(os.path.join(dest, "plan.json"), encoding="utf-8"))
        print(f"toda animação tem 8 quadros: a ação {name} é a que vale")
    act = A.as_frames(act, n)
    body = M.BODIES[c.arch]
    dirs = check_dirs(a.dirs, act["direcoes"])
    poses = A.solve_all(act, body)
    mudou = False
    for sub in ("cards", "raw", "strips", "out"):
        os.makedirs(os.path.join(dest, sub), exist_ok=True)
    if os.path.abspath(src) != os.path.abspath(kept):
        old = open(kept, encoding="utf-8").read() if os.path.exists(kept) else None
        new = open(src, encoding="utf-8").read()
        if old and old != new:
            mudou = True
            print("a ação mudou desde o último plano: as imagens já feitas são da versão anterior (com o sim do usuário, --redo refaz uma),"
                  " e o movimento volta a esperar a aprovação dele")
        shutil.copyfile(src, kept)
    ox, oy = big_origin(body)
    fp = os.path.join(dest, "plan.json")
    # o manequim vai vestido com o que a folha aprovada mostra; uma ação que já tem imagem do site com o manequim cinza continua com ele
    now = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {}
    begun = any(f.endswith(".png") for f in os.listdir(os.path.join(dest, "raw")))
    dress = c.pode_vestir() and not a.sem_roupa and (now.get("vestido") or not begun or a.vestir)
    if a.vestir and not c.pode_vestir():
        raise SystemExit("para vestir o manequim, a folha de 4 poses precisa estar aprovada (comp.py approve --aprovada)")
    big = None
    if dress:
        w_, h_, up = big_size(body)
        acs = {d: RP.Acao(c.arch, c.view, c.nativa(), c.sheet, d, tons_do_objeto(c.sheet, act)) for d in dirs}
        if any(ac.r is None for ac in acs.values()):
            print("AVISO: não deu para separar as peças da folha (a ficha diz a cor da pele, do cabelo e da roupa com hex?); o manequim vai cinza, em xadrez")
            dress = False
        else:
            big = {}
            for d in dirs:
                big[d] = [Image.fromarray(vestido(acs[d], p, w_, h_, -up)) for p in poses]
                if acs[d].cut:
                    raise SystemExit("o corpo sai da tela; confira os números da pose")
    big = big or {d: big_frames(body, poses, d, c.view) for d in dirs}
    boxes = {d: F.limits(big[d], (ox, oy)) for d in dirs}
    cell, foot = frame_size(body, list(boxes.values()))
    before = {g["id"]: g for g in json.load(open(fp, encoding="utf-8"))["gens"]} if os.path.exists(fp) else {}
    metades = {g["dir"] for g in before.values() if (len({b["row"] for b in g["boxes"]}) < 2 or len(g["boxes"]) < n)
               and (g.get("extracted") or os.path.exists(os.path.join(dest, "raw", f"{g['id']}.png")))}
    gens, copied = [], {}
    for d in dirs:
        x0, y0, x1, y1 = boxes[d]
        w, h = x1 - x0, y1 - y0
        each = [F.limits([im], (ox, oy)) for im in big[d]] if dress else [boxes[d]] * n      # vestido, cada quadro vai no meio do lugar dele
        largo = max(b[2] - b[0] for b in each)
        # os 8 numa imagem só quando cabem; em metades, quando não cabem, quando uma metade desta direção já tem imagem e quando os 4 últimos repetem os 4 primeiros
        inteira = None if d in metades or split(big[d], 4)[1] else F.plan_inteira(c.arch, largo, h, n)
        aspect, grid, per, rows = inteira or F.plan_grid(c.arch, largo, h, n, F.PROVADAS.get(c.arch) if dress else None)
        parts, copies = split(big[d], per * rows)
        halves = len(parts) > 1 or bool(copies)
        if copies:
            copied[d] = {str(k): j for k, j in copies.items()}
        for pi, ks in enumerate(parts):
            pos = F.slots(c.arch, grid, per, rows, boxes[d], len(ks), [each[k][2] - each[k][0] for k in ks])
            g = {"id": f"{d}_h{pi}" if halves else d, "dir": d, "aspect": aspect, "grid": list(grid), "per": per,
                 "boxes": [{"x": x, "y": y, "w": each[k][2] - each[k][0], "h": h, "ox": each[k][0], "oy": y0, "frame": k, "row": r}
                           for (x, y, r), k in zip(pos, ks)]}
            if copies and len(parts) == 1:
                g["repete"] = True
            gens.append(g)
            card = np.zeros((grid[1], grid[0], 3), np.uint8)
            card[:] = F.MAGENTA
            for b in g["boxes"]:
                s = np.array(big[d][b["frame"]].crop((ox + b["ox"], oy + y0, ox + b["ox"] + b["w"], oy + y1)))
                sub = card[b["y"]:b["y"] + h, b["x"]:b["x"] + b["w"]]
                sub[s[..., 3] > 0] = s[..., :3][s[..., 3] > 0]
            if not dress:
                card = F.xadrez(card)
            F.save_card(card, grid, aspect, os.path.join(dest, "cards", f"{g['id']}.png"), c.arch, dress)
    key = lambda g: json.dumps({k: g[k] for k in ("dir", "aspect", "grid", "boxes")}, sort_keys=True)
    for g in gens:
        old = before.get(g["id"])
        if old and old.get("extracted"):
            if key(old) == key(g):
                g["extracted"] = True
            else:
                print(f"AVISO: {g['id']} mudou de lugar ou de tamanho; a imagem antiga não serve mais (com o sim do usuário, --redo {g['id']})")
        if g["id"] in (a.redo or []):
            k = AC.guarda(os.path.join(dest, "raw"), g["id"])
            if k:
                print(f"{g['id']}: a imagem anterior ficou guardada como {g['id']}_tentativa{k}.png; volta com: comp.py volta --gen {g['id']} --to {k}")
            g.pop("extracted", None)
    plan = {"action": name, "base": first, "frames": n, "cell": list(cell), "foot": foot, "dirs": dirs, "gens": gens}
    if copied:
        plan["copias"] = copied
    if dress:
        plan["vestido"] = True
    if was.get("movimento_aprovado") and was.get("frames") == n and not mudou:
        plan["movimento_aprovado"] = True
    json.dump(plan,
              open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{name} em {c.name}: {n} quadros de {cell[0]}x{cell[1]}, direções {', '.join(dirs)}")
    for g in gens:
        px = F.SITE[g["aspect"]][0] / g["grid"][0]
        ks = [b["frame"] + 1 for b in g["boxes"]]
        print(f"  {g['id']:<7} quadros {ks[0]} a {ks[-1]}, {g['aspect']} {g['grid'][0]}x{g['grid'][1]} ({px:.1f} px por pixel do"
              f" desenho) -> cards/{g['id']}.png   [{'extraída' if g.get('extracted') else 'a gerar'}]")
    for d, c_ in copied.items():
        print(f"  {d}: os quadros {', '.join(str(int(k) + 1) for k in c_)} repetem os quadros {', '.join(str(j + 1) for j in c_.values())};"
              " não se geram, o extract copia")
    print(f"PLANO OK: {len(gens)} {'imagem' if len(gens) == 1 else 'imagens'} no site" + (f"; nos outros comandos, --action {name}" if name != first else ""))
    if not plan.get("movimento_aprovado") and not begun:
        print(f"agora: comp.py movimento --char <pasta> --action {name}, o GIF dos manequins para o usuário aprovar antes da primeira imagem")


# ---------------------------------------------------------------- o movimento, antes de gerar
def comecada(v):
    """A ação já tem alguma imagem feita: foi começada antes de a skill mostrar o movimento."""
    return any(g.get("extracted") or os.path.exists(v.raw(g["id"])) for g in v.plan["gens"])


def libera(v, g):
    """Antes da primeira imagem, o usuário aprova o movimento; antes de cada metade seguinte, a metade anterior."""
    if not v.plan.get("movimento_aprovado") and not comecada(v):
        raise SystemExit(f"antes de gerar, o usuário aprova o movimento: comp.py movimento --char <pasta> --action {v.name} monta o GIF dos manequins;"
                         " mostre a ele e pergunte. Com o sim, o mesmo comando com --aprovado")
    irmas = [x for x in v.plan["gens"] if x["dir"] == g["dir"]]
    i = next(k for k, x in enumerate(irmas) if x["id"] == g["id"])
    if i and not irmas[i - 1].get("extracted") and not g.get("extracted") and not os.path.exists(v.raw(g["id"])):
        raise SystemExit(f"a metade {i + 1} só vai depois de a metade {i} ser aprovada: comp.py check --action {v.name} --gen {irmas[i - 1]['id']} --extract"
                         " na imagem que o usuário mandar")


def parte(v, g):
    """Que pedaço da animação esta imagem é, em português."""
    irmas, ks = [x["id"] for x in v.plan["gens"] if x["dir"] == g["dir"]], [b["frame"] + 1 for b in g["boxes"]]
    if len(irmas) < 2:
        return f"a animação inteira, {v.n} quadros" + (f" (os quadros {ks[-1] + 1} a {v.n} repetem estes)" if len(ks) < v.n else "")
    k = irmas.index(g["id"])
    nome = "metade" if len(irmas) == 2 else "parte"
    return f"{nome} {k + 1} de {len(irmas)}, quadros {ks[0]} a {ks[-1]} de {v.n}" + (
        "" if k == len(irmas) - 1 else f"; a {nome} {k + 2} vai depois de esta ser aprovada")


def cmd_movimento(a):
    """O GIF e a fila dos manequins da ação, para o usuário aprovar o movimento antes da primeira imagem."""
    c = Char(a.char)
    v = Dressed(c, a.action)
    if a.aprovado:
        v.plan["movimento_aprovado"] = True
        v.save()
        g = next((x["id"] for x in v.plan["gens"] if not x.get("extracted")), v.plan["gens"][0]["id"])
        print(f"movimento de {v.name} aprovado: agora comp.py prompt --action {v.name} --gen {g}")
        return
    filas = []
    for d in v.plan["dirs"]:
        fila = []
        for k in range(v.n):
            f = v.man(d, k)
            if not v.plan.get("vestido"):
                f = np.dstack([F.xadrez(np.where(f[..., 3:] > 0, f[..., :3], np.array(F.MAGENTA)).astype(np.uint8)), f[..., 3]])
            fila.append(f)
        filas.append(fila)
    gif, png = PV.grava(filas, v.p("out", "manequins"), f"{c.name}_{v.name}", v.act["ms"], v.act["repete"])
    print(f"GIF DOS MANEQUINS: {gif} ({', '.join(F.DIR_NAME[d] for d in v.plan['dirs'])}; {v.n} quadros de {v.act['ms']} ms)")
    print(f"OS QUADROS EM FILA: {png}")
    print("mostre o GIF ao usuário e pergunte se o movimento está bom. Mudar agora não gasta geração. Com o sim: comp.py movimento --char <pasta>"
          f" --action {v.name} --aprovado")


# ---------------------------------------------------------------- prompt
def cmd_prompt(a):
    c = Char(a.char)
    if c.style:
        print("ESTILO DO PROJETO:", c.style["_path"])
    if a.poses:
        return prompt_poses(c, a)
    if not (a.action and a.gen):
        raise SystemExit("use --poses A|B|C (a folha do personagem), ou --action e --gen (uma geração da ação)")
    v = Dressed(c, a.action)
    g = v.gen(a.gen)
    pose = F.POSE_FOR[g["dir"]]
    libera(v, g)
    if v.plan.get("vestido") and a.imagem1 != "recorte":
        return prompt_vestida(c, v, g)
    img1, whole = c.pose_ref(g["dir"], a.imagem1 == "recorte")
    sizes = []
    for b in g["boxes"]:
        m = v.man(g["dir"], b["frame"])[..., 3] > 0
        ys, xs = np.nonzero(m)
        sizes.append((int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1))
    text = P.action(c.sheet, c.arch, c.view, v.act, g, v.body, v.poses, sizes, c.style, whole)
    ks = [b["frame"] + 1 for b in g["boxes"]]
    show_generation([(img1, f"a folha de 4 poses aprovada, inteira (o prompt usa a pose de {F.POSE_NAME[pose]})" if whole else
                      f"a pose de {F.POSE_NAME[pose]} do personagem (só a aparência)"),
                     (v.p("cards", f"{g['id']}.png"), f"o manequim nos quadros {ks[0]} a {ks[-1]} da ação ({F.DIR_NAME[g['dir']]})")],
                    g["aspect"], text, v.raw(g["id"]), parte(v, g))


def prompt_vestida(c, v, g):
    """A geração com o recorte da folha aprovada e os manequins vestidos, na mesma grade."""
    d = g["dir"]
    c.pose_ref(d)                               # para se a folha não está aprovada ou mudou
    ac = v.roupa(d)
    facts = ac.fatos()
    facts["veste"] = ac.lista()
    rows, tops, alto = [], [], {}
    for b in g["boxes"]:
        m = np.nonzero((v.man(d, b["frame"])[..., 3] > 0).any(1))[0]
        up = b["y"] - b["oy"] - v.foot          # do quadro do jogo para a imagem
        tops.append(ac.topo)                    # contado do chão da fileira de cada quadro
        r = alto.setdefault(b["row"], [10 ** 6, 0])
        r[0], r[1] = min(r[0], int(m[0]) + up + 1), max(r[1], int(m[-1]) + up + 1)
        rows.append((ac.topo + up + 1, int(m[-1]) + up + 1))
    facts["lugar"], facts["alturas"] = rows, RP.alturas(tops)
    faixa = [alto[r] for r in sorted(alto)]
    facts["vazio"] = (faixa[0][1] + 1, faixa[1][0] - 1) if len(faixa) > 1 else None
    tons = RP.V._tom_do_olho(np.concatenate(RP.V._blocos_dos_olhos(ac.r)), RP.V._pele(ac.r.pec.p), True) if ac.r.pec.eyes else None
    facts["iris"] = P.cor_dos_olhos(tuple(tons)) if tons else ""
    missing = [en for en, _ in A.props_used(v.act) if not any(P.objeto(c.sheet, k)[0] for k in A.M.PROPS if A.M.PROPS[k]["en"] == en)]
    if missing:
        print("AVISO: a folha não mostra " + ", ".join(missing) + "; descreva na ficha, com as cores, antes de entregar o pedido:"
              ' "objetos": {"espada": {"en": "a straight steel sword: ...", "cores": {"claro": "#...", "medio": "#...", "escuro": "#..."}}}')
    print("MEDIDO NA FOLHA: " + "; ".join(f"{k}: {x}" for k, x in [("altura", facts["altura"])] + list(facts["conta"].items())))
    text = P.vestida(c.sheet, c.arch, c.view, v.act, g, v.body, v.poses, facts, c.style)
    ks = [b["frame"] + 1 for b in g["boxes"]]
    show_generation([(c.recorte(g["grid"], g["aspect"]), "o recorte da folha aprovada, com as 4 poses, no bloco da animação"),
                     (v.p("cards", f"{g['id']}.png"), f"os manequins deste personagem nos quadros {ks[0]} a {ks[-1]} da ação ({F.DIR_NAME[d]})")],
                    g["aspect"], text, v.raw(g["id"]), parte(v, g))


# ---------------------------------------------------------------- leitura de uma imagem gerada
def read_gen(v, g, image, k=1.0):
    """Acha a figura de cada lugar na imagem, lida numa grade k vezes mais grossa que a da carta (k > 1 quando o site
    desenhou maior; k < 1 para ler no pixel mais fino do desenho). A figura são os pedaços cujo centro cai no lugar."""
    gw, gh = g["grid"]
    gw2, gh2 = max(8, round(gw / k)), max(8, round(gh / k))
    kk = gw / gw2
    rgb, _ = G.sample(image, gw2, gh2)
    a = G.remove_magenta(rgb)
    fg = a[..., 3] > 0
    grey = np.zeros(fg.shape, bool)
    for col in F.MANNEQUIN_GREYS + (M.PROP[:3],):
        for tone in (0, 12, -12):               # liso, e os dois tons do xadrez
            x = rgb.astype(int) - np.array(col)
            grey |= np.abs(x - tone).max(-1) <= (7 if tone == 0 else 4)
    rows = sorted({b["row"] for b in g["boxes"]})
    per = g["per"]
    lab, sizes = G.components(fg)
    res = []
    regs = []
    for i, b in enumerate(g["boxes"]):
        c = [x for x in g["boxes"] if x["row"] == b["row"]].index(b)
        r = rows.index(b["row"])
        regs.append((c * gw2 / per, r * gh2 / len(rows), (c + 1) * gw2 / per, (r + 1) * gh2 / len(rows)))
    owner, merged = {}, set()
    for comp in range(1, len(sizes)):
        if sizes[comp] < 2:
            continue
        ys, xs = np.nonzero(lab == comp)
        cy, cx = ys.mean(), xs.mean()
        for i, (x0, y0, x1, y1) in enumerate(regs):
            if x0 <= cx < x1 and y0 <= cy < y1:
                owner[comp] = i
                far = ((xs < x0 - 2) | (xs >= x1 + 2) | (ys < y0 - 2) | (ys >= y1 + 2)).mean()
                if far > 0.15 and sizes[comp] > 40:
                    merged.add(i)
                break
    for i, b in enumerate(g["boxes"]):
        m = np.zeros_like(fg)
        for comp, o in owner.items():
            if o == i:
                m |= lab == comp
        n = int(m.sum())
        bbox, cut = None, False
        if n:
            ys, xs = np.nonzero(m)
            bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            cut = bbox[0] == 0 or bbox[1] == 0 or bbox[2] == gw2 or bbox[3] == gh2
        res.append({"box": b, "mask": m, "n": n, "bbox": bbox, "cut": cut, "merged": i in merged, "pixels": a, "k": kk,
                    "man": v.man(g["dir"], b["frame"]), "grey": float((grey & m).sum()) / max(1, n), "xadrez": F.xadrez_deixado(rgb, m)})
    return res


def bb(m):
    ys, xs = np.nonzero(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(ys) else None


def est_scale(rs):
    rat = []
    for r in rs:
        mb = bb(r["man"][..., 3] > 0)
        if r["n"] and mb:
            gb = (r["bbox"][3] - r["bbox"][1]) * r["k"], (r["bbox"][2] - r["bbox"][0]) * r["k"]
            h, w = mb[3] - mb[1], mb[2] - mb[0]
            rat.append(gb[0] / h if h >= w else gb[1] / w)
    return float(np.median(rat)) if rat else 1.0


def place(v, r, size=None):
    """A figura no quadro do jogo. No tamanho do manequim, ela fica onde o site desenhou e só o pé (ou o corpo no chão)
    vai para a linha do manequim. Desenhada maior ou menor, vai para o lugar do manequim daquele quadro. size: quantas
    vezes o quadro é maior (a tira no pixel do desenho). Devolve (quadro, pixels cortados, ajuste do pé)."""
    w, h = v.cell
    s = 1.0 if size is None else size
    W, H = round(w * s), round(h * s)
    out = np.zeros((H, W, 4), np.uint8)
    ys, xs = np.nonzero(r["mask"])
    if not len(ys):
        return out, 0, 0
    b = r["box"]
    mb = bb(r["man"][..., 3] > 0)
    dy = 0
    if size is not None or abs(r["k"] - 1) < 0.02:
        xx = np.round(xs - (b["x"] - b["ox"] - w / 2) * s).astype(int)
        yy = np.round(ys - (b["y"] - b["oy"] - v.foot) * s).astype(int)
        dy = int(round(mb[3] * s)) - 1 - int(yy.max())
        if abs(dy) > 4 * s * v.body.get("folga", 1.0):
            dy = 0
        yy = yy + dy
    else:
        x0, y0, x1, y1 = r["bbox"]
        xx = xs - x0 + round((mb[0] + mb[2]) / 2 - (x1 - x0) / 2)
        yy = ys - y1 + mb[3]
    ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
    out[yy[ok], xx[ok]] = r["pixels"][ys[ok], xs[ok]]
    return out, int((~ok).sum()), dy


def iou(x, y):
    u = (x | y).sum()
    return float((x & y).sum()) / u if u else 0.0


def read_scaled(v, g, image):
    rs = read_gen(v, g, image)
    k = est_scale(rs)
    if abs(k - 1) < SCALE_TOL:
        k = 1.0
    else:
        rs = read_gen(v, g, image, k)
    for r in rs:
        r["draw"] = place(v, r)[0][..., 3] > 0
    return rs, k


def draw_period(arr, rs, block):
    """O tamanho do pixel do desenho, em px da imagem, medido nas figuras."""
    H, W = arr.shape[:2]
    out = []
    for r in rs:
        if not r["n"]:
            continue
        gh, gw = r["mask"].shape
        x0, y0, x1, y1 = r["bbox"]
        sub = arr[int(y0 * H / gh):int(y1 * H / gh), int(x0 * W / gw):int(x1 * W / gw)]
        if min(sub.shape[:2]) > 40:
            out.append(G.native_period(sub, block * 0.45, block * 1.6))
    return float(np.median(out)) if out else block


# ---------------------------------------------------------------- check
def standing(v, d):
    w, h = v.cell
    im, _ = M.render(v.body, M.solve(v.body, {}), d, F.cam(v.c.view, d), w, h, dy=v.foot - (v.body["foot_y"] + h - v.body["cell"]))
    return np.array(im)[..., 3] > 0


def cmd_check(a):
    c = Char(a.char)
    if a.poses:
        return cmd_check_poses(c, a.image or c.p("raw", "poses.png"), a)
    if not (a.action and a.gen):
        raise SystemExit("use --poses, ou --action e --gen")
    v = Dressed(c, a.action)
    g = v.gen(a.gen)
    image = a.image or v.raw(g["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    ok = check_gen(v, g, image, a)
    if a.extract and not a.corrigir:
        if ok:
            print("---- extract")
            extract_gen(v, g, image, a.sem_snap, a.cores_da_paleta)
        else:
            print(AC.NAO_MONTOU)
    return ok


def check_gen(v, g, image, a):
    im = Image.open(image).convert("RGB")
    W, H = im.size
    arr = np.asarray(im).astype(int)
    asp = g["aspect"]
    want = F.SITE[asp]
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o site grátis dá {want[0]}x{want[1]} em {asp})")
    if abs(W / H - want[0] / want[1]) > 0.03:
        print(f"TAMANHO: a proporção não é {asp}   <- o formato escolhido no site não foi o {asp}")
        return fecha(v, g, image, ["formato errado"], [], a)
    if abs(W - want[0]) / want[0] > 0.05:
        print("TAMANHO: largura diferente da do site   <- se for print de tela ou imagem reduzida, o usuário tem a imagem baixada?")
        notes.append("tamanho")
    border = np.concatenate([arr[:4].reshape(-1, 3), arr[-4:].reshape(-1, 3), arr[:, :4].reshape(-1, 3), arr[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso (chão, cenário, degradê)   <- a extração precisa de #FF00FF chapado")
        problems.append("fundo")
    rs, k = read_scaled(v, g, image)
    block = W / g["grid"][0]
    if abs(k - 1) >= SCALE_TOL:
        print(f"ESCALA: o site desenhou {k:.2f}x o tamanho dos manequins   <- o extract leva cada figura ao tamanho do manequim;"
              " olhe a prévia")
        notes.append(f"desenho {k:.2f}x o tamanho")
    per = draw_period(arr, rs, block)
    print(f"pixel do desenho: ~{per:.1f} px na imagem (a grade pede {block:.1f})")
    if per < block * FINE:
        notes.append("pixel mais fino que o da grade (sai também a tira no pixel do desenho)")
    d = g["dir"]
    stand = standing(v, d)
    good = []
    for i, r in enumerate(rs, 1):
        label = f"quadro {r['box']['frame'] + 1}"
        man = r["man"][..., 3] > 0
        if r["draw"].sum() < 0.25 * man.sum():
            print(f"{label}: VAZIO")
            problems.append("quadro vazio")
            continue
        x0, y0, x1, y1 = r["bbox"]
        r["own"] = iou(r["draw"], man)
        bad = []
        if r["grey"] > 0.35:
            bad.append("MANEQUIM: o site deixou o boneco cinza no lugar do personagem")
            problems.append("manequim no desenho")
        if r["xadrez"] > 0.3:
            bad.append("XADREZ: o site deixou no desenho o xadrez do manequim")
            problems.append("xadrez")
        if r["cut"]:
            bad.append("CORTADO: a figura encosta na borda da imagem")
            problems.append("cortado")
        if r["merged"]:
            bad.append("JUNTOS: a figura encosta na do quadro vizinho")
            problems.append("juntos")
        lost = place(v, r)[1]
        if lost > 0.03 * r["n"]:
            bad.append(f"passa do quadro do jogo: {lost} px ficam de fora")
            notes.append("passa do quadro")
        if r["own"] < 0.45:
            bad.append("a pose bate pouco com a do manequim; olhe")
            notes.append(f"{label} bate pouco")
        print(f"{label}: figura de {round((x1 - x0) * r['k'])}x{round((y1 - y0) * r['k'])}, bate com o manequim {r['own']:.2f}"
              + ("   <- " + "; ".join(bad) if bad else ""))
        good.append(r)
    if len(good) == len(rs) and len(rs) > 1:
        n = len(rs)
        man = [r["man"][..., 3] > 0 for r in rs]
        mm = lambda draws, mans: float(np.mean([iou(x, y) for x, y in zip(draws, mans)]))
        draws = [r["draw"] for r in rs]
        own = mm(draws, man)
        same = np.mean([(x != y).sum() / max(1, x.sum()) for x, y in zip(draws, draws[1:])])
        msame = np.mean([(x != y).sum() / max(1, x.sum()) for x, y in zip(man, man[1:])])
        print(f"média com os manequins: {own:.2f}")
        if same < 0.02 and msame > 0.06:
            print("QUADROS IGUAIS: os quadros não mudam   <- o site repetiu o mesmo desenho")
            problems.append("quadros iguais")
        # o espelho em volta do meio do corpo
        mir = mm([x[:, ::-1] for x in draws], man) if F.FAMILY[d] not in ("front", "back") else 0.0
        st = mm(draws, [stand] * n)
        if mir > own + 0.06 and mir >= st:
            print(f"ESPELHADO: bate melhor virado para o outro lado ({mir:.2f} contra {own:.2f})")
            problems.append("espelhado")
        elif st > own + 0.06:
            print(f"PARADO: o personagem parece parado de pé ({st:.2f}) e não na ação ({own:.2f})   <- o site copiou a Imagem 1")
            problems.append("parado, sem a ação")
        table = np.array([[iou(draws[i], man[j]) for j in range(n)] for i in range(n)])
        alt = max(float(np.mean([table[i, (i + s) % n] for i in range(n)])) for s in range(1, n))
        if alt > own + 0.06:
            print(f"ORDEM: outra ordem dos quadros bate melhor ({alt:.2f} contra {own:.2f})   <- olhe a ordem")
            notes.append("ordem")
        for o in v.plan["gens"]:
            if o["dir"] == d and o["id"] != g["id"] and len(o["boxes"]) == n:
                om = mm(draws, [v.man(d, b["frame"])[..., 3] > 0 for b in o["boxes"]])
                if om > own + 0.05:
                    print(f"ERRADO: as poses são as de {o['id']} ({om:.2f} contra {own:.2f})   <- imagem de outra parte, ou o site"
                          " repetiu a anterior")
                    problems.append(f"poses de {o['id']}")
    if os.path.exists(v.c.final_sheet()):
        o = Image.open(v.c.final_sheet()).convert("RGB")
        o = np.asarray(o if o.size == im.size else o.resize(im.size, Image.NEAREST)).astype(int)
        if (np.abs(o - arr).sum(-1) > 90).mean() < 0.02:
            print("CÓPIA DA FOLHA: o site devolveu a folha de 4 poses parada   <- corrigir é gerar de novo numa conversa nova e, se repetir, "
                  "com prompt --imagem1 recorte")
            problems.append("cópia da folha")
    for other in sorted(os.listdir(v.p("raw"))):
        op = v.p("raw", other)
        if not other.endswith(".png") or os.path.abspath(op) == os.path.abspath(image):
            continue
        o = Image.open(op).convert("RGB")
        if o.size == im.size and (np.abs(np.asarray(o).astype(int) - arr).sum(-1) > 60).mean() < 0.005:
            print(f"CÓPIA: a imagem repete {other}; o site devolveu a anterior (use uma conversa nova)")
            problems.append("cópia")
    return fecha(v, g, image, problems, notes, a)


def folha_mc(g):
    """A imagem como mesmo_chat.py fala dela."""
    rows = sorted({b["row"] for b in g["boxes"]})
    return MC.Folha(g["grid"], g["aspect"], [sum(b["row"] == r for b in g["boxes"]) for r in rows])


def nome_mc(e):
    """O nome curto de um problema do check, como P.REFAZ o conhece."""
    if e.startswith("desenho "):
        return "maior" if float(e.split()[1].rstrip("x").replace(",", ".")) > 1 else "menor"
    return "pixel fino" if e.startswith("pixel mais fino") else "poses" if e.startswith("poses de") or e.endswith("bate pouco") else e


def tira(v, g):
    """Guarda a imagem de agora para a corrigida entrar no lugar dela."""
    n = AC.guarda(v.p("raw"), g["id"])
    g.pop("extracted", None)
    v.save()
    return f"a imagem de agora ficou guardada como {g['id']}_tentativa{n}.png; volta com: comp.py volta --action {v.name} --gen {g['id']} --to {n}"


def fecha(v, g, image, problems, notes, a):
    """O fim do check: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele."""
    gid = g["id"]
    if a.corrigir:
        abertos = [e for e in dict.fromkeys(problems + notes) if not AC.aceito(v.c.p("ficha.json"), f"{v.name}/{gid}", image, e)]
        return MC.corrige(a, folha_mc(g), [nome_mc(e) for e in abertos], P.REFAZ, P.IGUAIS, lambda: tira(v, g), v.raw(gid),
                          f"comp.py check --char <pasta> --action {v.name} --gen {gid} --extract",
                          f"comp.py plan --char <pasta> --action {v.name} --redo {gid}, e comp.py prompt --action {v.name} --gen {gid} numa conversa nova", P.FIXO)
    return AC.fecha(v.c.p("ficha.json"), f"{v.name}/{gid}", image, problems, notes, a,
                    f"comp.py check --action {v.name} --gen {gid} --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)",
                    f"comp.py check --char <pasta> --action {v.name} --gen {gid} --extract", v.c.sheet,
                    impede=("formato errado", "quadro vazio", "cópia", "cópia da folha"))


# ---------------------------------------------------------------- extract
def finish(img, outline, pal, fiel=False):
    """Troca pelo contorno o arroxeado que o fundo magenta deixa na borda (só o pixel que encosta no transparente; o de
    dentro é cor do personagem e fica como o site desenhou), deixa o alfa binário e passa a paleta travada.
    fiel: as cores já são as que o site desenhou (snap.como_desenhado), e aqui não muda nenhuma."""
    img = img.copy()
    if fiel:
        img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
        img[img[..., 3] == 0] = 0
        return img, None
    x = img.astype(int)
    fringe = G.edge(x[..., 3] == 0) & (x[..., 3] > 0) & (x[..., 0] - x[..., 1] > 25) & (x[..., 2] - x[..., 1] > 25)
    img[fringe] = outline
    img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
    img[img[..., 3] == 0] = 0
    info = None
    if pal:
        img, info = PAL.snap(img, pal)
    return img, info


def missing_colors(arr, per, pal):
    """As cores do desenho que a paleta travada não tem (um objeto novo, um tom que a folha de poses não mostrou): lidas
    no miolo de cada pixel do desenho, longe do fundo, juntas por proximidade. Devolve [(hex, % do desenho)]."""
    H, W = arr.shape[:2]
    ys = ((np.arange(int(H / per)) + 0.5) * per).astype(int)
    xs = ((np.arange(int(W / per)) + 0.5) * per).astype(int)
    small = arr[ys][:, xs].astype(int)
    fg = np.abs(small - np.array(F.MAGENTA)).sum(-1) > 220
    inner = fg.copy()                               # o contorno mistura com o magenta e não conta
    for ax in (0, 1):
        for step in (1, -1, 2, -2):
            inner &= np.roll(fg, step, ax)
    px = small[inner]
    if not len(px):
        return []
    P = np.array(PAL.from_hex(pal)).reshape(-1, np.array(PAL.from_hex(pal)).shape[-1])[:, :3].astype(int)
    left = px[np.sqrt(((px[:, None] - P[None]) ** 2).sum(-1)).min(1) > 26]
    out = []
    while len(left) and len(out) < 8:
        near = np.sqrt(((left[:, None] - left[None]) ** 2).sum(-1)) < 22
        i = int(near.sum(1).argmax())
        if near[i].sum() < 0.0015 * len(px):
            break
        out.append(("#%02X%02X%02X" % tuple(int(x) for x in np.median(left[near[i]], 0)), 100.0 * near[i].sum() / len(px)))
        left = left[~near[i]]
    return out


def extract_gen(v, g, image, no_snap=False, na_paleta=False):
    import snap as SN
    c = v.c
    pal = c.sheet.get("palette_hex")
    fiel = not no_snap and not na_paleta                # as cores são as do desenho, e não as mais próximas na paleta (pedido do usuário em 25/12)
    if fiel:
        print("cores: as que o Gemini desenhou; --cores-da-paleta troca cada uma pela mais próxima da paleta")
    else:
        print("paleta:", f"a da ficha ({len(pal)} cores)" if pal else "nenhuma travada ainda (comp.py palette); as cores ficam as desta imagem")
    colors = PAL.DEFAULT_COLORS.get(c.base, 24)
    src = rgba(image)
    block = src.shape[1] / g["grid"][0]
    rs0 = read_gen(v, g, image)
    k = est_scale(rs0)
    k = 1.0 if abs(k - 1) < SCALE_TOL else k
    per = draw_period(src[..., :3].astype(int), rs0, block * k)
    n_px = src.shape[1] / per
    if abs(n_px - round(n_px / 8.0) * 8) < 1.5:         # o site desenha numa grade inteira (256 pixels de largura)
        per = src.shape[1] / (round(n_px / 8.0) * 8)

    if pal and not fiel:
        extra = missing_colors(src[..., :3], per, pal)
        if extra:
            print("cores do desenho que a paleta não tem: " + ", ".join(f"{h} ({p:.1f}%)" for h, p in extra)
                  + "; se forem do personagem ou do objeto, acrescente a palette_hex na ficha e rode comp.py extract")

    def clean(pixel, tag):
        if no_snap:
            return image
        path = v.p("out", f"{g['id']}_limpa{tag}.png")
        partes = [v.p("out", f"{x['id']}_limpa{tag}.png") for x in v.plan["gens"] if x["dir"] == g["dir"] and x["id"] != g["id"]]
        img, info = SN.clean_image(src, k=colors, palette=PAL.from_hex(pal) if pal else None, dark=SN.DARK["nenhuma"],
                                   outline=c.outline(), pixel=pixel, fiel=fiel, outra=SN.tons_guardados(*partes) if fiel else None)
        if fiel:
            SN.guarda_tons(info["tons_do_desenho"], path)
        if SN.edge_note(info):
            print(SN.edge_note(info))
        if c.arch == "heroic_128" and k == 1.0:
            gw, gh, rows = *g["grid"], sorted({b["row"] for b in g["boxes"]})
            col = [[x for x in g["boxes"] if x["row"] == b["row"]].index(b) for b in g["boxes"]]
            places = [(i * gw // g["per"], rows.index(b["row"]) * gh // len(rows), (i + 1) * gw // g["per"],
                       (rows.index(b["row"]) + 1) * gh // len(rows)) for i, b in zip(col, g["boxes"])]
            img, shoes = CO.shoe_outline(src, img, g["grid"], places, PAL.from_hex(pal) if pal and not fiel else None, fiel)
            if any(shoes):
                print("contorno do sapato que ia sumir com o fundo, posto de volta: " + ", ".join(map(str, shoes))
                      + " px por quadro (--sem-snap deixa como veio)")
        Image.fromarray(img).save(path)
        return path

    d, n = g["dir"], v.n

    def strip_for(rs, size, name):
        W, H = round(v.cell[0] * size), round(v.cell[1] * size)
        path = v.p("strips", f"{name}.png")
        strip = np.zeros((H, W * n, 4), np.uint8)
        if os.path.exists(path):
            old = rgba(path)
            if old.shape == strip.shape:
                strip = old
        got = []
        for r in rs:
            f, lost, dy = place(v, r, None if size == 1.0 else size)
            f, info = finish(f, c.outline(), pal, fiel)
            i = r["box"]["frame"]
            strip[:, i * W:(i + 1) * W] = f
            for to, src_ in v.plan.get("copias", {}).get(d, {}).items():
                if src_ == i:
                    strip[:, int(to) * W:(int(to) + 1) * W] = f
            got.append(f)
            why = ([f"pé alinhado {dy:+d}"] if dy else []) + ([f"{lost} px fora do quadro, cortados"] if lost else [])
            if why:
                print(f"quadro {i + 1}{'' if size == 1.0 else ' (fino)'}: " + ", ".join(why))
            if info and info["far_pct"] > PAL.FAR_WARN_PCT:
                print(f"quadro {i + 1}: {info['far_pct']}% dos pixels têm cor longe da paleta; veja se a roupa ou o objeto mudou de cor")
        Image.fromarray(strip).save(path)
        return path, got

    rs = read_gen(v, g, clean(block * k, ""), k)
    if any(not r["n"] for r in rs):
        raise SystemExit("há quadro vazio, e sem ele não dá para montar: avise o usuário e pergunte se ele quer corrigir (comp.py check diz qual)")
    path, got = strip_for(rs, 1.0, d)
    print(f"tira {d}: {path} (quadros {', '.join(str(b['frame'] + 1) for b in g['boxes'])} de {n}, {v.cell[0]}x{v.cell[1]})")
    fine = None
    if per < block * k * FINE and abs(k - 1) < SCALE_TOL:
        # o site desenhou com pixel menor que o da grade: a mesma tira também sai no pixel dele, sem reduzir
        kf = per / block
        fp = image
        if not no_snap:
            fp = v.p("out", f"{g['id']}_limpa_fina.png")
            Image.fromarray(G.native_clean(src[..., :3], per, c.outline())).save(fp)
        rsf = read_gen(v, g, fp, kf)
        fine, _ = strip_for(rsf, 1 / rsf[0]["k"], f"{d}_fina")
        print(f"tira no pixel do desenho (~{per:.1f} px, {1 / rsf[0]['k']:.2f}x maior, sem reduzir): {fine}")
        g["fine"] = 1 / rsf[0]["k"]
    prev = v.p("out", f"{g['id']}_preview.png")
    mans = [Image.fromarray(r["man"]) for r in rs]
    contact([mans, [Image.fromarray(f) for f in got]], ["manequim", c.name], prev, scale=zoom(v.body, 4))
    print("prévia (manequim em cima, personagem embaixo):", prev)
    g["extracted"] = True
    v.save()
    print("EXTRACT OK")


def cmd_extract(a):
    v = Dressed(Char(a.char), a.action)
    g = v.gen(a.gen)
    image = a.image or v.raw(g["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    extract_gen(v, g, image, a.sem_snap, a.cores_da_paleta)


def cmd_frame(a):
    """Põe numa tira a cópia de outro quadro dela (um quadro que saiu errado, numa ação que passa duas vezes pela pose)."""
    v = Dressed(Char(a.char), a.action)
    if not (1 <= a.copy <= v.n and 1 <= a.to <= v.n) or a.copy == a.to:
        raise SystemExit(f"--copy e --to são quadros diferentes, de 1 a {v.n}")
    done = 0
    for name in (a.dir, f"{a.dir}_fina"):
        path = v.p("strips", f"{name}.png")
        if not os.path.exists(path):
            continue
        s = rgba(path)
        k = 1
        while os.path.exists(keep := v.p("strips", f"{name}_antes_frame{'' if k == 1 else k}.png")):
            k += 1
        Image.fromarray(s).save(keep)
        w = s.shape[1] // v.n
        s[:, (a.to - 1) * w:a.to * w] = s[:, (a.copy - 1) * w:a.copy * w]
        Image.fromarray(s).save(path)
        done += 1
    if not done:
        raise SystemExit(f"sem tira de {a.dir} (extraia a geração primeiro)")
    a1, a2 = v.man(a.dir, a.copy - 1)[..., 3] > 0, v.man(a.dir, a.to - 1)[..., 3] > 0
    print(f"quadro {a.to} agora é a cópia do {a.copy} (os manequins dos dois batem {iou(a1, a2):.2f}); a tira de antes ficou guardada")
    print("FRAME OK")


# ---------------------------------------------------------------- folha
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
    dur = [ms] * len(qs)
    if not loop:
        dur[-1] = max(ms, 900)
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=dur, loop=0, disposal=2, **kw)
    leak = 0
    for fr in ImageSequence.Iterator(Image.open(path)):
        x = np.asarray(fr.convert("RGBA")).astype(int)
        leak += int(((x[..., 3] > 0) & (x[..., 0] > 240) & (x[..., 1] < 20) & (x[..., 2] > 240)).sum())
    return save_gif_uma_tabela(frames, path, dur, scale) if leak else leak     # cores que mudam entre os quadros trocam o índice do fundo


def halves_of(v, d):
    """Os quadros de cada imagem do site naquela direção."""
    return [[b["frame"] for b in g["boxes"]] for g in v.plan["gens"] if g["dir"] == d]


METADES = "diferença entre as metades"


def halves_key(v, d):
    """A impressão digital das imagens de uma direção: o aceite do usuário vale enquanto elas forem as mesmas."""
    ps = [v.raw(g["id"]) for g in v.plan["gens"] if g["dir"] == d]
    return AC.chave(*ps) if all(os.path.exists(p) for p in ps) else None


def seam_report(v, d, pedido=False):
    """Mede a emenda entre as imagens de uma direção e diz que parte de que quadro destoa. Só mede: a tira fica como o site
    desenhou, e o pedido de correção só sai com pedido=True, depois do sim do usuário."""
    parts = halves_of(v, d)
    if len(parts) < 2:
        return
    key = halves_key(v, d)
    if key and not pedido and AC.aceito(v.c.p("ficha.json"), f"{v.name}/{d}", key, METADES):
        print(f"emenda {d}: a diferença entre as metades já foi aceita pelo usuário, não pergunte de novo")
        return
    base = v.plan.get("emenda", {}).get(d, {}).get("base", 1) - 1
    tag = "_fina" if os.path.exists(v.p("strips", f"{d}_fina.png")) else ""     # onde o desenho está inteiro
    S = E.Seam(v, d, rgba(v.p("strips", f"{d}{tag}.png")), F.cam(v.c.view, d), parts)
    a = E.steps(S)
    cut = E.seams(S)
    inside = sorted(x for t, x in enumerate(a) if t not in cut and x is not None)
    usual = inside[len(inside) // 2] if inside else 0
    print(f"emenda {d}, quanto muda do que o manequim deixa parado (dentro das metades, ~{usual:.0f}%):")
    for t in cut:
        u = (t + 1) % v.n
        if u == 0 and not v.act["repete"]:
            continue
        print(f"  do quadro {t + 1} para o {u + 1}: " + ("nada fica parado, então a diferença não se mede; olhe o GIF" if a[t] is None else f"{a[t]:.0f}%"))
    every = E.differs(S, base)
    odd = {t: x for t, ps in every.items() if (x := [q for q in ps if E.seen(q[0], q[1], q[3])])}
    small = {}
    for t, ps in every.items():
        for p, pct, _, kind in ps:
            if not E.seen(p, pct, kind):
                small[p] = max(small.get(p, 0), pct)
    if small:
        print("  diferenças pequenas, que ficam como vieram: " + ", ".join(f"{E.NAMES[p]} até {x:.0f}%" for p, x in small.items()))
    if not odd:
        print("  EMENDA OK: nenhuma parte parada destoa a ponto de piscar; olhe o GIF mesmo assim")
        return
    for t in sorted(odd):
        print(f"  DESTOA: quadro {t + 1}: " + "; ".join(
            f"{E.NAMES[p]} " + (f"{pct:.0f}% diferente do quadro {s + 1}, na mesma pose" if kind == "desenho" else f"mudou de cor em relação ao quadro {s + 1}")
            for p, pct, s, kind in odd[t]))
    fix = [gen_of(v, d, h[0])["id"] for h in parts if any(t in odd for t in h)]
    if not pedido:
        print("  EMENDA: ERRO ACHADO, se pisca no GIF. Olhe; se pisca, PARE, avise o usuário e pergunte se ele quer corrigir ou aceitar como está")
        print(f"    se ele quiser corrigir ({len(fix)} {'geração' if len(fix) == 1 else 'gerações'}, {', '.join(fix)}, na mesma conversa):"
              f" comp.py emenda --char <pasta> --action {v.name} --dir {d} --pedido")
        print(f"    se ele aceitar como está: comp.py emenda --char <pasta> --action {v.name} --dir {d} --aceitar")
        print(f"    (a imagem tida como certa é a de {gen_of(v, d, parts[base][0])['id']}; se for outra, comp.py emenda --base <1 a {len(parts)}>)")
        return
    print("  Um pedido por imagem; a skill não copia parte de um quadro para outro")
    print(f"  (a imagem certa é a de {gen_of(v, d, parts[base][0])['id']}; se for outra, comp.py emenda --base <1 a {len(parts)}>)")
    for i, half in enumerate(parts):
        bad = {t: odd[t] for t in half if t in odd}
        if not bad:
            continue
        g, good = gen_of(v, d, half[0]), gen_of(v, d, parts[base][0])
        print(f"---- pedido de correção de {g['id']}, na mesma conversa que fez a imagem")
        print(f"ANEXE NA CONVERSA: {v.raw(good['id'])}")
        print(f"SALVAR COMO: {v.raw(g['id'])} (antes, comp.py guarda --action {v.name} --gen {g['id']}, para a de agora não se perder); depois comp.py check --gen {g['id']} --extract e sheet")
        print("PROMPT:")
        print(P.part_fix(g, good, bad))


def gen_of(v, d, k):
    return next(g for g in v.plan["gens"] if g["dir"] == d and k in [b["frame"] for b in g["boxes"]])


def cmd_seam(a):
    """Mede a emenda entre as imagens de uma ação em metades; com --pedido, dá o pedido de correção. Guarda qual imagem está certa."""
    v = Dressed(Char(a.char), a.action)
    if a.cabeca or a.usar:
        print("AVISO: --cabeca e --usar não valem mais. A skill não iguala mais as metades por código; ela só mede e, com o sim do usuário, dá o pedido de correção")
    dirs = [d for d in v.plan["dirs"] if (not a.dir or d == a.dir) and len(halves_of(v, d)) > 1]
    if not dirs:
        print("EMENDA: esta ação sai de uma imagem só por direção; não há emenda")
        return
    ready = [d for d in dirs if all(g.get("extracted") for g in v.plan["gens"] if g["dir"] == d)]
    if not ready:
        raise SystemExit("EMENDA: extraia as duas metades primeiro (comp.py check --extract)")
    if a.base and any(a.base > len(halves_of(v, d)) for d in ready):
        raise SystemExit(f"--base {a.base}: esta ação sai de menos imagens que isso por direção")
    for d in ready:
        if a.base:
            v.plan.setdefault("emenda", {}).setdefault(d, {})["base"] = a.base
            v.save()
        if a.aceitar:
            AC.registra(v.c.p("ficha.json"), f"{v.name}/{d}", halves_key(v, d), [METADES], v.c.sheet)
            print("aceito pelo usuário, registrado na ficha")
        seam_report(v, d, a.pedido)


def onde_guarda(a):
    """(pasta raw, nome) da folha de poses ou de uma geração de uma ação."""
    c = Char(a.char)
    if a.poses:
        return c.p("raw"), "poses", None
    if not (a.action and a.gen):
        raise SystemExit("use --poses, ou --action e --gen")
    v = Dressed(c, a.action)
    return v.p("raw"), v.gen(a.gen)["id"], v


def cmd_guarda(a):
    """Antes de uma correção: a imagem de agora sai do lugar e fica guardada, para o usuário poder voltar a ela."""
    raw, gid, v = onde_guarda(a)
    n = AC.guarda(raw, gid)
    if not n:
        raise SystemExit(f"não há imagem de {gid} em raw/")
    if v:
        v.gen(gid).pop("extracted", None)
        v.save()
    print(f"GUARDADA: {gid}_tentativa{n}.png; volta com: comp.py volta {'--poses' if a.poses else f'--action {v.name} --gen {gid}'} --to {n}")


def cmd_volta(a):
    """A imagem de antes de uma correção volta a ser a atual; a de agora fica guardada no lugar dela."""
    raw, gid, _ = onde_guarda(a)
    if AC.troca(raw, gid, a.to):
        print("VOLTA OK: agora comp.py check " + ("--poses" if a.poses else f"--gen {gid} --extract") + " monta tudo com ela")


def write_sheet(v, strips, rows, name):
    """A folha e o .meta.json de um jogo de tiras. Devolve (caminho, quadros por linha)."""
    h, wn = next(iter(strips.values())).shape[:2]
    w = wn // v.n
    fr = {}
    for d in rows:
        s = strips[F.MIRROR.get(d, d)]
        fr[d] = [s[:, k * w:(k + 1) * w] for k in range(v.n)]
        if d in F.MIRROR:
            fr[d] = [f[:, ::-1].copy() for f in fr[d]]
    sheet = np.concatenate([np.concatenate(fr[d], 1) for d in rows], 0)
    sp = v.p("out", f"{name}.png")
    Image.fromarray(sheet).save(sp)
    json.dump({"image": os.path.basename(sp), "frameWidth": w, "frameHeight": h, "framesPerRow": v.n, "rows": rows,
               "rowNames": [F.DIR_NAME[d] for d in rows], "frameDurationMs": v.act["ms"], "loop": v.act["repete"],
               "groundLine": round(v.foot * h / v.cell[1]), "anchor": "bottom", "action": v.name},
              open(v.p("out", f"{name}.meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return sp, fr


def keep_old_sheet(v, name, dirs, tag):
    """Uma folha feita por uma versão antiga tem a segunda metade igualada por código. Guarda essa folha com outro nome antes
    de gravar a nova, que sai como o Gemini desenhou."""
    old = [d for d in dirs if os.path.exists(v.p("strips", f"{d}{tag}_emenda.png"))]
    sheet, kept = v.p("out", f"{name}.png"), v.p("out", f"{name}_com_emenda_antiga.png")
    if old and os.path.exists(sheet) and not os.path.exists(kept):
        shutil.copyfile(sheet, kept)
        print(f"AVISO: a folha de antes tinha partes copiadas entre as metades por código. Ela ficou guardada em {kept};"
              " a nova sai como o Gemini desenhou")


def cmd_sheet(a):
    c = Char(a.char)
    v = Dressed(c, a.action)
    dirs = v.plan["dirs"]
    todo = [g["id"] for g in v.plan["gens"] if not g.get("extracted")]
    ready = [d for d in dirs if not any(g["dir"] == d and not g.get("extracted") for g in v.plan["gens"])]
    if todo:
        print(f"ainda faltam {', '.join(todo)}")
    if not ready:
        raise SystemExit("SHEET: nenhuma direção completa ainda")
    rows = [d for d in ROWS if d in ready or F.MIRROR.get(d) in ready]
    base = f"{c.name}_{v.name}"
    os.makedirs(v.p("out", "gif"), exist_ok=True)
    for tag in ("", "_fina"):
        if tag and not all(os.path.exists(v.p("strips", f"{d}{tag}.png")) for d in ready):
            continue
        came = {d: rgba(v.p("strips", f"{d}{tag}.png")) for d in ready}
        if len({s.shape for s in came.values()}) > 1:
            print("a folha no pixel do desenho não saiu: o site desenhou cada direção com um pixel diferente; as tiras ficam em strips/")
            continue
        keep_old_sheet(v, f"{base}{tag}", ready, tag)
        sp, fr = write_sheet(v, came, rows, f"{base}{tag}")
        h, w = next(iter(fr.values()))[0].shape[:2]
        scale = max(2, 256 // h)
        gap = np.zeros((h, 4, 4), np.uint8)
        together = [np.concatenate([x for d in rows for x in (fr[d][k], gap)][:-1], 1) for k in range(v.n)]
        leak = save_gif(together, v.p("out", "gif", f"{base}{tag}_todas.gif"), v.act["ms"], v.act["repete"], scale)
        for d in rows:
            leak += save_gif(fr[d], v.p("out", "gif", f"{base}{tag}_{d}.gif"), v.act["ms"], v.act["repete"], scale)
        print(f"folha{' no pixel do desenho' if tag else ''}: {sp} ({len(rows)} linhas {'/'.join(rows)}, {v.n} quadros de {w}x{h},"
              f" {v.act['ms']} ms); magenta visível nos GIFs: {leak}")
        # o manequim ao lado do personagem, como no exemplo; se há a versão no pixel do desenho, é ela que fica
        ims = []
        W, H = w * scale, h * scale
        for k in range(v.n):
            im = Image.new("RGB", ((W * 2 + 24) * len(ready), H), PANEL)
            for i, d in enumerate(ready):
                for j, f in enumerate((v.man(d, k), fr[d][k])):
                    f = Image.fromarray(f).resize((W, H), Image.NEAREST)
                    im.paste(f, (i * (W * 2 + 24) + j * W, 0), f)
            ims.append(im)
        cp = v.p("out", "gif", f"{base}_comparar.gif")
        save_flat_gif(ims, cp, v.act["ms"], v.act["repete"])
        print("manequim e personagem lado a lado:", cp)
    for d in ready:
        seam_report(v, d)
    print("SHEET OK")


# ---------------------------------------------------------------- status
def cmd_status(a):
    c = Char(a.char)
    print(f"{c.name}: {c.base}, vista {c.view}, estilo {c.style['_path'] if c.style else 'nenhum'}")
    print("folha de poses:", "ok" if c.has_poses() else ("imagem em raw/, falta conferir (check --poses)"
          if os.path.exists(c.p("raw", "poses.png")) else "falta (prompt --poses A|B|C)"))
    print("folha final:", "aprovada" if c.sheet.get("folha_aprovada") and os.path.exists(c.final_sheet()) else
          ("montada, falta o sim do usuário (approve --aprovada)" if os.path.exists(c.final_sheet()) else "falta (comp.py approve)"))
    print("paleta:", f"{len(c.sheet['palette_hex'])} cores" if c.sheet.get("palette_hex") else "falta (comp.py palette)")
    base = c.p("acoes")
    names = [os.path.basename(os.path.normpath(a.action))] if a.action else (sorted(os.listdir(base)) if os.path.isdir(base) else [])
    if not names:
        print("nenhuma ação ainda: comp.py plan --char ... --action ...")
    for n in names:
        v = Dressed(c, n)
        nxt = next((g["id"] for g in v.plan["gens"] if not g.get("extracted")), None)
        print(f"{n}: " + ", ".join(f"{g['id']} {'ok' if g.get('extracted') else ('em raw/, falta conferir' if os.path.exists(v.raw(g['id'])) else 'a gerar')}"
                                   for g in v.plan["gens"]) + (f"; próxima: {nxt}" if nxt else "; completa: comp.py sheet"))
        if not v.plan.get("movimento_aprovado") and not comecada(v):
            print(f"  antes da primeira imagem: comp.py movimento --action {v.name} (o GIF dos 8 manequins, e o sim do usuário)")
    AC.mostra(c.p("ficha.json"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, hlp, char=False, action=False):
        p = sub.add_parser(name, help=hlp)
        p.set_defaults(fn=fn)
        if char:
            p.add_argument("--char", required=True, help="a pasta do personagem (a mesma da nb3-humanoid)")
        if action:
            p.add_argument("--action", required=action == "need", help="a pasta da ação, ou o nome")
        return p

    sub.add_parser("doctor", help="confere Python, pillow, numpy, o manequim, a biblioteca e as imagens de acabamento")
    ES.add_command(sub, ES.cmd_style)
    add("actions", cmd_actions, "lista as ações prontas, as posturas, os lugares da mão e os objetos")
    p = add("action", cmd_action, "cria uma ação, vazia ou a partir de uma pronta", action="need")
    p.add_argument("--from", dest="source", help="nome de uma ação da biblioteca, ou a pasta de outra")
    p = add("mannequin", cmd_mannequin, "desenha o manequim na ação, confere e faz a prévia", action="need")
    p.add_argument("--arch", default="studio_64", choices=list(F.FORMATS))
    p.add_argument("--view", default="iso8", choices=list(F.VIEWS))
    p.add_argument("--dirs", help="S,SE,E,NE,N (padrão: as da ação)")
    p.add_argument("--out", help="outra pasta para os arquivos do manequim")
    p = add("new", cmd_new, "cria a ficha de um personagem que ainda não existe", char=True)
    p.add_argument("--arch", choices=list(F.FORMATS))
    p.add_argument("--view", choices=list(F.VIEWS))
    p = add("refs", cmd_refs, "amplia os desenhos de um sprite que o jogo já tem", char=True)
    p.add_argument("--sheet", required=True)
    p.add_argument("--frames", type=int, required=True, help="desenhos por linha")
    p.add_argument("--rows", type=int, default=1)
    p.add_argument("--names", required=True)
    p = add("palette", cmd_palette, "trava a paleta do personagem a partir da folha de poses", char=True)
    p.add_argument("--image")
    p.add_argument("--colors", type=int)
    p.add_argument("--own", action="store_true")
    p.add_argument("--only-style", action="store_true")
    p = add("plan", cmd_plan, "divide a ação em imagens do site e desenha as cartas com o manequim", char=True, action="need")
    p.add_argument("--dirs", help="S,SE,E,NE,N (padrão: as da ação)")
    p.add_argument("--vestir", action="store_true", help="passa uma ação começada com o manequim cinza para o manequim vestido (as imagens já feitas ficam)")
    p.add_argument("--sem-roupa", action="store_true", help="o manequim cinza, só em xadrez")
    p.add_argument("--redo", action="append", help="gera de novo esta geração (guarda a imagem como tentativa)")
    p = add("movimento", cmd_movimento, "o GIF dos 8 manequins, para o usuário aprovar antes da primeira imagem; --aprovado libera", char=True, action="need")
    p.add_argument("--aprovado", action="store_true", help="o usuário já viu o GIF dos manequins e disse sim")
    p = add("prompt", cmd_prompt, "imprime as imagens, o formato e o prompt de uma geração", char=True, action="opt")
    p.add_argument("--poses", choices=["A", "B", "C"], help="a folha de 4 poses: A sprite do jogo, B desenho ou foto, C descrição")
    p.add_argument("--source", help="a imagem do usuário em A e B")
    p.add_argument("--acabamento", choices=["folha", "frente"], default="folha")
    p.add_argument("--gen")
    p.add_argument("--imagem1", choices=["folha", "recorte"], default="folha",
                   help="a folha de 4 poses aprovada, inteira (padrão), ou só o recorte da pose da direção (plano B)")
    p = add("approve", cmd_approve, "fecha a folha de 4 poses; com --aprovada, libera a animação", char=True)
    p.add_argument("--aprovada", action="store_true", help="o usuário viu a folha final e disse sim")
    p = add("check", cmd_check, "confere a imagem que voltou do site", char=True, action="opt")
    p.add_argument("--poses", action="store_true")
    p.add_argument("--gen")
    p.add_argument("--image")
    p.add_argument("--extract", action="store_true", help="se passar, já extrai")
    p.add_argument("--sem-snap", action="store_true", help="extrai a imagem como veio, sem o snapper")
    p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")
    AC.opcao(p)
    MC.opcoes(p)
    p = add("extract", cmd_extract, "refaz só a extração", char=True, action="need")
    p.add_argument("--gen", required=True)
    p.add_argument("--image")
    p.add_argument("--sem-snap", action="store_true")
    p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")
    for name, fn, hlp in (("guarda", cmd_guarda, "antes de uma correção: a imagem de agora fica guardada"),
                          ("volta", cmd_volta, "a imagem de antes de uma correção volta ao lugar; a de agora fica guardada")):
        p = add(name, fn, hlp, char=True, action="opt")
        p.add_argument("--poses", action="store_true", help="a folha de 4 poses")
        p.add_argument("--gen")
        if name == "volta":
            p.add_argument("--to", type=int, help="o número da imagem guardada; sem --to, lista")
    p = add("frame", cmd_frame, "repete um quadro inteiro da tira no lugar de outro, sem mexer nos pixels dele", char=True, action="need")
    p.add_argument("--dir", required=True, choices=list(F.DIRS))
    p.add_argument("--copy", type=int, required=True)
    p.add_argument("--to", type=int, required=True)
    p = add("emenda", cmd_seam, "mede a diferença entre as metades, nas ações que saem de duas imagens (o sheet já mostra)", char=True,
            action="need")
    p.add_argument("--dir", choices=list(F.DIRS), help="só esta direção (padrão: todas as completas)")
    p.add_argument("--base", type=int, choices=[1, 2, 3, 4], help="a imagem que está certa, a que serve de modelo no pedido de correção (padrão: 1)")
    p.add_argument("--pedido", action="store_true", help="o usuário quer corrigir: imprime o pedido de correção")
    p.add_argument("--aceitar", action="store_true", help="o usuário aceitou a diferença como está")
    p.add_argument("--cabeca", choices=["sim", "nao"], help=argparse.SUPPRESS)      # da versão que igualava as metades
    p.add_argument("--usar", choices=["sim", "nao"], help=argparse.SUPPRESS)
    add("sheet", cmd_sheet, "monta a folha, os GIFs e a comparação com o manequim", char=True, action="need")
    add("status", cmd_status, "o que já foi gerado e o que falta", char=True, action="opt")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    a.fn(a)


if __name__ == "__main__":
    main()
