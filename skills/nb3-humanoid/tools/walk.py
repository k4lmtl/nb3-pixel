"""Ferramentas da skill nb3-humanoid.

Cada subcomando repete uma operação que, feita à mão, dava resultados diferentes a cada vez.
O personagem mora numa pasta (pixel_chars/<nome>/) com ficha.json, refs/, raw/, strips/ e out/;
o formato e a vista vêm da ficha. Os bonecos ficam em ../cards (juntos em atlas, recortados no cache) e as ferramentas de extração e
montagem em ./nb3 (vindas da nb3-pixel-character-craft, MIT; bonecos CC0).

    python walk.py doctor                                       (confere o ambiente; primeiro passo numa sessão nova)
    python walk.py formats
    python walk.py style   --from pixel_chars/x                 (mostra o estilo do projeto; --new cria)
    python walk.py new     --char pixel_chars/x --arch studio_64 --view topdown4   (com estilo, os dois são opcionais)
    python walk.py refs    --char pixel_chars/x --sheet art/x.png --frames 3 [--rows 2] --names S,N,E[,...]
    python walk.py prompt  --char pixel_chars/x --poses A --source refs/current_S.png   (folha de 4 poses)
    python walk.py check   --char pixel_chars/x --poses                                 (confere e recorta as poses)
    python walk.py prompt  --char pixel_chars/x --ref1 A --source refs/current_S.png   (personagem começado antes da folha)
    python walk.py check   --char pixel_chars/x --ref1
    python walk.py approve --char pixel_chars/x [--aprovada]     (a folha de 4 poses final; o sim libera a animação)
    python walk.py palette --char pixel_chars/x [--colors 20]
    python walk.py prompt  --char pixel_chars/x --cycle walk --step S_h0
    python walk.py status  --char pixel_chars/x --cycle walk
    python walk.py check   --char pixel_chars/x --cycle walk --step S_h1 --extract   (confere e, se passar, já extrai)
    python walk.py extract --char pixel_chars/x --cycle walk --step S_h1
    python walk.py join    --char pixel_chars/x --cycle walk --dir S
    python walk.py detalhe --char pixel_chars/x --cycle walk --step SE_h0 --de 1 --para 3,4 --oque "..."   (o pedido de correção)
    python walk.py sheet   --char pixel_chars/x --cycle walk
    python walk.py gifs    --char pixel_chars/x --cycle walk
    python walk.py adopt   --char pixel_chars/x --cycle walk --edited <imagem editada>
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys


def _doctor():
    """walk.py doctor: roda antes de importar numpy e pillow, para mostrar o que falta mesmo sem eles."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def cache():
        import formats as F
        return True, F._cache_root(), ""

    def cards():
        import formats as F
        from PIL import Image
        index = F.atlas_index()
        counts = []
        for arch, f in F.FORMATS.items():
            try:
                d = F.card_dir(arch)
            except SystemExit as e:
                return False, str(e), ""
            keys = [k for k in index if k.startswith(arch + "/")]
            for view in {F.card_view(v, d) for v in f["views"] for d in F.VIEWS[v]["dirs"]}:
                if not any(k.startswith(f"{arch}/{view}/") for k in keys):
                    return False, f"{arch} sem cartas de {view} no atlas.json", "baixe a skill de novo"
            for k in keys:
                path = os.path.join(d, *k.split("/")[1:])
                if not os.path.exists(path):
                    return False, f"a carta {k} não saiu do atlas", "apague a pasta de cache e rode de novo"
                with Image.open(path) as im:
                    im.verify()
            counts.append(f"{arch} {len(keys)}")
        return True, ", ".join(counts) + " (dos atlas em cards/)", ""

    def style_images():
        import formats as F
        from PIL import Image
        n = 0
        for arch in F.FORMATS:
            for path in (F.style_image(arch), F.style_poses_image(arch)):
                if path and os.path.exists(path):
                    with Image.open(path) as im:
                        im.verify()
                    n += 1
                elif path == F.style_image(arch):
                    return False, f"falta {path}", "baixe a skill de novo"
        return True, f"{n} em cards/style", ""

    def extractor():
        import formats as F
        names = ("extract_nb3_strip.py", "assemble_sheet.py", "stabilize_strip.py")
        lost = [f"cards/andar/{b}.png" for b in sorted({F.base(x) for x in F.LAYOUT})
                if not os.path.exists(os.path.join(F.CARDS, "andar", f"{b}.png"))]
        if lost:
            return False, "faltam " + ", ".join(lost), "baixe a skill de novo"
        gone = [n for n in names if not os.path.exists(os.path.join(here, "nb3", n))]
        if gone:
            return False, "faltam " + ", ".join(gone), "baixe a skill de novo"
        bad = F.extractor_grid_mismatches()
        if bad:
            return False, "; ".join(bad), "as grades de formats.py e nb3/extract_nb3_strip.py têm de ser iguais"
        import aceite, snap  # noqa: F401,E401
        return True, "tools/nb3, aceite, snap", ""

    doctor.run("nb3-humanoid", [("pasta de cache gravável", cache), ("bonecos (cartas)", cards),
                                  ("imagens de acabamento", style_images), ("ferramentas de extração", extractor),
                                  ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image, ImageOps, ImageSequence  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aceite as AC  # noqa: E402
import cabeca as CB  # noqa: E402
import conserto as CO  # noqa: E402
import estilo as ES  # noqa: E402
import formats as F  # noqa: E402
import palette as PAL  # noqa: E402
import prompts as P  # noqa: E402
import regua as RG  # noqa: E402
import vestir

NB3_TOOLS = os.path.join(HERE, "nb3")
OUTLINE = (26, 24, 32, 255)          # cor que substitui a franja roxa na borda, sem paleta
HEAD_ROWS = 10                       # linhas do alto que dão a largura da cabeça
FIX_ARCH = ("heroic_128",)           # formatos com os consertos automáticos (conserto.py)
SHEET_ROWS = {"topdown4": ["S", "E", "N", "W"], "iso8": ["S", "SE", "E", "NE", "N", "NW", "W", "SW"],
              "topdown8": ["S", "SE", "E", "NE", "N", "NW", "W", "SW"]}
SHEET_PERSPECTIVE = {"topdown8": "iso8"}   # a montagem de 8 linhas é a mesma do iso8


# ---------------------------------------------------------------- personagem
class Char:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: walk.py new --char {path} --arch <formato> --view <vista>")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        self.name = self.sheet.get("name") or os.path.basename(self.dir)
        self.base = self.sheet["arch"]
        self.arch = self._grid_arch()
        self._ruled = {}
        self.view = self.sheet["view"]
        self.f = F.fmt(self.arch)
        F.check_view(self.view)
        self.cell = self.f["cell"]
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))

    def _grid_arch(self):
        """O cozy_48 pede a grade de 128x96, em que o site o desenha. Um personagem começado antes dela, sem "grade" na ficha,
        continua na de 140x105, para as gerações novas combinarem com as que ele já tem."""
        grade = self.sheet.get("grade")
        if self.base == "chibi_32":             # o mesmo, com o lugar das figuras: a 26 blocos umas das outras, e não a 25
            raw = os.path.join(self.dir, "raw")
            step = self.sheet.get("passo") or (25 if os.path.isdir(raw) and any(
                n.lower().endswith(".png") and not n.startswith(("poses", "ref1")) for n in os.listdir(raw)) else 26)
            if step not in (25, 26):
                raise SystemExit(f'o passo da ficha é 26 ou 25, não {step!r}')
            return "chibi_32" if step == 26 else "chibi_32_25"
        if self.base != "cozy_48" or grade == "128x96":
            return self.base
        if grade not in (None, "140x105"):
            raise SystemExit(f'a grade da ficha é "128x96" ou "140x105", não {grade!r}')
        raw = os.path.join(self.dir, "raw")
        started = os.path.isdir(raw) and any(n.lower().endswith(".png") for n in os.listdir(raw))
        return "cozy_48_140" if grade or started else self.base

    def modo(self, cycle, d):
        """No studio_64, esta direção sai com os 8 quadros numa imagem só (o padrão) ou em duas metades? Vale, nesta ordem: a imagem que já existe;
        o que a ficha diz ("quadros_por_imagem", para o personagem todo, ou "imagens", que o comando manequins escreve para cada direção); e uma
        imagem só, quando há folha aprovada. Personagem antigo, sem ela, segue em metades."""
        if self.base != "studio_64" or d not in F.VIEWS[self.view]["dirs"]:
            return self
        tem = lambda s: os.path.exists(self.raw(cycle, s))
        metades = tem(f"{d}_h0") or tem(f"{d}_h1")
        fixo = self.sheet.get("quadros_por_imagem")
        if fixo not in (None, 4, 8):
            raise SystemExit(f'"quadros_por_imagem", na ficha, é 8 ou 4, não {fixo!r}')
        dito = (self.sheet.get("imagens") or {}).get(f"{cycle}_{d}") or fixo
        if tem(d) != metades:
            n = 4 if metades else 8
        else:
            n = dito or (8 if self.sheet.get("folha_aprovada") and os.path.exists(self.p("raw", "poses.png")) else 4)
        self.arch = "studio_64_8" if n == 8 else "studio_64"
        self.f = F.fmt(self.arch)
        return self

    def passos(self, cycle):
        """As gerações do ciclo neste personagem: (passo, direção, metade ou None)."""
        out = []
        for d in F.VIEWS[self.view]["dirs"]:
            out += [s for s in F.steps(self.modo(cycle, d).arch, self.view, cycle) if s[1] == d]
        return out

    def so_folha(self):
        """Daqui em diante, o formato da folha de 4 poses (os 8 quadros de 64 px numa imagem só usam outra grade)."""
        self.arch = F.da_folha(self.arch)
        self.f = F.fmt(self.arch)

    def ruled(self, cycle, step):
        """De que bonecos veio esta geração: dos de agora, com o pé bem no ar, ou dos de antes? O manequim guardado pelo prompt
        responde; sem ele, uma imagem que já está em raw/ vai com os bonecos em que as pernas dela mais batem."""
        if self.arch not in F.LAYOUT or cycle != "walk":
            return False
        raw = self.raw(cycle, step)
        if os.path.exists(self.doll(cycle, step)) or not os.path.exists(raw):
            return True
        if step not in self._ruled:
            d, h = self.step(cycle, step)
            size = Image.open(raw).size
            x, fit = mask_of(raw, size), []
            for new in (False, True):
                m = mask_of(F.card(self.arch, self.view, cycle, d, h, new), size)
                boxes = slot_boxes(*size, 2 if self.f["layout"] == "2x4" else 1)
                fit.append(np.mean([leg_iou(x[y], m[y], self.f["leg"]) or 0.0 for y in boxes]))
            self._ruled[step] = bool(fit[1] > fit[0])
        return self._ruled[step]

    def doll(self, cycle, step):
        return self.p("manequins", f"{self.prefix(cycle)}_{step}.png")

    def card(self, cycle, d, half):
        """A carta que vale para conferir e extrair uma geração: a mesma do pedido dela."""
        return F.card(self.arch, self.view, cycle, d, half, self.ruled(cycle, f"{d}_{half}" if half else d))

    def outline(self):
        """Cor do contorno: preto se o estilo pede; senão a medida na folha pelo subcomando palette (contorno_hex da ficha); senão a mais
        escura da paleta (a da ficha, ou a do projeto); sem paleta, quase preto."""
        own, st = self.sheet.get("contorno_hex"), self.style or {}
        if own in (self.sheet.get("palette_hex") or []) and st.get("outline") != "black":
            return tuple(int(own[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
        return ES.outline_rgba(self.style, OUTLINE, self.sheet.get("palette_hex"))

    def frame_ms(self, cycle):
        return F.FRAME_MS[cycle]

    def save_sheet_choice(self, key, value):
        fp = self.p("ficha.json")
        sheet = json.load(open(fp, encoding="utf-8"))
        sheet[key] = value
        json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        self.sheet[key] = value

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def prefix(self, cycle):
        return f"{self.name}_{cycle}"

    def raw(self, cycle, step):
        return self.p("raw", f"{self.prefix(cycle)}_{step}.png")

    def strip(self, cycle, step):
        return self.p("strips", f"{self.prefix(cycle)}_{step}.png")

    def out(self, cycle):
        return self.p("out", f"{self.prefix(cycle)}.png")

    def pose_ref(self, d, crop=False):
        """A Imagem 1 de uma direção dos ciclos: a folha de 4 poses aprovada, inteira. Com crop, só o recorte da pose
        dela (o plano B); sem folha (personagem antigo), o ref1.
        Devolve (caminho, pose ou None, folha inteira?)."""
        pose = F.POSE_FOR.get(d)
        src = self.p("raw", "poses.png")
        if not (os.path.exists(src) or self.has_poses()):
            return self.p("raw", "ref1.png"), None, False
        part = self.p("refs", f"pose_{pose}.png")
        if crop or not os.path.exists(src):      # sem a imagem da folha só há os recortes
            if not os.path.exists(part):
                raise SystemExit(f"sem o recorte {part}: rode walk.py check --char <pasta> --poses")
            return part, pose, False
        final = self.final_sheet()
        if not self.sheet.get("folha_aprovada") or not os.path.exists(final):
            raise SystemExit("a animação parte da folha de 4 poses final, e ela ainda não foi aprovada.\n"
                             "  1. walk.py approve --char <pasta> monta entrega/folha_4_poses.png: entregue essa imagem pronta ao usuário\n"
                             "  2. com o sim dele, walk.py approve --char <pasta> --aprovada libera a animação\n"
                             "  (personagem começado antes desta regra, com a folha já aprovada: só o passo 2)")
        if os.path.exists(src) and not same_image(src, final):
            raise SystemExit("raw/poses.png mudou depois da aprovação: rode walk.py approve --char <pasta>, entregue a folha nova "
                             "ao usuário e, com o sim dele, approve --aprovada")
        return final, pose, True

    def final_sheet(self):
        """A folha de 4 poses final, a que o usuário recebe pronta e de onde parte toda animação."""
        return self.p("entrega", "folha_4_poses.png")

    def crop_sheet(self):
        """O recorte da folha aprovada, no tamanho certo: as 4 poses, sem o fundo do site, com uma cor por bloco, na mesma escala dos manequins.
        É a Imagem 1 das animações. Nenhuma cor do personagem é trocada: cada bloco fica com a cor do miolo dele."""
        src, out = self.final_sheet(), self.p("entrega", "folha_recortada.png")
        low = RG.nativa(src, F.folha_grid(self.arch))
        if F.da_folha(self.arch) != self.arch:           # cada pose no meio da coluna dela, na grade da animação: o mesmo bloco dos manequins
            (gw, gh), n = self.f["grid"], len(F.POSE_ORDER)
            big, w = np.zeros((gh, gw, 4), low.dtype), low.shape[1] // n
            for k in range(n):
                x, y = k * gw // n + (gw // n - w) // 2, (gh - low.shape[0]) // 2
                big[y:y + low.shape[0], x:x + w] = low[:, k * w:(k + 1) * w]
            low = big
        rgb = np.where(low[..., 3:] > 0, low[..., :3], np.array([255, 0, 255], np.uint8)).astype(np.uint8)
        k = F.CARD_SCALE.get(self.arch, 10)
        Image.fromarray(rgb).resize((rgb.shape[1] * k, rgb.shape[0] * k), Image.NEAREST).save(out)
        return out

    def has_poses(self):
        return all(os.path.exists(self.p("refs", f"pose_{d}.png")) for d in F.POSE_ORDER)

    def step(self, cycle, step):
        """A direção e a metade de um passo. Também põe o personagem no formato daquela direção."""
        todos = self.passos(cycle)
        for s, d, h in todos:
            if s == step:
                self.modo(cycle, d)
                return d, h
        d = step.split("_")[0]
        if self.base == "studio_64" and any(d == e for _, e, _ in todos):
            if step == d:
                raise SystemExit(f"{d} vai em duas metades neste personagem: use --step {d}_h0 e depois {d}_h1")
            raise SystemExit(f"os 8 quadros de {d} vão numa imagem só: use --step {d}. Metades, só se o usuário preferir: manequins --cycle {cycle} --dir {d} --metades")
        raise SystemExit(f"passo {step} não existe em {self.base}/{self.view}. Há: " + ", ".join(s for s, _, _ in todos))


def same_image(a, b):
    x, y = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    return x.size == y.size and x.tobytes() == y.tobytes()


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()


def mask_of(path, size):
    a = np.asarray(Image.open(path).convert("RGB").resize(size, Image.NEAREST)).astype(int)
    return ~((a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 90))


def iou(a, b):
    union = (a | b).sum()
    return float((a & b).sum() / union) if union else 0.0


def purple_fringe(a):
    """O arroxeado que o fundo magenta deixa no contorno: só o pixel que encosta no transparente. O de dentro, como o de uma
    saia vinho, é cor do personagem e fica como o site desenhou."""
    x = a.astype(int)
    out = np.pad(x[..., 3] == 0, 1)
    edge = out[:-2, 1:-1] | out[2:, 1:-1] | out[1:-1, :-2] | out[1:-1, 2:]
    return edge & (x[..., 3] > 0) & (x[..., 0] - x[..., 1] > 25) & (x[..., 2] - x[..., 1] > 25)


def clean(a, outline=OUTLINE):
    """Troca a franja roxa da borda pelo contorno e deixa o alfa binário e o transparente zerado."""
    a = a.copy()
    a[purple_fringe(a)] = outline
    a[..., 3] = np.where(a[..., 3] > 0, 255, 0)
    a[a[..., 3] == 0] = 0
    return a


def frames(strip, cell):
    return [strip[:, i * cell:(i + 1) * cell] for i in range(strip.shape[1] // cell)]


def _runs(row):
    idx = np.nonzero(row)[0]
    if not len(idx):
        return []
    br = np.nonzero(np.diff(idx) > 1)[0]
    return list(zip(np.r_[idx[0], idx[br + 1]], np.r_[idx[br], idx[-1]]))


def head_mask(f, rows, neck):
    """Só a cabeça de um quadro: em cada linha do alto até `neck` linhas abaixo do topo, o trecho ligado ao meio
    da cabeça. A largura dela vem das primeiras `rows` linhas (o cabelo e o rosto); abaixo disso o trecho não passa
    dessa largura. Uma mão erguida ou um braço na mesma altura ficam de fora. Devolve (máscara, topo, centro x)."""
    a = f[..., 3] > 0
    m = np.zeros_like(a)
    ys, _ = np.where(a)
    if not len(ys):
        return m, 0, 0.0
    top = int(ys.min())
    cx = float(np.nonzero(a[top:top + 4].any(0))[0].mean())
    lo = hi = None
    for y in range(top, min(top + neck, a.shape[0])):
        rr = _runs(a[y])
        if not rr:
            continue
        hit = [r for r in rr if r[0] - 1 <= cx <= r[1] + 1]
        s, e = hit[0] if hit else min(rr, key=lambda r: min(abs(r[0] - cx), abs(r[1] - cx)))
        if lo is None:
            lo, hi = s, e
        elif y - top < rows:
            # a cabeça alarga aos poucos; um salto de mais de 2 px por linha é mão ou braço encostado
            lo, hi = max(min(lo, s), lo - 2), min(max(hi, e), hi + 2)
        s, e = max(s, lo - 1), min(e, hi + 1)
        if s <= e:
            m[y, s:e + 1] = a[y, s:e + 1]
    if lo is None:
        return m, top, cx
    return m, top, (lo + hi) / 2


def _shift(x, dy, dx):
    out = np.zeros_like(x)
    H, W = x.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = x[ys, xs]
    return out


# ---------------------------------------------------------------- formats / new
def cmd_formats(a):
    for line in F.extractor_grid_mismatches():
        print("GRADE DIVERGENTE:", line)
    for arch, f in F.FORMATS.items():
        print(f"{arch}: quadro {f['cell']}x{f['cell']}, personagem de {f['height'][0]} a {f['height'][1]} px, vistas "
              f"{'/'.join(f['views'])}, {F.aspect(arch)} em {'metades h0+h1' if f['layout'] == 'halves' else f['layout']}, "
              f"~{F.px_per_block(arch):.1f} px por pixel do desenho no site")
    for v, d in F.VIEWS.items():
        print(f"{v}: gera {', '.join(d['dirs'])}; espelha "
              + ", ".join(f"{k}<-{x}" for k, x in d["mirrored"].items()) + f"; ciclos {', '.join(d['cycles'])}")


def cmd_new(a):
    st = ES.find_and_load(os.path.dirname(os.path.abspath(a.char)))
    if st:
        print("estilo do projeto:", st["_path"])
        for key in ("arch", "view"):
            if getattr(a, key) is None:
                setattr(a, key, st.get(key) or None)
            elif st.get(key) and getattr(a, key) != st[key]:
                print(f"aviso: o estilo do projeto diz {key} = {st[key]}, e este personagem vai usar {getattr(a, key)}")
    if not (a.arch and a.view):
        raise SystemExit("diga --arch e --view (ou crie o estilo do projeto com walk.py style --new)")
    f = F.fmt(a.arch)
    if F.check_view(a.view) not in f["views"]:
        raise SystemExit(f"{a.arch} só tem as vistas {', '.join(f['views'])}")
    for sub in ("refs", "raw", "strips", "out"):
        os.makedirs(os.path.join(a.char, sub), exist_ok=True)
    fp = os.path.join(a.char, "ficha.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    sheet = {"name": os.path.basename(os.path.abspath(a.char)), "arch": a.arch, "view": a.view,
             "role": "", "hair": "", "outfit": "", "accent": "", "skin": "", "face_front": "", "palette": ""}
    if a.arch == "cozy_48":
        sheet["grade"] = "128x96"
    if st and ES.has_palette_text(st):
        print("palette: opcional, porque o estilo do projeto já diz a paleta e a luz; escreva só o que é deste personagem")
    fams = {F.DIRS[d][0] for d in F.VIEWS[a.view]["dirs"]}
    if "side" in fams:
        sheet.update(face_side="", outfit_side="")
    if fams & {"back", "back3q"}:
        sheet["outfit_back"] = ""
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(fp)
    for what, path in F.reference_images(a.arch):
        print(f"REFERÊNCIA do {a.arch} ({what}; mostre ao usuário antes de desenhar o dele): {path}")


# ---------------------------------------------------------------- refs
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


# ---------------------------------------------------------------- prompt / status
def show_generation(images, aspect, text, save_as):
    for i, (path, what) in enumerate(images, 1):
        flag = "" if os.path.exists(path) else "   <- NÃO EXISTE AINDA"
        print(f"IMAGEM {i}: {path}{flag}\n  legenda: Imagem {i}: {what}")
    print(f"FORMATO: {aspect}")
    print(f"SALVAR COMO: {save_as}")
    print("PROMPT:")
    print(text)


def poses_style_image(c, only_front=False):
    """A Imagem de acabamento da folha de poses: a âncora do estilo; senão a folha de acabamento de 4 poses do formato
    (como o site desenhou, no mesmo pixel das cartas); senão a de sempre. only_front: a imagem de sempre, que é a pose
    de frente da folha (quando o site copia a folha inteira)."""
    anchor = ES.anchor_path(c.style) if c.style else None
    if anchor:
        return anchor, "style"
    sheet = F.style_poses_image(c.arch)
    if sheet and os.path.exists(sheet) and not only_front:
        return sheet, "poses"
    return F.style_image(c.arch), "style"


def ruler_notes(c, facts):
    """O que a ferramenta mediu na folha, para conferir antes de entregar o pedido."""
    print("MEDIDO NA FOLHA: " + "; ".join(f"{k}: {v}" for k, v in [("altura", facts["altura"])] + list(facts["conta"].items())))
    for n in facts["notas"]:
        print(n)
    if facts["folha"] != F.folha_grid(c.arch)[0]:
        print(f"AVISO: a folha foi desenhada com {facts['folha']} blocos de largura, e a grade deste personagem tem {c.f['grid'][0]}"
              + ('. Se ele ainda não tem nenhum ciclo, ponha "grade": "128x96" na ficha e peça de novo'
                 if c.arch == "cozy_48_140" and facts["folha"] == 128 else ""))


def cmd_prompt(a):
    c = Char(a.char)
    if c.base == "cozy_48" and not c.sheet.get("grade"):
        c.save_sheet_choice("grade", "128x96" if c.arch == "cozy_48" else "140x105")
    if c.base == "chibi_32" and not c.sheet.get("passo"):
        c.save_sheet_choice("passo", 26 if c.arch == "chibi_32" else 25)
    if a.poses:
        c.so_folha()
        if a.ref1:
            raise SystemExit("use --poses ou --ref1, não os dois")
        st_path, st_kind = poses_style_image(c, getattr(a, "acabamento", "folha") == "frente" or c.arch in F.SO_A_FRENTE)
        imgs, aspect, text = P.poses(c.sheet, c.arch, c.view, a.poses, c.style, st_kind)
        paths = []
        for kind, what in imgs:
            if kind == "source":
                if not a.source:
                    raise SystemExit("--source <imagem do usuário> é obrigatório em A e B")
                paths.append((os.path.abspath(a.source), what))
            elif kind == "poses":
                paths.append((RG.bonecos_da_folha(c.arch, c.view), what))
            else:
                paths.append((st_path, what))
        if c.style:
            print("ESTILO DO PROJETO:", c.style["_path"])
        show_generation(paths, aspect, text, c.p("raw", "poses.png"))
        return
    if a.ref1:
        imgs, aspect, text = P.ref1(c.sheet, c.arch, c.view, a.ref1, c.style)
        paths = []
        for kind, what in imgs:
            if kind == "source":
                if not a.source:
                    raise SystemExit("--source <imagem do usuário> é obrigatório em A e B")
                paths.append((os.path.abspath(a.source), what))
            else:
                anchor = ES.anchor_path(c.style) if c.style else None
                paths.append((anchor or F.style_image(c.arch), what))
        if c.style:
            print("ESTILO DO PROJETO:", c.style["_path"])
        show_generation(paths, aspect, text, c.p("raw", "ref1.png"))
        return
    if not (a.cycle and a.step):
        raise SystemExit("use --poses A|B|C (ou --ref1 A|B|C), ou --cycle e --step")
    d, h = c.step(a.cycle, a.step)
    img1, pose, whole = c.pose_ref(d, a.imagem1 == "recorte")
    if c.arch in F.LUGARES and pose and whole:
        if not movimento_aprovado(c, a.cycle, d):
            raise SystemExit(f"falta o usuário aprovar o movimento: rode {comando(c, 'manequins')} --cycle {a.cycle} --dir {d}, mostre a ele o GIF dos 8 manequins "
                             "e espere o sim; depois, o mesmo comando com --aprovado. Mudar o movimento agora não gasta geração")
        if h == "h1" and not os.path.exists(c.strip(a.cycle, f"{d}_h0")):
            raise SystemExit(f"a metade 2 só vai depois da metade 1 aprovada: falta {comando(c, 'check', a.cycle, d + '_h0')} --extract")
    sheet4 = c.final_sheet() if os.path.exists(c.final_sheet()) else c.p("raw", "poses.png")
    if c.arch in F.LUGARES and pose and whole and os.path.exists(sheet4) or c.arch in F.LAYOUT and pose and os.path.exists(sheet4):
        card = c.doll(a.cycle, a.step)
        os.makedirs(os.path.dirname(card), exist_ok=True)
        facts = RG.monta(c.arch, c.view, a.cycle, d, h, c.sheet, sheet4, card)
        tons = vestir.tons_da_iris(c.arch, c.view, c.sheet, sheet4, d) if c.arch in F.LUGARES and whole else None
        facts["iris"] = P.cor_dos_olhos(tuple(tons)) if tons else ""
        imgs, aspect, text, card = P.ruled(c.sheet, c.arch, c.view, a.cycle, d, h, facts, c.style, pose, whole, card)
        ruler_notes(c, facts)
    else:
        imgs, aspect, text, card = P.generation(c.sheet, c.arch, c.view, a.cycle, d, h, c.style, pose, whole)
    if c.style:
        print("ESTILO DO PROJETO:", c.style["_path"])
    if whole and os.path.exists(sheet4):
        img1 = c.crop_sheet()
    print("PASSO: " + (f"metade {int(h[1]) + 1} de 2, quadros {'1 a 4' if h == 'h0' else '5 a 8'} de 8" if h else "os 8 quadros, numa imagem só") + "   (diga isso no roteiro)")
    show_generation([(img1, imgs[0][1]), (card, imgs[1][1])], aspect, text, c.raw(a.cycle, a.step))


def escolhe_imagens(c, a, key, out):
    """Os 8 quadros de 64 px vão numa imagem só sempre que cabem; senão, em metades. A escolha fica em "imagens", na ficha."""
    comecou = any(os.path.exists(c.raw(a.cycle, f"{a.dir}{s}")) for s in ("", "_h0", "_h1"))
    por_que = facts = None
    escolhidas = c.sheet.get("imagens_escolhidas") or []        # as que o usuário escolheu: a conta não muda
    if comecou:
        por_que = "esta direção já tem imagem gerada assim"
        if a.metades or a.uma_imagem:
            raise SystemExit("esta direção já tem imagem gerada; para mudar o jeito, tire antes as imagens dela de raw/, sem apagar")
    elif a.metades or a.uma_imagem:
        n, por_que = (4 if a.metades else 8), "escolha do usuário"
        c.save_sheet_choice("imagens_escolhidas", sorted({*escolhidas, key}))
    elif key in escolhidas and key in (c.sheet.get("imagens") or {}):
        n, por_que = c.sheet["imagens"][key], "escolha do usuário"
    elif c.sheet.get("quadros_por_imagem"):
        por_que = 'a ficha diz "quadros_por_imagem"'
    else:
        c.arch, c.f = "studio_64_8", F.fmt("studio_64_8")
        facts = RG.monta(c.arch, c.view, a.cycle, a.dir, None, c.sheet, c.final_sheet(), out + ".png")
        falta = nao_cabe(c, facts)
        n, por_que = (4 if falta else 8), falta
        if falta:
            os.remove(out + ".png")
            facts = None
    if not comecou and not (c.sheet.get("quadros_por_imagem") and not (a.metades or a.uma_imagem)):
        c.save_sheet_choice("imagens", {**(c.sheet.get("imagens") or {}), key: n})
        c.arch = "studio_64_8" if n == 8 else "studio_64"
        c.f = F.fmt(c.arch)
    print(("IMAGENS: os 8 quadros numa imagem só (1 geração)" if c.f["layout"] == "2x4" else "IMAGENS: duas metades de 4 quadros (2 gerações)")
          + (f": {por_que}" if por_que else ""))
    return facts


def movimento_aprovado(c, cycle, d):
    """O usuário já viu os 8 manequins desta direção se mexendo e disse sim? Uma direção que já tem imagem gerada começou antes desta regra."""
    steps = [f"{d}_h0", f"{d}_h1"] if c.f["layout"] == "halves" else [d]
    return f"{cycle}_{d}" in (c.sheet.get("movimento_aprovado") or []) or any(os.path.exists(c.raw(cycle, s)) for s in steps)


def nao_cabe(c, facts):
    """Por que os 8 quadros deste personagem não cabem na imagem única de 64 px, ou None. Cada manequim vestido precisa ficar inteiro no
    quadro dele, sem encostar na borda, e a figura inteira, com o salto do passo, também."""
    for k, q in enumerate(facts["quadros"], 1):
        ys, xs = np.nonzero(q[..., 3])
        if ys.min() < 1 or ys.max() > c.cell - 2:
            return f"no quadro {k} a figura encosta em cima ou embaixo"
        if xs.min() < 1 or xs.max() > c.cell - 2:
            return f"no quadro {k} a figura encosta de lado"
    return None


def cmd_manequins(a):
    """Os 8 manequins de uma direção, vestidos com a folha aprovada: a imagem dos 8 e o GIF do movimento, para o usuário aprovar antes de gerar."""
    c = Char(a.char)
    if a.dir not in F.VIEWS[c.view]["dirs"]:
        raise SystemExit(f"--dir é uma de {', '.join(F.VIEWS[c.view]['dirs'])}")
    key = f"{a.cycle}_{a.dir}"
    c.modo(a.cycle, a.dir)
    if (a.metades or a.uma_imagem) and c.base != "studio_64":
        raise SystemExit("--metades e --uma-imagem são do studio_64: em 32 e 48 px os 8 quadros vão sempre numa imagem só, e em 128 sempre em metades")
    if a.aprovado:
        c.save_sheet_choice("movimento_aprovado", sorted({*(c.sheet.get("movimento_aprovado") or []), key}))
        step = f"{a.dir}_h0" if c.f["layout"] == "halves" else a.dir
        print(f"movimento aprovado: {key}; agora {comando(c, 'prompt', a.cycle, step)}")
        return
    _, pose, whole = c.pose_ref(a.dir)
    if c.arch not in F.LUGARES or not (pose and whole):
        raise SystemExit("precisa da folha de 4 poses aprovada (approve --aprovada)")
    out = os.path.join(c.p("manequins"), c.prefix(a.cycle) + "_" + a.dir)
    os.makedirs(c.p("manequins"), exist_ok=True)
    facts = escolhe_imagens(c, a, key, out) if c.base == "studio_64" else None
    halves = c.f["layout"] == "halves"
    facts = facts or RG.monta(c.arch, c.view, a.cycle, a.dir, "h0" if halves else None, c.sheet, c.final_sheet(), out + ("_h0" if halves else "") + ".png")
    if nao_cabe(c, facts):
        print(f"ATENÇÃO: {nao_cabe(c, facts)} do quadro de {c.cell} px. Veja no GIF se algo saiu cortado: nesse caso o personagem é alto ou largo demais para "
              "este tamanho, em qualquer jeito de gerar. Avise o usuário antes de animar")
    fs = [Image.fromarray(q, "RGBA") for q in facts["quadros"]]
    scale = max(2, 384 // c.cell)
    strip = Image.new("RGBA", (c.cell * len(fs), c.cell))
    for i, f in enumerate(fs):
        strip.paste(f, (i * c.cell, 0))
    strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST).save(out + "_8_manequins.png")
    save_gif([f.resize((c.cell * scale,) * 2, Image.NEAREST) for f in fs], out + "_movimento.gif", c.frame_ms(a.cycle))
    print(f"os {len(fs)} manequins: {out}_8_manequins.png")
    print("Mostre o GIF e a imagem ao usuário e pergunte se o movimento está bom. Mudar agora não gasta geração. Só com o sim: o mesmo comando com --aprovado")


def cmd_approve(a):
    """Fecha a folha de 4 poses: confere, monta a imagem final em entrega/ e só com --aprovada libera a animação."""
    c = Char(a.char)
    src = c.p("raw", "poses.png")
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses: {src}")
    if not cmd_check_poses(c, src, feet=not a.aprovada):        # o sim do usuário vale mais que a conta dos pés
        raise SystemExit("a folha não passou na conferência")
    os.makedirs(c.p("entrega"), exist_ok=True)
    same = os.path.exists(c.final_sheet()) and same_image(src, c.final_sheet())
    Image.open(src).convert("RGB").save(c.final_sheet())
    if a.aprovada:
        c.save_sheet_choice("folha_aprovada", True)
        print("folha aprovada:", c.final_sheet(), "- agora a animação pode começar (prompt --cycle)")
    else:
        if not same:
            c.save_sheet_choice("folha_aprovada", False)
            if c.sheet.get("imagens"):                  # outra folha pode ter outra altura: o manequins decide de novo
                c.save_sheet_choice("imagens", {})
        print("folha montada:", c.final_sheet(), "- entregue como imagem pronta e espere o sim; depois rode de novo com --aprovada")


def guarda_cores(hexes, wanted, tol=24, keep=()):
    """(a paleta com as cores de wanted que lhe faltavam, quais entraram). A paleta não cresce: as duas cores mais parecidas dela viram uma."""
    pal = [np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) for h in hexes]
    new, fixed = [], [h in keep for h in hexes]
    for w in wanted:
        if min(np.abs(p - w).max() for p in pal) <= tol / 2:
            continue
        pairs = [(np.abs(p - q).sum(), i, j) for i, p in enumerate(pal) for j, q in enumerate(pal[:i]) if not fixed[i] and not fixed[j]]
        gap, i, j = min(pairs, key=lambda t: t[0])
        if gap > 40:                                    # não há duas parecidas para juntar
            break
        pal[j] = (pal[i] + pal[j]) / 2
        pal[i] = np.asarray(w, float)
        fixed[i] = True
        new.append(pal[i])
    code = lambda p: "#" + "".join(f"{int(round(v)):02X}" for v in p)
    return sorted((code(p) for p in pal), key=lambda h: sum(int(h[i:i + 2], 16) * k for i, k in ((1, .3), (3, .59), (5, .11)))), [code(p) for p in new]


def cores_esquecidas(low, hexes, far=36, least=8, most=3):
    """As cores de peças pequenas da folha, como um friso dourado, que ficaram longe de todas as da paleta: a mediana de cada grupo delas.
    low: a folha com uma cor por bloco. Um bloco só não conta: ele mistura duas cores vizinhas."""
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], float)
    m = low[..., 3] > 0
    inner = m & np.pad(m, 1)[2:, 1:-1] & np.pad(m, 1)[:-2, 1:-1] & np.pad(m, 1)[1:-1, 2:] & np.pad(m, 1)[1:-1, :-2]    # a beirada mistura com o magenta
    px, out = low[inner][:, :3].astype(float), []
    for _ in range(most):
        d = np.abs(px[:, None] - pal[None]).max(-1).min(1)
        lost = px[(d > far / 2) & (px @ np.array([.3, .59, .11]) > 90)]
        if len(lost) < least:
            break
        near = np.abs(lost[:, None] - lost[None]).max(-1) < far / 2
        k = near.sum(1).argmax()
        if near[k].sum() < least:
            break
        c = np.median(lost[near[k]], 0)
        out.append(c)
        pal = np.vstack([pal, c])
    return out


def cor_do_contorno(low, hexes):
    """A cor da paleta que é a do contorno da folha: a mais perto da mediana dos blocos escuros da beirada. A mais escura da paleta nem sempre
    é ela: numa folha com calça azul-marinho, metade do contorno saía azul e metade roxa."""
    m = low[..., 3] > 0
    around = np.pad(m, 1)
    edge = m & ~(around[2:, 1:-1] & around[:-2, 1:-1] & around[1:-1, 2:] & around[1:-1, :-2])
    px = low[edge][:, :3].astype(float)
    px = px[px @ np.array([.299, .587, .114]) < 80]
    if len(px) < 40:
        return None
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], float)
    return hexes[int(((pal - np.median(px, 0)) ** 2).sum(1).argmin())]


