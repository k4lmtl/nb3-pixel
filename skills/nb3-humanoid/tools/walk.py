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
    python walk.py join    --char pixel_chars/x --cycle walk --dir S --head h1
    python walk.py detalhe --char pixel_chars/x --cycle walk --step SE_h0 --de 1 --caixa 62,59,73,66 --para 3,4
    python walk.py mirror  --char pixel_chars/x --cycle walk --dir S
    python walk.py sheet   --char pixel_chars/x --cycle walk [--lock-head]
    python walk.py gifs    --char pixel_chars/x --cycle walk
    python walk.py adopt   --char pixel_chars/x --cycle walk --edited <imagem editada>
"""

import argparse
import json
import math
import os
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
        gone = [n for n in names if not os.path.exists(os.path.join(here, "nb3", n))]
        if gone:
            return False, "faltam " + ", ".join(gone), "baixe a skill de novo"
        bad = F.extractor_grid_mismatches()
        if bad:
            return False, "; ".join(bad), "as grades de formats.py e nb3/extract_nb3_strip.py têm de ser iguais"
        import snap  # noqa: F401
        return True, "tools/nb3, snap", ""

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
import conserto as CO  # noqa: E402
import estilo as ES  # noqa: E402
import formats as F  # noqa: E402
import palette as PAL  # noqa: E402
import prompts as P  # noqa: E402

NB3_TOOLS = os.path.join(HERE, "nb3")
OUTLINE = (26, 24, 32, 255)          # cor que substitui a franja roxa na borda, sem paleta
HEAD_ROWS = 10                       # linhas do alto que dão a largura da cabeça no join e no mirror
HEAD_HALF = "h0"                     # de que metade vem a cabeça no join
HEAD_NECK = {"heroic_128": 23}        # até quantas linhas abaixo do topo vai a cabeça copiada no join (padrão: 20)
FIX_ARCH = ("heroic_128",)           # formatos com os consertos automáticos (conserto.py)
HEAD_FRAME = 3                       # de que quadro dessa metade; 0 = cada quadro com o quadro igual da metade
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
        self.arch = self.sheet["arch"]
        self.view = self.sheet["view"]
        self.f = F.fmt(self.arch)
        F.check_view(self.view)
        self.cell = self.f["cell"]
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))

    def outline(self):
        """Cor do contorno: preto se o estilo pede; senão a mais escura da paleta (a da ficha, ou a do projeto);
        sem paleta, quase preto."""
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

    def has_poses(self):
        return all(os.path.exists(self.p("refs", f"pose_{d}.png")) for d in F.POSE_ORDER)

    def step(self, cycle, step):
        for s, d, h in F.steps(self.arch, self.view, cycle):
            if s == step:
                return d, h
        raise SystemExit(f"passo {step} não existe em {self.arch}/{self.view}. Há: "
                         + ", ".join(s for s, _, _ in F.steps(self.arch, self.view, cycle)))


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
    x = a.astype(int)
    return (x[..., 3] > 0) & (x[..., 0] - x[..., 1] > 25) & (x[..., 2] - x[..., 1] > 25)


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


def _keys(f):
    return (f[..., 0].astype(np.int64) << 16) | (f[..., 1].astype(np.int64) << 8) | f[..., 2].astype(np.int64)


def _grow(m, steps=1):
    for _ in range(steps):
        m = m | _shift(m, 1, 0) | _shift(m, -1, 0) | _shift(m, 0, 1) | _shift(m, 0, -1)
    return m


def _components(mask):
    lab = np.zeros(mask.shape, int)
    n = 0
    H, W = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        st = [(y0, x0)]
        while st:
            y, x = st.pop()
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    st.append((ny, nx))
    return lab, n


def head_colors(f, neck):
    """As cores do cabelo (as que se repetem nas 6 primeiras linhas) e as da roupa (as que se repetem logo abaixo
    do pescoço, sem as do cabelo). O resto é pele."""
    a = f[..., 3] > 0
    ys, _ = np.where(a)
    top = int(ys.min())
    k = _keys(f)
    hair = [c for c, n in zip(*np.unique(k[top:top + 6][a[top:top + 6]], return_counts=True)) if n >= 2]
    low = k[top + neck:top + neck + 6][a[top + neck:top + neck + 6]]
    body = [c for c, n in zip(*np.unique(low, return_counts=True)) if n >= 2 and c not in hair]
    return hair, body


def hand_mask(fd, hair, body, center):
    """A mão no quadro: pele ligada à roupa (pela manga, através do contorno) que não passa pelo meio da cabeça,
    com o contorno dela. O rosto e a nuca passam pelo meio; as orelhas não encostam na roupa."""
    a = fd[..., 3] > 0
    k = _keys(fd)
    skin = a & ~np.isin(k, hair) & ~np.isin(k, body)
    near = _grow(a & np.isin(k, body), 2)
    lab, n = _components(skin)
    hand = np.zeros_like(a)
    c = int(round(center))
    for i in range(1, n + 1):
        m = lab == i
        xs = np.nonzero(m.any(0))[0]
        if (m & near).any() and not xs.min() <= c <= xs.max():
            hand |= m
    return _grow(hand) & a


def paste_head(fs, fd, rows, neck):
    """Põe a cabeça do quadro fs no quadro fd, alinhada pelo topo e pelo centro da cabeça. Vão só os pixels da
    cabeça de fs (cabelo e pele; a gola só onde fd tinha cabeça), e só por cima: onde fs não tem pixel, fd fica como
    está. A mão de fd (pele ligada à manga, fora do meio da cabeça) fica por cima e nunca é apagada; só saem os
    restos da cabeça antiga de fd (cabelo e rosto) que ficariam fora da cabeça nova.
    Devolve (quadro, dy, dx, largura de fs, largura de fd)."""
    hair, body = head_colors(fs, neck)
    ms, ts, cs = head_mask(fs, rows, neck)
    md, td, cd = head_mask(fd, rows, neck)
    ks = _keys(fs)
    dy, dx = td - ts, int(round(cd - cs))
    src = _shift(fs, dy, dx)
    head = _shift(ms & ~np.isin(ks, body), dy, dx)
    collar = _shift(ms & np.isin(ks, body), dy, dx)
    kd = _keys(fd)
    dst_head = md & (fd[..., 3] > 0) & ~np.isin(kd, body)
    keep = hand_mask(fd, hair, body, cd)
    # a cabeça de fs por cima; a gola de fs só onde fd tinha cabeça (o queixo maior de fd não sobra)
    write = (head | (collar & dst_head)) & ~keep & (src[..., 3] > 0)
    out = fd.copy()
    out[write] = src[write]
    # restos da cabeça antiga de fd (cabelo e rosto fora da cabeça nova) saem; mão, braço e roupa nunca
    gone = dst_head & ~keep & (src[..., 3] == 0)
    out[gone] = 0
    # um pixel que ficou sozinho (um pedaço de contorno colado ou ao lado do que saiu) sai também
    a = out[..., 3] > 0
    nb = sum(_shift(a, y, x).astype(int) for y, x in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    out[a & (nb == 0) & (_grow(gone) | write)] = 0
    width = lambda m: int(np.ptp(np.nonzero(m.any(0))[0]) + 1) if m.any() else 0
    return out, dy, dx, width(ms), width(md)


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


def cmd_prompt(a):
    c = Char(a.char)
    if a.poses:
        if a.ref1:
            raise SystemExit("use --poses ou --ref1, não os dois")
        st_path, st_kind = poses_style_image(c, getattr(a, "acabamento", "folha") == "frente")
        imgs, aspect, text = P.poses(c.sheet, c.arch, c.view, a.poses, c.style, st_kind)
        paths = []
        for kind, what in imgs:
            if kind == "source":
                if not a.source:
                    raise SystemExit("--source <imagem do usuário> é obrigatório em A e B")
                paths.append((os.path.abspath(a.source), what))
            elif kind == "poses":
                paths.append((F.poses_card(c.arch, c.view), what))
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
    imgs, aspect, text, card = P.generation(c.sheet, c.arch, c.view, a.cycle, d, h, c.style, pose, whole)
    if c.style:
        print("ESTILO DO PROJETO:", c.style["_path"])
    show_generation([(img1, imgs[0][1]), (card, imgs[1][1])], aspect, text, c.raw(a.cycle, a.step))


def cmd_approve(a):
    """Fecha a folha de 4 poses: confere, monta a imagem final em entrega/ e só com --aprovada libera a animação."""
    c = Char(a.char)
    src = c.p("raw", "poses.png")
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses: {src}")
    if not cmd_check_poses(c, src):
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
        print("folha montada:", c.final_sheet(), "- entregue como imagem pronta e espere o sim; depois rode de novo com --aprovada")


def cmd_palette(a):
    c = Char(a.char)
    src = a.image or (c.p("raw", "poses.png") if os.path.exists(c.p("raw", "poses.png")) else c.p("raw", "ref1.png"))
    if not os.path.exists(src):
        raise SystemExit(f"sem folha de poses nem ref1: {src}")
    n = a.colors or PAL.DEFAULT_COLORS.get(c.arch, 20)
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
        print("o estilo do projeto ainda não tem paleta; para esta ser a do projeto: walk.py style --from "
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
    for s, d, h in F.steps(c.arch, c.view, a.cycle):
        r = "imagem ok" if os.path.exists(c.raw(a.cycle, s)) else "imagem falta"
        t = "tira ok" if os.path.exists(c.strip(a.cycle, s)) else "tira falta"
        print(f"{s}: {r}, {t}")
    if c.f["layout"] == "halves":
        for d in F.VIEWS[c.view]["dirs"]:
            print(f"{d} junto:", "ok" if os.path.exists(c.strip(a.cycle, d)) else "falta")
    print("folha:", "ok" if os.path.exists(c.out(a.cycle)) else "falta")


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


def cmd_check_poses(c, image, crop=True):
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
    problems, notes = [], []
    print(f"tamanho {W}x{H} (a folha sai em {aspect}, grade {gw}x{gh}, ~{block:.1f} px por pixel do desenho)")
    if abs(H / W - want) > 0.03:
        print(f"TAMANHO: a imagem não é {aspect}   <- o formato escolhido no site foi outro")
        print("POSES: GERAR DE NOVO (formato errado)")
        return False
    if abs(W - F.SITE_WIDTH[aspect]) > 40:
        notes.append(f"largura {W}, o site entrega {F.SITE_WIDTH[aspect]}")
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    pure = (np.abs(border - [255, 0, 255]).max(1) <= 40).mean() * 100
    print(f"fundo: {pure:.0f}% da borda é magenta puro")
    if pure < 95:
        print("FUNDO: a borda não é magenta liso   <- a extração precisa de #FF00FF chapado")
        problems.append("fundo")
    grey = np.zeros(a.shape[:2], bool)
    for col in F.MANNEQUIN_GREYS:
        grey |= np.abs(a - np.array(col)).max(2) <= 8
    heights, periods = [], []
    boxes = F.pose_boxes(c.arch, W, H)
    for d, box in zip(F.POSE_ORDER, boxes):
        name = F.POSE_NAME[d]
        m, bb = figure_in(a, box)
        if m is None:
            print(f"{name}: VAZIO   <- não há personagem na caixa {F.POSE_ORDER.index(d) + 1}")
            problems.append(f"{name} vazio")
            continue
        x0, y0, x1, y1 = bb
        bw, bh = box[2] - box[0], box[3] - box[1]
        hb = (y1 - y0 + 1) / block
        heights.append(hb)
        line = f"{name}: {hb:.0f} pixels do desenho de altura"
        if y0 <= 2 or y1 >= bh - 3:
            line += "   <- CORTADO: encosta na borda de cima ou de baixo"
            problems.append(f"{name} cortado")
        elif x0 <= 1 or x1 >= bw - 2:
            line += "   <- JUNTAS: encosta na caixa da pose vizinha"
            problems.append(f"{name} encosta na vizinha")
        mid = 0.5 * (lo + hi)
        if abs(hb / mid - 1) > POSE_TOL and not lo - 3 <= hb <= hi + 3:
            line += f"   <- ALTURA: o formato pede {lo} a {hi}; o site desenhou {'maior' if hb > mid else 'menor'}"
            problems.append(f"{name} {'grande' if hb > mid else 'pequeno'}")
        g = (grey[box[1]:box[3], box[0]:box[2]] & m).sum() / max(1, int(m.sum()))
        if g > 0.25:
            line += f"   <- BONECO CINZA: {g * 100:.0f}% da figura tem o cinza do boneco"
            problems.append(f"{name} boneco cinza")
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
    if problems:
        print("POSES: GERAR DE NOVO (" + ", ".join(problems) + ")")
        return False
    print("POSES OK" + (f", mas olhe a imagem ({'; '.join(notes)})" if notes else "")
          + "; a mesma pessoa nas 4 poses, a diagonal virada para baixo e para a direita, o lado olhando para a "
          "direita e as costas sem rosto ficam para o olho")
    if not crop:
        return True
    os.makedirs(c.p("refs"), exist_ok=True)
    for d, box in zip(F.POSE_ORDER, boxes):
        path = c.p("refs", f"pose_{d}.png")
        im.crop(box).save(path)
        print(f"pose {F.POSE_NAME[d]} ({d}): {path}")
    pal = c.sheet.get("palette_hex")
    low, info = SN.snap(np.asarray(im.convert("RGBA")), k=PAL.DEFAULT_COLORS.get(c.arch, 20),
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
                card = F.card(c.arch, c.view, cyc, d, hh)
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
    m = mask_of(F.card(c.arch, c.view, a.cycle, d, h), (W, H))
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
    if best == want or reordered or (mirrored and mir >= np.mean(scores[best]) - 0.01):
        print(f"POSES = {a.cycle} {h or ''}".rstrip())
    else:
        print(f"POSES = {best[0]} {best[1] or ''}".rstrip() + f"   <- ERRADO: o pedido era {a.cycle} {h or ''}")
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
            print("CÓPIA DA FOLHA: o site devolveu a folha de 4 poses parada; gere de novo numa conversa nova e, se repetir, "
                  "entregue com prompt --imagem1 recorte")
            problems.append("cópia da folha")
    if problems:
        print("CHECK: GERAR DE NOVO (" + ", ".join(problems) + ")")
        return False
    print("CHECK OK" + (f", mas olhe a imagem ({', '.join(notes)})" if notes else ""))
    return True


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
            print("EXTRACT: não rodou, porque a conferência pediu para gerar de novo")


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


def _extract_info(stdout):
    """O JSON que o extract_nb3_strip.py imprime na última linha."""
    for line in reversed(stdout.strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {}


def snap_clean(c, image, measured, pitch=None):
    """A imagem limpa pelo snapper (snap.clean_image) no mesmo tamanho, para a extração de sempre ler cores limpas.
    measured: a extração vai medir o pixel do desenho (--auto-pitch), então o snapper acha o dele;
    com pitch (o que ela mediu na imagem como veio), a célula do snapper é esse pixel; senão, o pixel do formato,
    o mesmo que a extração lê. Devolve o caminho em out/limpa/."""
    import snap as SN
    src = rgba(image)
    want = src.shape[1] / c.f["grid"][0]
    pal = c.sheet.get("palette_hex")
    cents = PAL.from_hex(pal) if pal else None
    k = PAL.DEFAULT_COLORS.get(c.arch, 20)
    if measured and pitch:
        kw = {"pixel": float(pitch)}          # o pixel que a extração mediu no desenho
    elif measured:
        kw = {"max_pixel": want * 1.15}
    else:
        kw = {"pixel": want}
    # sem prioridade para os escuros: o contorno fica como o site desenhou (escolha do usuário em 21/12)
    img, info = SN.clean_image(src, k=k, palette=cents, dark=SN.DARK["nenhuma"], outline=c.outline(), **kw)
    path = c.p("out", "limpa", os.path.basename(image))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img).save(path)
    if SN.edge_note(info):
        print(SN.edge_note(info))
    return path, info


def hair_offset(c, d):
    """Quanto o personagem parado é mais alto que o boneco (cabelo alto, chapéu), medido na folha de poses."""
    src = c.p("raw", "poses.png")
    if not os.path.exists(src) or d not in F.POSE_FOR:
        return 0
    k = F.POSE_ORDER.index(F.POSE_FOR[d])
    high = []
    for path in (src, F.poses_card(c.arch, c.view)):
        g = CO.sample(np.asarray(Image.open(path).convert("RGB")), c.f["grid"])
        w = g.shape[1] // 4
        s = CO.span(~CO.magenta(g[:, k * w:(k + 1) * w]))
        if s is None:
            return 0
        high.append(s[1] - s[0])
    return high[0] - high[1]


def fix_strip(c, s, cycle, d, h, shoes):
    """Os consertos automáticos de uma metade já extraída (conserto.py): a cabeça na altura da do boneco e na mesma coluna."""
    fs = frames(s, c.cell)
    card = CO.sample(np.asarray(Image.open(F.card(c.arch, c.view, cycle, d, h)).convert("RGB")), c.f["grid"])
    w = card.shape[1] // 4
    moved, big = CO.bob(fs, [card[:, k * w:(k + 1) * w] for k in range(4)], hair_offset(c, d))
    CO.align_heads(fs)
    print("CONSERTO: contorno do sapato devolvido em " + ", ".join(map(str, shoes or [0] * 4)) + " px por quadro; cabeça abaixada em "
          + ", ".join(map(str, moved)) + " px (a altura dos bonecos); --sem-conserto deixa como veio")
    for k, n in big:
        print(f"  quadro {k}: a cabeça está {abs(n)} px fora da altura do boneco; é tamanho errado, não balanço: gere de novo")
    for k, col, n, best in CO.detail_gaps(fs):
        print(f"  DETALHE: no quadro {k} a cor {col} tem {n} px e nos outros {best}; se é estampa ou adereço que sumiu,"
              " veja walk.py detalhe")


def cmd_detalhe(a):
    """Copia um detalhe da roupa de um quadro bom para os quadros em que ele sumiu. Quem escolhe a caixa é quem olha."""
    c = Char(a.char)
    path = c.strip(a.cycle, a.step)
    try:
        box = [int(v) for v in a.caixa.split(",")]
        dst = [int(v) for v in a.para.split(",")]
        assert len(box) == 4 and box[0] < box[2] and box[1] < box[3]
    except (ValueError, AssertionError):
        raise SystemExit("--caixa x0,y0,x1,y1 (dentro do quadro, x1 e y1 de fora) e --para 3,4")
    s = rgba(path).copy()
    fs = frames(s, c.cell)
    if not all(1 <= k <= len(fs) for k in dst + [a.de]):
        raise SystemExit(f"os quadros vão de 1 a {len(fs)}")
    shutil.copy(path, c.p("out", os.path.basename(path)[:-4] + "_antes_do_detalhe.png"))
    for k, dy, dx, n in CO.copy_detail(fs, a.de, box, dst):
        print(f"quadro {k}: caixa em dy={dy} dx={dx}, {n} pixels mudaram")
    Image.fromarray(s).save(path)
    print(path, "- amplie e olhe: a caixa não pode passar por cima de braço ou de mão")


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
                         " na imagem de 8 quadros, gere de novo (PROMPTS.md, \"Quando der errado\")")
    if auto and c.f["layout"] == "halves":
        print("--auto-pitch: use nas duas metades desta direção, para os pés ficarem na mesma linha no join")
    cmd = [sys.executable, os.path.join(NB3_TOOLS, "extract_nb3_strip.py"), "--input", image,
           "--archetype", c.arch, "--layout", lay, "--ref2", F.card(c.arch, c.view, a.cycle, d, h), "--output", out]
    res = subprocess.run(cmd + (["--auto-pitch"] if auto else []), capture_output=True, text=True)
    if res.returncode:
        sys.exit(res.stderr)
    info = _extract_info(res.stdout)
    snap_on = not getattr(a, "sem_snap", False)
    fix = c.arch in FIX_ARCH and snap_on and not auto and not getattr(a, "sem_conserto", False)
    shoes = []
    if snap_on:
        measured = auto
        np_ = info.get("nativePitch")
        limpa, sinfo = snap_clean(c, image, measured, (sum(np_) / 2) if (measured and np_) else None)
        if fix:
            pal_ = c.sheet.get("palette_hex")
            img, shoes = CO.shoe_outline(rgba(image), rgba(limpa), c.f["grid"], PAL.from_hex(pal_) if pal_ else None)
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
    mixel = info.get("var_score", 0) > MIXEL_VAR or info.get("leak_pct", 0) > MIXEL_LEAK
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
            limpa2, _ = snap_clean(c, image, True)
            alt_cmd = [x if x != image else limpa2 for x in alt_cmd]
        r2 = subprocess.run(alt_cmd, capture_output=True, text=True)
        i2 = _extract_info(r2.stdout) if not r2.returncode else {}
        if i2.get("nativePitch"):
            print(f"  no pixel medido do desenho ({i2['nativePitch'][0]:.1f} px), como o --auto-pitch do original: {alt}")
            print("  compare as duas tiras; para usar a medida: extract --auto-pitch. Ou gere de novo (PROMPTS.md, \"Quando der errado\")")
    elif mixel:
        print("  gere de novo numa conversa nova (PROMPTS.md, \"Quando der errado\")")
    s = rgba(out)
    fringe = int(purple_fringe(s).sum())
    s = clean(s, c.outline())
    pal = c.sheet.get("palette_hex")
    snapped = None
    if pal and not a.no_palette:
        s, snapped = PAL.snap(s, pal)
    if fix:
        fix_strip(c, s, a.cycle, d, h, shoes)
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
    print(f"franja roxa trocada pelo contorno: {fringe} px")
    if snapped:
        print(f"PALETA: {snapped['before']} cores viraram {snapped['after']} da paleta de {len(pal)}"
              + (f"   <- {snapped['far_pct']}% dos pixels têm cor que a folha de poses (ou o ref1) não tem: veja se a roupa mudou"
                 if snapped["far_pct"] > PAL.FAR_WARN_PCT else ""))
    elif not pal:
        print("PALETA: a ficha não tem palette_hex; rode walk.py palette depois de aprovar a folha de poses (ou o ref1)")
    print(out)
    print("ALTURAS OK" if not bad else f"ALTURAS: {bad} quadro(s) fora de {lo}-{hi} px")


# ---------------------------------------------------------------- join / mirror
def need_halves(c):
    if c.f["layout"] != "halves":
        raise SystemExit(f"{c.arch} não usa metades: a extração já dá a tira inteira")


def cmd_join(a):
    """Junta as duas metades de uma direção. Padrão: a cabeça do quadro 3 da metade h0 vai para os 8 quadros, cada
    uma no lugar da cabeça daquele quadro (o balanço segue o quadro), e só a cabeça é copiada (paste_head)."""
    c = Char(a.char)
    need_halves(c)
    h0, h1 = rgba(c.strip(a.cycle, f"{a.dir}_h0")), rgba(c.strip(a.cycle, f"{a.dir}_h1"))
    if a.neck is None:
        a.neck = HEAD_NECK.get(c.arch, 20)
    if c.arch in FIX_ARCH:
        h0, h1 = h0.copy(), h1.copy()
        CO.align_heads(frames(h1, c.cell), CO.align_heads(frames(h0, c.cell)))
    if a.head is None:
        a.head = c.sheet.get("head_half", HEAD_HALF)
        print(f"cabeça: {a.head}" + (" (a escolha guardada na ficha)" if "head_half" in c.sheet else " (o padrão)"))
    elif a.head != "none" and c.sheet.get("head_half") != a.head:
        c.save_sheet_choice("head_half", a.head)
        print(f"cabeça {a.head} guardada na ficha como head_half: as outras direções usam a mesma")
    if a.head_frame is None:
        a.head_frame = c.sheet.get("head_frame", HEAD_FRAME)
    elif c.sheet.get("head_frame", HEAD_FRAME) != a.head_frame:
        c.save_sheet_choice("head_frame", a.head_frame)
        print(f"quadro da cabeça {a.head_frame} guardado na ficha como head_frame")
    if a.head != "none":
        src, dst = (h0, h1) if a.head == "h0" else (h1, h0)
        sf = frames(src, c.cell)
        if a.head_frame:
            if not 1 <= a.head_frame <= len(sf):
                raise SystemExit(f"--head-frame vai de 1 a {len(sf)} (0: cada quadro com a cabeça do quadro igual da metade {a.head})")
            fs = sf[a.head_frame - 1]
            print(f"a cabeça do quadro {a.head_frame} da metade {a.head} vai para os {2 * len(sf)} quadros")
            for name, half in ((a.head, src), ("h1" if a.head == "h0" else "h0", dst)):
                for i, fd in enumerate(frames(half, c.cell)):
                    if half is src and i == a.head_frame - 1:
                        continue
                    new, dy, dx, ws, wd = paste_head(fs, fd, a.head_rows, a.neck)
                    fd[:] = new
                    print(f"{name} quadro {i + 1}: cabeça movida dy={dy} dx={dx}; larguras {ws} e {wd}")
        else:
            for i, (fs, fd) in enumerate(zip(sf, frames(dst, c.cell))):
                new, dy, dx, ws, wd = paste_head(fs, fd, a.head_rows, a.neck)
                fd[:] = new
                print(f"quadro {i + 1}: cabeça movida dy={dy} dx={dx}; larguras {ws} e {wd}")
    out = c.strip(a.cycle, a.dir)
    Image.fromarray(clean(np.concatenate([h0, h1], 1), c.outline())).save(out)
    print(out)


def cmd_mirror(a):
    """Plano B para direções de frente e de costas: quadros 5-8 = corpo espelhado dos quadros 1-4, cabeça original."""
    c = Char(a.char)
    need_halves(c)
    if F.DIRS[a.dir][0] not in ("front", "back"):
        raise SystemExit("o espelho só serve de frente ou de costas: de lado ou na diagonal ele anda para o lado oposto")
    if a.neck is None:
        a.neck = HEAD_NECK.get(c.arch, 21)
    h0 = rgba(c.strip(a.cycle, f"{a.dir}_h0"))
    out = []
    for f in frames(h0, c.cell):
        ys, xs = np.where(f[..., 3] > 0)
        cx = (xs.min() + xs.max()) / 2
        m = np.roll(f[:, ::-1], int(round(cx - (c.cell - 1 - cx))), axis=1).copy()
        m, _, _, _, _ = paste_head(f, m, HEAD_ROWS, a.neck)
        out.append(m)
    path = c.strip(a.cycle, f"{a.dir}_h1")
    if os.path.exists(path):
        shutil.copy(path, os.path.splitext(path)[0] + "_generated.png")
    Image.fromarray(clean(np.concatenate(out, 1), c.outline())).save(path)
    print(path)


# ---------------------------------------------------------------- sheet
def cmd_sheet(a):
    c = Char(a.char)
    if c.f["layout"] == "halves":
        missing = [d for d in F.VIEWS[c.view]["dirs"] if not os.path.exists(c.strip(a.cycle, d))]
        if missing:
            raise SystemExit("falta juntar: " + ", ".join(missing))
    out = c.out(a.cycle)
    cmd = [sys.executable, os.path.join(NB3_TOOLS, "assemble_sheet.py"), "--perspective", SHEET_PERSPECTIVE.get(c.view, c.view),
           "--archetype", c.arch, "--input-dir", c.p("strips"), "--prefix", c.prefix(a.cycle), "--output", out, "--emit-meta"]
    if a.lock_head:
        cmd.append("--lock-head")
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
    sh = Image.open(c.out(a.cycle)).convert("RGBA")
    out = c.p("out", "gif")
    os.makedirs(out, exist_ok=True)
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
    p.add_argument("--auto-pitch", action="store_true", help="com --extract: extrai no pixel medido do desenho (tiras 16:9)")
    p.add_argument("--sem-snap", action="store_true", help="com --extract: extração antiga, da imagem como veio, sem o snapper")
    p.add_argument("--sem-conserto", action="store_true", help="com --extract, no heroic_128: sem os consertos automáticos")
    p = add("extract", cmd_extract, cycle="req", step="req")
    p.add_argument("--image", help="padrão: raw/<nome>_<ciclo>_<passo>.png")
    p.add_argument("--no-palette", action="store_true", help="não leva as cores à paleta da ficha")
    p.add_argument("--auto-pitch", action="store_true", help="extrai no pixel medido do desenho, como o original (tiras 16:9)")
    p.add_argument("--sem-snap", action="store_true", help="extração antiga, da imagem como veio, sem o snapper")
    p.add_argument("--sem-conserto", action="store_true", help="heroic_128: sem os consertos automáticos (cabeça e contorno do sapato)")
    p = add("approve", cmd_approve)
    p.add_argument("--aprovada", action="store_true", help="o usuário já viu a folha pronta e disse sim: libera a animação")
    p = add("palette", cmd_palette)
    p.add_argument("--image", help="padrão: raw/poses.png, senão raw/ref1.png")
    p.add_argument("--colors", type=int, help="padrão: 16 a 24 pelo formato")
    p.add_argument("--own", action="store_true", help="não junta com a paleta do projeto")
    p.add_argument("--only-style", action="store_true", help="usa só a paleta do projeto")
    p = add("join", cmd_join, cycle="req")
    p.add_argument("--dir", required=True)
    p.add_argument("--head", choices=["h0", "h1", "none"], help="de que metade vem a cabeça; padrão: a da ficha (head_half), senão h0")
    p.add_argument("--head-frame", type=int, help="de que quadro dessa metade vem a cabeça para os 8 quadros;"
                   " padrão: o da ficha (head_frame), senão 3; 0 = cada quadro com o quadro igual da metade")
    p.add_argument("--head-rows", type=int, default=HEAD_ROWS, help="linhas do alto que dão a largura da cabeça")
    p.add_argument("--neck", type=int, help="até quantas linhas abaixo do topo vai a cabeça copiada; padrão: 20 (23 no heroic_128)")
    p = add("detalhe", cmd_detalhe, cycle="req", step="req")
    p.add_argument("--de", type=int, required=True, help="o quadro bom, de 1 a 4")
    p.add_argument("--caixa", required=True, help="x0,y0,x1,y1 do detalhe no quadro bom, em pixels do desenho")
    p.add_argument("--para", required=True, help="os quadros a consertar, como 3,4")
    p = add("mirror", cmd_mirror, cycle="req")
    p.add_argument("--dir", required=True); p.add_argument("--neck", type=int, help="padrão: 21 (23 no heroic_128)")
    p = add("sheet", cmd_sheet, cycle="req")
    p.add_argument("--lock-head", action="store_true")
    p = add("adopt", cmd_adopt, cycle="req")
    p.add_argument("--edited", required=True)
    p = add("gifs", cmd_gifs, cycle="req")
    p.add_argument("--scale", type=int); p.add_argument("--ms", type=int)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
