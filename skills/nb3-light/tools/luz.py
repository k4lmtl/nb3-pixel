"""Ferramentas da skill nb3-light: o mapa de volume (normal map) de uma folha pronta, para a luz do jogo dar volume ao desenho.

    python luz.py doctor                                        (confere o ambiente; primeiro passo da sessão)
    python luz.py map     --sheet heroi_walk.png [--out pixel_luz/heroi] [--strength 1.0] [--faces faces.json] [--frame 64x64]
    python luz.py check   --sheet heroi_walk.png --map pixel_luz/heroi/heroi_walk_normal.png
    python luz.py preview --sheet heroi_walk.png --map ... [--light fogo|luar|lampada|magia|#RRGGBB]
    python luz.py volta   --sheet heroi_walk.png --to 1         (volta a um mapa de antes; cada mapa trocado fica guardado em antes/)
    python luz.py grid    --sheet geladeira.png                 (o desenho ampliado com régua, para marcar as faces retas)
    python luz.py godot   --sheet ... --map ... --out <pasta do projeto>/luz   (shaders e cenas prontas, já com a folha)

A folha nunca é alterada. A grade vem do .meta.json ao lado dela.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)


def _doctor():
    import doctor

    def ferramentas():
        import folha, ilumina, volume  # noqa: F401,E401
        return True, "folha, volume, ilumina", ""

    def exemplo():
        import numpy as np
        import folha as F
        import volume as V
        fp = os.path.join(SKILL, "exemplos", "menina.png")
        im = F.abre(fp)
        g, _ = F.le_grade(fp, im)
        n, _ = V.mapa(im, g)
        guardado = F.abre(os.path.join(SKILL, "exemplos", "menina_normal.png"))
        m = im[..., 3] > 0
        dif = np.abs(V.para_imagem(n, im[..., 3]).astype(int) - guardado)[m].max()
        return dif <= 2, f"mapa refeito, diferença máxima {dif} de 255", "baixe a skill de novo"

    def godot():
        faltam = [f for f in ("sprite_luz_2d.gdshader", "sprite_luz_3d.gdshader", "teste_2d.tscn", "teste_3d.tscn", "anda_luz_2d.gd", "anda_luz_3d.gd")
                  if not os.path.isfile(os.path.join(SKILL, "godot", f))]
        return not faltam, "shaders e cenas" if not faltam else "faltam " + ", ".join(faltam), "baixe a skill de novo"

    doctor.run("nb3-light", [("ferramentas", ferramentas), ("exemplo", exemplo), ("arquivos do Godot", godot), ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import folha as F  # noqa: E402
import ilumina as I  # noqa: E402
import volume as V  # noqa: E402

FUNDO = (24, 25, 38)
TREMOR = 3.0        # % de pixels de mesma cor que pulam mais de um degrau de luz entre quadros vizinhos
PINTADA = 40.0      # força da luz já pintada a partir da qual ela briga com a luz do jogo


# ---------------------------------------------------------------- comum
def carrega(a, com_mapa=True):
    im = F.abre(a.sheet)
    quadro = None
    if a.frame:
        try:
            quadro = tuple(int(v) for v in a.frame.lower().split("x"))
            assert len(quadro) == 2
        except (ValueError, AssertionError):
            raise SystemExit("--frame é LARGURAxALTURA, por exemplo 64x64")
    g, meta = F.le_grade(a.sheet, im, a.meta, quadro)
    if not com_mapa:
        return im, g, meta
    mp = a.map or os.path.join(pasta(a), nome(a) + "_normal.png")
    if not os.path.isfile(mp):
        raise SystemExit(f"não achei o mapa {mp}: rode o map antes ou passe --map")
    a.map = mp
    return im, g, np.array(Image.open(mp).convert("RGBA"))


def nome(a):
    return os.path.splitext(os.path.basename(a.sheet))[0]


def pasta(a):
    return a.out or os.path.join("pixel_luz", nome(a))


def le_faces(fp):
    if not fp:
        return None
    d = json.load(open(fp, encoding="utf-8"))
    faces = d["faces"] if isinstance(d, dict) else d
    for f in faces:
        if len(f.get("pontos", [])) < 3:
            raise SystemExit(f"face {f.get('nome', '?')}: precisa de pelo menos 3 pontos")
        V.direcao(f)
    return faces


# ---------------------------------------------------------------- conferir
def tremor(im, n, g):
    """Por linha: % de pixels que não mudaram de cor e mesmo assim pularam mais de um degrau de luz no quadro seguinte."""
    out = []
    for r in range(g.linhas):
        q = [(im[r * g.h:(r + 1) * g.h, c * g.w:(c + 1) * g.w], n[r * g.h:(r + 1) * g.h, c * g.w:(c + 1) * g.w]) for c in range(g.colunas)]
        q = [x for x in q if (x[0][..., 3] > 0).any()]
        v = []
        if len(q) > 1:
            z, alc = .4 * g.w, 1.6 * max(g.w, g.h)
            for lx, ly in ((.06, .45), (.94, .45), (.5, .02)):
                S = [I.degrau(b, a[..., 3] > 0, lx * g.w, ly * g.h, z, alc) for a, b in q]
                for i in range(len(q)):
                    j = (i + 1) % len(q)
                    ig = (q[i][0] == q[j][0]).all(-1) & (q[i][0][..., 3] > 0)
                    if ig.any():
                        v.append((np.abs(S[i] - S[j])[ig] > 1).mean() * 100)
        out.append(float(np.mean(v)) if v else 0.0)
    return out


def confere(im, g, mp, faces=None):
    """Lista de problemas (cada um com o que fazer) e de avisos."""
    ruim, aviso = [], []
    if mp.shape[:2] != im.shape[:2]:
        return [f"TAMANHO: o mapa tem {mp.shape[1]}x{mp.shape[0]} e a folha {im.shape[1]}x{im.shape[0]}: refaça com o map"], aviso
    print(f"tamanho: {im.shape[1]}x{im.shape[0]}, {g.colunas}x{g.linhas} quadros de {g.w}x{g.h}")
    m = im[..., 3] > 0
    fora = int((m != (mp[..., 3] > 127)).sum())
    print(f"contorno: {fora} pixels diferentes do desenho")
    if fora:
        ruim.append(f"CONTORNO: {fora} pixels do mapa não batem com o desenho: a folha mudou depois do mapa, refaça com o map")
    n = V.de_imagem(mp)
    tam = np.linalg.norm(n[m], axis=-1)
    maus = int(((np.abs(tam - 1) > .03) | (n[m][:, 2] < -.01)).sum())
    print(f"vetores: comprimento de {tam.min():.3f} a {tam.max():.3f}, {maus} inválidos")
    if maus:
        ruim.append(f"VETOR: {maus} pixels com direção inválida: o mapa foi reduzido, comprimido ou editado; refaça com o map")
    if not faces:
        sx, sy = [], []
        for _, _, a, b in g.caixas():
            z = m[a, b]
            if z.sum() < 20:
                continue
            yy, xx = np.nonzero(z)
            v = n[a, b][z]
            sx.append(np.mean((xx - xx.mean()) * v[:, 0]))
            sy.append(np.mean((yy - yy.mean()) * v[:, 1]))
        ex, ey = float(np.mean(sx or [1])), float(np.mean(sy or [1]))
        print(f"eixos: direita {'certa' if ex > 0 else 'TROCADA'}, cima {'certo' if ey > 0 else 'TROCADO'}")
        if ex <= 0:
            ruim.append("EIXO X trocado: a luz da esquerda acenderia o lado direito. Folha espelhada pede mapa refeito, não espelhado")
        if ey <= 0:
            ruim.append("EIXO Y trocado (mapa no formato DirectX): o Godot quer OpenGL, com o verde para cima; refaça com o map")
    t = tremor(im, n, g)
    if g.colunas > 1:
        print("tremor da luz entre quadros: " + ", ".join(f"{a} {b:.1f}%" for a, b in zip(g.nomes, t)) + f" (limite {TREMOR:.0f}%)")
        for a, b in zip(g.nomes, t):
            if b > TREMOR:
                aviso.append(f"TREMOR na linha {a} ({b:.1f}%): olhe o GIF; baixa com --strength 0.7. Se os quadros são poses diferentes, e não uma animação, ignore")
    f, x, y = I.luz_pintada(im, n, g)
    print(f"luz já pintada no desenho: {f:.0f} (de {I.de_onde(x, y)}; briga com a do jogo a partir de {PINTADA:.0f})")
    if f >= PINTADA:
        aviso.append(f"LUZ PINTADA forte, de {I.de_onde(x, y)}: com a luz do outro lado, o desenho mostra as duas sombras. A folha é do usuário: veja a prévia e, se incomodar, avise e pergunte se ele quer gerar o desenho de novo com luz de frente (no pixel_estilo.json, light: front) ou aceitar como está")
    return ruim, aviso


def sigla(texto):
    """O nome do problema: as palavras em maiúsculas do começo da frase."""
    return re.match(r"(?:[A-Z]+ ?)+", texto).group().strip()


def folha_id(a):
    return hashlib.sha1(F.abre(a.sheet).tobytes()).hexdigest()[:16]


def meta_do_mapa(a, mapa=None):
    return os.path.splitext(mapa or a.map or os.path.join(pasta(a), nome(a) + "_normal.png"))[0] + ".meta.json"


def le_meta(fp):
    return json.load(open(fp, encoding="utf-8")) if os.path.isfile(fp) else {}


def fecha(a, ruim, aviso, ok, meu):
    """O fim do map e do check. O que o usuário aceitou nesta folha fica no .meta.json do mapa e não volta a aparecer.
    meu: o mapa acabou de sair daqui, e o usuário ainda não o viu."""
    fp, eu = meta_do_mapa(a), folha_id(a)
    meta = le_meta(fp)
    if a.aceitar:
        if "TAMANHO" in a.aceitar and any(sigla(x) == "TAMANHO" for x in ruim):
            raise SystemExit("TAMANHO não dá para aceitar: com outro tamanho, o mapa não cabe na folha. Diga isso ao usuário")
        meta.setdefault("aceitos", {})[eu] = sorted({*meta.get("aceitos", {}).get(eu, []), *a.aceitar})
        json.dump(meta, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    ja = set(meta.get("aceitos", {}).get(eu, []))
    calado = sorted({sigla(x) for x in ruim + aviso} & ja)
    if calado:
        print("já aceito pelo usuário nesta folha, não pergunte de novo: " + ", ".join(calado))
    ruim, aviso = ([x for x in v if sigla(x) not in ja] for v in (ruim, aviso))
    for x in aviso:
        print("AVISO  " + x)
    if ruim:
        for x in ruim:
            print("FALTA  " + x)
        if meu:
            print("MAPA: REFAZER")
        else:
            print(f"MAPA: ERRO ACHADO ({', '.join(sigla(x) for x in ruim)}). PARE: avise o usuário e pergunte se ele quer que o mapa seja refeito (por código,"
                  " nenhuma geração) ou aceita como está; o de agora fica guardado")
            print(f'  se ele aceitar: luz.py check com --aceitar "{sigla(ruim[0])}"')
        sys.exit(1)
    print(ok)


def antes(a):
    """(pasta, números) dos mapas que já foram trocados."""
    p = os.path.join(pasta(a), "antes")
    ns = [int(m.group(1)) for f in (os.listdir(p) if os.path.isdir(p) else []) if (m := re.fullmatch(re.escape(nome(a)) + r"_normal_(\d+)\.png", f))]
    return p, sorted(ns)


def guarda(a):
    """O mapa de agora e o .meta.json dele vão para antes/. Devolve o número, ou None se não havia mapa."""
    fp = os.path.join(pasta(a), nome(a) + "_normal.png")
    if not os.path.isfile(fp):
        return None
    p, ns = antes(a)
    n = max(ns, default=0) + 1
    os.makedirs(p, exist_ok=True)
    os.replace(fp, os.path.join(p, f"{nome(a)}_normal_{n}.png"))
    if os.path.isfile(meta_do_mapa(a, fp)):
        shutil.copyfile(meta_do_mapa(a, fp), os.path.join(p, f"{nome(a)}_normal_{n}.meta.json"))
    return n


def c_volta(a):
    p, ns = antes(a)
    if a.to not in ns:
        print("mapas guardados: " + (", ".join(map(str, ns)) or "nenhum"))
        if a.to is None:
            return
        raise SystemExit(f"não há mapa {a.to}")
    ficou = guarda(a)
    fp = os.path.join(pasta(a), nome(a) + "_normal.png")
    os.replace(os.path.join(p, f"{nome(a)}_normal_{a.to}.png"), fp)
    m = os.path.join(p, f"{nome(a)}_normal_{a.to}.meta.json")
    if os.path.isfile(m):
        os.replace(m, meta_do_mapa(a, fp))
    print(f"VOLTA OK: o mapa {a.to} está no lugar" + (f"; o que estava lá ficou guardado como {ficou}" if ficou else ""))


# ---------------------------------------------------------------- comandos
def c_map(a):
    im, g, meta = carrega(a, False)
    if not (im[..., 3] > 0).any():
        raise SystemExit("a folha está vazia (tudo transparente)")
    if (im[..., 3] > 0).all():
        raise SystemExit("a folha não tem fundo transparente: use a folha já extraída, não a imagem do site")
    faces = le_faces(a.faces)
    n, mats = V.mapa(im, g, a.strength, faces=faces)
    out = pasta(a)
    mp = V.para_imagem(n, im[..., 3])
    velho = os.path.join(out, nome(a) + "_normal.png")
    aceitos = le_meta(meta_do_mapa(a, velho)).get("aceitos")
    if os.path.isfile(velho) and not np.array_equal(np.array(Image.open(velho).convert("RGBA")), mp):
        k = guarda(a)
        print(f"o mapa de antes ficou guardado; volta com: luz.py volta --to {k}")
    fp = F.grava(mp, os.path.join(out, nome(a) + "_normal.png"))
    info = {"image": os.path.basename(fp), "sheet": os.path.basename(a.sheet), "frameWidth": g.w, "frameHeight": g.h, "framesPerRow": g.colunas,
            "rows": g.nomes, "frameDurationMs": g.ms, "loop": g.repete, "normalFormat": "OpenGL (Y+)", "strength": a.strength, "faces": faces or [], **({"aceitos": aceitos} if aceitos else {})}
    json.dump(info, open(os.path.join(out, nome(a) + "_normal.meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"mapa: {fp} ({mats} partes no quadro mais cheio" + (f", {len(faces)} faces marcadas" if faces else "") + ")")
    if faces:
        falta = sum(V.sem_face(im[y, x][..., 3] > 0, faces) for _, _, y, x in g.caixas())
        if falta:
            print(f"fora das faces: {falta} pixels continuam arredondados")
    a.map = fp
    fecha(a, *confere(im, g, mp, faces), "MAPA OK", True)


def c_check(a):
    im, g, mp = carrega(a)
    meta = os.path.splitext(a.map)[0] + ".meta.json"
    faces = json.load(open(meta, encoding="utf-8")).get("faces") if os.path.isfile(meta) else None
    fecha(a, *confere(im, g, mp, faces), "MAPA OK", False)


def fonte(t):
    try:
        return ImageFont.load_default(t)
    except TypeError:
        return ImageFont.load_default()


def escala(g):
    return max(1, min(8, 300 // max(g.w, g.h)))


def cola(q, W, H, k, fundo=FUNDO):
    """Um quadro ampliado, sem suavizar, no meio de um painel W x H (em pixels do desenho)."""
    p = np.zeros((H, W, 3), np.uint8) + np.array(fundo, np.uint8)
    y, x = (H - q.shape[0]) // 2, (W - q.shape[1]) // 2
    z = q[..., 3] > 0
    p[y:y + q.shape[0], x:x + q.shape[1]][z] = q[..., :3][z]
    return p


def painel(ps, nomes, k):
    alto, vao, f = 30, 6, fonte(16)
    larg = sum(p.shape[1] * k for p in ps) + vao * (len(ps) - 1)
    im = Image.new("RGB", (larg, ps[0].shape[0] * k + alto), (12, 12, 20))
    d = ImageDraw.Draw(im)
    x = 0
    for p, t in zip(ps, nomes):
        im.paste(Image.fromarray(p).resize((p.shape[1] * k, p.shape[0] * k), 0), (x, alto))
        d.text((x + p.shape[1] * k / 2, alto / 2), t, font=f, fill=(236, 232, 220), anchor="mm")
        x += p.shape[1] * k + vao
    return im


def grava_gif(fr, fp, ms):
    am = Image.new("RGB", (fr[0].width, fr[0].height * 4))
    for i in range(4):
        am.paste(fr[i * len(fr) // 4], (0, i * fr[0].height))
    pal = am.quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in fr]
    q[0].save(fp, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False)
    print("prévia: " + fp)


def estrela(p, x, y, c):
    x, y = int(round(x)), int(round(y))
    for d in range(-2, 3):
        for u, v in ((x + d, y), (x, y + d)):
            if 0 <= u < p.shape[1] and 0 <= v < p.shape[0]:
                p[v, u] = (255, 252, 240) if abs(d) < 2 else np.clip(np.array(c) * 255, 0, 255)


def c_preview(a):
    im, g, mp = carrega(a)
    n, c, k, out = V.de_imagem(mp), I.cor(a.light), escala(g), pasta(a)
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, nome(a))
    q = {(r, col): (im[y, x], n[y, x]) for r, col, y, x in g.caixas() if (im[y, x][..., 3] > 0).any()}
    z, alc, f = .45 * g.w, 1.5 * max(g.w, g.h), a.power
    W, H = int(g.w * 1.3), int(g.h * 1.15)
    ox, oy = (W - g.w) // 2, (H - g.h) // 2
    r0 = min(r for r, _ in q)
    cols = [col for r, col in q if r == r0]
    # 1: a luz dando a volta, com e sem o mapa
    fr, N = [], 32
    for i in range(N):
        t = 2 * np.pi * i / N
        lx, ly = g.w * (.5 + .56 * np.sin(t)), g.h * (.42 - .4 * np.cos(t))
        A, B = q[r0, cols[int(i * 85 / g.ms) % len(cols)]]
        L = [(lx, ly, z, c, f, alc)]
        ps = [cola(x, W, H, k) for x in (A, I.acende(A, I.liso(A), L, degraus=a.steps), I.acende(A, B, L, degraus=a.steps))]
        for p in ps[1:]:
            estrela(p, lx + ox, ly + oy, c)
        fr.append(painel(ps, ("desenho", "luz sem o mapa", "luz com o mapa"), k))
    grava_gif(fr, base + "_luz.gif", 85)
    # 2: cada linha da folha na sua animacao, com a luz parada de um lado e do outro
    if len(q) > 1:
        fr, ls = [], sorted({r for r, _ in q})[:4]
        k2 = max(1, min(k, 1200 // (W * len(ls))))
        for lado in (.04, .96):
            for col in range(g.colunas):
                ps = []
                for r in ls:
                    A, B = q.get((r, col)) or q[r, max(x for y, x in q if y == r)]
                    ps.append(cola(I.acende(A, B, [(lado * g.w, .4 * g.h, z, c, f, alc)], degraus=a.steps), W, H, k2))
                fr.append(painel(ps, [g.nomes[r] for r in ls], k2))
        grava_gif(fr, base + "_linhas.gif", max(60, g.ms))
    # 3: parado, para olhar pixel por pixel
    ls = sorted({r for r, _ in q})[:4]
    folhas = []
    for r in ls:
        A, B = q[r, min(x for y, x in q if y == r)]
        ps = [A, V.para_imagem(B, A[..., 3])] + [I.acende(A, B, [(lx * g.w, ly * g.h, z, c, f, alc)], degraus=a.steps) for lx, ly in ((.0, .4), (1.0, .4), (.5, -.05), (.5, 1.05))]
        folhas.append(painel([cola(p, W, H, k) for p in ps], ("desenho", "mapa", "da esquerda", "da direita", "de cima", "de baixo"), min(k, 4)))
    tudo = Image.new("RGB", (folhas[0].width, sum(x.height for x in folhas)))
    y = 0
    for x in folhas:
        tudo.paste(x, (0, y))
        y += x.height
    tudo.save(base + "_quadros.png")
    print("quadros: " + base + "_quadros.png")


def c_grid(a):
    im, g, _ = carrega(a, False)
    A = im[:g.h, :g.w]
    k = max(4, min(12, 1100 // max(g.w, g.h)))
    b = 26
    T = Image.new("RGB", (g.w * k + b, g.h * k + b), (12, 12, 20))
    T.paste(Image.fromarray(cola(A, g.w, g.h, k, (70, 74, 96))).resize((g.w * k, g.h * k), 0), (b, b))
    d, f = ImageDraw.Draw(T), fonte(11)
    for v in range(0, g.w + 1, 5):
        d.line([(b + v * k, b), (b + v * k, b + g.h * k)], fill=(255, 220, 90) if v % 10 == 0 else (120, 124, 150))
        if v % 10 == 0:
            d.text((b + v * k, b / 2), str(v), font=f, fill=(255, 230, 140), anchor="mm")
    for v in range(0, g.h + 1, 5):
        d.line([(b, b + v * k), (b + g.w * k, b + v * k)], fill=(255, 220, 90) if v % 10 == 0 else (120, 124, 150))
        if v % 10 == 0:
            d.text((b / 2, b + v * k), str(v), font=f, fill=(255, 230, 140), anchor="mm")
    faces = le_faces(a.faces)
    for i, x in enumerate(faces or []):
        p = [(b + u * k, b + v * k) for u, v in x["pontos"]]
        d.line(p + p[:1], fill=(90, 255, 210), width=3)
        d.text(tuple(np.mean(p, 0)), str(x.get("nome", i + 1)), font=fonte(18), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 60, 50), anchor="mm")
    os.makedirs(pasta(a), exist_ok=True)
    fp = os.path.join(pasta(a), nome(a) + "_regua.png")
    T.save(fp)
    print(f"régua: {fp} (um traço a cada 5 pixels, um número a cada 10)")
    molde = os.path.join(pasta(a), "faces.json")
    if not faces and not os.path.exists(molde):
        yy, xx = np.nonzero(A[..., 3])
        x0, x1, y0, y1 = int(xx.min()), int(xx.max()) + 1, int(yy.min()), int(yy.max()) + 1
        json.dump({"faces": [{"nome": "frente", "olha": "frente", "pontos": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "curva": 0}]},
                  open(molde, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"molde: {molde} (troque os pontos; 'olha': {', '.join(V.LADOS)})")


def main():
    ap = argparse.ArgumentParser(description="Mapa de volume (normal map) para folhas de pixel art.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="confere o ambiente")

    def novo(cmd, ajuda, mapa=True):
        p = sub.add_parser(cmd, help=ajuda)
        p.add_argument("--sheet", required=True, help="a folha pronta (PNG com fundo transparente)")
        p.add_argument("--meta", help="o JSON da folha (padrão: o que está ao lado dela)")
        p.add_argument("--frame", help="tamanho do quadro à mão, LARGURAxALTURA, quando não há meta")
        p.add_argument("--out", help="pasta de saída (padrão: pixel_luz/<folha>)")
        p.add_argument("--map", help=argparse.SUPPRESS if not mapa else "o mapa (padrão: <out>/<folha>_normal.png)")
        return p

    p = novo("map", "faz o mapa e confere", False)
    p.add_argument("--strength", type=float, default=1.0, help="quanto de volume: 0.5 discreto, 1 padrão, 1.5 forte")
    p.add_argument("--faces", help="faces.json com as faces retas (veja grid)")
    q = novo("check", "confere um mapa que já existe")
    for x in (p, q):
        x.add_argument("--aceitar", action="append", metavar="NOME", help='o usuário aceitou como está o que a conferência apontou: "LUZ PINTADA", TREMOR...')
    novo("volta", "volta a um mapa de antes", False).add_argument("--to", type=int, help="o número do mapa; sem --to, lista")
    p = novo("preview", "GIF com a luz passando, com e sem o mapa")
    p.add_argument("--light", default="fogo", help="fogo, luar, lampada, magia, veneno, branca ou #RRGGBB")
    p.add_argument("--power", type=float, default=1.55, help="força da luz")
    p.add_argument("--steps", type=int, default=4, help="degraus da luz (0: lisa)")
    p = novo("grid", "o desenho com régua, para marcar as faces retas", False)
    p.add_argument("--faces", help="desenha as faces deste faces.json por cima")
    p = novo("godot", "shaders e cenas de teste, com a folha e o mapa")
    p.add_argument("--px", type=float, default=1 / 32, help="metros por pixel do desenho no 3D (padrão 1/32)")
    a = ap.parse_args()
    if a.cmd == "godot":
        import motor
        im, g, mp = carrega(a)
        if not a.out:
            raise SystemExit("--out: a pasta dentro do projeto Godot, por exemplo meu_jogo/luz_teste")
        motor.exporta(a, g, nome(a), a.map)
    else:
        {"map": c_map, "check": c_check, "preview": c_preview, "grid": c_grid, "volta": c_volta}[a.cmd](a)


if __name__ == "__main__":
    main()