def cmd_palette(a):
    c = Char(a.char)
    src = a.image or (c.p("raw", "poses.png") if os.path.exists(c.p("raw", "poses.png")) else c.p("raw", "ref1.png"))
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses nem ref1: {src}")
    n = a.colors or PAL.DEFAULT_COLORS.get(c.base, 20)
    project = (c.style or {}).get("palette_hex") or []
    if a.only_style:
        if not project:
            raise SystemExit("o estilo do projeto não tem palette_hex")
        hexes, used = list(project), 0
    else:
        hexes, used = PAL.build(src, n)
        if a.image is None and c.arch in F.LUGARES:
            try:
                hexes, face = guarda_cores(hexes, vestir.cores_do_rosto(c.arch, c.view, c.sheet, src))
            except (SystemExit, KeyError):
                face = []
            hexes, small = guarda_cores(hexes, cores_esquecidas(RG.nativa(src, F.folha_grid(c.arch)), hexes), keep=face)
            if face + small:
                print("cores do rosto e de peças pequenas que a paleta não tinha: " + " ".join(face + small))
    fp = c.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    old = sheet.get("palette_hex")
    if project and not a.only_style and not a.own:
        hexes, from_proj = ES.merge_palette(hexes, project)
        print(f"todas as {len(hexes)} cores são da paleta do projeto" if from_proj == len(hexes) else
              f"{from_proj} das {len(hexes)} cores agora são as da paleta do projeto; as outras são só deste personagem")
    elif c.style and not project and not a.only_style:
        print("o estilo do projeto ainda não tem paleta; para esta ser a do projeto: walk.py style --from "
              f"{a.char} --palette-from {src}")
    sheet["palette_hex"] = hexes
    sheet.pop("contorno_hex", None)
    if a.image is None and not a.only_style and c.arch in F.LUGARES:
        edge = cor_do_contorno(RG.nativa(src, F.folha_grid(c.arch)), hexes)
        if edge:
            sheet["contorno_hex"] = edge
            print(f"cor do contorno, medida na folha: {edge}")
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


