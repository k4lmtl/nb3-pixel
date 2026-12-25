"""Ferramentas da skill nb3-object: objetos e itens em pixel art no site grátis do Gemini (Nano Banana).

Um grupo de objetos mora numa pasta (pixel_objetos/<grupo>/) com ficha.json, plan.json, cards/, raw/, items/,
anims/ e out/. Os objetos parados saem vários por imagem, cada um numa caixa cinza do tamanho dele; as animações
prontas (baú abrindo, tocha...) saem com 8 quadros sobre manequins cinza feitos por código, em 16:9, numa imagem só ou em
metades de 4. Quem desenha os quadros é sempre o site. O estilo do projeto (pixel_estilo.json), quando existe,
dá a vista, a paleta, a luz e o contorno, iguais aos dos personagens da nb3-humanoid.

    python obj.py doctor                                    (confere o ambiente; primeiro passo numa sessão nova)
    python obj.py style     --from pixel_objetos/x          (mostra o estilo do projeto; --new cria)
    python obj.py new       --set pixel_objetos/x [--kind objeto|icone] [--view topdown4] [--size 32|48|64|128]
    python obj.py sizes     [--size 48]                     (a medida comum de cada objeto em cada tamanho)
    python obj.py templates
    python obj.py mannequin --template bau --size 43x36 --out manequins/   (só os manequins, em imagem e GIF)
    python obj.py plan      --set pixel_objetos/x [--redo f1] [--plain]
    python obj.py prompt    --set pixel_objetos/x --gen f1
    python obj.py check     --set pixel_objetos/x --gen f1 --extract   (confere e, se passar, já extrai)
    python obj.py extract   --set pixel_objetos/x --gen f1
    python obj.py extract   --set pixel_objetos/x --gen f1 --snap   (pelo snapper; já é o padrão com pixel fino)
    python obj.py volta     --set pixel_objetos/x --gen f1 --to 1   (a imagem de antes volta ao lugar; a de agora fica guardada)
    python obj.py pick      --set pixel_objetos/x --gen f1 --item bau --from 2   (o item da tentativa 2; sem --from lista)
    python obj.py approve   --set pixel_objetos/x --gen f1 [--aprovada]   (a folha final; o sim libera a animação dos itens dela)
    python obj.py movimento --set pixel_objetos/x --anim bau_abrindo [--aprovado]   (o GIF dos 8 manequins vestidos; o sim libera a geração)
    python obj.py check     --set pixel_objetos/x --gen f1 --corrigir [--oque '...']   (o pedido de correção para a mesma conversa)
    python obj.py palette   --set pixel_objetos/x --gen f1 [--add]
    python obj.py status    --set pixel_objetos/x
"""

import argparse
import json
import math
import os
import re
import sys