def cmd_status(a):
    c = Char(a.char)
    print("estilo do projeto:", c.style["_path"] if c.style else "nenhum")
    old = os.path.exists(c.p("raw", "ref1.png")) and not (c.has_poses() or os.path.exists(c.p("raw", "poses.png")))
    if old:
        print("ref1: ok (personagem começado antes da folha de poses; os ciclos continuam com ele)")
    else:
        print("folha de poses:", "ok (poses recortadas em refs/)" if c.has_poses() else
              ("imagem em raw/, falta conferir (check --poses)" if os.path.exists(c.p("raw", "poses.png")) else "falta"))
        print("folha final:", "aprovada" if c.sheet.get("folha_aprovada") and os.path.exists(c.final_sheet()) else
              ("montada, falta o sim do usuário (approve --aprovada)" if os.path.exists(c.final_sheet()) else "falta (walk.py approve)"))
    print("paleta:", f"{len(c.sheet['palette_hex'])} cores" if c.sheet.get("palette_hex") else "falta (walk.py palette)")
    for s, d, h in c.passos(a.cycle):
        r = "imagem ok" if os.path.exists(c.raw(a.cycle, s)) else "imagem falta"
        t = "tira ok" if os.path.exists(c.strip(a.cycle, s)) else "tira falta"
        print(f"{s}: {r}, {t}")
    for d in F.VIEWS[c.view]["dirs"]:
        if c.modo(a.cycle, d).f["layout"] == "halves":
            print(f"{d} junto:", "ok" if os.path.exists(c.strip(a.cycle, d)) else "falta")
    print("folha:", "ok" if os.path.exists(c.out(a.cycle)) else "falta")
    AC.mostra(c.p("ficha.json"))


# ---------------------------------------------------------------- check
CHECK_WEAK = 0.45     # pernas abaixo disso, em média, mal batem com os bonecos
CHECK_MARGIN = 0.05   # quanto o espelho ou outra ordem precisa ganhar da ordem pedida para contar


def slot_boxes(W, H, rows):
    return [(slice(r * H // rows, (r + 1) * H // rows), slice(k * W // 4, (k + 1) * W // 4))
            for r in range(rows) for k in range(4)]


def leg_iou(xs, cm, leg, flip=False):
    """Semelhança das pernas: só a faixa de baixo da figura do boneco, onde fica a passada."""
    if flip:
        cm = cm[:, ::-1]
    yy = np.where(cm.any(1))[0]
    if not len(yy):
        return None
    band = slice(int(yy.max() - (yy.max() - yy.min()) * leg), yy.max() + 1)
    return iou(xs[band], cm[band])


def pixel_rhythm(a, lo, hi):
    """O ritmo das bordas nas colunas e nas linhas: (tamanho do pixel do desenho em px da imagem, se o ritmo é claro).
    Bordas a cada p px também batem em p/2 e p/3, nunca em 2p: vale o maior período com um pico de verdade."""
    a = a.astype(float)
    freq = np.linspace(1.0 / (hi * 1.08), 1.0 / (lo * 0.92), 900)
    power = np.zeros(len(freq))
    for axis in (1, 0):
        prof = np.minimum(np.abs(np.diff(a, axis=axis)).sum(2), 200).sum(1 - axis)
        prof = prof - prof.mean()
        wave = np.exp(-2j * np.pi * freq[:, None] * np.arange(len(prof))[None])
        power += 0.5 * np.abs(wave @ prof) / math.sqrt(max(1e-9, float((prof ** 2).sum()) * len(prof)))
    peak = (power >= np.roll(power, 1)) & (power >= np.roll(power, -1))
    peak &= (freq >= 1.0 / hi) & (freq <= 1.0 / lo)
    if not peak.any():
        return 0.0, False
    top = power[peak].max()
    clear = top >= max(0.2, 2.6 / math.sqrt(min(a.shape[:2])))
    return float(1.0 / freq[np.nonzero(peak & (power >= 0.75 * top))[0][0]]), bool(clear)


def native_period(a, lo, hi):
    """Tamanho do pixel do desenho, em px da imagem, pelo ritmo das bordas. Sem um ritmo claro (o site não desenhou
    numa grade regular), o menor período que explica as bordas, como antes."""
    p, clear = pixel_rhythm(a, lo, hi)
    if clear:
        return p
    g = np.abs(np.diff(a.astype(float), axis=1)).mean(2)
    prof = g.mean(0)
    L = len(prof)
    res = []
    for p in np.linspace(lo, hi, 241):
        s = max(float(prof[np.clip(np.round(np.arange(ph, L, p)).astype(int), 0, L - 1)].mean())
                for ph in np.arange(0, p, 0.5))
        res.append((p, s))
    top = max(s for _, s in res)
    return min(p for p, s in res if s >= 0.9 * top)


def cmd_check_ref1(c, image):
    im = Image.open(image).convert("RGB")
    a = np.asarray(im).astype(int)
    H, W = a.shape[:2]
    cell = c.cell
    block = W / cell
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o ref1 sai em 1:1)")
    if abs(W / H - 1) > 0.03:
        print("TAMANHO: a imagem não é quadrada   <- o formato escolhido no site não foi o 1:1")
        problems.append("formato errado")
    # fundo: a borda inteira tem de ser magenta liso
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso (degradê, sombra, cenário ou outra cor)   <- a extração precisa de #FF00FF chapado")
        problems.append("fundo")
    fig = ~PAL.is_magenta(a)
    ys, xs = np.where(fig)
    if not len(ys):
        print("VAZIO: não há personagem")
        print("REF1: GERAR DE NOVO (vazio)")
        return
    hb = (ys.max() - ys.min() + 1) / block
    lo, hi = c.f["height"]
    print(f"altura: {hb:.0f} pixels do desenho (o formato pede {lo} a {hi})")
    if not lo - 3 <= hb <= hi + 3:
        print("ALTURA: fora do tamanho do formato   <- o personagem saiu " + ("pequeno" if hb < lo else "grande") + " demais")
        problems.append("altura")
    if ys.min() <= 2 or xs.min() <= 2 or xs.max() >= W - 3 or ys.max() >= H - 3:
        print("CORTADO: o personagem encosta na borda da imagem")
        problems.append("cortado")
    p = native_period(a[ys.min():ys.max() + 1], block * 0.5, block * 2.0)
    print(f"pixel do desenho: ~{p:.1f} px na imagem (o formato pede {block:.1f}, uma grade de {cell}x{cell})")
    if abs(p / block - 1) > 0.2:
        print("GRADE: o pixel do desenho não tem o tamanho do formato   <- detalhe "
              + ("fino" if p < block else "grosso") + " demais; o extract vai borrar ou perder detalhe")
        problems.append("grade")
    sharp = len(PAL.flat_pixels(image)) / max(1, int(fig.sum())) * 100
    print(f"nitidez: {sharp:.0f}% do personagem em blocos lisos")
    if sharp < 45:
        print("NITIDEZ: pouca área lisa   <- a grade está borrada ou tem detalhe mais fino que o pixel do formato")
        problems.append("nitidez")
    # rosa na roupa: tons parecidos com o magenta, lisos (não a franja da borda) e longe do #FF00FF puro
    flat = np.ones(a.shape[:2], bool)
    for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        flat &= np.abs(a - np.roll(np.roll(a, dy, 0), dx, 1)).max(2) <= 12
    pinkish = PAL.is_magenta(a) & (np.abs(a - [255, 0, 255]).max(2) > 60) & flat
    box = np.zeros_like(pinkish)
    box[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
    pink = (pinkish & box).sum() / max(1, int(fig.sum())) * 100
    if pink > 0.5 and "fundo" not in problems:
        print(f"ROSA: {pink:.1f}% do personagem tem rosa ou lilás parecido com o fundo   <- a extração apaga essas cores; troque na ficha")
        problems.append("rosa na roupa")
    if problems:
        print("REF1: GERAR DE NOVO (" + ", ".join(problems) + ")")
    else:
        print("REF1 OK" + (f", mas olhe a imagem ({', '.join(notes)})" if notes else "") + "; o rosto e as cores da ficha ficam para o olho")


POSE_TOL = 0.15      # altura da figura até 15% fora da do formato ainda passa; acima disso, o site mudou o tamanho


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


def reject_poses(c, problems, fix, notes=(), image=None):
    """O fim da conferência da folha: um erro que o usuário não aceitou para tudo e vira pergunta; com o sim dele (--corrigir), sai o pedido de
    correção, para a mesma conversa do Gemini. True quando a folha pode seguir."""
    image = image or c.p("raw", "poses.png")
    cmd = comando(c, "check") + " --poses"
    new = [k for k, x in enumerate(problems) if not AC.aceito(c.p("ficha.json"), os.path.basename(image)[:-4], image, x)]
    if not (CORRIGIR and new):
        return fecha(c, image, problems, notes, cmd + " --corrigir", cmd, "POSES", ["formato errado"] + [x for x in problems if x.endswith(" vazio")])
    n = guarda_volta(c.p("raw", "poses.png"))
    print(f"CORREÇÃO: na MESMA conversa que fez a folha, sem anexar nada, cole o pedido. A folha de agora ficou guardada como tentativa {n} "
          f"(walk.py volta --poses --to {n})")
    print("PROMPT:")
    print(P.sheet_fix(c.sheet, c.arch, [fix[k] for k in new] if len(fix) == len(problems) else fix))
    return False


def cmd_check_poses(c, image, crop=True, feet=True):
    c.so_folha()
    """Confere a folha de poses e, se passar, recorta cada pose em refs/pose_<D>.png (a caixa inteira da pose, como o
    site desenhou, no pixel da grade) e grava a prévia no pixel do desenho em out/."""
    import snap as SN
    im = Image.open(image).convert("RGB")
    a = np.asarray(im).astype(int)
    H, W = a.shape[:2]
    aspect, rows, cols = F.poses_layout(c.arch)
    gw, gh = c.f["grid"]
    block = W / gw
    lo, hi = c.f["height"]
    want = 3 / 4 if aspect == "4:3" else 9 / 16
    problems, notes, fix = [], [], []
    print(f"tamanho {W}x{H} (a folha sai em {aspect}, grade {gw}x{gh}, ~{block:.1f} px por pixel do desenho)")
    if abs(H / W - want) > 0.03:
        print(f"TAMANHO: a imagem não é {aspect}   <- o formato escolhido no site foi outro")
        return reject_poses(c, ["formato errado"], [("formato", None, 0)])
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
        per = native_period(sub, block * 0.5, block * 2.0)
        periods.append(per)
        line += f", pixel ~{per:.1f} px"
        print(line)
    if heights and max(heights) - min(heights) > 0.1 * max(heights):
        notes.append(f"alturas diferentes entre as poses ({min(heights):.0f} a {max(heights):.0f})")
    if periods:
        med = float(np.median(periods))
        print(f"pixel do desenho: ~{med:.1f} px na imagem (a grade pede {block:.1f})")
        if med < block * 0.8:       # não reprova: a referência vai sem mexer nos pixels que o site desenhou
            print("GRADE: pixel mais fino que o da grade   <- os ciclos saem com esse pixel fino; o extract grava também a tira "
                  "no pixel do desenho (_fina)")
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
        print(f"ROSA: {pink:.1f}% tem rosa ou lilás parecido com o fundo   <- a extração apaga essas cores; troque na ficha")
        problems.append("rosa na roupa")
        fix.append(("rosa", None, 0))
    if "boneco cinza" not in " ".join(problems) and not any(k in ("vazio", "junto", "cortado") for k, _, _ in fix):
        low = RG.nativa(image, c.f["grid"])[..., 3] > 0         # os pés, no pixel do desenho: 1 bloco de diferença para o boneco passa
        w = low.shape[1] // 4
        ups = {d: RG.pes_da_pose(low[:, k * w:(k + 1) * w], d) for k, d in enumerate(F.POSE_ORDER)}
        print("pés, em blocos acima da sola mais baixa: " + ", ".join(
            f"{F.POSE_NAME[d]} {'só um aparece' if n is None else n} (boneco {F.pe_de_tras(c.arch, d)})" for d, n in ups.items()))
        for d, n in ups.items():
            if n is not None and n > F.pe_de_tras(c.arch, d) + 1:
                print(f"PÉ NO AR: na pose de {F.POSE_NAME[d]}, o outro pé está {n} blocos acima, e o boneco pede {F.pe_de_tras(c.arch, d)}")
                if feet:
                    problems.append(f"pé no ar na pose de {F.POSE_NAME[d]}")
                    fix.append(("pé", d, n))
    if not reject_poses(c, problems, fix, notes, image):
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


OFF_PLACE = 3         # blocos, na maioria dos quadros, a partir dos quais as figuras não estão em cima dos manequins


def off_place(c, cycle, step, x, boxes):
    """Quantos blocos (para baixo, para a direita) separam as figuras dos manequins do pedido, pela mediana dos quadros.
    Quando o site usa a Imagem 2, isso é zero. Sem manequim guardado, None."""
    if not os.path.exists(c.doll(cycle, step)):
        return None
    gw, gh = c.f["grid"]
    H, W = x.shape
    ys, xs = (((np.arange(n) + 0.5) * size / n).astype(int) for n, size in ((gh, H), (gw, W)))
    fig, doll = x[ys][:, xs], mask_of(c.doll(cycle, step), (gw, gh))
    moves = []
    for r, k in slot_boxes(gw, gh, len(boxes) // 4):
        f, d = fig[r, k], doll[r, k]
        if f.any() and d.any():
            moves.append(max((iou(_shift(f, -dy, -dx), d), -abs(dy) - abs(dx), dy, dx) for dy in range(-8, 9) for dx in range(-4, 5))[2:])
    return tuple(int(np.median(v)) for v in zip(*moves)) if moves else None


def peca_da_cor(c, eye):
    """A peça da roupa que a ficha descreve com a cor dos olhos, como "royal blue tunic": serve de amostra da cor certa."""
    name = eye.split(" (")[0]
    hit = re.search(rf"(?:\b[a-z]+ )?\b{name} (?!and\b|or\b)[a-z]+", c.sheet.get("outfit", "").lower()) if name else None
    return re.sub(r"^(a|an|the|dark|light|with|and|of) ", "", hit.group(0)) if hit else ""


def olhos_da_geracao(c, cycle, d, half, image):
    """(quadros de 0 a 7 com a íris de outra cor, a cor certa, a que veio), pelo manequim vestido com a folha de 4 poses."""
    folha = c.final_sheet()
    if c.arch not in F.LUGARES or not os.path.exists(folha):
        return [], "", ""
    pal = [tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in c.sheet.get("palette_hex") or []]
    try:
        iris, base, tons = vestir.confere(c.arch, c.view, cycle, d, half, c.sheet, folha, image, pal)
    except (SystemExit, KeyError):
        return [], "", ""
    wrong = [k for k, (_, ok) in iris.items() if not ok]
    if tons:                                            # a cor vai ao Gemini com nome e com os dois tons, que um código só ele lê como chapado
        base = tuple(tons)
    came = iris[wrong[0]][0] if wrong else None
    return (wrong, P.cor_dos_olhos(base), P.cor_dos_olhos(came)) if len(wrong) >= 2 else ([], "", "")    # num quadro só, o olho pode estar meio tapado


def cmd_check(a):
    c = Char(a.char)
    if a.poses:
        return cmd_check_poses(c, a.image or c.p("raw", "poses.png"))
    if a.ref1:
        return cmd_check_ref1(c, a.image or c.p("raw", "ref1.png"))
    if not (a.cycle and a.step):
        raise SystemExit("use --poses (ou --ref1), ou --cycle e --step")
    d, h = c.step(a.cycle, a.step)
    image = a.image or c.raw(a.cycle, a.step)
    im = Image.open(image)
    W, H = im.size
    asp = F.aspect(c.arch)
    want_ratio = {"4:3": 4 / 3, "16:9": 16 / 9}[asp]
    want_w = F.SITE_WIDTH[asp]
    problems, notes = [], []
    print(f"tamanho {W}x{H} (o site grátis dá {want_w} de largura em {asp})")
    if abs(W / H - want_ratio) > 0.03:
        print(f"TAMANHO: a proporção não é {asp}   <- o formato escolhido no site não foi o {asp}")
        problems.append("formato errado")
    elif abs(W - want_w) / want_w > 0.05:
        print("TAMANHO: largura diferente da do site   <- se for print de tela ou imagem reduzida, peça a imagem baixada")
        notes.append("tamanho")
    rows = 2 if c.f["layout"] == "2x4" else 1
    boxes = slot_boxes(W, H, rows)
    x = mask_of(image, (W, H))
    empty = [i + 1 for i, (ys, xs) in enumerate(boxes) if x[ys, xs].sum() < 0.002 * x[ys, xs].size]
    if empty:
        print("QUADRO VAZIO: " + ", ".join(map(str, empty)))
        problems.append("quadro vazio")
    scores = {}
    for cyc in F.VIEWS[c.view]["cycles"]:
        for hh in (("h0", "h1") if c.f["layout"] == "halves" else (None,)):
            try:
                card = c.card(cyc, d, hh)
            except SystemExit:
                continue
            m = mask_of(card, (W, H))
            vals = [leg_iou(x[ys, xs], m[ys, xs], c.f["leg"]) for ys, xs in boxes]
            scores[(cyc, hh)] = [v for v in vals if v is not None]
    best = max(scores, key=lambda k: np.mean(scores[k]))
    for k, v in sorted(scores.items(), key=lambda kv: -np.mean(kv[1]))[:3]:
        print(f"pernas x {k[0]} {k[1] or ''}: " + " ".join(f"{s:.2f}" for s in v) + f"  (média {np.mean(v):.2f})")
    want = (a.cycle, h)

    # a carta pedida, quadro a quadro: ordem dos quadros e lado para onde anda
    m = mask_of(c.card(a.cycle, d, h), (W, H))
    n = len(boxes)
    M = np.zeros((n, n))
    for i, (ys, xs) in enumerate(boxes):
        for j, (yc, xc) in enumerate(boxes):
            M[i, j] = leg_iou(x[ys, xs], m[yc, xc], c.f["leg"]) or 0.0
    diag = float(np.mean(np.diag(M)))
    alts = {f"deslocados {k} quadro(s)": float(np.mean([M[i, (i + k) % n] for i in range(n)])) for k in range(1, n)}
    alts["na ordem inversa"] = max(float(np.mean([M[i, (k - i) % n] for i in range(n)])) for k in range(n))
    order_name, order_val = max(alts.items(), key=lambda kv: kv[1])
    reordered = order_val > diag + CHECK_MARGIN and order_val >= np.mean(scores[best]) - 0.01
    mir = None
    if F.DIRS[d][1][0] != 0:
        mir = float(np.mean([leg_iou(x[ys, xs], m[ys, xs], c.f["leg"], flip=True) or 0.0 for ys, xs in boxes]))
    mirrored = mir is not None and mir > diag + CHECK_MARGIN
    if mirrored:
        reordered = False
    if c.arch in F.LAYOUT:
        rgb, p = np.asarray(im.convert("RGB")).astype(int), W / c.f["grid"][0]
        if not pixel_rhythm(rgb, 0.8 * p, 1.25 * p)[1]:
            for lo, hi in ((0.45 * p, 0.8 * p), (1.25 * p, 2 * p)):
                q, clear = pixel_rhythm(rgb, lo, hi)
                if clear and abs(q / p - 0.5) > 0.03:
                    print(f"PIXEL: o desenho saiu com pixel de {q:.2f} px, e o pedido era {p:.2f}".replace(".", ",")
                          + "   <- na grade do formato ele fica borrado")
                    problems.append("pixel de outro tamanho")
                    break
    off = off_place(c, a.cycle, a.step, x, boxes)
    if off and max(map(abs, off)) >= OFF_PLACE:
        dy, dx = off
        print("FORA DO LUGAR: as figuras estão uns " + " e ".join(
            f"{abs(n)} blocos {'abaixo' if n > 0 and v else 'acima' if v else 'à direita' if n > 0 else 'à esquerda'}"
            for n, v in ((dy, True), (dx, False)) if n) + " dos manequins   <- o site não usou a Imagem 2 e inventou as poses. "
            "Confira se ela foi anexada, depois da Imagem 1")
        problems.append("poses fora dos manequins")
    if best == want or reordered or (mirrored and mir >= np.mean(scores[best]) - 0.01):
        print(f"POSES = {a.cycle} {h or ''}".rstrip())
    else:
        print(f"POSES = {best[0]} {best[1] or ''}".rstrip() + f"   <- ERRADO: o pedido era {a.cycle} {h or ''}")
        if "poses fora dos manequins" not in problems:
            problems.append("poses de outro ciclo")
    if reordered:
        print(f"FORA DE ORDEM: os quadros batem melhor com os bonecos {order_name} ({order_val:.2f} contra {diag:.2f})")
        problems.append("fora de ordem")
    if mir is not None:
        print(f"pernas x bonecos espelhados: {mir:.2f} (na direção pedida: {diag:.2f})")
    if mirrored:
        print("ESPELHADO: o personagem anda para o lado oposto ao pedido")
        problems.append("espelhado")
    if not problems and diag < CHECK_WEAK:
        print(f"FRACO: as pernas batem pouco com os bonecos (média {diag:.2f})   <- olhe a imagem antes de seguir")
        notes.append("fraco")

    prev = None
    if h == "h1":
        prev = c.raw(a.cycle, a.step.replace("h1", "h0"))
    if a.against:
        prev = a.against
    if prev and os.path.exists(prev):
        same = iou(x, mask_of(prev, (W, H)))
        pix = np.abs(np.asarray(im.convert("RGB")).astype(int)
                     - np.asarray(Image.open(prev).convert("RGB").resize((W, H))).astype(int)).mean()
        print(f"contra {os.path.basename(prev)}: silhueta {same:.3f}, diferença média de cor {pix:.1f}")
        if same > 0.99 and pix < 4:
            print("CÓPIA: a imagem repete a outra; o site devolveu a anterior.")
            problems.append("cópia")
    if os.path.exists(c.final_sheet()):
        same = iou(x, mask_of(c.final_sheet(), (W, H)))
        pix = np.abs(np.asarray(im.convert("RGB")).astype(int)
                     - np.asarray(Image.open(c.final_sheet()).convert("RGB").resize((W, H), Image.NEAREST)).astype(int)).mean()
        if same > 0.95 and pix < 8:
            print("CÓPIA DA FOLHA: o site devolveu a folha de 4 poses parada; se repetir depois da correção, "
                  "entregue com prompt --imagem1 recorte")
            problems.append("cópia da folha")
    wrong = []
    if not problems:
        wrong, eye, came = olhos_da_geracao(c, a.cycle, d, h, image)
        if wrong:
            print("OLHOS: a íris mudou de tom nos quadros " + ", ".join(str(k % n + 1) for k in wrong) + f": na folha é {eye} e veio {came}")
            notes.append("cor dos olhos")
        if h:                                           # na animação, os olhos iguais nos 8 quadros valem mais que a cor certa numa metade só
            other = c.raw(a.cycle, a.step.replace(h, "h1" if h == "h0" else "h0"))
            if os.path.exists(other) and bool(olhos_da_geracao(c, a.cycle, d, "h1" if h == "h0" else "h0", other)[0]) != bool(wrong):
                print("METADES: os olhos têm um tom nesta metade e outro na outra. Mostre as duas ao usuário e, se houver uma tentativa guardada de "
                      "mesmo tom, o GIF com ela também")
                notes.append("olhos diferentes entre as metades")
    gid = os.path.basename(image)[:-4]
    new = [x for x in problems if not AC.aceito(c.p("ficha.json"), gid, image, x)]
    if CORRIGIR and (new or wrong):
        show_fix(c, a.cycle, a.step, P.redo_fix(c.arch, new) if new else P.volta_fix(c.arch, wrong, eye, came, like=peca_da_cor(c, eye)))
        if new:
            print("Se voltar com o mesmo defeito, avise e pergunte de novo. O plano B é o pedido inteiro outra vez, numa conversa nova: "
                  + comando(c, "prompt", a.cycle, a.step))
        return False
    cmd = comando(c, "check", a.cycle, a.step)
    return fecha(c, image, problems, notes, cmd + " --corrigir", cmd + " --extract", impede=("formato errado", "quadro vazio", "cópia", "cópia da folha"),
                 metade=bool(h), explica={"poses fora dos manequins": "o recorte sai pelo lugar dos manequins e pode cortar a figura",
                                          "pixel de outro tamanho": "a tira sai na grade do formato e o desenho pode ficar borrado"})


def cmd_check_cmd(a):
    """check; com --extract, extrai na mesma hora se a conferência passar."""
    if a.extract and (a.ref1 or a.poses or not (a.cycle and a.step)):
        raise SystemExit("--extract é para uma geração: use com --cycle e --step (o check --poses já recorta as poses; "
                         "o ref1 não se extrai)")
    ok = cmd_check(a)
    if a.extract:
        if ok:
            print("---- extract")
            cmd_extract(a)
        else:
            print("EXTRACT: não rodou, porque a correção ainda vai voltar" if CORRIGIR else AC.NAO_MONTOU)


# ---------------------------------------------------------------- extract
def fine_strip(c, image, out):
    """A tira no pixel que o site desenhou, quando ele é mais fino que o do formato: sem reduzir, cada quadro fica
    maior (102x102 no studio_64 quando o site desenha a 5,25 px). Cada pixel é a mediana do miolo do bloco dele, e cada
    quadro fica no lugar em que está na tira normal. Devolve (caminho, tamanho do pixel) ou None."""
    import snap as SN
    src = rgba(image)
    H, W = src.shape[:2]
    want = W / c.f["grid"][0]
    fig = ~PAL.is_magenta(src[..., :3].astype(int))
    ys, xs = np.where(fig)
    if not len(ys):
        return None
    p, clear = pixel_rhythm(src[ys.min():ys.max() + 1, xs.min():xs.max() + 1, :3].astype(int), want * 0.45, want * 1.6)
    if not clear or p > want * 0.8:
        return None
    nx = round(W / p / 8.0) * 8 if abs(W / p - round(W / p / 8.0) * 8) < 1.5 else round(W / p)
    p = W / nx                                      # o site desenha numa grade inteira (256 pixels de largura)
    ny = int(round(H / p))
    pts = [src[np.clip(((np.arange(ny) + fy) * p).astype(int), 0, H - 1)][:, np.clip(((np.arange(nx) + fx) * p).astype(int), 0, W - 1)]
           for fy in (0.34, 0.5, 0.66) for fx in (0.34, 0.5, 0.66)]
    low = clean(SN.remove_background(np.median(np.stack(pts), 0).astype(np.uint8), c.outline()), c.outline())
    pal = c.sheet.get("palette_hex")
    if pal:
        low, _ = PAL.snap(low, pal)
    size = want / p
    cell = round(c.cell * size)
    strip = np.zeros((cell, cell * 4, 4), np.uint8)
    for i, f in enumerate(frames(rgba(out), c.cell)):
        part = low[:, i * nx // 4:(i + 1) * nx // 4]
        fy, fx = np.where(part[..., 3] > 0)
        gy, gx = np.where(f[..., 3] > 0)
        if not len(fy) or not len(gy):
            continue
        dx = int(round((gx.mean() + 0.5) * size - (fx.mean() + 0.5)))
        dy = int(round((gy.max() + 1) * size)) - (int(fy.max()) + 1)
        ty, tx = fy + dy, fx + dx
        ok = (ty >= 0) & (ty < cell) & (tx >= 0) & (tx < cell)
        strip[ty[ok], tx[ok] + i * cell] = part[fy[ok], fx[ok]]
    path = out[:-4] + "_fina.png"
    Image.fromarray(strip).save(path)
    return path, p


MIXEL_VAR = 3.0     # os limites da tabela de problemas do original (references/prompt-templates.md)
MIXEL_LEAK = 2.5
MIXEL_VAR_8 = 4.0   # 8 figuras de 5 px por bloco têm mais bordas na imagem: uma certa deu 2,9 (25/12/2026)


def _extract_info(stdout):
    """O JSON que o extract_nb3_strip.py imprime na última linha."""
    for line in reversed(stdout.strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {}


def snap_clean(c, image, measured, pitch=None, fiel=True):
    """A imagem limpa pelo snapper (snap.clean_image) no mesmo tamanho, para a extração de sempre ler cores limpas.
    measured: a extração vai medir o pixel do desenho (--auto-pitch), então o snapper acha o dele;
    com pitch (o que ela mediu na imagem como veio), a célula do snapper é esse pixel; senão, o pixel do formato,
    o mesmo que a extração lê. Devolve o caminho em out/limpa/."""
    import snap as SN
    src = rgba(image)
    want = src.shape[1] / c.f["grid"][0]
    pal = c.sheet.get("palette_hex")
    cents = PAL.from_hex(pal) if pal else None
    k = PAL.DEFAULT_COLORS.get(c.base, 20)
    if measured and pitch:
        kw = {"pixel": float(pitch)}          # o pixel que a extração mediu no desenho
    elif measured:
        kw = {"max_pixel": want * 1.15}
    else:
        kw = {"pixel": want}
    # sem prioridade para os escuros: o contorno fica como o site desenhou (escolha do usuário em 21/12)
    # fiel: as cores são as do desenho, e não as mais próximas na paleta da folha (pedido do usuário em 25/12)
    path = c.p("out", "limpa", os.path.basename(image))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    par = {"_h0": "_h1", "_h1": "_h0"}.get(path[-7:-4])  # a outra metade: o mesmo tom sai igual nas duas
    outra = SN.tons_guardados(path[:-7] + par + ".png") if fiel and par else None
    img, info = SN.clean_image(src, k=k, palette=cents, dark=SN.DARK["nenhuma"], outline=c.outline(), borrado=not fiel and F.da_folha(c.arch) != c.arch, fiel=fiel, outra=outra, **kw)
    if fiel:
        SN.guarda_tons(info["tons_do_desenho"], path)
    Image.fromarray(img).save(path)
    if SN.edge_note(info):
        print(SN.edge_note(info))
    return path, info


def fix_strip(c, s, shoes):
    """O que o extract acerta numa metade do heroic_128: o contorno do sapato (já devolvido na imagem limpa) e os quadros
    inteiros na mesma coluna pela cabeça. A altura de cada cabeça fica como o site a desenhou; o join diz qual destoa."""
    fs = frames(s, c.cell)
    CO.align_heads(fs)
    print("CONSERTO: contorno do sapato devolvido em " + ", ".join(map(str, shoes or [0] * 4))
          + " px por quadro; quadros inteiros alinhados pela cabeça; --sem-conserto deixa como veio")
    for k, col, n, best in CO.detail_gaps(fs):
        print(f"  DETALHE: no quadro {k} a cor {col} tem {n} px e nos outros {best}; se um braço ou o giro do corpo a cobre, é do movimento e não"
              " é erro; se é estampa ou adereço que sumiu,"
              f" walk.py detalhe --para {k} dá o pedido de correção para o Gemini")


def cmd_detalhe(a):
    """O pedido de correção de um detalhe da roupa que sumiu em algum quadro. Não mexe na tira: quem desenha é o Gemini."""
    c = Char(a.char)
    d, h = c.step(a.cycle, a.step)
    first, n = (4 if h == "h1" else 0), (4 if c.f["layout"] == "halves" else 8)
    if a.saia:
        try:
            ks = [first + int(v) - 1 for v in a.saia.split(",")]
            assert all(first <= k < first + n for k in ks)
        except (ValueError, AssertionError):
            raise SystemExit(f"--saia pede os quadros desta imagem, de 1 a {n}, como --saia 4")
        solto = [first + int(v) - 1 for v in (a.para or "").split(",") if v] if a.tirar else []       # --tirar com --para vai junto
        wrong, eye, came = olhos_da_geracao(c, a.cycle, d, h, c.raw(a.cycle, a.step))      # os olhos vão na mesma mensagem, se mudaram de cor
        show_fix(c, a.cycle, a.step, P.volta_fix(c.arch, wrong, eye, came, ks, a.oque or "the skirt", solto, a.tirar, like=peca_da_cor(c, eye)), errors=["saia"])
        return
    if not a.para:
        raise SystemExit("diga os quadros: --para 3,4, ou --saia 4 para uma saia que se abre entre as pernas")
    try:
        dst = [int(v) for v in a.para.split(",")]
        assert all(1 <= k <= n for k in dst + [a.de]) and a.de not in dst
    except (ValueError, AssertionError):
        raise SystemExit(f"--de e --para são quadros diferentes desta imagem, de 1 a {n}, como --de 1 --para 3,4")
    if a.caixa:
        print("AVISO: --caixa não vale mais. O detalhe não é copiado por código; o pedido abaixo é para o Gemini, e a tira não mudou")
    what = a.oque or "the detail on the clothes (the print or the accessory)"
    if not a.oque:
        print('diga o que sumiu com --oque, em inglês, como --oque "the yellow ring of the chest print"')
    if a.tirar:
        show_fix(c, a.cycle, a.step, P.extra_fix(c.arch, [first + k - 1 for k in dst], first + a.de - 1, what, a.tirar), errors=["peça solta"])
        return
    wrong, eye, came = olhos_da_geracao(c, a.cycle, d, h, c.raw(a.cycle, a.step)) if os.path.exists(c.raw(a.cycle, a.step)) else ([], "", "")
    if wrong:                                           # os olhos que mudaram de cor vão na mesma mensagem
        show_fix(c, a.cycle, a.step, P.volta_fix(c.arch, wrong, eye, came, like=peca_da_cor(c, eye), detalhe=([first + k - 1 for k in dst], first + a.de - 1, what)), errors=["detalhe da roupa"])
        return
    show_fix(c, a.cycle, a.step, P.detail_fix(c.arch, [first + k - 1 for k in dst], first + a.de - 1, what), errors=["detalhe da roupa"])


def cmd_extract(a):
    c = Char(a.char)
    bad = F.extractor_grid_mismatches()
    if bad:
        raise SystemExit("as grades divergem entre formats.py e nb3/extract_nb3_strip.py:\n  " + "\n  ".join(bad))
    d, h = c.step(a.cycle, a.step)
    image = a.image or c.raw(a.cycle, a.step)
    out = c.strip(a.cycle, a.step)
    lay = {"halves": "1x4"}.get(c.f["layout"], c.f["layout"])
    auto = getattr(a, "auto_pitch", False)
    if auto and lay == "2x4":
        raise SystemExit("--auto-pitch é para as tiras de 4 quadros em 16:9 (studio_64 e heroic_128), como no original;"
                         " na imagem de 8 quadros, com o sim do usuário, gere de novo (PROMPTS.md, \"Quando der errado\")")
    if auto and c.f["layout"] == "halves":
        print("--auto-pitch: use nas duas metades desta direção, para os pés ficarem na mesma linha no join")
    cmd = [sys.executable, os.path.join(NB3_TOOLS, "extract_nb3_strip.py"), "--input", image,
           "--archetype", c.arch, "--layout", lay, "--ref2", c.card(a.cycle, d, h), "--output", out]
    res = subprocess.run(cmd + (["--auto-pitch"] if auto else []), capture_output=True, text=True)
    if res.returncode:
        sys.exit(res.stderr)
    info = _extract_info(res.stdout)
    snap_on = not getattr(a, "sem_snap", False)
    fiel = snap_on and not getattr(a, "cores_da_folha", False)
    fix = c.arch in FIX_ARCH and snap_on and not auto and not getattr(a, "sem_conserto", False)
    shoes = []
    if snap_on:
        measured = auto
        np_ = info.get("nativePitch")
        limpa, sinfo = snap_clean(c, image, measured, (sum(np_) / 2) if (measured and np_) else None, fiel)
        if fix:
            pal_ = c.sheet.get("palette_hex")
            img, shoes = CO.shoe_outline(rgba(image), rgba(limpa), c.f["grid"], PAL.from_hex(pal_) if pal_ and not fiel else None, fiel)
            Image.fromarray(img).save(limpa)
        res = subprocess.run([x if x != image else limpa for x in cmd] + (["--auto-pitch"] if auto else []),
                             capture_output=True, text=True)
        if res.returncode:
            sys.exit(res.stderr)
        print(f"snapper: imagem limpa ({sinfo['pixel']:.1f} px, {sinfo['colors']} cores) -> {limpa};"
              " --sem-snap extrai a imagem como veio")
    if info.get("nativePitch"):
        print(f"pixel do desenho medido: {info['nativePitch'][0]:.1f} x {info['nativePitch'][1]:.1f} px na imagem"
              f" (o formato pede {F.px_per_block(c.arch):.1f})")
    mixel = info.get("var_score", 0) > (MIXEL_VAR_8 if c.arch == "studio_64_8" else MIXEL_VAR) or info.get("leak_pct", 0) > MIXEL_LEAK
    if "var_score" in info:
        print(f"grade: var_score {info['var_score']:.2f}, leak_pct {info.get('leak_pct', 0):.2f}%"
              + ("   <- MIXEL: detalhe mais fino que o pixel do formato" if mixel else ""))
    fina = fine_strip(c, image, out) if lay == "1x4" else None
    if fina:
        print(f"  o site desenhou com pixel mais fino que o do formato ({fina[1]:.2f} px): a tira sem reduzir, com o detalhe, está em")
        print(f"  {fina[0]} (quadros de {rgba(fina[0]).shape[0]} px); mostre as duas. O join e a folha usam a do formato")
    elif mixel and lay == "1x4" and not auto:
        alt = out[:-4] + "_autopitch.png"
        alt_cmd = cmd[:-1] + [alt, "--auto-pitch"]
        if snap_on:
            limpa2, _ = snap_clean(c, image, True, fiel=fiel)
            alt_cmd = [x if x != image else limpa2 for x in alt_cmd]
        r2 = subprocess.run(alt_cmd, capture_output=True, text=True)
        i2 = _extract_info(r2.stdout) if not r2.returncode else {}
        if i2.get("nativePitch"):
            print(f"  no pixel medido do desenho ({i2['nativePitch'][0]:.1f} px), como o --auto-pitch do original: {alt}")
            print("  compare as duas tiras; para usar a medida: extract --auto-pitch. Ou, com o sim do usuário, gere de novo (PROMPTS.md, \"Quando der errado\")")
    elif mixel:
        print("  avise e pergunte ao usuário; se ele quiser corrigir, gere de novo numa conversa nova (PROMPTS.md, \"Quando der errado\")")
    s = rgba(out)
    fringe = int(purple_fringe(s).sum())
    if fiel:                                            # as cores já são as do desenho, e o magenta que vazou já saiu
        s[s[..., 3] == 0] = 0
    else:
        s = clean(s, c.outline())
    pal = c.sheet.get("palette_hex")
    snapped = None
    if pal and not a.no_palette and not fiel:
        s, snapped = PAL.snap(s, pal)
    if fix:
        fix_strip(c, s, shoes)
    Image.fromarray(s).save(out)
    lo, hi = c.f["height"]
    bad = 0
    for i, f in enumerate(frames(s, c.cell)):
        ys, xs = np.where(f[..., 3] > 0)
        if not len(ys):
            print(f"quadro {i + 1}: VAZIO")
            bad += 1
            continue
        hgt = ys.max() - ys.min() + 1
        ok = lo - 2 <= hgt <= hi + 2
        bad += not ok
        print(f"quadro {i + 1}: altura {hgt} px (linhas {ys.min()}-{ys.max()}), x {xs.min()}-{xs.max()}" + ("" if ok else "   <- FORA"))
    if fiel:
        print(f"CORES: as do desenho do Gemini, {sinfo['tons']} tons" + (f"; {sinfo['tons_novos']} não estão na paleta da folha e ficaram como vieram" if pal else "")
              + "; --cores-da-folha troca cada cor pela mais próxima da folha")
        if fringe:
            print(f"  {fringe} px da borda têm tom arroxeado: veja se é a roupa ou o fundo que vazou")
    else:
        print(f"franja roxa trocada pelo contorno: {fringe} px")
    if snapped:
        print(f"PALETA: {snapped['before']} cores viraram {snapped['after']} da paleta de {len(pal)}"
              + (f"   <- {snapped['far_pct']}% dos pixels têm cor que a folha de poses (ou o ref1) não tem: veja se a roupa mudou"
                 if snapped["far_pct"] > PAL.FAR_WARN_PCT else ""))
    elif not pal:
        print("PALETA: a ficha não tem palette_hex; rode walk.py palette depois de aprovar a folha de poses (ou o ref1)")
    if lay == "2x4" and c.base == "studio_64":           # como o join das metades: a cabeça na mesma coluna
        fs = frames(s, c.cell)
        if all((f[..., 3] > 0).any() for f in fs):
            _, rs, _ = CB.measure(fs, head_masks(c, fs))
            print("quadros inteiros movidos para o lado, em colunas: " + ", ".join(f"{n:+d}" if n else "0" for n in line_up(fs, [r["dx"] for r in rs])))
            Image.fromarray(s).save(out)
    print(out)
    print("ALTURAS OK" if not bad else f"ALTURAS: {bad} quadro(s) fora de {lo}-{hi} px")
    if lay == "2x4":
        head_report(c, frames(s, c.cell), a.cycle, d)


# ---------------------------------------------------------------- join / mirror
def need_halves(c):
    if c.f["layout"] != "halves":
        raise SystemExit(f"{c.arch} não usa metades: a extração já dá a tira inteira")


def head_masks(c, fs):
    return [head_mask(f, HEAD_ROWS, CB.NECK[c.arch])[0] for f in fs]


def doll_height(c, fs, cycle, d):
    """Quanto cada figura é mais alta que o boneco do quadro dela, em relação aos outros quadros: a cabeça que sobe ou
    desce fora do ritmo dos bonecos."""
    dolls = [p for h in (("h0", "h1") if c.f["layout"] == "halves" else (None,)) for p in F.read_poses(c.arch, c.card(cycle, d, h))]
    spans = [CO.span(f[..., 3] > 0) for f in fs]
    more = [(s[1] - s[0]) - round(p["bot"] - p["top"]) for s, p in zip(spans, dolls)]
    mid = int(np.floor(np.median(more) + 0.5))
    return [m - mid for m in more]


CORRIGIR = CHAT_NOVO = False                            # --corrigir: o usuário já disse sim; --conversa-nova: o plano B
ARGS = argparse.Namespace()                             # os argumentos do comando, para o aceite


def comando(c, nome, cycle=None, step=None):
    """O comando desta imagem, para as linhas de corrigir e de aceitar."""
    return f'walk.py {nome} --char "{c.dir}"' + (f" --cycle {cycle} --step {step}" if step else "")


DO_MOVIMENTO = ("cabeça", "altura da cabeça", "fraco")   # o que a ferramenta mede e que pode ser só o corpo, o cabelo ou o pano se mexendo


def do_movimento(c, gid, image, erros, notas):
    """Tira da lista o que você olhou e viu que faz parte do movimento (--movimento): não é erro, então não vira pergunta. Fica em "movimento",
    na ficha, preso à imagem, à parte do que o usuário aceitou."""
    k, vistos = AC.chave(image), c.sheet.get("movimento") or []
    novos = [e for e in dict.fromkeys(getattr(ARGS, "movimento", None) or []) if e in erros + notas]
    novos = [e for e in novos if not any((x["geracao"], x["imagem"], x["erro"]) == (gid, k, e) for x in vistos)]
    if novos:
        vistos = vistos + [{"geracao": gid, "imagem": k, "erro": e} for e in novos]
        fp = c.p("ficha.json")
        d = json.load(open(fp, encoding="utf-8"))
        d["movimento"] = c.sheet["movimento"] = vistos
        json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    fora = {x["erro"] for x in vistos if (x["geracao"], x["imagem"]) == (gid, k)}
    if fora & set(erros + notas):
        print("faz parte do movimento, não é erro: " + ", ".join(e for e in erros + notas if e in fora))
    return [e for e in erros if e not in fora], [e for e in notas if e not in fora]


def fecha(c, image, erros, notas, corrigir, seguir, rotulo="CHECK", impede=(), metade=False, explica=None):
    """aceite.fecha com o que é desta skill: a correção vai na mesma conversa, e a de uma metade pode deixar a cor diferente da outra."""
    gid = os.path.basename(image)[:-4]
    erros, notas = do_movimento(c, gid, image, erros, notas)
    ok = AC.fecha(c.p("ficha.json"), gid, image, erros, notas, ARGS, corrigir + ", que dá o pedido para a mesma conversa", seguir, c.sheet, impede=impede,
                  custo="1 geração", rotulo=rotulo, explica=explica)
    mexe = [e for e in dict.fromkeys([*erros, *notas]) if e in DO_MOVIMENTO and not AC.aceito(c.p("ficha.json"), gid, image, e)]
    if mexe:
        print("  ANTES DE PERGUNTAR, analise: a diferença acompanha o movimento (cabelo, saia ou braço que balança, algo que passa na frente) e vai e volta "
              "nos quadros vizinhos? Então não é erro, e não ofereça correção: "
              + seguir + "".join(f' --movimento "{e}"' for e in mexe))
    if metade and any(not AC.aceito(c.p("ficha.json"), gid, image, e) for e in [*erros, *notas]):
        print("  diga também: a correção de uma metade só pode deixar a cor diferente da outra metade, e aí a animação pisca")
    return ok


def guarda_volta(path):
    """Copia a imagem de agora para <geração>_tentativa<N>.png, se ela ainda não está guardada: o usuário pode preferir a de antes da correção."""
    raw, gid = os.path.dirname(path), os.path.basename(path)[:-4]
    if not os.path.exists(path):
        return None
    tem = AC.tentativas(raw, gid)
    for n in tem:
        if same_image(path, os.path.join(raw, f"{gid}_tentativa{n}.png")):
            return n
    n = max(tem, default=0) + 1
    shutil.copyfile(path, os.path.join(raw, f"{gid}_tentativa{n}.png"))
    return n


def cmd_volta(a):
    """Volta a uma imagem de antes de uma correção. A de agora também fica guardada."""
    c = Char(a.char)
    if not a.poses and not (a.cycle and a.step):
        raise SystemExit("use --poses, ou --cycle e --step")
    path = c.p("raw", "poses.png") if a.poses else c.raw(a.cycle, a.step)
    if not a.poses:
        c.modo(a.cycle, a.step.split("_")[0])
    if AC.troca(os.path.dirname(path), os.path.basename(path)[:-4], a.to):
        print("agora rode check --poses de novo" if a.poses else "agora rode check --extract" + (" e join de novo" if c.f["layout"] == "halves" else " de novo"))


def show_fix(c, cycle, step, text, attach=(), errors=()):
    """O pedido de correção, só depois do sim do usuário (--corrigir). attach: as imagens a anexar, em ordem; vazio na maioria dos pedidos."""
    if not CORRIGIR:
        print("PARE: nenhum pedido de correção sai antes do sim do usuário. Olhe a imagem ampliada, junte os outros erros que vir e pergunte a ele, numa mensagem "
              "só, se quer corrigir ou aceitar como está")
        print("  se ele quiser corrigir (1 geração): este mesmo comando com --corrigir, que dá o pedido para a mesma conversa")
        print(f"  se ele aceitar como está: {comando(c, 'check', cycle, step)} --extract" + "".join(f' --aceitar "{e}"' for e in errors))
        if c.f["layout"] == "halves":
            print("  diga também: a correção de uma metade só pode deixar a cor diferente da outra metade, e aí a animação pisca")
        return
    if attach:
        print(f"---- pedido de correção de {step}, " + ("numa conversa NOVA, em 16:9" if CHAT_NOVO else "na mesma conversa que fez a imagem, com esta imagem anexada"))
        for n, path in enumerate(attach, 1):
            print(f"IMAGEM {n}: {path}")
    else:
        print(f"---- pedido de correção de {step}, na mesma conversa que fez a imagem")
    kept = guarda_volta(c.raw(cycle, step))
    print(f"SALVAR COMO: {c.raw(cycle, step)}" + (f" (a de agora ficou guardada como tentativa {kept}; para voltar a ela: walk.py volta --cycle {cycle} --step {step} --to {kept})" if kept else "")
          + "; depois check --extract" + (" e join de novo" if c.f["layout"] == "halves" else ""))
    print("PROMPT:")
    print(text)


def sheet_head(c, d):
    """A cabeça da pose aprovada desta direção, no tamanho dos quadros: (RGBA, máscara), ou None (folha antiga, NE)."""
    if d not in F.POSE_FOR or c.arch not in F.LAYOUT or not os.path.exists(c.final_sheet()):
        return None
    try:
        low = RG.nativa(c.final_sheet(), F.folha_grid(c.arch))
    except SystemExit:
        return None
    w = low.shape[1] // 4
    k = F.POSE_ORDER.index(F.POSE_FOR[d])
    m = RG._maior(low[:, k * w:(k + 1) * w, 3] > 0)
    f = np.where(m[..., None], low[:, k * w:(k + 1) * w], 0)
    return (f.astype(int), head_mask(f, HEAD_ROWS, CB.NECK[c.arch])[0]) if m.any() else None


def head_report(c, fs, cycle, d):
    """Compara a cabeça dos 8 quadros de uma direção (cabeca.py) e diz qual destoa, com o pedido de correção pronto para o
    Gemini. Só mede: nenhum pixel muda."""
    if any(not (f[..., 3] > 0).any() for f in fs):
        print("CABEÇA: há quadro vazio; nada a comparar")
        return
    res = CB.compare(fs, head_masks(c, fs), c.cell, sheet_head(c, d))
    ref, odd = res["modelo"], res["destoa"]
    halves = c.f["layout"] == "halves"
    where = lambda k: f"quadro {k + 1}" + (f" ({k % 4 + 1}º da metade h{k // 4})" if halves else "")
    crown = any(r.get("coroa", 0) >= CB.CROWN for r in res["medidas"])
    if crown:                              # o cabelo pisca: quem serve de modelo é o quadro com o cabelo da folha
        ref = res["coroa"]
    print(f"CABEÇA dos 8 quadros, comparada com a do {where(ref)}, " + ("a que tem o cabelo da folha aprovada:" if crown else "a que mais se parece com as outras:"))
    for k, r in enumerate(res["medidas"]):
        print(f"  quadro {k + 1}: altura {r['altura']} px, topo na linha {r['topo']}, "
              + (f"{r['olhos']} px entre os olhos, " if r["olhos"] is not None else "") + f"{r['mudou']:.0f}% diferente"
              + (f", alto do cabelo {r['coroa']:.0f}%" if "coroa" in r else ""))
    if crown:
        print(f"  CABELO: o alto dele muda de forma de um quadro para o outro, e pisca na animação; o certo é o do {where(ref)}")
    aside = [k for k, r in enumerate(res["medidas"]) if r.get("lado") and k not in odd]
    if aside:
        print(f"  ROSTO: nos quadros {', '.join(str(k + 1) for k in aside)} o cabelo tem a forma certa e está 1 px para o lado em relação ao rosto; "
              "é pouco, olhe no GIF")
    if res["medidas"][ref]["olhos"] is None:
        print("  olhos: não medidos (costas, perfil ou desenho pequeno demais); confira no olho")
    jumps = [(k, n) for k, n in enumerate(doll_height(c, fs, cycle, d)) if abs(n) >= 2]
    for k, n in jumps:
        print(f"  RITMO: no {where(k)} a cabeça está {abs(n)} px mais {'alta' if n > 0 else 'baixa'} que a do boneco, em relação "
              "aos outros quadros; olhe no GIF se ela pula")
    apart = halves and CB.halves_differ(res)
    if apart:
        half = 1 - ref // 4
        print(f"  METADES: a cabeça da h{half} não é a da h{ref // 4}: {res['entre']:.0f}% diferente de uma para a outra, e "
              f"{res['dentro']:.0f}% dentro de cada uma")
        print(f"  DESTOA: os 4 quadros da metade h{half}: a cabeça foi desenhada de outro jeito")
        for k in range(4 * half, 4 * half + 4):
            odd[k] = []                # a cabeça inteira troca pela da outra imagem: o que cada quadro tem não importa
    for k in sorted(k for k in odd if odd[k]):
        print(f"  DESTOA: {where(k)}: " + "; ".join(why for why, _ in odd[k]))
    step_of = lambda part: f"{d}_h{part}" if halves else d

    def ok(part, erros, notas):
        """O aceite da cabeça de uma imagem; sem a imagem em raw/, só a pergunta."""
        raw, cmd = c.raw(cycle, step_of(part)), comando(c, "join") + f" --cycle {cycle} --dir {d}" if halves else comando(c, "extract", cycle, d)
        return os.path.exists(raw) and fecha(c, raw, erros, notas, cmd + " --corrigir", cmd, f"CABEÇA {step_of(part)}", metade=halves)
    if not odd:
        print("CABEÇA OK: o desenho dela não destoa em nenhum quadro; olhe o GIF" + (", com atenção ao RITMO" if jumps else " mesmo assim"))
        for part in sorted({k // 4 if halves else 0 for k, _ in jumps}):
            if CORRIGIR and "altura da cabeça" in (getattr(ARGS, "oque_corrigir", None) or []):
                show_fix(c, cycle, step_of(part), P.height_fix(c.arch, {k: n for k, n in jumps if not halves or k // 4 == part}))
            else:
                ok(part, [], ["altura da cabeça"])
        return
    print("CABEÇA: DESTOA. Olhe a tira ampliada e o GIF: só é erro o que se vê e não faz parte do movimento. A skill não copia a cabeça por código")
    for part in ((0, 1) if halves else (0,)):
        bad = [k for k in sorted(odd) if not halves or k // 4 == part]
        if not bad:
            continue
        step = step_of(part)
        if not CORRIGIR:
            ok(part, ["cabeça"], [])
            continue
        if os.path.exists(c.raw(cycle, step)) and AC.aceito(c.p("ficha.json"), os.path.basename(c.raw(cycle, step))[:-4], c.raw(cycle, step), "cabeça"):
            continue
        good = [k for k in range(8) if k not in odd and (not halves or k // 4 == part)]
        good.sort(key=lambda k: (res["medidas"][k].get("coroa", 0), res["medidas"][k]["mudou"]))
        fresh = CHAT_NOVO and halves                    # o plano B, se a mesma conversa não acertar
        attach = ([c.raw(cycle, step)] if fresh else []) + ([] if good or not halves else [c.raw(cycle, f"{d}_h{ref // 4}")])
        only_hair = all(len(odd[k]) == 1 and res["medidas"][k].get("coroa", 0) >= CB.CROWN for k in bad)
        text = P.head_fix(c.arch, {k: [en for _, en in odd[k]] for k in bad}, good[0] if good else ref, outside=not good, crown=only_hair, fresh=fresh)
        show_fix(c, cycle, step, text, attach)


def line_up(fs, dxs):
    """Move cada quadro inteiro para o lado, para as cabeças ficarem na mesma coluna. dxs: onde está a cabeça de cada um em
    relação ao modelo. Um quadro que seria cortado na beira fica onde está. Devolve quantas colunas cada um andou."""
    mid = int(np.floor(np.median(dxs) + 0.5))
    out = []
    for f, dx in zip(fs, dxs):
        n = mid - dx
        cols = np.nonzero((f[..., 3] > 0).any(0))[0]
        if n and 0 <= cols[0] + n and cols[-1] + n < f.shape[1]:
            f[:] = _shift(f, 0, n)
        else:
            n = 0
        out.append(n)
    return out


def is_mirrored(c, cycle, d):
    """A metade 2 desta direção ainda é o espelho da 1, feito pelo mirror de uma versão antiga? Ele guardava a do site em
    _h1_generated.png; as pernas dos quadros 5 a 8 são então as dos quadros 1 a 4, viradas."""
    if not os.path.exists(c.strip(cycle, f"{d}_h1_generated")):
        return False
    for f, g in zip(*(frames(rgba(c.strip(cycle, f"{d}_{h}")), c.cell) for h in ("h0", "h1"))):
        legs = [x[c.cell * 6 // 10:, :, 3] > 0 for x in (f[:, ::-1], g)]
        if not any((np.roll(legs[0], n, 1) == legs[1]).all() for n in range(-c.cell // 2, c.cell // 2)):
            return False
    return True


def cmd_join(a):
    """Junta as duas metades de uma direção: os 8 quadros inteiros, como o site os desenhou, com a cabeça na mesma coluna.
    Nenhum pixel passa de um quadro para outro. Depois confere a cabeça e, se um quadro destoa, dá o pedido de correção."""
    c = Char(a.char).modo(a.cycle, a.dir)
    need_halves(c)
    old = [k for k in ("head_half", "head_frame") if k in c.sheet]
    if old:
        print(f"a ficha tem {' e '.join(old)}, da versão que copiava a cabeça; não vale mais nada e pode ficar lá")
    if is_mirrored(c, a.cycle, a.dir):
        print(f"AVISO: a metade 2 desta direção foi feita por espelho numa versão antiga da skill. Para voltar à que o Gemini desenhou: "
              f"walk.py extract --char {a.char} --cycle {a.cycle} --step {a.dir}_h1, e join de novo; ou peça a metade 2 outra vez")
    s = np.concatenate([rgba(c.strip(a.cycle, f"{a.dir}_{h}")) for h in ("h0", "h1")], 1)
    fs = frames(s, c.cell)
    if all((f[..., 3] > 0).any() for f in fs):
        _, rs, _ = CB.measure(fs, head_masks(c, fs))
        print("quadros inteiros movidos para o lado, em colunas: " + ", ".join(f"{n:+d}" if n else "0" for n in line_up(fs, [r["dx"] for r in rs])))
    out = c.strip(a.cycle, a.dir)
    Image.fromarray(s).save(out)
    print(out)
    head_report(c, frames(rgba(out), c.cell), a.cycle, a.dir)


def cmd_mirror(a):
    """Saiu em 23/12/2026: os quadros 5 a 8 eram feitos por código. O caminho agora é pedir a metade 2 de novo."""
    c = Char(a.char)
    need_halves(c)
    print("AVISO: o mirror saiu da skill, e nenhum arquivo mudou. Ele fazia os quadros 5 a 8 espelhando os quadros 1 a 4 por "
          "código, e quem desenha os quadros é só o Gemini.")
    print(f"Com o sim do usuário, peça a metade 2 de novo, numa conversa nova: walk.py prompt --char {a.char} --cycle {a.cycle} --step {a.dir}_h1")
    print("Se ela voltar outra vez com as poses da metade 1, use --imagem1 recorte no mesmo comando.")


# ---------------------------------------------------------------- sheet
def cmd_sheet(a):
    c = Char(a.char)
    if c.f["layout"] == "halves":                       # em 64, algumas direções podem ter vindo numa imagem só: a tira delas já é a inteira
        missing = [d for d in F.VIEWS[c.view]["dirs"] if not os.path.exists(c.strip(a.cycle, d))]
        if missing:
            raise SystemExit("falta a tira inteira (extract, e join onde são metades): " + ", ".join(missing))
    out = c.out(a.cycle)
    cmd = [sys.executable, os.path.join(NB3_TOOLS, "assemble_sheet.py"), "--perspective", SHEET_PERSPECTIVE.get(c.view, c.view),
           "--archetype", c.base, "--input-dir", c.p("strips"), "--prefix", c.prefix(a.cycle), "--output", out, "--emit-meta"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        sys.exit(res.stderr)
    meta_path = os.path.splitext(out)[0] + ".meta.json"
    meta = json.load(open(meta_path, encoding="utf-8"))
    ms = c.frame_ms(a.cycle)
    meta.update(output=os.path.basename(out), cycle=a.cycle, frameDurationMs=ms, recommendedFps=round(1000 / ms, 2))
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    qc = meta["qc"]
    print(f"folha {meta['sheetSize']}, linhas {meta['rows']}, {ms} ms por quadro, passou: {qc['pass']}")
    for v in qc.values():
        if isinstance(v, list):
            for r in v:
                if isinstance(r, dict) and "dir" in r:
                    print(f"  {r['dir']}: pé flutuando {r.get('floatingFootAlert')}, cabeça muda {r.get('headPixelBoilPct')}% dos pixels, "
                          f"balanço {r.get('bobSpanPx')} px, cabeça para o lado {r.get('headCxWobblePx')} px")
    print(out)


# ---------------------------------------------------------------- adopt
def same_pixels(x, y):
    return bool(((x[..., 3] > 0) == (y[..., 3] > 0)).all()
                and not (np.abs(x[..., :3].astype(int) - y[..., :3].astype(int)).sum(2)[y[..., 3] > 0] > 30).any())


def cmd_adopt(a):
    c = Char(a.char)
    sheet = c.out(a.cycle)
    ed, cur = rgba(a.edited), rgba(sheet)
    if ed.shape != cur.shape:
        sys.exit(f"tamanhos diferentes: {ed.shape} x {cur.shape}")
    cell, rows = c.cell, SHEET_ROWS[c.view]
    both = (ed[..., 3] > 0) & (cur[..., 3] > 0)
    changed = ((ed[..., 3] > 0) != (cur[..., 3] > 0)) | \
        (both & (np.abs(ed[..., :3].astype(int) - cur[..., :3].astype(int)).sum(2) > 30))
    for r, d in enumerate(rows):
        cells = [int(changed[r * cell:(r + 1) * cell, k * cell:(k + 1) * cell].sum()) for k in range(cur.shape[1] // cell)]
        if any(cells):
            print(f"{d}: pixels mudados por quadro {cells}")
    for m, src in F.VIEWS[c.view]["mirrored"].items():
        rs, rm = rows.index(src), rows.index(m)
        e = ed[rs * cell:(rs + 1) * cell]
        mirrored = np.concatenate([np.asarray(ImageOps.mirror(Image.fromarray(f))) for f in frames(e, cell)], 1)
        print(f"{m} igual ao espelho do {src}:", same_pixels(mirrored, ed[rm * cell:(rm + 1) * cell]))
    if not changed.any():
        print("nada mudou")
        return
    base = os.path.splitext(sheet)[0]
    shutil.copy(sheet, base + "_before_edit.png")
    ed = clean(ed, c.outline())
    Image.fromarray(ed).save(sheet)
    for r, d in enumerate(rows):
        if d in F.VIEWS[c.view]["mirrored"]:
            continue
        strip = c.strip(a.cycle, d)
        if changed[r * cell:(r + 1) * cell].any() and os.path.exists(strip):
            shutil.copy(strip, os.path.splitext(strip)[0] + "_before_edit.png")
            Image.fromarray(ed[r * cell:(r + 1) * cell]).save(strip)
            print("tira atualizada:", strip)
    print("folha adotada; a anterior ficou em", base + "_before_edit.png")


# ---------------------------------------------------------------- gifs
def save_gif(imgs, path, ms):
    qs = []
    for f in imgs:
        bg = Image.new("RGBA", f.size, (255, 0, 255, 255))
        bg.alpha_composite(f)
        qs.append(bg.convert("RGB").quantize(colors=255, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE))
    pal = qs[0].getpalette()
    key = next(i for i in range(len(pal) // 3) if pal[i * 3:i * 3 + 3] == [255, 0, 255])
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=ms, loop=0, disposal=2, transparency=key)
    leak = 0
    for fr in ImageSequence.Iterator(Image.open(path)):
        x = np.asarray(fr.convert("RGBA")).astype(int)
        leak += int(((x[..., 3] > 0) & (x[..., 0] > 240) & (x[..., 1] < 20) & (x[..., 2] > 240)).sum())
    print(path, "magenta visível:", leak)


def cmd_gifs(a):
    c = Char(a.char)
    cell = c.cell
    ms = a.ms or c.frame_ms(a.cycle)
    scale = a.scale or max(2, 384 // cell)
    out = c.p("out", "gif")
    os.makedirs(out, exist_ok=True)
    if a.dir:                                           # uma direção só, assim que as metades dela passam: o GIF e a imagem completa
        src = c.modo(a.cycle, a.dir).strip(a.cycle, a.dir)
        if not os.path.exists(src):
            raise SystemExit(f"falta a tira de {a.dir}: extract" + (" das duas metades e join" if c.f["layout"] == "halves" else ""))
        s = Image.open(src).convert("RGBA")
        base = os.path.join(out, f"{c.prefix(a.cycle)}_{a.dir}")
        save_gif([s.crop((i * cell, 0, (i + 1) * cell, cell)).resize((cell * scale,) * 2, Image.NEAREST) for i in range(s.width // cell)],
                 base + ".gif", ms)
        shutil.copy(src, base + "_completa.png")
        print(f"{base}_completa.png (os {s.width // cell} quadros, {s.width}x{s.height}, fundo transparente)\n{ms} ms por quadro")
        return
    sh = Image.open(c.out(a.cycle)).convert("RGBA")
    n = sh.width // cell
    rows = SHEET_ROWS[c.view][:sh.height // cell]
    for r, d in enumerate(rows):
        imgs = [sh.crop((i * cell, r * cell, (i + 1) * cell, (r + 1) * cell)).resize((cell * scale,) * 2, Image.NEAREST)
                for i in range(n)]
        save_gif(imgs, os.path.join(out, f"{c.prefix(a.cycle)}_{d}.gif"), ms)
    k = len(rows)
    big = max(1, 256 // cell)
    imgs = []
    for i in range(n):
        canvas = Image.new("RGBA", (cell * k, cell), (0, 0, 0, 0))
        for r in range(k):
            canvas.alpha_composite(sh.crop((i * cell, r * cell, (i + 1) * cell, (r + 1) * cell)), (r * cell, 0))
        imgs.append(canvas.resize((cell * k * big, cell * big), Image.NEAREST))
    save_gif(imgs, os.path.join(out, f"{c.prefix(a.cycle)}_all.gif"), ms)
    print(f"{ms} ms por quadro")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    cycles = sorted({c for v in F.VIEWS.values() for c in v["cycles"]})

    def add(name, fn, cycle=False, step=False):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        if name not in ("formats", "style"):
            p.add_argument("--char", required=True, help="pasta do personagem, com ficha.json")
        if cycle:
            p.add_argument("--cycle", required=cycle == "req", default=None if cycle == "req" else None, choices=cycles)
        if step:
            p.add_argument("--step", required=step == "req", help="S_h0, S_h1, E_h0... ou S, SE, E... (veja status)")
        return p

    sub.add_parser("doctor", help="confere Python, pillow, numpy, bonecos e imagens; primeiro passo numa sessão nova")
    add("formats", cmd_formats)
    ES.add_command(sub, ES.cmd_style)
    p = add("new", cmd_new)
    p.add_argument("--arch", help=f"{', '.join(F.FORMATS)}; padrão: o do estilo do projeto")
    p.add_argument("--view", help=f"{', '.join(F.VIEWS)}; padrão: a do estilo do projeto")
    p = add("refs", cmd_refs)
    p.add_argument("--sheet", required=True); p.add_argument("--frames", type=int, required=True, help="desenhos por linha")
    p.add_argument("--rows", type=int, default=1, help="linhas da folha"); p.add_argument("--names", required=True, help="nomes linha por linha; - pula")
    p = add("prompt", cmd_prompt, cycle="opt", step="opt")
    p.add_argument("--poses", choices=["A", "B", "C"], help="a folha de 4 poses (diagonal, frente, costas, lado)")
    p.add_argument("--acabamento", choices=["folha", "frente"], default="folha",
                   help="com --poses: a folha de acabamento inteira (padrão) ou só a pose de frente dela")
    p.add_argument("--ref1", choices=["A", "B", "C"], help="o ref1 de frente (só personagens começados antes da folha)")
    p.add_argument("--source", help="a imagem do usuário, em A e B")
    p.add_argument("--imagem1", choices=["folha", "recorte"], default="folha",
                   help="com --cycle: a folha de 4 poses aprovada, inteira (padrão), ou só o recorte da pose da direção"
                        " (plano B, se o site devolver a folha parada ou misturar as direções)")
    add("status", cmd_status, cycle="req")
    p = add("check", cmd_check_cmd, cycle="opt", step="opt")
    p.add_argument("--poses", action="store_true", help="confere a folha de poses e, se passar, recorta as poses")
    p.add_argument("--ref1", action="store_true", help="confere o ref1 em vez de uma geração")
    p.add_argument("--image", help="padrão: raw/poses.png, raw/ref1.png ou raw/<nome>_<ciclo>_<passo>.png"); p.add_argument("--against")
    p.add_argument("--extract", action="store_true", help="se a conferência passar, já extrai a tira")
    p.add_argument("--no-palette", action="store_true", help="com --extract: não leva as cores à paleta da ficha")
    p.add_argument("--cores-da-folha", action="store_true", help="com --extract: troca cada cor do desenho pela mais próxima da folha")
    p.add_argument("--auto-pitch", action="store_true", help="com --extract: extrai no pixel medido do desenho (tiras 16:9)")
    p.add_argument("--sem-snap", action="store_true", help="com --extract: extração antiga, da imagem como veio, sem o snapper")
    p.add_argument("--sem-conserto", action="store_true", help="com --extract, no heroic_128: sem os consertos automáticos")
    p = add("extract", cmd_extract, cycle="req", step="req")
    p.add_argument("--image", help="padrão: raw/<nome>_<ciclo>_<passo>.png")
    p.add_argument("--no-palette", action="store_true", help="não leva as cores à paleta da ficha")
    p.add_argument("--cores-da-folha", action="store_true", help="troca cada cor do desenho pela mais próxima da folha")
    p.add_argument("--auto-pitch", action="store_true", help="extrai no pixel medido do desenho, como o original (tiras 16:9)")
    p.add_argument("--sem-snap", action="store_true", help="extração antiga, da imagem como veio, sem o snapper")
    p.add_argument("--sem-conserto", action="store_true", help="heroic_128: sem devolver o contorno do sapato nem alinhar os quadros")
    p = add("approve", cmd_approve)
    p.add_argument("--aprovada", action="store_true", help="o usuário já viu a folha pronta e disse sim: libera a animação")
    p = add("palette", cmd_palette)
    p.add_argument("--image", help="padrão: raw/poses.png, senão raw/ref1.png")
    p.add_argument("--colors", type=int, help="padrão: 16 a 24 pelo formato")
    p.add_argument("--own", action="store_true", help="não junta com a paleta do projeto")
    p.add_argument("--only-style", action="store_true", help="usa só a paleta do projeto")
    p = add("join", cmd_join, cycle="req")
    p.add_argument("--dir", required=True)
    p = add("detalhe", cmd_detalhe, cycle="req", step="req")
    p.add_argument("--de", type=int, default=1, help="o quadro da mesma imagem em que o detalhe está certo; padrão: 1")
    p.add_argument("--para", help="os quadros em que o detalhe sumiu, como 3,4")
    p.add_argument("--oque", help='o que sumiu, em inglês, como "the yellow ring of the chest print"')
    p.add_argument("--tirar", help='para uma peça solta que sobrou: onde ela está, em inglês, como "between the belt and the elbow"')
    p.add_argument("--saia", help="os quadros em que a barra da saia se abre entre as pernas, como num short: 4; o nome da peça vai em --oque")
    p.add_argument("--caixa", help=argparse.SUPPRESS)          # da versão que copiava a caixa por código
    p = add("mirror", cmd_mirror, cycle="req")
    p.add_argument("--dir", required=True); p.add_argument("--neck", type=int, help=argparse.SUPPRESS)
    p = add("sheet", cmd_sheet, cycle="req")
    p = add("adopt", cmd_adopt, cycle="req")
    p.add_argument("--edited", required=True)
    p = add("gifs", cmd_gifs, cycle="req")
    p.add_argument("--dir", help="só uma direção, da tira dela: o GIF e a imagem completa, sem esperar as outras direções")
    p.add_argument("--scale", type=int); p.add_argument("--ms", type=int)

    p = add("manequins", cmd_manequins, cycle="req")
    p.add_argument("--dir", required=True, help="a direção: S, SE, E, NE ou N")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--metades", action="store_true", help="studio_64: o usuário prefere esta direção em duas imagens de 4 quadros")
    g.add_argument("--uma-imagem", action="store_true", help="studio_64: os 8 quadros numa imagem só, mesmo que a conta diga que não cabem")
    p.add_argument("--aprovado", action="store_true", help="o usuário viu o GIF dos 8 manequins e disse sim: libera o prompt desta direção")
    p = add("volta", cmd_volta, cycle="opt", step="opt")
    p.add_argument("--poses", action="store_true", help="a folha de 4 poses")
    p.add_argument("--to", type=int, help="o número da tentativa guardada; sem ele, mostra quais há")
    for name in ("check", "extract", "join", "detalhe", "approve"):
        p = sub.choices[name]
        p.add_argument("--corrigir", action="store_true", help="o usuário viu o erro e disse que quer corrigir: dá o pedido de correção")
        p.add_argument("--conversa-nova", action="store_true", help="com --corrigir: o plano B, quando a mesma conversa não acertou")
        if name != "detalhe":
            AC.opcao(p)
        if name in ("check", "join", "extract"):
            p.add_argument("--movimento", action="append", choices=DO_MOVIMENTO,
                           help="você olhou a tira e a diferença faz parte do movimento: não é erro, segue sem perguntar ao usuário")
    for name in ("join", "extract"):
        sub.choices[name].add_argument("--altura", dest="oque_corrigir", action="append_const", const="altura da cabeça",
                                       help="com --corrigir: o pedido para a cabeça que pula (RITMO)")

    a = ap.parse_args()
    global CORRIGIR, CHAT_NOVO, ARGS
    ARGS = a
    CORRIGIR, CHAT_NOVO = getattr(a, "corrigir", False), getattr(a, "conversa_nova", False)
    a.fn(a)


if __name__ == "__main__":
    main()