def _doctor():
    """obj.py doctor: roda antes de importar numpy e pillow, para mostrar o que falta mesmo sem eles."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import doctor

    def style_images():
        from PIL import Image
        folder = os.path.join(os.path.dirname(here), "cards", "style")
        want = ("chibi_32", "cozy_48", "studio_64", "lado", "icones", "pixel_certo", "objetos_de_frente", "objetos_de_frente_32_48_64")
        gone = [w for w in want if not os.path.exists(os.path.join(folder, f"{w}.png"))]
        if gone:
            return False, "faltam " + ", ".join(f"{w}.png" for w in gone), "baixe a skill de novo"
        for w in want:
            with Image.open(os.path.join(folder, f"{w}.png")) as im:
                im.verify()
        extra = os.path.join(folder, "objetos_exemplo.png")   # a folha de acabamento no pixel do desenho (opcional)
        if os.path.exists(extra):
            with Image.open(extra) as im:
                im.verify()
            return True, f"{len(want) + 1} em cards/style (com objetos_exemplo.png)", ""
        return True, f"{len(want)} em cards/style", ""

    def tools():
        import grade  # noqa: F401
        import aceite  # noqa: F401
        import layout  # noqa: F401
        import manequins  # noqa: F401
        import mesmo_chat  # noqa: F401
        import pele  # noqa: F401
        import previa  # noqa: F401
        import palette  # noqa: F401
        import prompts  # noqa: F401
        import snap  # noqa: F401
        return True, "aceite, grade, layout, manequins, mesmo_chat, palette, pele, previa, prompts, snap", ""

    doctor.run("nb3-object", [("imagens de acabamento", style_images), ("ferramentas", tools),
                                ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aceite as AC  # noqa: E402
import estilo as ES  # noqa: E402
import grade as G  # noqa: E402
import layout as L  # noqa: E402
import manequins as M  # noqa: E402
import mesmo_chat as MC  # noqa: E402
import palette as PAL  # noqa: E402
import pele as PE  # noqa: E402
import previa as PV  # noqa: E402
import prompts as P  # noqa: E402

SKILL = os.path.dirname(HERE)
STYLE_CARDS = os.path.join(SKILL, "cards", "style")
OUTLINE = (26, 24, 32, 255)
KINDS = ("objeto", "icone")
VIEWS = ("topdown4", "iso8", "side2")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
AUTO_COLORS = 32


# ---------------------------------------------------------------- grupo
class Group:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        fp = os.path.join(self.dir, "ficha.json")
        if not os.path.exists(fp):
            raise SystemExit(f"sem ficha: {fp}. Crie com: obj.py new --set {path}")
        self.sheet = json.load(open(fp, encoding="utf-8"))
        self.name = self.sheet.get("name") or os.path.basename(self.dir)
        self.kind = self.sheet.get("kind", "objeto")
        self.peles = {}
        self.view = self.sheet.get("view")
        self.style = ES.find_and_load(self.dir, self.sheet.get("style"))
        if self.kind not in KINDS:
            raise SystemExit(f"kind '{self.kind}' não existe: {', '.join(KINDS)}")
        if self.kind == "objeto" and self.view not in VIEWS:
            raise SystemExit(f"a ficha precisa de view ({', '.join(VIEWS)})")

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def items(self):
        out = {}
        for it in self.sheet.get("items", []):
            iid = str(it.get("id", "")).strip()
            if not iid and not str(it.get("what", "")).strip():
                continue    # linha vazia do modelo
            if not ID_RE.match(iid):
                raise SystemExit(f"id '{iid}': use só letras minúsculas, números, _ e - (vira o nome do arquivo)")
            if iid in out:
                raise SystemExit(f"id repetido: {iid}")
            if not str(it.get("what", "")).strip():
                raise SystemExit(f"o item {iid} não tem 'what' (a descrição)")
            if it.get("porte") and not (it.get("w") and it.get("h")):
                it = dict(it, **dict(zip("wh", L.porte(it["porte"], self.arch()))))
            w, h = it.get("w"), it.get("h")
            if not (isinstance(w, int) and isinstance(h, int) and 4 <= w <= L.MAIOR and 4 <= h <= L.MAIOR):
                raise SystemExit(f"o item {iid} precisa de w e h inteiros, de 4 a {L.MAIOR} pixels do jogo, ou de um porte (obj.py sizes)")
            if not L.fits([(w, h)]):
                raise SystemExit(f"o item {iid} ({w}x{h}) não cabe numa imagem do site")
            if it.get("anchor") not in (None, "", "chao", "centro"):
                raise SystemExit(f"o item {iid} tem anchor '{it['anchor']}'; use chao ou centro")
            out[iid] = dict(it, id=iid)
        return out

    def anims(self):
        out = {}
        items = None
        for an in self.sheet.get("anims", []):
            aid = str(an.get("id", "")).strip()
            if not aid:
                continue
            if not ID_RE.match(aid) or re.match(r"^f\d+$", aid):
                raise SystemExit(f"id de animação '{aid}': letras minúsculas, números, _ e -, e não no formato f1, f2")
            if aid in out:
                raise SystemExit(f"id repetido: {aid}")
            an = dict(an, id=aid)
            if an.get("template") and an["template"] not in P.ANIMS:
                raise SystemExit(f"template '{an['template']}' não existe: {', '.join(P.ANIMS)}")
            if an.get("item"):
                items = items if items is not None else self.items()
                if an["item"] not in items:
                    raise SystemExit(f"a animação {aid} aponta o item {an['item']}, que não está na ficha")
                base = items[an["item"]]
                an.setdefault("what", base["what"])
                if base.get("nome"):
                    an.setdefault("nome", base["nome"])
                an.setdefault("w", base["w"])
                an.setdefault("h", base["h"])
                if base.get("quadro"):
                    an.setdefault("quadro", base["quadro"])
            elif an.get("porte") and not (an.get("w") and an.get("h")):
                an.update(zip("wh", L.porte(an["porte"], self.arch())))
            if not str(an.get("what", "")).strip():
                raise SystemExit(f"a animação {aid} precisa de 'what' ou de 'item'")
            frames = [0] if self.mannequin(an) else P.anim_frames(an)[0]
            if not self.mannequin(an) and len(frames) != L.QUADROS and not self.feita(aid):
                raise SystemExit(f"a animação {aid} tem {len(frames)} quadros; toda animação tem {L.QUADROS}: escreva os {L.QUADROS} em 'frames'")
            w, h = an.get("w"), an.get("h")
            if not (isinstance(w, int) and isinstance(h, int) and 4 <= w <= L.MAIOR and 4 <= h <= L.MAIOR):
                raise SystemExit(f"a animação {aid} precisa de w e h inteiros, de 4 a {L.MAIOR} (ou de um item, ou de um porte)")
            if an.get("anchor") not in (None, "", "chao", "centro"):
                raise SystemExit(f"a animação {aid} tem anchor '{an['anchor']}'; use chao ou centro")
            out[aid] = an
        return out

    def feita(self, aid):
        """A animação já tem imagem do site: uma começada antes de toda animação ter 8 quadros segue com os dela."""
        return any(x.get("anim") == aid and os.path.exists(self.raw(x["id"])) for x in self.load_plan()["gens"])

    def arch(self):
        return self.sheet.get("arch") or (self.style or {}).get("arch") or ""

    def quadro(self, x):
        """O lado do quadro do jogo deste item ou animação (32, 48, 64, 128), ou None num grupo sem tamanho."""
        q = x.get("quadro", self.sheet.get("quadro"))
        if q in (None, "", 0):
            return None
        if not isinstance(q, int) or not 8 <= q <= 256:
            raise SystemExit(f"quadro {q!r}: use um número inteiro de pixels, como 32, 48, 64 ou 128")
        return q

    def mannequin(self, an):
        """Esta animação sai com manequins (8 quadros)? Só um modelo pronto, sem 'frames' próprios, numa vista que ele tem."""
        if an.get("frames") or not M.serve(an.get("template"), "" if self.kind == "icone" else self.view):
            return False
        w, h = an.get("w"), an.get("h")
        return not (isinstance(w, int) and isinstance(h, int)) or M.serve(an["template"], None, w, h)

    def item_anchor(self, it):
        return it.get("anchor") or ("centro" if self.kind == "icone" else "chao")

    def model(self, an, gen=None):
        """O modelo pronto da animação: o de manequim ou o antigo, de uma caixa por quadro (o que a imagem já gerada usou)."""
        man = gen.get("manequim") if gen is not None else self.mannequin(an)
        return (P.MODELOS if man else P.ANIMS).get(an.get("template") or "", {})

    def anim_anchor(self, an):
        t = self.model(an)
        return an.get("anchor") or t.get("anchor") or ("centro" if self.kind == "icone" else "chao")

    def anim_ms(self, an, gen=None):
        t = self.model(an, gen)
        if gen is not None and t.get("antes") and len(gen["boxes"]) * gen.get("partes", 1) == len(t["antes"]["frames"]):
            t = t["antes"]
        return an.get("ms") or t.get("ms") or 120

    def anim_loop(self, an, gen=None):
        if "loop" in an:
            return bool(an["loop"])
        return self.model(an, gen).get("loop", True)

    def look_image(self, gen=None):
        a = ES.anchor_path(self.style) if self.style else None
        if a:
            return self.on_card(a, gen, "a imagem âncora do projeto (só o visual: contorno, sombra, luz e cores)")
        sheet = os.path.join(STYLE_CARDS, "objetos_exemplo.png")
        if gen is not None and self.kind != "icone" and self.view != "side2" and not self.fine():
            return self.right_pixel(gen), ("a imagem de acabamento no pixel da grade: um personagem de exemplo (só o tamanho do pixel,"
                                           " o contorno e os poucos tons; o personagem não vai para a folha)")
        if gen is not None and self.kind != "icone" and self.view != "side2" and os.path.exists(sheet):
            # grupo começado com a folha de pixel fino (itens extraídos na escala 2): segue com ela, para os itens combinarem
            return sheet, ("a folha de acabamento no mesmo pixel das cartas, com objetos de exemplo (só o tamanho do pixel,"
                           " o contorno e o sombreado; os objetos dela não vão para a folha)")
        if self.kind == "icone":
            return (os.path.join(STYLE_CARDS, "icones.png"),
                    "a imagem de acabamento, com ícones de exemplo (só o tamanho do pixel, o contorno e o sombreado; os ícones dela não vão para a folha)")
        arch = self.sheet.get("arch") or (self.style or {}).get("arch") or "cozy_48"
        p = os.path.join(STYLE_CARDS, "lado.png" if arch == "side_chibi_64" else f"{arch}.png")
        if not os.path.exists(p):
            p = os.path.join(STYLE_CARDS, "studio_64.png" if arch == "heroic_128" else "cozy_48.png")
        if os.path.basename(p) == "lado.png":
            return p, "a imagem de acabamento, um personagem de lado (só o tamanho do pixel, o contorno e o sombreado; o personagem não vai para a folha)"
        return self.on_card(p, gen, "a imagem de acabamento, com objetos de exemplo (só o visual, com o contorno e o sombreado; os objetos dela não vão para a folha)")

    def on_card(self, path, gen, what):
        """Uma Imagem 1 de pixel mais fino que o da carta puxa o site para o pixel fino, porque ele copia o pixel que recebe. Aqui
        ela vai para a grade da carta, 1 pixel dela por bloco (o desenho inteiro ou, se não couber, a maior figura dele). Quando
        não dá para medir o pixel dela, vai como está, e o prompt manda tirar o tamanho do pixel só da Imagem 2."""
        if gen is None:
            return path, what
        arr = np.asarray(Image.open(path).convert("RGB"))
        H, W = arr.shape[:2]
        gw, gh = gen["grid"]
        p, clear = G.pixel_rhythm(arr.astype(int), min(3.0, W / gw), max(20.0, 2 * W / gw))
        if clear and p and W / p <= 1.1 * gw:
            return path, what
        own = what + "; o pixel dela não é o da carta"
        edge = np.concatenate([arr[:2].reshape(-1, 3), arr[-2:].reshape(-1, 3), arr[:, :2].reshape(-1, 3), arr[:, -2:].reshape(-1, 3)])
        if not clear or not p or PAL.is_magenta(edge.astype(int)).mean() < .95:
            return path, own
        nw, nh = round(W / p), round(H / p)
        px = G.remove_magenta(G.sample(path, nw, nh, centered=True)[0])
        if G.fine_detail(path, nw, nh, px[..., 3] > 0) > FINE_GRID:
            return path, own
        lab, sizes = G.components(px[..., 3] > 0)
        whole = [px[..., 3] > 0] + [lab == i for i in sorted(range(1, len(sizes)), key=lambda i: -sizes[i])[:6]]
        for m in whole:
            ys, xs = np.nonzero(m)
            if len(ys) < 60 or xs.max() - xs.min() >= gw - 4 or ys.max() - ys.min() >= gh - 4:
                continue
            fig = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
            fig[~m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]] = 0
            out = on_canvas(fig, (gw, gh), self.p("cards", f"{os.path.splitext(os.path.basename(path))[0]}_{gw}x{gh}.png"))
            Image.open(out).resize(L.SITE[gen["aspect"]], Image.NEAREST).save(out)
            return out, what + ", posta no tamanho de pixel desta carta"
        return path, own

    def fine(self):
        """As folhas extraídas do grupo estão todas no pixel fino do site (escala 2 ou mais)? Uma só no meio das outras não conta."""
        fp = self.p("plan.json")
        gens = json.load(open(fp, encoding="utf-8"))["gens"] if os.path.exists(fp) else []
        done = [g.get("escala", 1) > 1 for g in gens if g["type"] == "itens" and g.get("extracted")]
        return bool(done) and all(done)

    def right_pixel(self, gen):
        """O personagem de exemplo desenhado na grade desta carta: 1 pixel dele = 1 quadrado do xadrez. Com a folha de
        exemplo de pixel fino como Imagem 1, o site copiava o pixel dela e desenhava 2x mais fino que o pedido."""
        gw, gh = gen["grid"]
        fig = Image.open(os.path.join(STYLE_CARDS, "pixel_certo.png")).convert("RGB")
        im = Image.new("RGB", (gw, gh), (255, 0, 255))
        im.paste(fig, ((gw - fig.width) // 2, (gh - fig.height) // 2))
        out = self.p("cards", f"acabamento_{gw}x{gh}.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.resize((1152, 864) if gen["aspect"] == "4:3" else (1344, 756), Image.NEAREST).save(out)
        return out

    def palette(self):
        own = self.sheet.get("palette_hex")
        if own:
            return own, "da ficha"
        return None, None

    def outline(self, image=None):
        """A cor do contorno. Sem paleta travada, num grupo com tamanho, a mais escura da folha (image, a imagem do site): com
        um quase preto fixo, a borda ficava com duas cores."""
        own = self.sheet.get("palette_hex")
        if image:
            self.folha = image
        if not own and self.sheet.get("quadro") and getattr(self, "folha", None):
            own = PAL.build(self.folha, AUTO_COLORS)[0]
        return ES.outline_rgba(self.style, (0, 0, 0, 255) if self.view == "side2" else OUTLINE, own)

    # plano
    def load_plan(self):
        fp = self.p("plan.json")
        return json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"gens": []}

    def save_plan(self, plan):
        json.dump(plan, open(self.p("plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def raw(self, gid):
        return self.p("raw", f"{gid}.png")

    def card(self, gid):
        return self.p("cards", f"{gid}.png")


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()


def pixel_of(what):
    """O que a Imagem 1 diz do pixel: 'grid' (o da carta), 'other' (outro, que o site não deve copiar), True (o que o site costuma desenhar, mais fino) ou nada."""
    if "não é o da carta" in what:
        return "other"
    return "grid" if "pixel da grade" in what else "mesmo pixel" in what


# ---------------------------------------------------------------- new / templates
def reference_image(kind, view, arch):
    """O exemplo a mostrar ao usuário antes de ele escolher os objetos: objetos de frente no top-down (uma folha
    com 32, 48 e 64, ou a de 128), com a quina para a frente no isométrico, ícones, ou o personagem de perfil na vista de lado."""
    if kind == "icone":
        name = "icones.png"
    elif view == "side2":
        name = "lado.png"
    elif view == "iso8":
        name = f"{arch}.png" if arch in ("chibi_32", "cozy_48", "studio_64") else "studio_64.png"
    else:
        name = "objetos_de_frente_32_48_64.png" if arch in ("chibi_32", "cozy_48", "studio_64") else "objetos_de_frente.png"
    return os.path.join(STYLE_CARDS, name)


def cmd_sizes(a):
    """A medida comum de cada objeto em cada tamanho; o que não está aqui segue o vizinho mais parecido."""
    cols = [(arch, q, alt) for arch, (q, alt) in L.TAMANHOS.items() if not a.size or q == a.size]
    print("porte".ljust(10) + "".join(f"{q} ({arch})".ljust(18) for arch, q, _ in cols))
    print("personagem".ljust(10) + "".join(f"~{alt} de altura".ljust(18) for _, _, alt in cols))
    for nome in L.PORTES:
        print(nome.ljust(10) + "".join("{}x{}".format(*L.porte(nome, arch)).ljust(18) for arch, _, _ in cols))
    print(f"um item pode ter de 4 a {L.MAIOR} px; um que se anima com manequim, até {L.ANIM_GRID[0] // 2 - L.ANIM_GAP}x{L.ANIM_GRID[1] - L.ANIM_GAP} já com o movimento")


def cmd_new(a):
    if a.size:
        if a.arch and a.arch != L.POR_LADO[a.size]:
            raise SystemExit(f"--size {a.size} é o formato {L.POR_LADO[a.size]}, e --arch diz {a.arch}: use só um dos dois")
        a.arch = L.POR_LADO[a.size]
    st = ES.find_and_load(os.path.dirname(os.path.abspath(a.set)))
    if st:
        print("estilo do projeto:", st["_path"])
        if a.view is None:
            a.view = st.get("view") or None
        if a.arch is None:
            a.arch = st.get("arch") or None
    if a.kind == "objeto" and not a.view:
        raise SystemExit("diga --view (topdown4, iso8 ou side2), ou crie o estilo do projeto com obj.py style --new")
    for sub in ("cards", "raw", "items", "anims", "out", "refs"):
        os.makedirs(os.path.join(a.set, sub), exist_ok=True)
    fp = os.path.join(a.set, "ficha.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    sheet = {"name": os.path.basename(os.path.abspath(a.set)), "kind": a.kind, "view": a.view or "",
             "arch": a.arch or "", "palette": "",
             "items": [{"id": "", "what": "", "w": 0, "h": 0}], "anims": []}
    if a.size or (a.kind == "objeto" and a.arch in L.TAMANHOS):
        sheet["quadro"] = L.TAMANHOS[a.arch][0]
        print(f"tamanho {sheet['quadro']} ({a.arch}): o personagem tem ~{L.TAMANHOS[a.arch][1]} px de altura; as medidas comuns estão em "
              f"obj.py sizes --size {sheet['quadro']}, e o PNG final sai em quadros de {sheet['quadro']}x{sheet['quadro']}")
    if st and ES.has_palette_text(st):
        print("palette: opcional, porque o estilo do projeto já diz a paleta e a luz; escreva só o que é deste grupo")
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(fp)
    print("REFERÊNCIA (uma folha pronta; mostre ao usuário antes de desenhar a dele):", reference_image(a.kind, a.view, a.arch))
    if st and st.get("tile"):
        print(f"tile do projeto: {st['tile']} px (um objeto de chão de 1 tile = {st['tile']}x{st['tile']})")


def cmd_templates(a):
    print("com manequim, 8 quadros:")
    for k, t in P.MODELOS.items():
        vistas = "vistas " + ", ".join(M.VISTAS[k]) if k in M.VISTAS else "todas as vistas"
        print(f"  {k}: {t['ms']} ms, {'repete' if t['loop'] else 'uma vez (e volta de trás para a frente)'}, {vistas}, "
              f"a partir de {M.MENOR[k][0]}x{M.MENOR[k][1]}; {t['hint']}")
    print("sem manequim, com uma caixa por quadro (nas outras vistas, em objeto menor ou com \"frames\" próprios, também de 8 quadros):")
    for k, t in P.ANIMS.items():
        print(f"  {k}: {len(t['frames'])} quadros, {t['ms']} ms, {'repete' if t['loop'] else 'uma vez'}, "
              f"apoio {t['anchor']}; {t['hint']}")


def cmd_mannequin(a):
    """Só os manequins de um modelo, para olhar o movimento antes de gastar uma geração."""
    m = re.fullmatch(r"(\d+)x(\d+)", a.size)
    if not m:
        raise SystemExit("--size é LARGURAxALTURA do objeto parado, em pixels do desenho: 43x36")
    w, h = int(m.group(1)), int(m.group(2))
    if not M.serve(a.template, None, w, h):
        raise SystemExit(f"{a.template} precisa de pelo menos {M.MENOR[a.template][0]}x{M.MENOR[a.template][1]}")
    frames = M.quadros(a.template, w, h)
    fh, fw = frames[0].shape
    fit = L.anim_layout(fw, fh)
    if not fit:
        raise SystemExit(f"os quadros de {fw}x{fh} não cabem numa imagem do site")
    grid, lay = fit
    os.makedirs(a.out, exist_ok=True)
    for p in range(M.QUADROS // lay[0]):
        name = a.template if lay[0] == M.QUADROS else f"{a.template}_p{p + 1}"
        gen = {"grid": list(grid), "boxes": L.anim_boxes(a.template, fw, fh, grid, lay, p * lay[0])}
        print(L.draw_frames(gen, frames[p * lay[0]:(p + 1) * lay[0]], os.path.join(a.out, f"{name}.png")))
    x, y = np.arange(fw)[None], np.arange(fh)[:, None]
    ims = [np.dstack([M.cor(f, x, y), np.where(f > 0, 255, 0)]).astype(np.uint8) for f in frames]
    t = P.MODELOS[a.template]
    gif = os.path.join(a.out, f"{a.template}.gif")
    if t["loop"]:
        save_gif(ims, gif, t["ms"], True, max(2, 256 // max(fw, fh)))
    else:
        save_round_trip(ims, gif, t["ms"], max(2, 256 // max(fw, fh)))
    print(gif)


# ---------------------------------------------------------------- plan
def make_boxes(g, an, plain, metades=False):
    """As imagens de uma animação sem manequim: uma, com os 8 quadros em 2 fileiras de 4, ou duas metades de 4, se eles não couberem juntos."""
    aid, n, size = an["id"], L.QUADROS, (an["w"], an["h"])
    nomes = [f"{aid}_{k}" for k in range(1, n + 1)]
    extra = {"anim": aid, "anchor": g.anim_anchor(an)}
    if not metades and L.best_grid([size] * n, por=4):
        return [make_gen(aid, "anim", nomes, [size] * n, False, plain, 4, **extra)]
    m = n // 2
    return [make_gen(f"{aid}_p{p + 1}", "anim", nomes[p * m:(p + 1) * m], [size] * m, False, plain, 4, inicio=p * m, partes=2, **extra) for p in range(2)]


def make_gen(gid, gtype, members, sizes, one_row, plain, por=None, **extra):
    res = L.best_grid(sizes, one_row, por) or (L.best_grid(sizes) if one_row else None)
    if not res:
        raise SystemExit(f"{gid}: não cabe numa imagem do site")
    aspect, grid, pos = res
    boxes = [{"id": m, "x": x, "y": y, "w": w, "h": h, "row": row} for m, (w, h), (x, y, row) in zip(members, sizes, pos)]
    boxes.sort(key=lambda b: (b["row"], b["x"]))
    g = {"id": gid, "type": gtype, "aspect": aspect, "grid": list(grid), "boxes": boxes, "plain": bool(plain)}
    g.update(extra)
    return g


def item_pixels(g, iid):
    """O item como está na folha, no pixel em que o site o desenhou (RGBA, cortado rente), ou None sem folha nem item."""
    src = sheet_of(g, iid)
    if src and src.get("escala", 1) == 1 and iid not in (src.get("picked") or {}):
        sg = at_drawn_grid(src, g.raw(src["id"]))
        for r in read_gen(g, sg, g.raw(src["id"]))[2]:
            if r["box"]["id"] == iid and r["n"]:
                return content_image(r)
    path = g.p("items", f"{iid}.png")
    if not os.path.exists(path):
        return None
    px = rgba(path)
    m = px[..., 3] > 0
    y, x = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return px[y[0]:y[-1] + 1, x[0]:x[-1] + 1] if len(y) else None


def item_shape(g, an):
    """(a silhueta do objeto da animação na folha, a máscara da chama dele num objeto aceso), ou (None, None)."""
    px = item_pixels(g, an["item"]) if an.get("item") else None
    if px is None:
        return None, None
    fire = None
    if an.get("template") == "fogo":
        px, fire = M.separa_chama(px, an.get("chama"))
    return px[..., 3] > 0, fire


def outline_ink(px):
    """A cor escura a pedir para o contorno, quando o do item é claro (None se ele já é escuro): o prompt pede contorno escuro, e com
    um item de contorno claro o site desenha uns quadros de um jeito e outros do outro."""
    m = px[..., 3] > 0
    p = np.pad(m, 1)
    c = px[m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])][:, :3].astype(float)
    lum = c @ (.3, .59, .11)
    return None if np.median(lum) <= 60 else [int(round(v * .55)) for v in np.median(c[lum <= np.percentile(lum, 40)], axis=0)]


def pele_de(g, an, size=None):
    """A pele do objeto da animação (tools/pele.py), ou None quando não dá para vestir: sem a folha extraída, ou o item em outra medida."""
    chave = (an["id"], tuple(size or ()))
    if chave not in g.peles:
        g.peles[chave] = None
        px = item_pixels(g, an["item"]) if an.get("item") else None
        op, fire = {k: an[k] for k in ("corpo", "chama", "marca", "chapa") if k in an}, None
        if px is not None and an["template"] == "fogo":
            px, fire = M.separa_chama(px, an.get("chama"))
            op["fogo_da"] = fire
        if px is not None and (not size or tuple(size) == (px.shape[1], px.shape[0])) and M.serve(an["template"], None, px.shape[1], px.shape[0]):
            if an["template"] in ("fogo", "brilho"):
                op["forma"] = px[..., 3] > 0
            g.peles[chave] = PE.Pele(px, an["template"], {k: v for k, v in op.items() if v is not None})
    return g.peles[chave]


def vestida(g, an, size=None):
    """A animação com o que a pele leu do objeto: a altura da frente do baú e a largura do fecho da folha."""
    p = pele_de(g, an, size)
    return dict(an, corpo=p.op["corpo"], fecho=False) if p and an["template"] == "bau" else an


def anim_frames(g, an, size=None, veste=False):
    """Os 8 manequins de uma animação e a medida do objeto parado. size: a medida já usada nas imagens geradas; veste: a forma dos
    manequins vestidos com o objeto aprovado."""
    if veste:
        an = vestida(g, an, size)
    shape, fire = item_shape(g, an)
    w, h = size or ((shape.shape[1], shape.shape[0]) if shape is not None else (an["w"], an["h"]))
    if not M.serve(an["template"], None, w, h):
        raise SystemExit(f"a animação {an['id']}: o objeto tem {w}x{h}, e o manequim de {an['template']} precisa de pelo menos "
                         f"{M.MENOR[an['template']][0]}x{M.MENOR[an['template']][1]}; escreva 'frames' (os 8 quadros) para usar caixas")
    op = {k: an[k] for k in ("corpo", "fecho", "chama", "marca") if k in an}
    if shape is not None and shape.shape == (h, w):
        op["forma"] = shape
        if fire is not None:
            op["fogo_da"] = fire
    return M.quadros(an["template"], w, h, **op), (w, h)


def make_anim(g, an, plain, size=None, veste=True):
    """As imagens de uma animação com manequim: uma, com os 8 quadros, ou as partes, se eles não couberem juntos. veste: com o objeto
    aprovado, quando a folha dele já foi extraída (uma animação que já tem uma parte pronta acaba como começou)."""
    aid = an["id"]
    veste = bool(veste and pele_de(g, an, size))
    frames, (w, h) = anim_frames(g, an, size, veste)
    fh, fw = frames[0].shape
    src = sheet_of(g, an["item"]) if an.get("item") and not size else None
    fit = L.anim_layout(fw, fh, sheet_area(g, src) if src else None, bool(size) or an.get("fina", False))
    if not fit:
        raise SystemExit(f"a animação {aid}: os quadros têm {fw}x{fh} e não cabem; o máximo é {L.ANIM_GRID[0] // 2 - L.ANIM_GAP}x"
                         f"{L.ANIM_GRID[1] - L.ANIM_GAP}")
    grid, lay = fit
    n = lay[0]
    return [{"id": aid if n == M.QUADROS else f"{aid}_p{p + 1}", "type": "anim", "aspect": "16:9", "grid": list(grid),
             "boxes": L.anim_boxes(aid, fw, fh, grid, lay, p * n), "plain": bool(plain), "anim": aid, "anchor": g.anim_anchor(an),
             "manequim": True, **({"vestido": True} if veste else {}), "medidas": [w, h], "inicio": p * n, "partes": M.QUADROS // n} for p in range(M.QUADROS // n)]


def attempt_number(path):
    m = re.search(r"_tentativa(\d+)\.png$", path)
    return int(m.group(1)) if m else None


def attempts(g, gid):
    """As imagens desta geração em raw/: as tentativas guardadas (<id>_tentativa<N>.png), a antiga e a atual."""
    raw = g.p("raw")
    if not os.path.isdir(raw):
        return []
    found = [f for f in os.listdir(raw) if re.fullmatch(rf"{re.escape(gid)}_tentativa\d+\.png", f)]
    found.sort(key=lambda f: attempt_number(f))
    for f in (f"{gid}_old.png", f"{gid}.png"):
        if os.path.exists(os.path.join(raw, f)):
            found.append(f)
    return found


def update_plan(g, redo=(), plain=None, quiet=False):
    items = g.items()
    anims = g.anims()
    old = g.load_plan()
    keep, msgs = [], []
    for gen in old["gens"]:
        generated = os.path.exists(g.raw(gen["id"]))
        if gen["id"] in redo:
            if generated:
                n = AC.guarda(g.p("raw"), gen["id"], gen)
                msgs.append(f"{gen['id']}: a imagem gerada foi guardada como {gen['id']}_tentativa{n}.png e a geração será refeita;"
                            f" ela volta com: volta --gen {gen['id']} --to {n}"
                            + (f", e só um item dela com: pick --gen {gen['id']} --item <id> --from {n}" if gen["type"] == "itens" else ""))
            continue
        if not generated:
            continue
        if gen["type"] == "itens":
            for b in gen["boxes"]:
                it = items.get(b["id"])
                if it is None:
                    msgs.append(f"{gen['id']}: o item {b['id']} saiu da ficha, mas a folha já foi gerada com ele")
                elif (it["w"], it["h"]) != (b["w"], b["h"]):
                    msgs.append(f"{gen['id']}: o item {b['id']} mudou de tamanho depois da imagem; para refazer, com o sim do usuário: plan --redo {gen['id']}")
        else:
            an = anims.get(gen["anim"])
            if gen.get("manequim"):
                now = item_shape(g, an)[0] if an else None
                if now is not None and [now.shape[1], now.shape[0]] != gen["medidas"]:
                    msgs.append(f"{gen['id']}: o objeto mudou de tamanho na folha depois da imagem; para refazer, com o sim do usuário: plan --redo {gen['id']}")
            elif an and not g.mannequin(an) and (an["w"], an["h"], len(P.anim_frames(an, len(gen["boxes"]) * gen.get("partes", 1))[0])) != (gen["boxes"][0]["w"], gen["boxes"][0]["h"], len(gen["boxes"]) * gen.get("partes", 1)):
                msgs.append(f"{gen['id']}: a animação mudou depois da imagem; para refazer, com o sim do usuário: plan --redo {gen['id']}")
        keep.append(gen)
    use_plain = plain if plain is not None else old.get("plain", False)
    placed = {b["id"] for gen in keep if gen["type"] == "itens" for b in gen["boxes"]}
    used_ids = {gen["id"] for gen in keep}
    numbers = (f"f{k}" for k in range(1, 1000) if f"f{k}" not in used_ids)
    pending = [it for iid, it in items.items() if iid not in placed]
    groups, cur = [], []
    for it in pending:
        trial = cur + [it]
        if cur and (len(trial) > L.MAX_ITEMS or not L.fits(sorted([(x["w"], x["h"]) for x in trial], key=lambda s: -s[1]))):
            groups.append(cur)
            cur = [it]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    new = []
    for grp in groups:
        grp = sorted(grp, key=lambda x: -x["h"])
        new.append(make_gen(next(numbers), "itens", [x["id"] for x in grp], [(x["w"], x["h"]) for x in grp], False, use_plain))
    anim_done = {gen["anim"] for gen in keep if gen["type"] == "anim"}
    for aid, an in anims.items():
        done = [gen for gen in keep if gen["type"] == "anim" and gen["anim"] == aid and gen.get("manequim")]
        if done or (aid not in anim_done and g.mannequin(an)):
            made = {gen["id"] for gen in done}      # a parte que falta segue a medida das que já voltaram
            new += [x for x in make_anim(g, an, use_plain, done[0]["medidas"] if done else None, not done or bool(done[0].get("vestido"))) if x["id"] not in made]
            continue
        feitas = [gen for gen in keep if gen["type"] == "anim" and gen["anim"] == aid]
        if any(gen.get("partes", 1) < 2 for gen in feitas):
            continue
        new += [x for x in make_boxes(g, an, use_plain, bool(feitas)) if x["id"] not in used_ids]
    gens = keep + new
    gens.sort(key=lambda x: (x["type"] != "itens", int(x["id"][1:]) if x["type"] == "itens" else 0, x["id"]))
    plan = {"plain": use_plain, "gens": gens}
    os.makedirs(g.p("cards"), exist_ok=True)
    drawn = {}
    for gen in plan["gens"]:
        if not gen.get("manequim"):
            L.draw_card(gen, g.card(gen["id"]))
        elif not (os.path.exists(g.raw(gen["id"])) and os.path.exists(g.card(gen["id"]))):
            an = anims[gen["anim"]]
            p = pele_de(g, an, gen["medidas"]) if gen.get("vestido") else None
            if gen["anim"] not in drawn:
                drawn[gen["anim"]] = p.quadros() if p else anim_frames(g, an, gen["medidas"])[0]
            L.draw_frames(gen, drawn[gen["anim"]][gen["inicio"]:gen["inicio"] + len(gen["boxes"])], g.card(gen["id"]), p.pinta if p else None)
    g.save_plan(plan)
    if not quiet:
        for m in msgs:
            print("AVISO:", m)
    return plan


def print_plan(g, plan):
    for gen in plan["gens"]:
        state = "gerada" if os.path.exists(g.raw(gen["id"])) else "a gerar"
        if gen.get("manequim"):
            n = len(gen["boxes"])
            what = (f"animação {gen['anim']}, os 8 quadros numa imagem só" if n == M.QUADROS else
                    f"animação {gen['anim']}, quadros {gen['inicio'] + 1} a {gen['inicio'] + n} de 8")
            print(f"{gen['id']} ({state}): {gen['aspect']}, grade {gen['grid'][0]}x{gen['grid'][1]}, "
                  f"{L.px_per_block(gen['aspect'], gen['grid']):g} px por pixel do desenho; {what}, objeto de {gen['medidas'][0]}x{gen['medidas'][1]}")
            print(f"  manequins: {g.card(gen['id'])}")
            continue
        what = (", ".join(b["id"] for b in gen["boxes"]) if gen["type"] == "itens"
                else f"animação {gen['anim']}, {len(gen['boxes'])} quadros de {gen['boxes'][0]['w']}x{gen['boxes'][0]['h']}")
        print(f"{gen['id']} ({state}): {gen['aspect']}, grade {gen['grid'][0]}x{gen['grid'][1]}, "
              f"~{L.px_per_block(gen['aspect'], gen['grid']):.1f} px por pixel do desenho; {what}")
        print(f"  carta: {g.card(gen['id'])}")


def cmd_plan(a):
    g = Group(a.set)
    plan = update_plan(g, redo=set(a.redo or []), plain=True if a.plain else (False if a.checker else None))
    print_plan(g, plan)


def get_gen(g, gid):
    plan = update_plan(g, quiet=True)
    for gen in plan["gens"]:
        if gen["id"] == gid:
            return gen
    raise SystemExit(f"geração {gid} não existe. Há: " + ", ".join(x["id"] for x in plan["gens"]))


# ---------------------------------------------------------------- prompt
def item_ref(g, iid):
    """O item aprovado ampliado sobre magenta, para ser a Imagem 1 das animações dele."""
    src = g.p("items", f"{iid}.png")
    if not os.path.exists(src):
        return None
    im = Image.open(src).convert("RGBA")
    k = max(1, min(700 // im.width, 700 // im.height))
    im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    canvas = Image.new("RGBA", (1024, 1024), (255, 0, 255, 255))
    canvas.alpha_composite(im, ((1024 - im.width) // 2, (1024 - im.height) // 2))
    out = g.p("refs", f"{iid}_ref.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    canvas.convert("RGB").save(out)
    return out


def same_image(a, b):
    x, y = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    return x.size == y.size and x.tobytes() == y.tobytes()


def sheet_of(g, iid):
    """A folha de objetos em que o item saiu, já extraída, ou None (item posto à mão em items/)."""
    for gen in g.load_plan()["gens"]:
        if gen["type"] == "itens" and gen.get("extracted") and any(b["id"] == iid for b in gen["boxes"]):
            return gen if os.path.exists(g.raw(gen["id"])) else None
    return None


def final_sheet(g, gen):
    return g.p("entrega", f"folha_{gen['id']}.png")


def compose_sheet(g, gen):
    """A folha de objetos final: a imagem do site; se algum item veio de outra tentativa (pick), a folha é montada com os
    itens de items/, cada um na caixa dele, no tamanho do site."""
    if not gen.get("picked"):
        return Image.open(g.raw(gen["id"])).convert("RGB")
    k = 1 if gen.get("fina") else gen.get("escala", 1)
    gen = regrid(gen, gen["lida"]) if gen.get("lida") else gen
    gw, gh = gen["grid"][0] * k, gen["grid"][1] * k
    base = Image.new("RGBA", (gw, gh), (255, 0, 255, 255))
    items = g.items()
    for b in gen["boxes"]:
        path = g.p("items", f"{b['id']}.png")
        if not os.path.exists(path):
            raise SystemExit(f"falta {path}: extraia a folha antes")
        im = Image.open(path).convert("RGBA")
        x = b["x"] * k + (b["w"] * k - im.width) // 2
        y = b["y"] * k + ((b["h"] * k - im.height) // 2 if g.item_anchor(items.get(b["id"], {})) == "centro" else b["h"] * k - im.height)
        base.paste(im, (x, y), im)
    W, H = L.SITE[gen["aspect"]]
    a = np.asarray(base.convert("RGB"))
    return Image.fromarray(a[(np.arange(H) * gh // H)][:, (np.arange(W) * gw // W)])


def build_final(g, gen):
    """Monta entrega/folha_<geração>.png e diz se ela ficou igual à que já estava lá."""
    path = final_sheet(g, gen)
    os.makedirs(g.p("entrega"), exist_ok=True)
    tmp = path[:-4] + "_nova.png"
    compose_sheet(g, gen).save(tmp)
    same = os.path.exists(path) and same_image(tmp, path)
    os.replace(tmp, path)
    return same


def set_approved(g, gid, value):
    plan = g.load_plan()
    for gen in plan["gens"]:
        if gen["id"] == gid:
            gen["aprovada"] = value
    g.save_plan(plan)


def approved_sheet(g, gen):
    """A folha aprovada, inteira, para a Imagem 1 de uma animação. Para se ela ainda não foi aprovada."""
    started = any(x["type"] == "anim" and os.path.exists(g.raw(x["id"])) for x in g.load_plan()["gens"])
    if "aprovada" not in gen and started:       # grupo começado antes da trava: a folha dele já valia
        build_final(g, gen)
        set_approved(g, gen["id"], True)
        print(f"grupo começado antes da folha inteira: a folha {gen['id']} já estava aprovada e passa a ir inteira")
        return final_sheet(g, gen)
    if not gen.get("aprovada") or not os.path.exists(final_sheet(g, gen)):
        raise SystemExit(f"a animação parte da folha de objetos final, e a {gen['id']} ainda não foi aprovada.\n"
                         f"  1. obj.py approve --set <pasta> --gen {gen['id']} monta entrega/folha_{gen['id']}.png: entregue essa imagem pronta ao usuário\n"
                         f"  2. com o sim dele, obj.py approve --set <pasta> --gen {gen['id']} --aprovada libera a animação")
    if not build_final(g, gen):
        set_approved(g, gen["id"], False)
        raise SystemExit(f"a folha {gen['id']} mudou depois da aprovação: entregue a nova ({final_sheet(g, gen)}) ao usuário e, com o "
                         f"sim dele, obj.py approve --gen {gen['id']} --aprovada")
    return final_sheet(g, gen)


def cmd_approve(a):
    """Monta a folha de objetos final em entrega/; só com --aprovada libera as animações dos itens dela."""
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    if gen["type"] != "itens":
        raise SystemExit("approve é para folhas de objetos (f1, f2...)")
    if not gen.get("extracted") or not os.path.exists(g.raw(gen["id"])):
        raise SystemExit(f"a folha {gen['id']} ainda não foi conferida e extraída: obj.py check --gen {gen['id']} --extract")
    same = build_final(g, gen)
    if a.aprovada:
        set_approved(g, gen["id"], True)
        print("folha aprovada:", final_sheet(g, gen), "- agora os itens dela podem ser animados")
    else:
        if not same or "aprovada" not in gen:
            set_approved(g, gen["id"], False)
        print("folha montada:", final_sheet(g, gen), "- entregue como imagem pronta e espere o sim; depois rode de novo com --aprovada")


def on_canvas(px, grid, path):
    """Um desenho de 1 pixel por bloco no meio de uma tela magenta nessa grade, 10 px por bloco."""
    h, w = px.shape[:2]
    a = np.zeros((grid[1], grid[0], 3), np.uint8)
    a[:] = L.MAGENTA
    y, x = (grid[1] - h) // 2, (grid[0] - w) // 2
    a[y:y + h, x:x + w] = np.where(px[..., 3:] > 0, px[..., :3], np.array(L.MAGENTA, np.uint8))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(a).resize((grid[0] * 10, grid[1] * 10), Image.NEAREST).save(path)
    return path


def sheet_area(g, src):
    """A largura e a altura, em blocos, do que está desenhado numa folha de objetos."""
    path = g.raw(src["id"])
    sg = as_read(src, path)
    fg = ~G.is_magenta_bg(G.sample(path, *sg["grid"])[0])[0]
    y, x = np.flatnonzero(fg.any(1)), np.flatnonzero(fg.any(0))
    return int(x[-1] - x[0] + 1), int(y[-1] - y[0] + 1)


def sheet_on_grid(g, src, grid):
    """A folha aprovada, inteira, na grade da animação: cada bloco dela continua um bloco, só a tela em volta muda.
    None se ela não couber (folha de pixel fino)."""
    sheet = approved_sheet(g, src)
    sg = as_read(src, sheet)
    gw, gh = sg["grid"]
    px = G.sample(sheet, gw, gh)[0]
    strong, _ = G.is_magenta_bg(px)
    px = np.dstack([px, np.where(strong, 0, 255)]).astype(np.uint8)
    if gw > grid[0] or gh > grid[1]:
        y, x = np.flatnonzero((~strong).any(1)), np.flatnonzero((~strong).any(0))
        px = px[y[0]:y[-1] + 1, x[0]:x[-1] + 1]
        if px.shape[1] > grid[0] - 2 or px.shape[0] > grid[1] - 2:
            return None
    return on_canvas(px, grid, g.p("refs", f"folha_{src['id']}_{grid[0]}x{grid[1]}.png"))


def mannequin_prompt(g, gen, an, imagem1):
    """(Imagem 1, texto) de uma imagem da animação com manequim."""
    pele = pele_de(g, an, gen["medidas"]) if gen.get("vestido") else None
    frames, size = anim_frames(g, an, gen["medidas"], bool(pele))
    imagem1 = imagem1 or ("recorte" if pele else "folha")
    if pele and "fecho" not in an:
        an = dict(vestida(g, an, gen["medidas"]), fecho=pele.fecho() if an["template"] == "bau" else False)
    if pele and an["template"] == "bau":
        an = dict(an, placa=pele.placa, friso=pele.friso(), sobe=pele.fecho_na_tampa(), forro=an.get("forro") or f"plain {pele.nome(pele.forro())[0]}, 2 tones darker than the outside, flat. ZERO cloth, ZERO jewels, ZERO pattern")
    grid = gen["grid"]
    src = sheet_of(g, an["item"]) if an.get("item") else None
    path, papel = None, "folha"
    if src and imagem1 == "folha":
        path = sheet_on_grid(g, src, grid)
        what = f"a folha de objetos {src['id']} aprovada, inteira, no pixel dos manequins (o prompt anima só o item {an['item']})"
        if not path:
            print(f"a folha {src['id']} não cabe na grade {grid[0]}x{grid[1]}: vai só o item {an['item']}")
    elif src:
        approved_sheet(g, src)
    if not path and an.get("item") and os.path.exists(g.p("items", f"{an['item']}.png")):
        path = on_canvas(rgba(g.p("items", f"{an['item']}.png")), grid, g.p("refs", f"{an['item']}_{grid[0]}x{grid[1]}.png"))
        papel, what = "item", f"o recorte do item {an['item']} da folha aprovada, no pixel dos manequins"
    if not path:
        papel, (path, what) = "look", g.look_image(gen)
    if an.get("item") and papel == "look":
        print(f"AVISO: o item {an['item']} ainda não foi extraído; a animação dele sai da folha aprovada, então gere a folha antes")
    if not str(an.get("nome", "")).strip():
        print(f"AVISO: a animação {an['id']} está sem 'nome' (o objeto em 1 a 3 palavras, em inglês: treasure chest); o prompt vai dizer só 'object'")
    names = {iid: it.get("nome") or iid.replace("_", " ") for iid, it in g.items().items()}
    if src:
        for b in src["boxes"]:
            names.setdefault(b["id"], b["id"].replace("_", " "))
    if "contorno" not in an and an.get("item") and papel != "look":
        px = item_pixels(g, an["item"])
        ink = outline_ink(px) if px is not None else None
        an = dict(an, contorno=ink) if ink else an
    return (path, what), P.anim_manequim(g.sheet, g.style, gen, an, frames, size, papel, names, src, pele)


def comecada(g, aid):
    """A animação já tem alguma imagem feita: foi começada antes de a skill mostrar o movimento."""
    return any(x.get("anim") == aid and os.path.exists(g.raw(x["id"])) for x in g.load_plan()["gens"])


def libera(g, gen):
    """Antes da primeira imagem, o usuário aprova a folha e o movimento; antes de cada metade seguinte, a metade anterior."""
    aid, an = gen["anim"], g.anims()[gen["anim"]]
    src = sheet_of(g, an["item"]) if an.get("item") else None
    if src:
        approved_sheet(g, src)
    if gen.get("manequim") and aid not in (g.sheet.get("movimento_aprovado") or []) and not comecada(g, aid):
        raise SystemExit(f"antes de gerar, o usuário aprova o movimento: obj.py movimento --set <pasta> --anim {aid} monta o GIF dos 8 manequins;"
                         " mostre a ele e pergunte. Com o sim, o mesmo comando com --aprovado")
    if gen.get("inicio") and not os.path.exists(g.raw(gen["id"])):
        antes = next((x for x in g.load_plan()["gens"] if x.get("anim") == aid and x.get("inicio", -1) + len(x["boxes"]) == gen["inicio"]), None)
        if antes and (antes.get("vestido") or not antes.get("manequim")) and not antes.get("conferida"):
            raise SystemExit(f"esta parte só vai depois de a anterior ser aprovada: obj.py check --gen {antes['id']} --extract na imagem que o usuário mandar")


def parte(gen):
    """Que pedaço da animação esta imagem é, em português."""
    n, ini = len(gen["boxes"]), gen.get("inicio", 0)
    partes = gen.get("partes", 1)
    if partes < 2:
        return f"a animação inteira, {n} quadros"
    k = ini // n + 1
    nome = "metade" if partes == 2 else "parte"
    return f"{nome} {k} de {partes}, quadros {ini + 1} a {ini + n} de 8" + ("" if k == partes else f"; a {nome} {k + 1} vai depois de esta ser aprovada")


def cmd_movimento(a):
    """O GIF e a fila dos 8 manequins de uma animação, para o usuário aprovar o movimento antes de gerar."""
    g = Group(a.set)
    an = g.anims().get(a.anim)
    if not an:
        raise SystemExit(f"a animação {a.anim} não está na ficha ({', '.join(g.anims()) or 'nenhuma'})")
    if not g.mannequin(an):
        raise SystemExit("esta animação sai de caixas, sem manequim: não há movimento para mostrar antes")
    src = sheet_of(g, an["item"]) if an.get("item") else None
    if src:
        approved_sheet(g, src)
    if a.aprovado:
        g.sheet["movimento_aprovado"] = sorted(set(g.sheet.get("movimento_aprovado") or []) | {a.anim})
        json.dump(g.sheet, open(g.p("ficha.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        gens = [x["id"] for x in update_plan(g, quiet=True)["gens"] if x.get("anim") == a.anim]
        print(f"movimento de {a.anim} aprovado: agora obj.py prompt --gen {gens[0]}")
        return
    gens = [x for x in update_plan(g, quiet=True)["gens"] if x.get("anim") == a.anim]
    size = gens[0]["medidas"]
    p = pele_de(g, an, size) if gens[0].get("vestido") else None
    fs = p.quadros() if p else anim_frames(g, an, size)[0]
    Y, X = np.mgrid[:fs[0].shape[0], :fs[0].shape[1]]
    fila = [np.dstack([(p.pinta if p else M.cor)(f, X, Y), np.where(f > 0, 255, 0)]).astype(np.uint8) for f in fs]
    loop, ms = g.anim_loop(an), g.anim_ms(an)
    gif, png = PV.grava([fila], g.p("out", "manequins"), a.anim, ms, loop)
    print(f"GIF DOS MANEQUINS: {gif} (8 quadros de {ms} ms)")
    print(f"OS QUADROS EM FILA: {png}")
    if not p:
        print("os manequins estão cinza: a folha do objeto ainda não foi extraída, ou o item não veio dela")
    print("mostre o GIF ao usuário e pergunte se o movimento está bom. Mudar agora não gasta geração. Com o sim: obj.py movimento --set <pasta>"
          f" --anim {a.anim} --aprovado")


def cmd_prompt(a):
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    if g.style:
        print("ESTILO DO PROJETO:", g.style["_path"])
    if gen["type"] == "itens":
        items = g.items()
        img1 = g.look_image(gen)
        text = P.item_sheet(g.sheet, g.style, gen, items, native=pixel_of(img1[1]))
        img2 = (g.card(gen["id"]), f"as caixas cinza ({len(gen['boxes'])} objetos, o tamanho e o lugar de cada um)")
    elif gen.get("manequim"):
        libera(g, gen)
        img1, text = mannequin_prompt(g, gen, g.anims()[gen["anim"]], a.imagem1)
        n, ini = len(gen["boxes"]), gen["inicio"]
        img2 = (g.card(gen["id"]), f"os manequins {'vestidos com o objeto aprovado' if gen.get('vestido') else 'cinza'} (" + ("os 8 quadros" if n == M.QUADROS else f"quadros {ini + 1} a {ini + n} de 8") + ")")
    else:
        libera(g, gen)
        an = g.anims()[gen["anim"]]
        ref = item_ref(g, an["item"]) if an.get("item") else None
        img1 = (ref, f"o item {an['item']} aprovado (a aparência)") if ref else g.look_image(gen)
        role, src = None, sheet_of(g, an["item"]) if ref and a.imagem1 != "recorte" else None
        if src:                                         # a folha aprovada, inteira; sem folha, o item sozinho
            img1 = (approved_sheet(g, src), f"a folha de objetos {src['id']} aprovada, inteira (o prompt anima só o item {an['item']})")
            role = P.sheet_role(src, an["item"], len(gen["boxes"]))
        img2 = (g.card(gen["id"]), f"as caixas cinza ({len(gen['boxes'])} quadros)")
        text = P.anim_sheet(g.sheet, g.style, gen, an, an["what"], bool(ref), native=pixel_of(img1[1]), role=role)
        t = P.ANIMS.get(an.get("template") or "")
        if t and an.get("template") == "bau" and an.get("item"):
            base = g.items()[an["item"]]
            if an["h"] < base["h"] * 1.3:
                print(f"AVISO: a caixa tem {an['h']} de altura e o baú fechado {base['h']}; {t['hint']} (h na animação)")
    for i, (path, what) in enumerate((img1, img2), 1):
        flag = "" if os.path.exists(path) else "   <- NÃO EXISTE AINDA"
        print(f"IMAGEM {i}: {path}{flag}\n  legenda: Imagem {i}: {what}")
    if gen["type"] == "anim":
        print(f"DIGA AO USUÁRIO: {parte(gen)}")
    print("CONVERSA: uma nova")
    print(f"FORMATO: {gen['aspect']}")
    print(f"SALVAR COMO: {g.raw(gen['id'])}")
    print("PROMPT:")
    print(text)


# ---------------------------------------------------------------- leitura de uma imagem gerada
def read_gen(g, gen, image):
    gw, gh = gen["grid"]
    grid_rgb, mad = G.sample(image, gw, gh, centered=gen.get("_k", 1) != 1)
    a = G.remove_magenta(grid_rgb)
    fg = a[..., 3] > 0
    grey = L.box_grey(grid_rgb)
    boxes = []
    for b in gen["boxes"]:
        x0, y0, x1, y1 = L.slot(b, gen["grid"])
        sub = fg[y0:y1, x0:x1]
        inbox = np.zeros_like(sub)
        bx0, by0 = b["x"] - x0, b["y"] - y0
        inbox[max(0, by0 - 1):by0 + b["h"] + 1, max(0, bx0 - 1):bx0 + b["w"] + 1] = True
        lab, sizes = G.components(sub)
        keep = np.zeros_like(sub)
        for k in range(1, len(sizes)):
            m = lab == k
            if (m & inbox).any() and sizes[k] >= 2:
                keep |= m
        n = int(keep.sum())
        outside = int((keep & ~inbox).sum())
        gw, gh = gen["grid"]
        cut = bool((x0 > 0 and keep[:, 0].any()) or (x1 < gw and keep[:, -1].any())
                   or (y0 > 0 and keep[0].any()) or (y1 < gh and keep[-1].any()))
        ys, xs = np.nonzero(keep)
        bbox = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if n else None
        if gen.get("manequim"):
            boxes.append({"box": b, "slot": (x0, y0, x1, y1), "mask": keep, "n": n, "outside": outside, "cut": cut, "bbox": bbox,
                          "grey": L.xadrez_deixado(grid_rgb[y0:y1, x0:x1], keep) if gen.get("vestido") else mannequin_left(grid_rgb[y0:y1, x0:x1]), "pixels": a[y0:y1, x0:x1]})
            continue
        gsub = grey[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
        if gen.get("plain"):
            grey_frac = float(gsub.mean())
        else:
            alt = gsub[:, :-1] & gsub[:, 1:] & (np.abs(grid_rgb[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"] - 1].astype(int)
                                                       - grid_rgb[b["y"]:b["y"] + b["h"], b["x"] + 1:b["x"] + b["w"]].astype(int)).max(-1) >= 8)
            grey_frac = float(alt.mean()) * 2
        boxes.append({"box": b, "slot": (x0, y0, x1, y1), "mask": keep, "n": n, "outside": outside, "cut": cut, "bbox": bbox,
                      "grey": grey_frac, "pixels": a[y0:y1, x0:x1]})
    return a, grid_rgb, boxes, fg


def mannequin_left(rgb):
    """Quanto do quadro ainda tem o xadrez cinza dos manequins (de 0 a 1)."""
    x = rgb.astype(int)
    hit = 0
    for t in (M.TOM[M.FIXO], M.TOM[M.MOVE]):
        hi, lo = (np.abs(x - (np.array(t) + d)).max(-1) <= 6 for d in (9, -9))
        hit += int(((hi[:, :-1] & lo[:, 1:]) | (lo[:, :-1] & hi[:, 1:])).sum())
    fg = int((~G.is_magenta_bg(rgb)[0]).sum())
    return hit / max(1, fg)


def content_image(r):
    px = r["pixels"].copy()
    px[~r["mask"]] = 0
    x0, y0, x1, y1 = r["bbox"]
    return px[y0:y1, x0:x1]


FINE_MAX = 20      # % do miolo com detalhe menor que o pixel acima do qual a grade não serve
FINE_LOOSE = 10    # o mesmo numa folha sem um ritmo claro de pixels; na grade certa, as folhas de objetos ficam abaixo de 2%
FINE_ITEM = 8      # num item sozinho, contando a borda; nas folhas certas, até 3%
FINE_RATIO = 1.5   # quantas vezes o pixel do desenho pode ser menor que o pedido antes de a folha ser barrada
FINE_GRID = 5      # a % máxima na grade do desenho, para ler a folha nela
FINEST = 2.5       # o menor pixel do desenho que se procura, em px da imagem
ESCALAS = ("auto", "desenho", "1", "2", "3")


def grid_of(gen, W, p):
    """A grade do formato da folha em que cada bloco tem p px da imagem, ou None se p não dá uma grade inteira."""
    a, b = (4, 3) if gen["aspect"] == "4:3" else (16, 9)
    m = round(W / p / a)
    return (m * a, m * b) if m and abs(W / p - m * a) < .012 * m * a else None


def fine_pixel(g, gen, image):
    """O site desenhou com pixel mais fino que o pedido? None se não, ou {"px": o pixel do desenho na imagem (None sem um ritmo
    claro), "pede": o da folha, "grade": a grade do desenho ou None, "pct": % do miolo com detalhe menor que o pixel da folha,
    "itens": os itens finos, quando não é a folha inteira}.
    Quem decide é o ritmo das bordas, procurado até FINEST px. Só a % de detalhe não basta: em 24/12/2026 uma folha pedida em
    9,6 px voltou em 4,5, deu 16% e foi extraída com 4 ou 5 pixels do desenho dentro de cada pixel do item."""
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    W = arr.shape[1]
    block = W / gen["grid"][0]
    ys, xs = np.nonzero(~PAL.is_magenta(arr))
    if not len(ys) or block / FINE_RATIO <= FINEST:
        return None
    lo, hi = FINEST, block * 1.6
    p, clear = G.pixel_rhythm(arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1], lo, hi)
    fg = G.remove_magenta(G.sample(image, *gen["grid"])[0])[..., 3] > 0
    out = {"px": None, "pede": block, "grade": None, "pct": G.fine_detail(image, *gen["grid"], fg), "itens": []}
    if clear and p and block / p >= FINE_RATIO:
        grid = grid_of(gen, W, p)
        if grid and G.fine_detail(image, *grid, G.remove_magenta(G.sample(image, *grid)[0])[..., 3] > 0) > FINE_GRID:
            grid = None         # quase uma grade inteira, mas a leitura nela ainda junta pixels: fica com o snapper
        return dict(out, px=p, grade=grid)
    if gen.get("manequim"):
        return None
    if not clear:
        # um ritmo perto do pedido (blocos de 9 px no lugar de 8), claro só na busca estreita, não é pixel fino
        return out if out["pct"] > FINE_LOOSE and not drawn_grid(image, gen) else None
    spread = G.block_spread(image, *gen["grid"])
    for b in gen["boxes"]:
        x0, y0, x1, y1 = L.slot(b, gen["grid"])
        m = fg[y0:y1, x0:x1]
        if not m.any() or (spread[y0:y1, x0:x1][m] > 45).mean() * 100 <= FINE_ITEM:
            continue
        q, ok = G.pixel_rhythm(arr[int(y0 * block):int(y1 * block), int(x0 * block):int(x1 * block)], lo, hi)
        if ok and q and block / q >= FINE_RATIO:
            out["itens"].append((b["id"], q))
    return out if out["itens"] else None


def num(v):
    return f"{v:.1f}".replace(".", ",")


def say_fine(f):
    """A linha GRADE (pixel fino) do check, do extract e do pick."""
    if f["itens"]:
        who = ", ".join(f"{i} ({num(q)} px)" for i, q in f["itens"])
        return f"GRADE (pixel fino): a folha pede {num(f['pede'])} px por pixel do desenho, e estes itens vieram mais finos: {who}"
    if not f["px"]:
        return (f"GRADE (pixel fino): {f['pct']:.0f}% do miolo tem detalhe menor que o pixel da folha ({num(f['pede'])} px na imagem), e os "
                "pixels do desenho não seguem uma grade regular")
    return (f"GRADE (pixel fino): cada pixel do desenho tem {num(f['px'])} px na imagem, e a folha pede {num(f['pede'])}: no tamanho da "
            f"ficha, uns {num((f['pede'] / f['px']) ** 2)} pixels do desenho virariam 1, e o detalhe se perde")


def fine_ways(gen, f):
    """O que fazer com uma folha de pixel fino."""
    gid, k = gen["id"], num(f["pede"] / f["px"]) if f["px"] else "2"
    if gen.get("manequim"):
        return ("Os jeitos de seguir, para o usuário escolher:\n"
                f"  1. gerar de novo numa conversa nova: obj.py plan --redo {gid}\n"
                "  2. se repetir, \"fina\": true na animação e plan --redo: ela vai para a grade de 256x144\n"
                f"  3. extract --gen {gid} --escala 1: na grade dos manequins, com o detalhe borrado")
    out = ["Os jeitos de seguir, para o usuário escolher:",
           f"  1. gerar de novo numa conversa nova: obj.py plan --redo {gid}. É o que deixa os itens no tamanho da ficha e nítidos"]
    if f["itens"]:
        out.append(f"     para trocar só os itens finos: extract --gen {gid} --escala 1 nesta imagem e, com a nova, pick --item <id>")
    else:
        out.append(f"  2. extract --gen {gid} --escala desenho: nítidos, mas uns {k}x maiores que a ficha e com pixel mais fino que o resto do jogo")
    out.append(f"  {3 - bool(f['itens'])}. extract --gen {gid} --escala 1: no tamanho da ficha, com o detalhe borrado")
    return "\n".join(out)


def keeps_fine(g, gen):
    """Folha já extraída no pixel fino, ou grupo todo nele: segue assim, para os itens novos combinarem com os prontos."""
    return gen["type"] == "itens" and ((gen.get("extracted") and gen.get("escala", 1) > 1) or g.fine())


def at_fine_grid(gen, grid):
    """A folha lida na grade em que o site a desenhou, mais fina que a da carta: 1 pixel do desenho por pixel do item."""
    return dict(regrid(gen, grid), _k=2)


def as_read(gen, path):
    """Uma folha já extraída, na grade em que ela foi lida."""
    if gen.get("fina"):
        return at_fine_grid(gen, gen["lida"])
    return at_drawn_grid(scale_gen(gen, gen.get("escala", 1)), path)


def drawn_grid(image, gen):
    """A grade em que o site desenhou a imagem, medida pelo ritmo das bordas, ou None se não estiver clara."""
    arr = np.asarray(Image.open(image).convert("RGB")).astype(int)
    H, W = arr.shape[:2]
    ys, xs = np.nonzero(~PAL.is_magenta(arr))
    if not len(ys):
        return None
    block = W / gen["grid"][0]
    p, clear = G.pixel_rhythm(arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1], block * .6, block * 1.6)
    if not clear or not p:
        return None
    return grid_of(gen, W, p)


def regrid(gen, grid):
    """A mesma folha lida em outra grade do mesmo formato: as caixas acompanham."""
    fx, fy = grid[0] / gen["grid"][0], grid[1] / gen["grid"][1]
    s = dict(gen, grid=list(grid))
    s["boxes"] = [dict(b, x=round(b["x"] * fx), y=round(b["y"] * fy), w=round(b["w"] * fx), h=round(b["h"] * fy)) for b in gen["boxes"]]
    for b in s["boxes"]:
        if b.get("cell"):
            b["cell"] = [round(v * f) for v, f in zip(b["cell"], (fx, fy, fx, fy))]
    return s


def at_drawn_grid(gen, image, say=False):
    """Uma folha de itens, ou uma animação com manequim, na grade em que o site desenhou, quando ela é clara e não é a pedida.
    Pedida em 144x108 (8 px), a folha de 23/12/2026 voltou em 128x96 (9 px exatos): lida na pedida, a extração repetia linhas
    e colunas de cada item. Na animação a folga é menor: mais longe que 15%, os quadros não combinam mais com o item da folha."""
    man = gen.get("manequim")
    if gen["type"] != "itens" and not man:
        return gen
    grid = drawn_grid(image, gen)
    if not grid or not .03 < abs(grid[0] / gen["grid"][0] - 1) < (.15 if man else FINE_RATIO - 1):
        return gen
    new = regrid(gen, grid)
    fine = [G.fine_detail(image, *s["grid"], G.remove_magenta(G.sample(image, *s["grid"])[0])[..., 3] > 0) for s in (gen, new)]
    if fine[1] > FINE_MAX or fine[1] > fine[0]:
        return gen
    if say:
        px = L.SITE[gen["aspect"]][0]
        print(f"GRADE: o site desenhou em blocos de {px / grid[0]:.2f} px ({grid[0]}x{grid[1]}), e a carta pedia {px / gen['grid'][0]:.2f} "
              f"({gen['grid'][0]}x{gen['grid'][1]}); " + (f"os quadros saem {grid[0] / gen['grid'][0]:.2f}x o tamanho do item da folha: compare os dois"
                                                       if man else "os itens saem no tamanho em que foram desenhados (--escala 1 usa a grade da carta)"))
    return new


def scale_gen(gen, k):
    """A mesma geração lida numa grade k vezes mais fina: grade e caixas multiplicadas por k."""
    if k == 1:
        return gen
    s = dict(gen, grid=[gen["grid"][0] * k, gen["grid"][1] * k], _k=k)
    s["boxes"] = [dict(b, x=b["x"] * k, y=b["y"] * k, w=b["w"] * k, h=b["h"] * k) for b in gen["boxes"]]
    return s


def fine_at(g, gen, image, k):
    s = scale_gen(gen, k)
    _, _, _, fg = read_gen(g, s, image)
    return G.fine_detail(image, s["grid"][0], s["grid"][1], fg)


def choose_scale(g, gen, image, asked):
    """Em que grade extrair: a da folha (1) ou a do pixel que o site desenhou (2), pelo detalhe que cabe em cada bloco.
    Como no extract_nb3_strip.py --auto-pitch do original: extrai no pixel que o site desenhou, não no pedido.
    asked: "auto", "desenho" ou 1, 2, 3. Devolve (k, {k: % de detalhe fino})."""
    fines = {1: fine_at(g, gen, image, 1)}
    if gen.get("manequim"):         # a grade dos manequins já é a do pixel do site
        return 1, fines
    if asked not in ("auto", "desenho"):
        k = int(asked)
        if k != 1:
            fines[k] = fine_at(g, gen, image, k)
        return k, fines
    if fines[1] <= (FINE_LOOSE if asked == "desenho" else FINE_MAX):
        return 1, fines
    fines[2] = fine_at(g, gen, image, 2)
    return 2, fines


def anim_bases(rs, anchor):
    """Onde cada quadro se apoia, em coordenadas da caixa: a base (fundo e centro do quarto de baixo) ou o centro."""
    out = []
    for r in rs:
        b = r["box"]
        sx, sy = r["slot"][0] - b["x"], r["slot"][1] - b["y"]
        ys, xs = np.nonzero(r["mask"])
        if anchor == "chao":
            bot = ys.max()
            low = ys >= bot - max(1, (bot - ys.min() + 1) // 4)
            out.append((float(xs[low].mean()) + sx, float(bot) + sy))
        else:
            out.append(((xs.min() + xs.max()) / 2 + sx, (ys.min() + ys.max()) / 2 + sy))
    return out


def compare_mannequins(g, gen, rs, image, a):
    """Cada quadro contra o manequim dele: a altura, a ordem e a parte que não se mexe. Só aponta; não conserta nada."""
    an = g.anims()[gen["anim"]]
    frames = anim_frames(g, an, gen["medidas"], bool(gen.get("vestido")))[0][gen["inicio"]:gen["inicio"] + len(rs)]
    H, W = rs[0]["box"]["h"], rs[0]["box"]["w"]
    if frames[0].shape != (H, W):       # o site desenhou em outro pixel: os manequins vão para ele, só para comparar
        frames = [f[np.arange(H) * f.shape[0] // H][:, np.arange(W) * f.shape[1] // W] for f in frames]
    bases = anim_bases(rs, gen["anchor"])
    mx, my = float(np.median([x for x, _ in bases])), float(np.median([y for _, y in bases]))
    bh, bw = frames[0].shape
    drawn, rgb = [], []
    for r, (x, y) in zip(rs, bases):
        # o quadro na caixa do manequim, com a base (ou o centro) na mesma linha
        dx = round(mx - x) + round((bw - 1) / 2 - mx if gen["anchor"] == "centro" else 0)
        dy = round(my - y) + round((bh - 1) / 2 - my if gen["anchor"] == "centro" else bh - 1 - my)
        m, c = np.zeros((bh, bw), bool), np.zeros((bh, bw, 3), int)
        ys, xs = np.nonzero(r["mask"])
        Y, X = ys + r["slot"][1] - r["box"]["y"] + dy, xs + r["slot"][0] - r["box"]["x"] + dx
        ok = (Y >= 0) & (Y < bh) & (X >= 0) & (X < bw)
        m[Y[ok], X[ok]] = True
        c[Y[ok], X[ok]] = r["pixels"][ys[ok], xs[ok], :3]
        drawn.append(m)
        rgb.append(c)
    notes = []
    fixed = np.stack([f == M.FIXO for f in frames]).all(0) & np.stack(drawn).all(0)
    hs, hm, moved, order = [], [], [], []
    for i, (d, f) in enumerate(zip(drawn, frames)):
        y = np.flatnonzero((f > 0).any(1))
        hm.append(int(y[-1] - y[0] + 1))
        hs.append(int(rs[i]["bbox"][3] - rs[i]["bbox"][1]))
        moved.append(100 * float((np.abs(rgb[i] - rgb[0]).max(-1) > 40)[fixed].mean()) if fixed.any() else 0.0)
        iou = [float((d & (e > 0)).sum() / max(1, (d | (e > 0)).sum())) for e in frames]
        if max(iou) - iou[i] > .06:
            order.append((i, int(np.argmax(iou))))
    ini = gen["inicio"] + 1
    print(f"altura dos quadros: {hs}; manequins: {hm}")
    print("parte que não se mexe, diferente do quadro " + f"{ini}: " + ", ".join(f"{v:.0f}%" for v in moved))
    ja = bool({"parte parada muda", AC.TUDO} & set(a.aceitar or [])) or AC.aceito(g.p("ficha.json"), gen["id"], image, "parte parada muda")
    for i, v in enumerate(moved):
        if v > 12:
            print(f"DESTOA: no quadro {ini + i} a parte parada muda ({v:.0f}%)"
                  + ("" if ja else "   <- olhe ampliado; se muda mesmo, avise o usuário e pergunte se ele quer corrigir"))
            notes.append("parte parada muda")
    for i, j in order:
        print(f"ORDEM: o quadro {ini + i} parece mais com o manequim {ini + j}   <- olhe a prévia")
        notes.append("ordem")
    return notes


# ---------------------------------------------------------------- check
def cmd_check(a):
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    image = a.image or g.raw(gen["id"])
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
        return fecha(g, gen, image, ["formato errado"], [], a)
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
    a.escala = escala_aceita(g, gen, image, a.escala)
    asked, base, k = a.escala, gen, 1
    fino = fine_pixel(g, gen, image) if a.escala in ("auto", "desenho", "1") else None
    if fino:
        print(say_fine(fino))
        keep = not fino["itens"] and not gen.get("manequim") and (asked == "desenho" or asked == "auto" and keeps_fine(g, gen))
        if keep:
            print("  os itens saem no pixel do desenho" + (f" ({num(fino['pede'] / fino['px'])}x a ficha)" if fino["px"] else " (uns 2x a ficha)")
                  + (", como as outras folhas do grupo" if asked == "auto" else ""))
            notes.append("pixel fino: itens maiores que a ficha")
        else:
            if not AC.decidido(g.p("ficha.json"), gen["id"], image, AC.FINO, a):
                print(fine_ways(gen, fino))
            problems.append(AC.FINO)
        if asked != "1" and not fino["itens"]:      # as caixas conferem no pixel do desenho
            gen = at_fine_grid(gen, fino["grade"]) if fino["grade"] else scale_gen(gen, 2)
    elif a.escala == "auto":
        gen = at_drawn_grid(gen, image, say=True)
    block = W / gen["grid"][0]
    fig = ~PAL.is_magenta(arr)
    ys, xs = np.nonzero(fig)
    if len(ys) and not fino:
        k, fines = choose_scale(g, gen, image, a.escala)
        print(f"detalhe menor que o pixel da folha ({block:.1f} px na imagem): {fines[1]:.0f}% do miolo"
              + (f"; no pixel {k}x mais fino ({block / k:.1f} px): {fines[k]:.0f}%" if k != 1 else ""))
        if k == 1 and fines[1] > FINE_MAX:
            print("GRADE: detalhe mais fino que o pixel da folha   <- extraindo na grade da folha (--escala 1), esse detalhe borra")
            problems.append("grade")
        elif k != 1:
            print(f"GRADE (pixel fino): --escala {k}; o extract lê a folha num pixel {k}x mais fino ({block / k:.1f} px): os itens saem {k}x maiores que a ficha")
            notes.append(f"pixel fino: itens {k}x maiores que a ficha")
        else:
            p = G.native_period(arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1], block * 0.5, block * 2.0)
            if p > block * 1.2:
                print("GRADE GROSSA: o pixel do desenho parece maior que o da folha   <- olhe se os objetos saíram com pouco detalhe")
                notes.append("pixel grosso")
    gen = scale_gen(gen, k)
    full, grid_rgb, rs, fgmask = read_gen(g, gen, image)
    names = [b["id"] for b in gen["boxes"]]
    for i, r in enumerate(rs, 1):
        b = r["box"]
        label = f"caixa {i} ({b['id']}, {b['w']}x{b['h']})"
        if r["n"] < 0.05 * b["w"] * b["h"]:
            print(f"{label}: VAZIO")
            problems.append("caixa vazia")
            continue
        x0, y0, x1, y1 = r["bbox"]
        msg = f"{label}: desenho de {x1 - x0}x{y1 - y0}"
        bad = []
        if r["grey"] > 0.25:
            bad.append("MANEQUIM: o site deixou o xadrez do manequim no desenho" if gen.get("vestido") else "MANEQUIM: o site deixou o boneco cinza no desenho" if gen.get("manequim") else "CAIXA CINZA: o site deixou a caixa da carta no desenho")
            problems.append("caixa cinza")
        if r["cut"]:
            bad.append("SAIU DA CAIXA: o desenho passa do espaço da caixa e foi cortado")
            problems.append("fora da caixa")
        elif r["outside"] > 0.10 * r["n"]:
            bad.append(f"SAIU DA CAIXA: {r['outside']} px fora da caixa")
            problems.append("fora da caixa")
        if (x1 - x0) < 0.6 * b["w"] and (y1 - y0) < 0.6 * b["h"]:
            bad.append("PEQUENO: bem menor que a caixa")
            notes.append("pequeno")
        print(msg + ("   <- " + "; ".join(bad) if bad else ""))
    if gen["type"] == "anim" and all(r["n"] for r in rs):
        bases = anim_bases(rs, gen.get("anchor", "chao"))
        imgs = [content_image(r) for r in rs]
        same = 0
        man = anim_frames(g, g.anims()[gen["anim"]], gen["medidas"], bool(gen.get("vestido")))[0][gen["inicio"]:] if gen.get("manequim") else None
        for i in range(len(imgs) - 1):
            x, y = imgs[i], imgs[i + 1]
            if x.shape == y.shape:
                diff = ((x[..., 3] > 0) != (y[..., 3] > 0)) | (np.abs(x[..., :3].astype(int) - y[..., :3].astype(int)).sum(-1) > 40)
                moves = int((man[i] != man[i + 1]).sum()) if man else 0     # um brilho pequeno muda poucos pixels, e não é repetição
                same += diff.mean() < 0.02 and (not moves or diff.sum() < moves / 2)
        if same == len(imgs) - 1:
            print("QUADROS IGUAIS: os quadros não mudam   <- o site repetiu o mesmo desenho")
            problems.append("quadros iguais")
        if gen.get("manequim"):
            notes += compare_mannequins(g, gen, rs, image, a)
        bx = [round(x) for x, _ in bases]
        by = [round(y) for _, y in bases]
        print(f"apoio dos quadros na caixa: x {bx}, y {by} (o extract alinha todos pelo do meio)")
    for other in os.listdir(g.p("raw")):
        op = g.p("raw", other)
        if op == os.path.abspath(image) or not other.endswith(".png") or other == os.path.basename(image):
            continue
        try:
            o = Image.open(op).convert("RGB")
        except OSError:
            continue
        if o.size == im.size and (np.abs(np.asarray(o).astype(int) - arr).sum(-1) > 60).mean() < 0.005:
            print(f"CÓPIA: a imagem repete {other}; o site devolveu a anterior (use uma conversa nova"
                  + ("; se repetir, prompt --imagem1 recorte)" if gen["type"] == "anim" else ")"))
            problems.append("cópia")
    del names
    return fecha(g, gen, image, problems, notes, a)


def escala_aceita(g, gen, image, asked):
    """A escala que o usuário escolheu quando aceitou esta mesma imagem com pixel fino, para não perguntar de novo."""
    x = AC.aceito(g.p("ficha.json"), gen["id"], image, AC.FINO) if asked == "auto" else None
    return x.get("escala", asked) if x else asked


def fecha(g, gen, image, problems, notes, a):
    """O fim do check: um erro que o usuário ainda não aceitou para tudo e vira pergunta para ele."""
    gid, itens = gen["id"], gen["type"] == "itens"
    seguir = f"obj.py check --gen {gid} --extract" + (f" --escala {a.escala}" if a.escala != "auto" else "")
    refazer = f"obj.py check --gen {gid} --corrigir dá o pedido para a mesma conversa (o que só se vê no olho vai em --oque, --errado e --fazer)"
    if a.corrigir:
        abertos = [e for e in dict.fromkeys(problems + notes) if not AC.aceito(g.p("ficha.json"), gid, image, e)]
        return MC.corrige(a, folha_mc(next((x for x in g.load_plan()["gens"] if x["id"] == gid), gen), not itens and bool(g.anims()[gen["anim"]].get("item"))), abertos, P.REFAZ_FOLHA if itens else P.REFAZ, P.IGUAIS_FOLHA if itens else P.IGUAIS, lambda: tira(g, gen), g.raw(gid),
                          f"obj.py check --set <pasta> --gen {gid} --extract",
                          f"obj.py plan --set <pasta> --redo {gid}, e obj.py prompt --gen {gid} numa conversa nova", P.FIXO_FOLHA if itens else P.FIXO)
    return AC.fecha(g.p("ficha.json"), gid, image, problems, notes, a, refazer, seguir, g.sheet,
                    impede=("formato errado", "cópia") + (() if itens else ("caixa vazia",)),
                    explica={"caixa vazia": "a folha segue sem esse item"})


def folha_mc(gen, item=True):
    """A imagem como mesmo_chat.py fala dela."""
    itens, rows = gen["type"] == "itens", sorted({b["row"] for b in gen["boxes"]})
    return MC.Folha(gen["grid"], gen["aspect"], [sum(b["row"] == r for b in gen["boxes"]) for r in rows], "object" if itens else "frame",
                    "object sheet" if itens else "animation", igual="exactly as in Image 1" if item and not itens else "as the first request describes it")


def tira(g, gen):
    """Guarda a imagem de agora para a corrigida entrar no lugar dela."""
    plan = g.load_plan()
    limpo = next((x for x in plan["gens"] if x["id"] == gen["id"]), gen)
    n = AC.guarda(g.p("raw"), gen["id"], limpo)
    for k in ("extracted", "conferida"):
        limpo.pop(k, None)
    g.save_plan(plan)
    return f"a imagem de agora ficou guardada como {gen['id']}_tentativa{n}.png; volta com: obj.py volta --gen {gen['id']} --to {n}"


def default_colors(g, a):
    """16 cores para uma folha de objetos de cores bem diferentes misturam os tons: o ferro de um baú saiu com pontos verdes."""
    if getattr(a, "cores", None) is None:
        a.cores = 40 if g.sheet.get("quadro") else 16


def cmd_check_cmd(a):
    """check; com --extract, extrai na mesma hora se a conferência passar."""
    ok = cmd_check(a)
    if a.corrigir:
        return
    if ok:                                              # a parte seguinte da animação só sai depois desta
        g = Group(a.set)
        plan = g.load_plan()
        for x in plan["gens"]:
            if x["id"] == a.gen and x.get("partes", 1) > 1:
                x["conferida"] = True
                g.save_plan(plan)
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


def flame_edge(img, fringe):
    """A chama não tem contorno escuro: na borda dela, o vermelho que o fundo magenta deixou rosado ganha a cor viva mais
    parecida entre os vizinhos do mesmo quadro, em vez de virar um ponto escuro. Devolve (img, o que sobrou da franja, que é do suporte)."""
    x = img.astype(int)
    vivo = fringe & (x[..., 0] >= 180)
    rosa = vivo & (x[..., 2] > x[..., 0] * .25)
    ok = (x[..., 3] > 0) & (x[..., 0] >= 180) & ~rosa
    for r, c in zip(*np.nonzero(rosa)):
        perto = [(int(np.abs(x[r + i, c + j, :2] - x[r, c, :2]).sum()), r + i, c + j) for i in (-1, 0, 1) for j in (-1, 0, 1)
                 if 0 <= r + i < x.shape[0] and 0 <= c + j < x.shape[1] and ok[r + i, c + j]]
        if perto:
            img[r, c] = x[min(perto)[1:]]
        else:
            vivo[r, c] = False
    return img, fringe & ~vivo


def fiel(a):
    """As cores saem como o Gemini as desenhou (o padrão), e não trocadas pela mais próxima da paleta."""
    return not getattr(a, "sem_snap", False) and not getattr(a, "cores_da_paleta", False)


CORES_DO_GEMINI = "as que o Gemini desenhou; --cores-da-paleta troca cada uma pela mais próxima da paleta"


def finish(img, outline, pal, chama=False, como_veio=False):
    img = img.copy()
    if como_veio:                                       # as cores já são as que o site desenhou (snap.como_desenhado)
        img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
        img[img[..., 3] == 0] = 0
        return img, None
    fringe = purple_fringe(img)
    if chama:
        img, fringe = flame_edge(img, fringe)
    img[fringe] = outline
    img[..., 3] = np.where(img[..., 3] > 0, 255, 0)
    img[img[..., 3] == 0] = 0
    info = None
    if pal:
        img, info = PAL.snap(img, pal)
    return img, info


def resolve_palette(g, image, no_palette):
    if no_palette:
        return None, "nenhuma (--no-palette)"
    own, how = g.palette()
    if own:
        return own, how
    hexes, _ = PAL.build(image, AUTO_COLORS)
    project = (g.style or {}).get("palette_hex")
    if project:
        hexes, k = ES.merge_palette(hexes, project)
        return hexes, f"automática desta imagem ({len(hexes)} cores, {k} da paleta do projeto); trave com obj.py palette"
    return hexes, f"automática desta imagem ({len(hexes)} cores); trave com obj.py palette"


def place(content, w, h, anchor):
    ch, cw = content.shape[:2]
    W, H = max(w, cw), max(h, ch)
    canvas = np.zeros((H, W, 4), np.uint8)
    x = (W - cw) // 2
    y = H - ch if anchor == "chao" else (H - ch) // 2
    canvas[y:y + ch, x:x + cw] = content
    return canvas


def in_frame(imgs, q, anchor):
    """Os desenhos, inteiros e sem mudar de tamanho, em quadros do jogo de q x q (ou de quantos q precisar): no meio e apoiados
    na borda de baixo, ou centrados. Todos no mesmo lugar do quadro."""
    h, w = (max(i.shape[k] for i in imgs) for k in (0, 1))
    W, H = -(-w // q) * q, -(-h // q) * q
    return [place(i, W, H, anchor) for i in imgs]


def frame_items(g, ids, k=1):
    """Cada item extraído, também no quadro do jogo do grupo, em entrega/quadros_<lado>/. k: quantos pixels do desenho por pixel
    da ficha."""
    items = g.items()
    for iid in ids:
        src, q = g.p("items", f"{iid}.png"), g.quadro(items[iid])
        if not q or not os.path.exists(src):
            continue
        out = g.p("entrega", f"quadros_{q}", f"{iid}.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img = in_frame([rgba(src)], q * k, g.item_anchor(items[iid]))[0]
        Image.fromarray(img).save(out)
        big = img.shape[1] > q * k or img.shape[0] > q * k
        print(f"no quadro do jogo: {out} ({img.shape[1]}x{img.shape[0]})" + (f"   <- não cabe em {q}x{q}" if big else ""))


def preview(imgs, path, scale=None, gap=2):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scale = scale or max(2, 192 // max(max(i.shape[:2]) for i in imgs))
    H = max(i.shape[0] for i in imgs)
    W = sum(i.shape[1] for i in imgs) + gap * (len(imgs) + 1)
    canvas = Image.new("RGBA", (W, H + 2 * gap), (30, 30, 36, 255))
    x = gap
    for i in imgs:
        canvas.alpha_composite(Image.fromarray(i), (x, gap + H - i.shape[0]))
        x += i.shape[1] + gap
    canvas = canvas.resize((canvas.width * scale, canvas.height * scale), Image.NEAREST)
    canvas.save(path)
    return path


def save_gif(frames, path, ms, loop, scale):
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
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=ms, loop=0 if loop else 1, disposal=2, transparency=key, optimize=False)
    leak = 0
    for fr in ImageSequence.Iterator(Image.open(path)):
        x = np.asarray(fr.convert("RGBA")).astype(int)
        leak += int(((x[..., 3] > 0) & (x[..., 0] > 240) & (x[..., 1] < 20) & (x[..., 2] > 240)).sum())
    return leak


def save_round_trip(frames, path, ms, scale):
    """Os mesmos quadros, inteiros, na ida e de trás para a frente, com uma pausa em cada ponta."""
    n = len(frames)
    seq = list(range(n)) + list(range(n - 2, 0, -1))
    return save_gif([frames[i] for i in seq], path, [600] + [ms] * (n - 2) + [900] + [ms] * (n - 2), True, scale)


# ---------------------------------------------------------------- snapper (--snap)
def snap_items(g, gen, image, a, palette=None):
    """--snap: os quatro passos do Pixel Snapper (snap.py) na folha inteira, sem o fundo, e cada item recortado
    pela caixa dele. Devolve ({id: {img, n, cut, box}}, info, k), com k = quantos pixels do desenho cabem num
    pixel da folha (2 quando o site desenhou fino)."""
    import snap as SN
    src = rgba(image)
    steps = {} if getattr(a, "passos", False) else None
    own, _ = g.palette()
    if fiel(a) and own and palette is None:
        palette = PAL.from_hex(own)
    out, info = SN.snap(src, k=a.cores, dark=SN.DARK[a.escuros], steps=steps, outline=g.outline(), palette=palette, fiel=fiel(a))
    if own and not fiel(a):
        out, _ = PAL.snap(out, own)
    os.makedirs(g.p("out"), exist_ok=True)
    Image.fromarray(out).save(g.p("out", f"{gen['id']}_snap.png"))
    H, W = src.shape[:2]
    gw, gh = gen["grid"]
    bx, by = W / gw, H / gh
    cols, rows = info["cols"], info["rows"]
    k = max(1, round(bx / info["pixel"]))
    res = {}
    for b in gen["boxes"]:
        x0, y0, x1, y1 = L.slot(b, gen["grid"])
        c0, c1 = SN.cell_of(cols, x0 * bx), SN.cell_of(cols, x1 * bx - 1) + 1
        r0, r1 = SN.cell_of(rows, y0 * by), SN.cell_of(rows, y1 * by - 1) + 1
        sub = out[r0:r1, c0:c1]
        inbox = np.zeros(sub.shape[:2], bool)
        ic0, ic1 = SN.cell_of(cols, b["x"] * bx) - c0, SN.cell_of(cols, (b["x"] + b["w"]) * bx - 1) + 1 - c0
        ir0, ir1 = SN.cell_of(rows, b["y"] * by) - r0, SN.cell_of(rows, (b["y"] + b["h"]) * by - 1) + 1 - r0
        inbox[max(0, ir0 - 1):ir1 + 1, max(0, ic0 - 1):ic1 + 1] = True
        lab, sizes = G.components(sub[..., 3] > 0)
        keep = np.zeros_like(inbox)
        for i in range(1, len(sizes)):
            m = lab == i
            if (m & inbox).any() and sizes[i] >= 2:
                keep |= m
        n = int(keep.sum())
        cut = bool((x0 > 0 and keep[:, 0].any()) or (x1 < gw and keep[:, -1].any())
                   or (y0 > 0 and keep[0].any()) or (y1 < gh and keep[-1].any()))
        img = None
        if n:
            ys, xs = np.nonzero(keep)
            px = sub.copy()
            px[~keep] = 0
            img = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        res[b["id"]] = {"img": img, "n": n, "cut": cut, "box": b}
    if steps is not None:
        print("passos do snapper:", snap_steps(gen, steps, out, info, g.p("out", f"{gen['id']}_snap_passos.png"), bx, by))
    return res, info, k


def clean_for_extract(g, gen, image, k, a):
    """A imagem limpa pelo snapper (snap.clean_image) no mesmo tamanho, com a célula do snapper no pixel da grade
    que a extração vai ler (a da ficha, ou k vezes mais fina). Devolve o caminho dela em out/."""
    import snap as SN
    src = rgba(image)
    W = src.shape[1]
    own, _ = g.palette()
    cents = PAL.from_hex(own) if own else None
    os.makedirs(g.p("out"), exist_ok=True)
    base = os.path.splitext(os.path.basename(image))[0]
    path = g.p("out", f"{gen['id']}_limpa.png" if base == gen["id"] else f"{gen['id']}_limpa_{base}.png")
    partes = [g.p("out", f"{x['id']}_limpa.png") for x in g.load_plan()["gens"] if gen.get("anim") and x.get("anim") == gen["anim"] and x["id"] != gen["id"]]
    img, info = SN.clean_image(src, k=getattr(a, "cores", 16), palette=cents, dark=SN.DARK[getattr(a, "escuros", "nenhuma")],
                               outline=g.outline(), pixel=W / gen["grid"][0] / k, fiel=fiel(a), outra=SN.tons_guardados(*partes) if fiel(a) else None)
    if fiel(a):
        SN.guarda_tons(info["tons_do_desenho"], path)
    Image.fromarray(img).save(path)
    if SN.edge_note(info):
        print(SN.edge_note(info))
    print(f"snapper: imagem limpa no pixel da grade ({info['pixel']:.1f} px, {info['colors']} cores) -> {path};"
          " --sem-snap usa a imagem como veio")
    return path


def snap_steps(gen, st, out, info, path, bx, by):
    """Uma imagem com os quatro passos em volta do primeiro item: cores, perfis de borda, cortes e o resultado."""
    from PIL import ImageDraw
    b = gen["boxes"][0]
    x0, y0, x1, y1 = L.slot(b, gen["grid"])
    X0, Y0, X1, Y1 = int(x0 * bx), int(y0 * by), int(x1 * bx), int(y1 * by)
    z = max(2, 360 // max(X1 - X0, Y1 - Y0))
    bgc = (40, 40, 48, 255)

    def panel(arr):
        im = Image.fromarray(arr[Y0:Y1, X0:X1])
        base = Image.new("RGBA", im.size, bgc)
        base.alpha_composite(im)
        return base.resize((base.width * z, base.height * z), Image.NEAREST)

    p1 = panel(st["cores"])
    p2 = p1.copy()
    d = ImageDraw.Draw(p2)
    px, py = st["perfil_x"][X0:X1], st["perfil_y"][Y0:Y1]
    for i, v in enumerate(px):
        hgt = int(v / (px.max() or 1) * p2.height * 0.4)
        d.line([(i * z + z // 2, p2.height), (i * z + z // 2, p2.height - hgt)], fill=(170, 220, 190, 200))
    for i, v in enumerate(py):
        wid = int(v / (py.max() or 1) * p2.width * 0.4)
        d.line([(0, i * z + z // 2), (wid, i * z + z // 2)], fill=(170, 200, 230, 200))
    p3 = p1.copy()
    d = ImageDraw.Draw(p3)
    cols, rows = info["cols"], info["rows"]
    for c in cols:
        if X0 <= c <= X1:
            d.line([((c - X0) * z, 0), ((c - X0) * z, p3.height)], fill=(120, 230, 160, 255))
    for r in rows:
        if Y0 <= r <= Y1:
            d.line([(0, (r - Y0) * z), (p3.width, (r - Y0) * z)], fill=(120, 230, 160, 255))
    import snap as SN
    c0, c1 = SN.cell_of(cols, X0), SN.cell_of(cols, X1 - 1) + 1
    r0, r1 = SN.cell_of(rows, Y0), SN.cell_of(rows, Y1 - 1) + 1
    res = Image.fromarray(out[r0:r1, c0:c1])
    base = Image.new("RGBA", res.size, bgc)
    base.alpha_composite(res)
    p4 = base.resize(p1.size, Image.NEAREST)
    names = ["1. cores", "2. perfis de borda", "3. cortes", "4. reamostragem"]
    gap = 10
    sheet = Image.new("RGBA", (p1.width * 4 + gap * 5, p1.height + 30 + gap), (20, 20, 24, 255))
    d = ImageDraw.Draw(sheet)
    for i, (pn, nm) in enumerate(zip((p1, p2, p3, p4), names)):
        x = gap + i * (p1.width + gap)
        sheet.paste(pn, (x, 30))
        d.text((x, 8), nm, fill=(230, 230, 230, 255))
    sheet.save(path)
    return path


def stop_fine(g, gen, fino, asked, cmd="extract"):
    """Diz que a folha veio com pixel fino e para antes de gravar, a não ser que a escala tenha sido pedida ou que o grupo
    inteiro já esteja nesse pixel."""
    print(say_fine(fino))
    if asked == "1" or (not fino["itens"] and not gen.get("manequim") and (asked == "desenho" or keeps_fine(g, gen))):
        return
    print(fine_ways(gen, fino))
    raise SystemExit(f"{cmd.upper()}: NADA GRAVADO (pixel fino). Avise o usuário e pergunte qual dos jeitos ele quer")


def cmd_extract(a):
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    image = a.image or g.raw(gen["id"])
    if not os.path.exists(image):
        raise SystemExit(f"sem imagem: {image}")
    a.escala = escala_aceita(g, gen, image, a.escala)
    if gen.get("manequim"):
        extract_mannequins(g, gen, a)
        return
    default_colors(g, a)
    g.outline(image)                    # a cor do contorno sai da imagem do site, antes da limpeza
    asked = gen
    fino = fine_pixel(g, gen, image) if a.escala in ("auto", "desenho", "1") and not getattr(a, "snap", False) else None
    if fino:
        stop_fine(g, gen, fino, a.escala)
        if a.escala != "auto":
            AC.registra(g.p("ficha.json"), gen["id"], image, [AC.FINO], g.sheet, escala=a.escala)
    elif a.escala == "desenho":
        print("--escala desenho: esta folha não veio com pixel fino; sai como sempre")
    snapped = None
    auto_snap = False
    drawn = None                        # a grade do desenho, quando ela é mais fina que a da carta e dá para medir
    if fino and a.escala != "1":
        # uma folha extraída em pixel fino antes desta medida continua no snapper: os itens dela não mudam de tamanho
        if fino["grade"] and (gen.get("fina") or not (gen.get("extracted") and gen.get("escala", 1) > 1)):
            drawn = fino["grade"]
            gen = at_fine_grid(gen, drawn)
            print(f"  lendo a folha em {drawn[0]}x{drawn[1]}, 1 pixel do desenho por pixel do item")
        elif gen["type"] == "itens" and not getattr(a, "sem_snap", False):
            auto_snap = True
            print("  extraindo pelo snapper, no pixel que ele achar; --sem-snap lê a imagem como veio")
    elif not fino and a.escala in ("auto", "desenho") and not getattr(a, "snap", False):
        gen = at_drawn_grid(gen, image, say=True)
    lida = gen["grid"] if gen is not asked else None
    if getattr(a, "snap", False) or auto_snap:
        if gen["type"] != "itens":
            raise SystemExit("--snap é para folhas de itens; uma animação sai pelo extract normal")
        snapped, sinfo, k = snap_items(g, gen, image, a)
        print(f"snapper: pixel do desenho de {sinfo['pixel']:.1f} px, folha limpa de {sinfo['size'][0]}x{sinfo['size'][1]}"
              f" com {sinfo['colors']} cores ({g.p('out', gen['id'] + '_snap.png')}); prioridade para escuros: {a.escuros}")
        if k != 1:
            print(f"escala {k}: os itens saem {k}x maiores que a ficha")
    elif drawn:
        k = max(2, round(fino["pede"] / fino["px"]))
        print(f"escala {k}: no jogo, estes itens têm {num(fino['pede'] / fino['px'])}x mais pixels que os da ficha")
    else:
        k, fines = (2, {1: fino["pct"]}) if fino and a.escala != "1" else choose_scale(g, gen, image, "auto" if a.escala == "desenho" else a.escala)
        if k != 1:
            print(f"escala {k}: extraindo no pixel que o site desenhou ({fines[1]:.0f}% de detalhe mais fino que o pixel da folha);"
                  f" os itens saem {k}x maiores que a ficha")
        elif fines[1] > FINE_MAX or fino:
            print(f"escala 1: {fines[1]:.0f}% de detalhe mais fino que o pixel da folha vai borrar")
    plan = g.load_plan()
    other = {x["id"]: x.get("escala", 1) for x in plan["gens"] if x["id"] != gen["id"] and x.get("extracted")}
    diff = [i for i, e in other.items() if e != k]
    if diff:
        print(f"AVISO: {', '.join(diff)} foi extraída em outra escala; os itens do grupo ficam com tamanhos de pixel diferentes")
    for x in plan["gens"]:
        if x["id"] == gen["id"]:
            x["escala"], x["extracted"] = k, True
            x.pop("lida", None)
            x.pop("fina", None)
            if lida and (k == 1 or drawn):
                x["lida"] = lida
            if drawn:
                x["fina"] = True
            if snapped is not None:
                x["snap"] = True
            else:
                x.pop("snap", None)
            x["limpa"] = snapped is None and not getattr(a, "sem_snap", False)
            for iid, src in (x.pop("picked", None) or {}).items():
                print(f"AVISO: {iid} tinha vindo de {src}, por escolha do usuário, e volta a ser desta imagem; para repor: pick --item {iid} --from {src}")
    g.save_plan(plan)
    if snapped is not None:
        extract_snapped(g, gen, snapped, k, fiel(a))
        return
    if not getattr(a, "sem_snap", False):
        image = clean_for_extract(g, gen, image, 1 if drawn else k, a)
    gen = gen if drawn else scale_gen(gen, k)
    _, _, rs, _ = read_gen(g, gen, image)
    if gen.get("partes", 1) > 1:                        # uma animação sem manequim em metades: a tira sai quando as duas voltarem
        todas = sorted((x for x in g.load_plan()["gens"] if x.get("anim") == gen["anim"]), key=lambda x: x["inicio"])
        falta = [x["id"] for x in todas if x["id"] != asked["id"] and not os.path.exists(g.raw(x["id"]))]
        if falta:
            print(f"a animação sai quando todas as partes voltarem; falta {', '.join(falta)}")
            print("EXTRACT OK")
            return
        lidos = []
        for x in todas:
            if x["id"] == asked["id"]:
                lidos += rs
                continue
            y = scale_gen(at_drawn_grid(x, g.raw(x["id"])), k)
            im = g.raw(x["id"]) if getattr(a, "sem_snap", False) else clean_for_extract(g, y, g.raw(x["id"]), k, a)
            lidos += read_gen(g, y, im)[2]
        rs = lidos
    if fiel(a):
        pal, how = None, CORES_DO_GEMINI
    elif drawn and not g.palette()[0] and not getattr(a, "sem_snap", False):
        # como no pixel fino pelo snapper: a imagem limpa já tem poucas cores, e juntar mais mistura os tons de objetos diferentes
        pal, how = None, "as cores do snapper; trave com obj.py palette"
    else:
        pal, how = resolve_palette(g, image, a.no_palette)
    outline = g.outline()
    print(f"paleta: {how}")
    stats = []
    if gen["type"] == "itens":
        items = g.items()
        done = []
        os.makedirs(g.p("items"), exist_ok=True)
        for r in rs:
            b = r["box"]
            if not r["n"]:
                print(f"{b['id']}: VAZIO, pulado")
                continue
            img = place(content_image(r), b["w"], b["h"], g.item_anchor(items[b["id"]]))
            img, info = finish(img, outline, pal, como_veio=fiel(a))
            if info:
                stats.append(info)
            path = g.p("items", f"{b['id']}.png")
            Image.fromarray(img).save(path)
            ch, cw = img.shape[:2]
            grew = "" if (cw, ch) == (b["w"], b["h"]) else f"   <- MAIOR QUE A CAIXA ({b['w']}x{b['h']}): veja se é o desenho ou sobra"
            ficha = f" (ficha {items[b['id']]['w']}x{items[b['id']]['h']})" if k != 1 else ""
            print(f"{b['id']}: {cw}x{ch}{ficha}, {len(np.unique(img[img[..., 3] > 0][:, :3], axis=0))} cores -> {path}{grew}")
            done.append(img)
        frame_items(g, [b["id"] for b in gen["boxes"]], k)
        if done:
            print("prévia:", preview(done, g.p("out", f"{gen['id']}_preview.png")))
        if k != 1:
            print(f"no jogo: para ocuparem o mesmo espaço que os itens no tamanho da ficha, desenhe estes com escala 1/{k}")
    else:
        an = g.anims()[gen["anim"]]
        anchor = gen.get("anchor", "chao")
        if any(not r["n"] for r in rs):
            raise SystemExit("há quadro vazio, e sem ele a animação não monta: avise o usuário e pergunte se ele quer corrigir (obj.py check diz qual)")
        bases = anim_bases(rs, anchor)
        mx = float(np.median([x for x, _ in bases]))
        my = float(np.median([y for _, y in bases]))
        w, h = rs[0]["box"]["w"], rs[0]["box"]["h"]
        placed = []
        for k, (r, (bx, by)) in enumerate(zip(rs, bases), 1):
            dx, dy = round(mx - bx), round(my - by)
            if abs(dx) or abs(dy):
                print(f"quadro {k}: realinhado {dx:+d}, {dy:+d}")
            b = r["box"]
            sx, sy = r["slot"][0] - b["x"] + dx, r["slot"][1] - b["y"] + dy
            px = r["pixels"].copy()
            px[~r["mask"]] = 0
            placed.append((px, sx, sy))
        # área ocupada por todos os quadros, em coordenadas da caixa
        occ = [(sx + np.nonzero(px[..., 3])[1].min(), sy + np.nonzero(px[..., 3])[0].min(),
                sx + np.nonzero(px[..., 3])[1].max() + 1, sy + np.nonzero(px[..., 3])[0].max() + 1) for px, sx, sy in placed]
        x0 = min(0, min(o[0] for o in occ))
        y0 = min(0, min(o[1] for o in occ))
        x1 = max(w, max(o[2] for o in occ))
        y1 = max(h, max(o[3] for o in occ))
        FW, FH = x1 - x0, y1 - y0
        if (FW, FH) != (w, h):
            print(f"o desenho passa da caixa: quadro de {FW}x{FH} em vez de {w}x{h}")
        frames = []
        for px, sx, sy in placed:
            f = np.zeros((FH, FW, 4), np.uint8)
            ys, xs = np.nonzero(px[..., 3])
            f[ys + sy - y0, xs + sx - x0] = px[ys, xs]
            f, info = finish(f, outline, pal, como_veio=fiel(a))
            if info:
                stats.append(info)
            frames.append(f)
        os.makedirs(g.p("anims"), exist_ok=True)
        strip = np.concatenate(frames, 1)
        sp = g.p("anims", f"{an['id']}.png")
        Image.fromarray(strip).save(sp)
        ms, loop = g.anim_ms(an), g.anim_loop(an)
        scale = max(2, 256 // max(FW, FH))
        gp = g.p("anims", f"{an['id']}.gif")
        leak = save_gif(frames, gp, ms, loop, scale)
        meta = {"image": os.path.basename(sp), "frameWidth": FW, "frameHeight": FH, "frames": len(frames),
                "frameDurationMs": ms, "loop": loop, "anchor": anchor}
        json.dump(meta, open(g.p("anims", f"{an['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"tira: {sp} ({len(frames)} quadros de {FW}x{FH}, {ms} ms, {'repete' if loop else 'uma vez'})")
        print(f"gif: {gp} (magenta visível: {leak})")
        print("prévia:", preview(frames, g.p("out", f"{gen['id']}_preview.png")))
    if stats:
        far = max(s["far_pct"] for s in stats)
        print(f"PALETA: até {max(s['before'] for s in stats)} cores por desenho viraram até {max(s['after'] for s in stats)}"
              + (f"   <- até {far}% dos pixels têm cor longe da paleta: veja se a cor do objeto mudou" if far > PAL.FAR_WARN_PCT else ""))
    print("EXTRACT OK")


ANIM_COLORS = 48


def anim_palette(px):
    """Até 48 cores tiradas dos 8 quadros juntos: o site varia o tom de um pixel ou outro entre os quadros, e a mesma tabela
    para todos evita que a parte parada pisque."""
    import snap as SN
    return ["#%02X%02X%02X" % tuple(int(v) for v in c) for c in np.unique(SN.kmeans_palette(px[None], ANIM_COLORS), axis=0)]


def sem_pisca(brutos, frames, tol=20):
    """A parte parada não pisca: um pixel que veio do site com quase a mesma cor em quadros seguidos ganha neles a mesma cor da paleta, a que mais
    saiu. Só a escolha da cor muda; nenhum desenho passa de um quadro para outro. Devolve quantos pixels acertou."""
    b, f = np.stack(brutos).astype(int), np.stack(frames)
    cheio, certos = (b[..., 3] > 0) & (f[..., 3] > 0), 0
    liga = cheio[1:] & cheio[:-1] & (np.abs(b[1:, ..., :3] - b[:-1, ..., :3]).max(-1) <= tol)
    muda = liga & (f[1:] != f[:-1]).any(-1)
    for y, x in zip(*np.nonzero(muda.any(0))):
        k = 0
        while k < len(f):
            k1 = k + 1
            while k1 < len(f) and liga[k1 - 1, y, x]:
                k1 += 1
            cs, qt = np.unique(f[k:k1, y, x], axis=0, return_counts=True)
            if len(cs) > 1:
                certos += int(k1 - k - qt.max())
                f[k:k1, y, x] = cs[qt.argmax()]
            k = k1
    for k in range(len(f)):
        frames[k][:] = f[k]
    return certos


def extract_mannequins(g, gen, a):
    """A animação com manequim: recorta os 8 quadros (de uma imagem ou das partes), alinha os quadros inteiros pela base e grava a
    tira, os GIFs e o JSON. Nenhum pixel passa de um quadro para outro."""
    an = g.anims()[gen["anim"]]
    parts = sorted((x for x in g.load_plan()["gens"] if x.get("anim") == gen["anim"] and x.get("manequim")), key=lambda x: x["inicio"])
    images = {x["id"]: a.image if a.image and x["id"] == gen["id"] else g.raw(x["id"]) for x in parts}
    gone = [i for i, p in images.items() if not os.path.exists(p)]
    if gone:
        print(f"a animação sai quando todas as partes voltarem; falta {', '.join(gone)}")
        return
    first = images[parts[0]["id"]]
    own, how = (None, None) if a.no_palette else g.palette()
    import snap as SN
    tons = None
    anchor = gen["anchor"]
    cells, bases = [], []
    for x in parts:
        fino = fine_pixel(g, x, images[x["id"]]) if a.escala in ("auto", "desenho", "1") else None
        if fino:
            escala = escala_aceita(g, x, images[x["id"]], a.escala)
            stop_fine(g, x, fino, escala)
            if escala == "1":
                AC.registra(g.p("ficha.json"), x["id"], images[x["id"]], [AC.FINO], g.sheet, escala="1")
    parts = [at_drawn_grid(x, images[x["id"]], say=True) if a.escala in ("auto", "desenho") else x for x in parts]
    if len({tuple(x["grid"]) for x in parts}) > 1:
        raise SystemExit("as partes voltaram com pixels de tamanhos diferentes, e os quadros não combinam: avise o usuário e pergunte se ele quer refazer a que a linha GRADE aponta")
    for x in parts:
        rs = read_gen(g, x, images[x["id"]])[2]
        if any(not r["n"] for r in rs):
            raise SystemExit(f"há quadro vazio em {x['id']}, e sem ele a animação não monta: avise o usuário e pergunte se ele quer corrigir (obj.py check diz qual)")
        if fiel(a):                                     # as cores que o site desenhou, as mesmas em todas as partes
            fig = np.zeros((x["grid"][1], x["grid"][0]), bool)
            for r in rs:
                sx, sy = r["slot"][:2]
                fig[sy:sy + r["mask"].shape[0], sx:sx + r["mask"].shape[1]] |= r["mask"]
            cor, usados = SN.cores_na_grade(rgba(images[x["id"]]), fig, PAL.from_hex(own) if own else None, tons)
            tons = usados if tons is None else np.concatenate([tons, usados])
            src = rgba(images[x["id"]])
            print(SN.nota_cores(SN.confere_cores(np.dstack([cor, np.where(fig, 255, 0).astype(np.uint8)]), src,
                                                 *(np.linspace(0, src.shape[1 - k], x["grid"][k] + 1) for k in (0, 1)))))
        for r, (bx, by) in zip(rs, anim_bases(rs, anchor)):
            px = r["pixels"].copy()
            if fiel(a):
                sx, sy = r["slot"][:2]
                px[..., :3] = cor[sy:sy + px.shape[0], sx:sx + px.shape[1]]
            px[~r["mask"]] = 0
            cells.append(px)
            bases.append((bx + r["box"]["x"] - r["slot"][0], by + r["box"]["y"] - r["slot"][1]))
    mx, my = float(np.median([x for x, _ in bases])), float(np.median([y for _, y in bases]))
    moved, occ = [], []
    for k, (px, (bx, by)) in enumerate(zip(cells, bases), 1):
        dx, dy = round(mx - bx), round(my - by)
        if dx or dy:
            print(f"quadro {k}: realinhado {dx:+d}, {dy:+d}")
        ys, xs = np.nonzero(px[..., 3])
        moved.append((px[ys, xs], ys + dy, xs + dx))
        occ.append((xs.min() + dx, ys.min() + dy, xs.max() + dx, ys.max() + dy))
    x0, y0, x1, y1 = (f(v) for f, v in zip((min, min, max, max), zip(*occ)))
    side = max(mx - x0, x1 - mx)                    # o quadro fica centrado na base, para o jogo não precisar de ajuste
    x0, x1 = int(math.floor(mx - side + .5)), int(math.ceil(mx + side - .5))
    if anchor == "centro":
        up = max(my - y0, y1 - my)
        y0, y1 = int(math.floor(my - up + .5)), int(math.ceil(my + up - .5))
    FW, FH = int(x1 - x0 + 1), int(y1 - y0 + 1)
    if not own and not a.no_palette and not fiel(a):    # as cores do próprio desenho, as mesmas nos 8 quadros
        own, how = anim_palette(np.concatenate([c for c, _, _ in moved])), "do próprio desenho; trave com obj.py palette"
    print(f"cores: {CORES_DO_GEMINI} ({len(tons)} tons)" if fiel(a) else "paleta: " + (f"{len(own)} cores {how}" if own else "nenhuma (--no-palette)"))
    # o arroxeado da borda vira a cor mais escura do desenho; o miolo fica como o site o desenhou
    outline = ES.outline_rgba(g.style, (0, 0, 0, 255) if g.view == "side2" else OUTLINE, own)
    frames, stats, brutos = [], [], []
    for col, ys, xs in moved:
        f = np.zeros((FH, FW, 4), np.uint8)
        f[ys - y0, xs - x0] = col
        brutos.append(f.copy())
        f, info = finish(f, outline, own, chama=an.get("template") == "fogo", como_veio=fiel(a))
        if info:
            stats.append(info)
        frames.append(f)
    if own or fiel(a):
        certos = sem_pisca(brutos, frames, 10 if fiel(a) else 20)      # com as cores do desenho, só junta tons que o olho não separa
        if certos:
            print(f"cores: {certos} pixels da parte parada ficaram com a mesma cor nos quadros em que o site os desenhou iguais")
    os.makedirs(g.p("anims"), exist_ok=True)
    sp = g.p("anims", f"{an['id']}.png")
    Image.fromarray(np.concatenate(frames, 1)).save(sp)
    ms, loop, scale = g.anim_ms(an, gen), g.anim_loop(an, gen), max(2, 256 // max(FW, FH))
    gp = g.p("anims", f"{an['id']}.gif")
    leak = save_gif(frames, gp, ms, loop, scale)
    json.dump({"image": os.path.basename(sp), "frameWidth": FW, "frameHeight": FH, "frames": len(frames), "frameDurationMs": ms,
               "loop": loop, "anchor": anchor}, open(g.p("anims", f"{an['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"tira: {sp} ({len(frames)} quadros de {FW}x{FH}, {ms} ms, {'repete' if loop else 'uma vez'})")
    print(f"gif: {gp} (magenta visível: {leak})")
    if not loop:
        back = g.p("anims", f"{an['id']}_ida_e_volta.gif")
        print(f"gif de ida e volta: {back} (magenta visível: {save_round_trip(frames, back, ms, scale)})")
    q = g.quadro(an)
    if q:
        framed = in_frame(frames, q, anchor)
        fp = g.p("entrega", f"quadros_{q}", f"{an['id']}.png")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        Image.fromarray(np.concatenate(framed, 1)).save(fp)
        QH, QW = framed[0].shape[:2]
        json.dump({"image": os.path.basename(fp), "frameWidth": QW, "frameHeight": QH, "frames": len(framed), "frameDurationMs": ms,
                   "loop": loop, "anchor": anchor}, open(fp[:-4] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        sc = max(2, 256 // max(QW, QH))
        (save_gif(framed, fp[:-4] + ".gif", ms, True, sc) if loop else save_round_trip(framed, fp[:-4] + ".gif", ms, sc))
        print(f"no quadro do jogo: {fp} ({len(framed)} quadros de {QW}x{QH}), com o GIF e o JSON ao lado"
              + ("" if (QW, QH) == (q, q) else f"   <- não cabe em {q}x{q}: o quadro ocupa {QW // q}x{QH // q}"))
    print("prévia:", preview(frames, g.p("out", f"{an['id']}_preview.png")))
    if stats:
        far = max(s["far_pct"] for s in stats)
        print(f"PALETA: até {max(s['before'] for s in stats)} cores por quadro viraram até {max(s['after'] for s in stats)}"
              + (f"   <- até {far}% dos pixels têm cor longe da paleta: compare com a folha" if far > PAL.FAR_WARN_PCT else ""))
    plan = g.load_plan()
    for x in plan["gens"]:
        if x["id"] in images:
            x["extracted"] = True
    g.save_plan(plan)
    print("EXTRACT OK")


# ---------------------------------------------------------------- pick
def resolve_attempt(g, gid, src):
    """--from: um caminho, o número da tentativa (2), ou o nome de um arquivo em raw/ (f1_tentativa2, atual)."""
    if os.path.exists(src):
        return src
    names = [f"{gid}_tentativa{src}.png"] if src.isdigit() else []
    if src in ("atual", "current"):
        names.append(f"{gid}.png")
    names += [src, f"{src}.png", f"{gid}_{src}.png"]
    for n in names:
        fp = g.p("raw", n)
        if os.path.exists(fp):
            return fp
    have = attempts(g, gid)
    raise SystemExit(f"não achei a imagem {src}. Em raw/ há: " + (", ".join(have) if have else "nada desta geração"))


def box_problem(r):
    b = r["box"]
    if r["n"] < 0.05 * b["w"] * b["h"]:
        return "VAZIO"
    if r["grey"] > 0.25:
        return "CAIXA CINZA: o site deixou a caixa da carta no desenho"
    if r["cut"] or r["outside"] > 0.10 * r["n"]:
        return "SAIU DA CAIXA"
    return None


def cmd_pick(a):
    """Troca só alguns itens de uma folha pelos de outra tentativa da mesma folha; os outros itens ficam como estão."""
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    if gen["type"] != "itens":
        raise SystemExit("pick é para folhas de itens; uma animação sai inteira de uma imagem só")
    names = [b["id"] for b in gen["boxes"]]
    if not a.from_:
        have = attempts(g, gen["id"])
        print(f"imagens de {gen['id']} em raw/: " + (", ".join(have) if have else "nenhuma"))
        picked = gen.get("picked") or {}
        for iid in names:
            src = picked.get(iid)
            print(f"  {iid}: " + (f"veio de {src}" if src else ("da imagem extraída" if os.path.exists(g.p("items", f"{iid}.png")) else "não extraído")))
        print(f"para trocar, com o sim do usuário: pick --gen {gen['id']} --item <id> --from <número da tentativa ou arquivo>")
        return
    want = a.item or []
    bad = [i for i in want if i not in names]
    if bad or not want:
        raise SystemExit(f"diga --item com itens desta folha: {', '.join(names)}" + (f" (não são dela: {', '.join(bad)})" if bad else ""))
    image = resolve_attempt(g, gen["id"], a.from_)
    default_colors(g, a)
    g.outline(g.raw(gen["id"]) if os.path.exists(g.raw(gen["id"])) else image)
    plan = g.load_plan()
    pgen = next(x for x in plan["gens"] if x["id"] == gen["id"])
    fino = fine_pixel(g, gen, image) if a.escala in ("auto", "desenho", "1") and not a.snap else None
    if fino and fino["itens"]:          # só importam os itens pedidos
        fino["itens"] = [x for x in fino["itens"] if x[0] in want]
        fino = fino if fino["itens"] else None
    fina = None                         # a grade fina em que os outros itens da folha foram lidos
    if fino:
        if pgen.get("extracted") and pgen.get("escala", 1) == 1 and a.escala != "1":
            print(say_fine(fino))
            raise SystemExit("PICK: nada trocado. Os outros itens da folha estão no tamanho da ficha, e deste jeito o item sairia borrado: "
                             "escolha outra tentativa ou pergunte ao usuário: gerar de novo, ou o item borrado com --escala 1")
        stop_fine(g, gen, fino, a.escala, "pick")
        if fino["grade"] and a.escala != "1" and (pgen.get("fina") or not pgen.get("extracted")):
            fina = fino["grade"]
    if pgen.get("fina") and a.escala == "auto" and not a.snap and (not fina or list(fina) != list(pgen["lida"])):
        print(f"AVISO: esta imagem não foi desenhada na grade {pgen['lida'][0]}x{pgen['lida'][1]} dos outros itens da folha; o item sai com outro tamanho")
    if a.escala == "auto" and not a.snap and not fina and not pgen.get("fina") and not pgen.get("snap") and (pgen.get("lida") or not pgen.get("extracted")):
        gen = at_drawn_grid(gen, image, say=True)
        if pgen.get("lida") and gen["grid"] != pgen["lida"]:
            print(f"AVISO: esta imagem foi desenhada na grade {gen['grid'][0]}x{gen['grid'][1]}, e os outros itens da folha na "
                  f"{pgen['lida'][0]}x{pgen['lida'][1]}; o item sai com outro tamanho")
        elif not pgen.get("extracted") and gen["grid"] != pgen["grid"]:
            pgen["lida"] = gen["grid"]
    use_snap = a.snap or (pgen.get("snap") and not a.sem_snap)
    if not use_snap and not pgen.get("extracted") and not a.sem_snap and a.escala != "1":
        use_snap = bool(fino) and not fina      # pixel fino sem uma grade medida: snapper, como no extract
    if use_snap:
        import snap as SN
        main_img = g.raw(gen["id"])
        cents = None
        if os.path.exists(main_img) and os.path.abspath(main_img) != os.path.abspath(image):
            # as cores da imagem atual da folha, para o item trocado combinar com os outros
            cents = SN.kmeans_palette(SN.remove_background(rgba(main_img), g.outline()), a.cores)
        snapped, sinfo, k = snap_items(g, gen, image, a, palette=cents)
        if pgen.get("extracted") and pgen.get("escala", 1) != k:
            print(f"AVISO: nesta imagem o snapper achou escala {k}, e os outros itens da folha saíram em escala {pgen.get('escala', 1)}")
        print(f"de {os.path.basename(image)}, pelo snapper (pixel de {sinfo['pixel']:.1f} px), escala {k}")
        bad = [i for i in want if not snapped[i]["n"]]
        for i in bad:
            print(f"{i}: VAZIO   <- nesta imagem o item não serve; escolha outra tentativa")
        if bad:
            print("PICK: nada trocado")
            return
        items = g.items()
        os.makedirs(g.p("items"), exist_ok=True)
        picked = pgen.setdefault("picked", {})
        for i in want:
            save_snapped_item(g, items[i], snapped[i], k, g.outline(), fiel(a))
            if os.path.abspath(image) == os.path.abspath(g.raw(gen["id"])):
                picked.pop(i, None)
            else:
                picked[i] = os.path.basename(image)
        if not picked:
            pgen.pop("picked")
        if not pgen.get("extracted"):
            pgen["escala"], pgen["extracted"], pgen["snap"] = k, True, True
        g.save_plan(plan)
        frame_items(g, want, k)
        done = [rgba(g.p("items", f"{i}.png")) for i in names if os.path.exists(g.p("items", f"{i}.png"))]
        print("prévia da folha:", preview(done, g.p("out", f"{gen['id']}_preview.png")))
        print("PICK OK")
        return
    if fina:
        k = max(2, round(fino["pede"] / fino["px"]))
        gen = at_fine_grid(gen, fina)
    elif a.escala not in ("auto", "desenho"):
        k = int(a.escala)
    elif pgen.get("extracted"):
        k = pgen.get("escala", 1)
        auto, _ = choose_scale(g, gen, image, "auto")
        if auto != k:
            print(f"AVISO: esta imagem pediria escala {auto}, mas os outros itens da folha saíram em escala {k}; usando {k}"
                  f" para o pixel ficar igual (force com --escala)")
    else:
        k = 2 if fino else choose_scale(g, gen, image, "auto")[0]
    print(f"de {os.path.basename(image)}, escala {k}" + (f" (itens {k}x maiores que a ficha)" if k != 1 else ""))
    src_image = image
    if not a.sem_snap:
        image = clean_for_extract(g, gen, image, 1 if fina else k, a)
    sg = gen if fina else scale_gen(gen, k)
    _, _, rs, _ = read_gen(g, sg, image)
    rs = {r["box"]["id"]: r for r in rs}
    probs = {i: box_problem(rs[i]) for i in want}
    for i, pr in probs.items():
        if pr:
            print(f"{i}: {pr}   <- nesta imagem o item não serve; escolha outra tentativa")
    if any(probs.values()):
        print("PICK: nada trocado")
        return
    main_img = g.raw(gen["id"]) if os.path.exists(g.raw(gen["id"])) else image
    if fiel(a):
        pal, how = None, CORES_DO_GEMINI
    elif fina and not g.palette()[0] and not a.sem_snap:
        pal, how = None, "as cores do snapper; trave com obj.py palette"
    else:
        pal, how = resolve_palette(g, main_img, a.no_palette)
    print(f"paleta: {how}" + (f" (a de {os.path.basename(main_img)}, para combinar com os outros itens)" if "automática" in how else ""))
    items = g.items()
    outline = g.outline()
    os.makedirs(g.p("items"), exist_ok=True)
    picked = pgen.setdefault("picked", {})
    for i in want:
        r, b = rs[i], rs[i]["box"]
        img = place(content_image(r), b["w"], b["h"], g.item_anchor(items[i]))
        img, _ = finish(img, outline, pal, como_veio=fiel(a))
        path = g.p("items", f"{i}.png")
        Image.fromarray(img).save(path)
        ch, cw = img.shape[:2]
        ficha = f" (ficha {items[i]['w']}x{items[i]['h']})" if k != 1 else ""
        print(f"{i}: {cw}x{ch}{ficha}, {len(np.unique(img[img[..., 3] > 0][:, :3], axis=0))} cores -> {path}")
        if os.path.abspath(src_image) == os.path.abspath(g.raw(gen["id"])):
            picked.pop(i, None)
        else:
            picked[i] = os.path.basename(src_image)
    if not picked:
        pgen.pop("picked")
    if not pgen.get("extracted"):
        pgen["escala"], pgen["extracted"] = k, True
        if fina:
            pgen["lida"], pgen["fina"] = list(fina), True
    g.save_plan(plan)
    frame_items(g, want, k)
    done = [rgba(g.p("items", f"{i}.png")) for i in names if os.path.exists(g.p("items", f"{i}.png"))]
    print("prévia da folha:", preview(done, g.p("out", f"{gen['id']}_preview.png")))
    print("PICK OK")


def cmd_volta(a):
    """A imagem de antes de uma correção volta a ser a atual; a de agora fica guardada no lugar dela."""
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    r = AC.troca(g.p("raw"), gen["id"], a.to, gen)
    if not r:
        return
    if r[1]:
        plan = g.load_plan()
        plan["gens"] = [r[1] if x["id"] == gen["id"] else x for x in plan["gens"]]
        g.save_plan(plan)
    print(f"VOLTA OK: agora obj.py check --gen {gen['id']} --extract monta tudo com ela")


def save_snapped_item(g, it, r, k, outline, como_veio=False):
    b = r["box"]
    img = place(r["img"], b["w"] * k, b["h"] * k, g.item_anchor(it))
    img, _ = finish(img, outline, None, como_veio=como_veio)
    path = g.p("items", f"{b['id']}.png")
    Image.fromarray(img).save(path)
    ch, cw = img.shape[:2]
    grew = "" if (cw, ch) == (b["w"] * k, b["h"] * k) else f"   <- MAIOR QUE A CAIXA ({b['w'] * k}x{b['h'] * k}): veja se é o desenho ou sobra"
    ficha = f" (ficha {b['w']}x{b['h']})" if k != 1 else ""
    print(f"{b['id']}: {cw}x{ch}{ficha}, {len(np.unique(img[img[..., 3] > 0][:, :3], axis=0))} cores -> {path}{grew}")
    return img


def extract_snapped(g, gen, snapped, k, como_veio=False):
    items = g.items()
    outline = g.outline()
    own, _ = g.palette()
    print("paleta: " + ("a da ficha" if own else "as cores do snapper; trave com obj.py palette"))
    os.makedirs(g.p("items"), exist_ok=True)
    done = []
    for b in gen["boxes"]:
        r = snapped[b["id"]]
        if not r["n"]:
            print(f"{b['id']}: VAZIO, pulado")
            continue
        if r["cut"]:
            print(f"{b['id']}: o desenho encosta na borda da área da caixa e pode ter sido cortado")
        done.append(save_snapped_item(g, items[b["id"]], r, k, outline, como_veio))
    frame_items(g, [b["id"] for b in gen["boxes"]], k)
    if done:
        print("prévia:", preview(done, g.p("out", f"{gen['id']}_preview.png")))
    if k != 1:
        print(f"no jogo: para ocuparem o mesmo espaço que os itens no tamanho da ficha, desenhe estes com escala 1/{k}")
    print("EXTRACT OK")


# ---------------------------------------------------------------- palette / status
def cmd_palette(a):
    g = Group(a.set)
    gen = get_gen(g, a.gen)
    src = a.image or g.raw(gen["id"])
    if not os.path.exists(src):
        raise SystemExit(f"sem imagem: {src}")
    hexes, used = PAL.build(src, a.colors)
    old = g.sheet.get("palette_hex") or []
    if a.add and old:
        merged, _ = ES.merge_palette(hexes, old, tol=PAL.MERGE_DIST + 4)
        new = [h for h in merged if h not in old]
        hexes = old + new
        print(f"{len(new)} cores novas somadas às {len(old)} da ficha")
    project = (g.style or {}).get("palette_hex") or []
    if project and not a.own:
        hexes, k = ES.merge_palette(hexes, project)
        print(f"{k} das {len(hexes)} cores são da paleta do projeto")
    fp = g.p("ficha.json")
    sheet = json.load(open(fp, encoding="utf-8"))
    sheet["palette_hex"] = hexes
    json.dump(sheet, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sw = g.p("out", "palette.png")
    os.makedirs(os.path.dirname(sw), exist_ok=True)
    PAL.swatch(hexes, sw)
    print(f"{len(hexes)} cores (de {used} px lisos de {os.path.basename(src)}):")
    print(" ".join(hexes))
    if old and not a.add:
        print("a paleta anterior foi trocada: refaça o extract das gerações já extraídas")
    print("amostra:", sw)


def cmd_status(a):
    g = Group(a.set)
    print("estilo do projeto:", g.style["_path"] if g.style else "nenhum")
    print("paleta:", f"{len(g.sheet['palette_hex'])} cores" if g.sheet.get("palette_hex") else "falta (obj.py palette depois da primeira folha aprovada)")
    plan = update_plan(g, quiet=True)
    for gen in plan["gens"]:
        raw = "imagem ok" if os.path.exists(g.raw(gen["id"])) else "imagem falta"
        if gen["type"] == "itens":
            got = sum(os.path.exists(g.p("items", f"{b['id']}.png")) for b in gen["boxes"])
            print(f"{gen['id']}: {raw}, {got} de {len(gen['boxes'])} itens extraídos ({', '.join(b['id'] for b in gen['boxes'])})")
            for iid, src in (gen.get("picked") or {}).items():
                print(f"  {iid} veio de {src}")
            if gen.get("extracted"):
                print("  folha final: " + ("aprovada" if gen.get("aprovada") else "falta o sim do usuário (obj.py approve)"))
        else:
            ok = os.path.exists(g.p("anims", f"{gen['anim']}.png"))
            if gen.get("manequim"):
                n = len(gen["boxes"])
                print(f"{gen['id']}: {raw}, tira {'ok' if ok else 'falta'} (animação com manequim, quadros {gen['inicio'] + 1} a {gen['inicio'] + n})")
                continue
            print(f"{gen['id']}: {raw}, tira {'ok' if ok else 'falta'} (animação, quadros {gen.get('inicio', 0) + 1} a {gen.get('inicio', 0) + len(gen['boxes'])})")
    AC.mostra(g.p("ficha.json"))


def snap_args(p):
    p.add_argument("--snap", action="store_true",
                   help="folhas de itens: recorta cada item da folha limpa pelo snapper, no pixel que ele achou; já é o"
                        " padrão numa folha de pixel fino sem grade regular (nos outros casos o snapper limpa a imagem na grade da leitura)")
    p.add_argument("--cores", type=int, help="quantas cores o snapper usa (padrão 16, como o Pixel Snapper, ou 40 num grupo com tamanho)")
    p.add_argument("--escuros", choices=["nenhuma", "media", "forte"], default="nenhuma",
                   help="prioridade para pixels escuros no voto do snapper (padrão nenhuma: o contorno fica como o site"
                        " desenhou, escolha do usuário em 21/12; media ou forte engrossam o contorno)")
    p.add_argument("--passos", action="store_true", help="com --snap: grava out/<gen>_snap_passos.png com os quatro passos")
    p.add_argument("--sem-snap", action="store_true",
                   help="extração antiga: lê a imagem como veio, sem o snapper")
    p.add_argument("--cores-da-paleta", action="store_true",
                   help="troca cada cor do desenho pela mais próxima da paleta travada (só se o usuário pedir; o padrão mantém as cores do Gemini)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, gen=False):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        if name != "templates":
            p.add_argument("--set", required=True, help="pasta do grupo de objetos, com ficha.json")
        if gen:
            p.add_argument("--gen", required=True, help="f1, f2... (folhas de objetos) ou o id de uma animação (veja plan)")
        return p

    sub.add_parser("doctor", help="confere Python, pillow, numpy e as imagens de acabamento; primeiro passo numa sessão nova")
    ES.add_command(sub, ES.cmd_style)
    p = add("new", cmd_new)
    p.add_argument("--kind", choices=KINDS, default="objeto", help="objeto (no mundo, na vista do jogo) ou icone (inventário)")
    p.add_argument("--view", choices=VIEWS, help="padrão: a do estilo do projeto")
    p.add_argument("--size", type=int, choices=sorted(L.POR_LADO), help="o tamanho do jogo, o mesmo do personagem: o quadro de cada PNG final")
    p.add_argument("--arch", help="o mesmo tamanho pelo nome do formato dos personagens (padrão: o do estilo)")
    add("templates", cmd_templates)
    p = sub.add_parser("sizes", help="a medida comum de cada objeto em cada tamanho")
    p.set_defaults(fn=cmd_sizes)
    p.add_argument("--size", type=int, choices=sorted(L.POR_LADO))
    p = sub.add_parser("mannequin", help="só os manequins de um modelo, para ver o movimento (não precisa de grupo)")
    p.set_defaults(fn=cmd_mannequin)
    p.add_argument("--template", required=True, choices=sorted(M.FAZ))
    p.add_argument("--size", required=True, help="LARGURAxALTURA do objeto parado, em pixels do desenho")
    p.add_argument("--out", required=True, help="pasta de saída")
    p = add("plan", cmd_plan)
    p.add_argument("--redo", action="append", help="refaz esta geração mesmo já gerada (a imagem vira <id>_tentativa<N>.png)")
    p.add_argument("--plain", action="store_true", help="caixas lisas, sem o xadrez (se o site desenhar o xadrez)")
    p.add_argument("--checker", action="store_true", help="volta às caixas com xadrez")
    p = add("prompt", cmd_prompt, gen=True)
    p.add_argument("--imagem1", choices=["folha", "recorte"],
                   help="na animação de um item: o recorte dele na folha aprovada (padrão), ou a folha de objetos inteira")
    p = add("movimento", cmd_movimento)
    p.add_argument("--anim", required=True, help="o id da animação na ficha")
    p.add_argument("--aprovado", action="store_true", help="o usuário já viu o GIF dos manequins e disse sim: libera a geração")
    p = add("volta", cmd_volta, gen=True)
    p.add_argument("--to", type=int, help="o número da imagem guardada; sem --to, lista")
    p = add("approve", cmd_approve, gen=True)
    p.add_argument("--aprovada", action="store_true", help="o usuário já viu a folha pronta e disse sim: libera a animação")
    p = add("check", cmd_check_cmd, gen=True)
    p.add_argument("--image", help="padrão: raw/<gen>.png")
    p.add_argument("--extract", action="store_true", help="se a conferência passar, já extrai os itens ou a animação")
    AC.opcao(p)
    MC.opcoes(p)
    p.add_argument("--no-palette", action="store_true", help="com --extract: não leva as cores à paleta")
    p.add_argument("--escala", choices=ESCALAS, default="auto",
                   help="grade da extração: auto (a da folha; para se o site desenhou com pixel mais fino), desenho (o pixel do"
                        " desenho: itens maiores que a ficha), 1 (força a da folha, com borrão), 2 ou 3 (vezes mais fina)")
    snap_args(p)
    p = add("extract", cmd_extract, gen=True)
    p.add_argument("--image", help="padrão: raw/<gen>.png")
    p.add_argument("--no-palette", action="store_true")
    p.add_argument("--escala", choices=ESCALAS, default="auto",
                   help="grade da extração: auto (a da folha; para se o site desenhou com pixel mais fino), desenho (o pixel do"
                        " desenho: itens maiores que a ficha), 1 (força a da folha, com borrão), 2 ou 3 (vezes mais fina)")
    snap_args(p)
    p = add("pick", cmd_pick, gen=True)
    p.add_argument("--item", action="append", help="o item a trocar (repita para mais de um)")
    p.add_argument("--from", dest="from_", help="a tentativa: número (2), arquivo em raw/ ou caminho; sem --from, lista as imagens")
    p.add_argument("--no-palette", action="store_true")
    p.add_argument("--escala", choices=ESCALAS, default="auto",
                   help="padrão: a mesma escala dos itens já extraídos desta folha")
    snap_args(p)
    p = add("palette", cmd_palette, gen=True)
    p.add_argument("--image"); p.add_argument("--colors", type=int, default=AUTO_COLORS)
    p.add_argument("--add", action="store_true", help="soma as cores desta folha às da ficha")
    p.add_argument("--own", action="store_true", help="não junta com a paleta do projeto")
    add("status", cmd_status)
    # "style" não leva --set: procura a partir de --from
    sub.choices["style"].set_defaults(fn=ES.cmd_style)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
