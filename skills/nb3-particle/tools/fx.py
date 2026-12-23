"""Ferramentas da skill nb3-particle: efeitos e partículas em pixel art, feitos por código.

make desenha, colore e anima um efeito a partir de um manequim: os volumes e o movimento dele, num arquivo JSON.
Um efeito mora numa pasta (pixel_efeitos/<nome>/) com efeito.json, manequim.json, analise/ (o que a referência ensinou),
partes/ (o desenho no quadro mais cheio) e out/ (a folha, o brilho, o .meta.json e o GIF).

    python fx.py doctor                                                  (confere o ambiente; primeiro passo da sessão)
    python fx.py mannequins                                              (os 15 efeitos prontos e as formas)
    python fx.py make      --effect pixel_efeitos/x --from veneno [--colors gelo] [--frames 4|8|12|16] [--size 48]
    python fx.py mannequin --effect pixel_efeitos/x --from veneno        (só a prévia cinza, para julgar o movimento)
    python fx.py effects                                                 (as rampas de cor, e o que as outras seções leem)
    python fx.py analyze   --effect pixel_efeitos/x --ref ref.gif [--cols 8 --rows 1] [--crop x,y,w,h]
    python fx.py status    --effect pixel_efeitos/x
    python fx.py style     --from pixel_efeitos/x                        (o estilo do projeto; --new cria)

Animar uma imagem que a pessoa já tem (IMAGEM.md):
    python fx.py check     --effect pixel_efeitos/x --image efeito.png --from chama|estouro|explosao|buraco_negro [--size 64]
    python fx.py parts     --effect pixel_efeitos/x                      (mostra as partes de novo, depois de mudar 'onde')
    python fx.py animate   --effect pixel_efeitos/x [--frames 4|8|12|16]

Efeitos em camadas e partículas soltas:
    python fx.py new       --effect pixel_efeitos/x --from portal [--colors veneno,aqua]
    python fx.py draw      --effect pixel_efeitos/x [--frames 4|8|12|16] [--size 64]
    python fx.py particles --out pixel_efeitos/soltas --colors brasa [--shapes faisca,ponto]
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

    def lib():
        import efeitos as E
        import analise as A
        n = 0
        for nome in E.biblioteca():
            e = E.ler(os.path.join(E.LIB, nome + ".json"))
            if e["nome"] != nome:
                return False, f"{nome}.json tem o nome {e['nome']}", "o nome do efeito é o do arquivo"
            r, _ = A.medir([q for q, _ in E.desenha(e, 4)])
            if not r["cor"]["tons"]:
                return False, f"{nome} saiu vazio", "baixe a skill de novo"
            n += 1
        rec = os.path.join(E.SKILL, "receitas")
        pin = len([f for f in os.listdir(rec) if f.endswith(".json")]) if os.path.isdir(rec) else 0
        import manequim as M
        import traco
        mq = os.path.join(E.SKILL, "manequins")
        des = json.load(open(os.path.join(E.SKILL, "desenhos", "desenhos.json"), encoding="utf-8"))
        prontos = sorted(f[:-5] for f in os.listdir(mq) if f.endswith(".json"))
        for nome in prontos:
            m = M.le(os.path.join(mq, nome + ".json"))
            tem = (traco.quadro(m, m["cheio"]) >= 0).any() if m.get("quadro_a_quadro") else nome in des and os.path.exists(os.path.join(E.SKILL, "desenhos", nome + ".png"))
            tem = tem and os.path.exists(os.path.join(E.SKILL, "quadros", nome + ".png"))
            if not tem:
                return False, f"o efeito {nome} está sem desenho", "baixe a skill de novo"
        return n > 0 and pin > 0 and len(prontos) > 0, f"{len(prontos)} efeitos prontos, {n} em camadas, {pin} receitas para animar uma imagem", "baixe a skill de novo"

    def tools():
        import analise, anima, camadas, cores, energia, fios, grade, manequim, palette, imagem, retoque, segue, snap, traco, vaos  # noqa: F401,E401
        return True, "analise, anima, camadas, cores, energia, fios, manequim, imagem, retoque, segue, traco", ""

    doctor.run("nb3-particle", [("ferramentas", tools), ("biblioteca de efeitos", lib), ("estilo do projeto", doctor.style_check)])


if __name__ == "__main__" and sys.argv[1:2] == ["doctor"]:
    _doctor()
    sys.exit(0)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analise as A  # noqa: E402
import anima as N  # noqa: E402
import camadas as K  # noqa: E402
import cores as C  # noqa: E402
import efeitos as E  # noqa: E402
import estilo as ES  # noqa: E402
import fios as F  # noqa: E402
import palette as PAL  # noqa: E402
import imagem as Z  # noqa: E402
import vaos as V  # noqa: E402
import manequim as M  # noqa: E402
import segue as SG  # noqa: E402
import retoque as RT  # noqa: E402
import traco as TR  # noqa: E402

FUNDO = (20, 18, 30)


# ---------------------------------------------------------------- gravar
def soma(im, halo, fundo=FUNDO, cima=0.3):
    """O quadro como aparece no jogo, com o brilho somado por baixo e um pouco por cima (cima=0: só por baixo, e as cores ficam exatas)."""
    base = np.ones(im.shape[:2] + (3,)) * np.array(fundo, float)
    b = halo[..., :3] * (halo[..., 3:] / 255.0)
    m = im[..., 3] > 0
    out = np.minimum(255, base + b)
    out[m] = np.minimum(255, im[..., :3][m] + b[m] * cima)
    return out.astype(np.uint8)


def grava_gif(quadros, caminho, ms, repete, escala, pausa=0):
    """GIF em fundo escuro, com uma paleta só para todos os quadros. pausa: ms a mais no último, para ver o fim."""
    grande = [np.repeat(np.repeat(q, escala, 0), escala, 1) for q in quadros]
    todos = Image.fromarray(np.concatenate(quadros, 0)).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    ims = [Image.fromarray(q).quantize(palette=todos, dither=Image.Dither.NONE) for q in grande]
    tempos = [ms] * len(ims)
    tempos[-1] += pausa
    ims[0].save(caminho, save_all=True, append_images=ims[1:], duration=tempos, loop=0, disposal=1, optimize=False)
    return caminho


def escala_de(w, h, lado=256):
    return max(1, lado // max(w, h))


def grava(e, quadros, halos, pasta, nome, n, centro, clarao, extra=None):
    """A folha, o brilho em separado, o .meta.json, o GIF e a prova com os quadros numerados."""
    os.makedirs(pasta, exist_ok=True)
    h, w = quadros[0].shape[:2]
    col = min(n, 8)
    li = -(-n // col)
    ms = E.ms(e, n)

    def folha(lista):
        s = np.zeros((li * h, col * w, 4), np.uint8)
        for i, q in enumerate(lista):
            r, c = divmod(i, col)
            s[r * h:(r + 1) * h, c * w:(c + 1) * w] = q
        return Image.fromarray(s)

    base = os.path.join(pasta, nome)
    folha(quadros).save(base + ".png")
    tem = any(b[..., 3].any() for b in halos)
    if tem:
        folha(halos).save(base + "_brilho.png")
    elif os.path.exists(base + "_brilho.png"):
        os.remove(base + "_brilho.png")
    meta = {"nome": nome, "quadro": [w, h], "quadros": n, "colunas": col, "linhas": li, "ms": ms, "repete": bool(e["repete"]),
            "centro": [round(float(centro[0]), 1), round(float(centro[1]), 1)], "quadro_do_clarao": clarao,
            "brilho": f"{nome}_brilho.png, mesma grade, somado (blend Add) atrás do efeito" if tem else None}
    meta.update(extra or {})
    json.dump(meta, open(base + ".meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    juntos = [soma(q, b, cima=0.0 if e.get("tipo") == "manequim" else 0.3) for q, b in zip(quadros, halos)]
    grava_gif(juntos, base + ".gif", ms, e["repete"], escala_de(w, h, 256 if max(w, h) <= 64 else 440), 0 if e["repete"] else 500)
    prova = [np.dstack([j, np.full(j.shape[:2], 255, np.uint8)]) for j in juntos]
    A.folha_numerada(prova, os.path.join(pasta, "quadros.png"), lado=max(168, 2 * max(w, h)))
    return meta


# ---------------------------------------------------------------- effects / new
def cmd_effects(a):
    print("RAMPAS DE COR (--colors):", ", ".join(C.RAMPAS))
    print("ANIMAR UMA IMAGEM (fx.py check --image <arquivo> --from <receita>; IMAGEM.md):")
    for nome in receitas():
        e = le_imagem(os.path.join(RECEITAS, nome + ".json"))
        print(f"  {nome:<14} {e['titulo']}: {'repete' if e['repete'] else 'a imagem é o auge, toca uma vez'}; partes: {', '.join(p['nome'] for p in e['partes'])}")
    print("MOVIMENTOS de uma parte da imagem que se repete ('move'):")
    for t, campos in N.MOVES.items():
        print(f"  {t:<11} {campos or '-'}")
    print("DEPOIS DO AUGE ('fim'):")
    for t, campos in N.FINS.items():
        print(f"  {t:<11} {campos or '-'}")
    print("EFEITOS EM CAMADAS (fx.py new --from <nome>):")
    for nome in E.biblioteca():
        e = E.ler(os.path.join(E.SKILL, "efeitos", nome + ".json"))
        print(f"  {nome:<14} {e['titulo']}: {e['w']}x{e['h']}, {'repete' if e['repete'] else 'toca uma vez'}, "
              f"{e['duracao']} ms; camadas: {', '.join(c['tipo'] for c in e['camadas'])}")
    print("CAMADAS (EFEITOS.md diz o que cada campo faz):")
    for t, campos in E.CAMPOS.items():
        print(f"  {t:<11} {campos}")
    print("FORMAS DE PARTÍCULA:", ", ".join(K.FORMAS))


def pasta_de(ref):
    return os.path.abspath(ref)


def cmd_new(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    e = E.ler(a.origem) if a.origem else json.loads(json.dumps(E.MODELO))
    e.pop("_path", None)
    e["nome"] = os.path.basename(d)
    if a.colors:
        nomes = [c.strip() for c in a.colors.split(",") if c.strip()]
        chaves = list(e["cores"]) or ["principal"]
        if len(nomes) > len(chaves):
            chaves += ["segunda", "terceira", "quarta"][len(chaves) - 1:len(nomes) - 1]
        for k, v in zip(chaves, nomes):
            C.rampa(v)
            e["cores"][k] = v
    os.makedirs(d, exist_ok=True)
    camadas = e.pop("camadas")
    txt = json.dumps(e, ensure_ascii=False, indent=1)[:-2] + ',\n "camadas": [\n  '
    txt += ",\n  ".join(json.dumps(c, ensure_ascii=False) for c in camadas) + "\n ]\n}\n"
    open(fp, "w", encoding="utf-8").write(txt)
    print(fp)
    if not a.origem:
        print("efeito vazio: escreva as camadas seguindo EFEITOS.md, ou comece de um pronto com --from")


# ---------------------------------------------------------------- analyze
def cmd_analyze(a):
    recorte = None
    if a.crop:
        try:
            recorte = [int(v) for v in a.crop.split(",")]
            assert len(recorte) == 4
        except (ValueError, AssertionError):
            raise SystemExit("--crop é x,y,largura,altura em pixels da imagem")
    qs, ms = A.abrir(a.ref, a.cols, a.rows, recorte)
    if a.frames:
        ini, fim = (int(v) for v in a.frames.split("-"))
        qs = qs[ini - 1:fim]
        ms = ms[ini - 1:fim] if ms else None
        if not qs:
            raise SystemExit("--frames ficou fora da animação")
    qs, pixel = A.reduz(qs)
    r, mk = A.medir(qs, ms, pixel)
    if not any(f["area"] for f in r["por_quadro"]):
        raise SystemExit("não achei o efeito na imagem: recorte só ele com --crop, sobre um fundo liso")
    d = os.path.join(pasta_de(a.effect), "analise")
    os.makedirs(d, exist_ok=True)
    nome = re.sub(r"[^a-z0-9_-]+", "_", os.path.splitext(os.path.basename(os.path.normpath(a.ref)))[0].lower()).strip("_") or "ref"
    nome = a.name or nome
    r["nome"] = nome
    r["leitura"] = [list(x) for x in A.leitura(r)]
    json.dump(r, open(os.path.join(d, nome + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    A.folha_numerada(qs, os.path.join(d, nome + "_quadros.png"), fundo=r["fundo"] or FUNDO, lado=168 if len(qs) > 1 else 640)
    print(f"{r['quadros']} quadro(s), pixel do desenho ~{pixel:.1f} px, {r['tamanho'][0]}x{r['tamanho'][1]} no pixel dele")
    print("O QUE A REFERÊNCIA MOSTRA:")
    for k, v in r["leitura"]:
        print(f"  {k}: {v}")
    if r["quadros"] > 1:
        f = r["por_quadro"]
        print("QUADRO A QUADRO:")
        print("  área (% do maior): " + " ".join(f"{100 * x['area'] / max(1, max(y['area'] for y in f)):.0f}" for x in f))
        print("  branco (%):        " + " ".join(f"{100 * x['branco']:.0f}" for x in f))
        print("  pedaços:           " + " ".join(str(x["pedacos"]) for x in f))
        print("  muda até o próximo (%): " + " ".join(f"{100 * x:.0f}" for x in r["muda"]))
    print("abra:", os.path.join(d, nome + "_quadros.png"))
    print("ANALISE OK: os números não dizem tudo. Olhe os quadros um a um e escreva em 'regras' o que ESTE efeito aprende daqui")


# ---------------------------------------------------------------- draw
def clarao_de(e, n):
    em = next((c.get("em", 0.0) for c in e["camadas"] if c["tipo"] == "clarao"), None)
    return None if em is None else min(n - 1, int(em * n))


def referencias(d):
    p = os.path.join(d, "analise")
    out = []
    for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
        if f.endswith(".json"):
            out.append(json.load(open(os.path.join(p, f), encoding="utf-8")))
    return out


def compara(r, refs, e):
    """O efeito ao lado das referências, medida por medida."""
    def linha(x):
        c = x["cor"]
        ped = [f["pedacos"] for f in x["por_quadro"] if f["area"]] or [0]
        muda = x["muda"] if x["repete"] else x["muda"][:-1]
        return [str(x["quadros"]), str(len(x["claroes"])) if x["quadros"] > 1 else "-", str(c["tons"]), f"{c['leque']:.0f}°", c["degrade"] or "não",
                f"{min(ped)}-{max(ped)}", f"{100 * float(np.mean(muda)):.0f}%" if muda else "-"]
    cab = ["", "quadros", "clarão", "tons", "leque de cor", "degradê", "pedaços", "muda/quadro"]
    linhas = [[e["nome"] + " (seu)"] + linha(r)] + [[x["nome"]] + linha(x) for x in refs]
    larg = [max(len(l[i]) for l in [cab] + linhas) for i in range(len(cab))]
    print("COM A REFERÊNCIA:")
    for l in [cab] + linhas:
        print("  " + "  ".join(v.ljust(k) for v, k in zip(l, larg)).rstrip())


def alvo(a):
    """(pasta de trabalho, efeito): um pronto pelo nome é desenhado em pixel_efeitos/<nome>/."""
    e = E.ler(a.effect)
    if os.path.dirname(e["_path"]) == os.path.abspath(E.LIB):
        return os.path.abspath(a.out or os.path.join("pixel_efeitos", e["nome"])), e
    return os.path.dirname(e["_path"]), e


def trava(quadros, st):
    """Leva o efeito às cores do projeto."""
    hexes = (st or {}).get("palette_hex")
    if not hexes:
        raise SystemExit("--lock precisa de um pixel_estilo.json com palette_hex (fx.py style --palette-from <imagem>)")
    out, longe = [], []
    for q in quadros:
        n, info = PAL.snap(q, hexes)
        out.append(n)
        longe.append(info["far_pct"])
    return out, max(longe)


def cmd_draw(a):
    d, e = alvo(a)
    n = a.frames or e["quadros"]
    pares = E.desenha(e, n, a.size)
    qs, halos = [p[0] for p in pares], [p[1] for p in pares]
    st = ES.find_and_load(d)
    if a.lock:
        qs, longe = trava(qs, st)
        print(f"cores levadas à paleta do projeto; {longe:.0f}% dos pixels do pior quadro estavam longe dela"
              + ("   <- o efeito mudou de cor; olhe, e se perdeu a cara dele desenhe sem --lock" if longe > 25 else ""))
    w, h = E.tamanho(e, a.size)
    cl = clarao_de(e, n)
    pasta = os.path.join(d, "codigo" if n == e["quadros"] and not a.size else f"codigo_{n}q" + (f"_{max(w, h)}px" if a.size else ""))
    meta = grava(e, qs, halos, pasta, e["nome"], n, (e["centro"][0] * w, e["centro"][1] * h), cl)
    r, mk = A.medir(qs, [meta["ms"]] * n)
    r["repete"] = bool(e["repete"])
    for k, v in A.leitura(r):
        print(f"{k}: {v}")
    refs = referencias(d)
    if refs:
        compara(r, refs, e)
    ruim = A.avisos(r, qs, mk, e["repete"], cl, e.get("aceita") or ())
    for k, v in ruim:
        print(f"OLHE {k}: {v}")
    print(f"folha: {os.path.join(pasta, e['nome'] + '.png')} ({n} quadros de {w}x{h}, {meta['ms']} ms)"
          + (f"; brilho em separado: {e['nome']}_brilho.png" if meta["brilho"] else ""))
    print(f"GIF: {os.path.join(pasta, e['nome'] + '.gif')}; quadros numerados: {os.path.join(pasta, 'quadros.png')}")
    print("EFEITO OK" + (f", mas olhe ({', '.join(k for k, _ in ruim)})" if ruim else "") + "; abra quadros.png e olhe um a um antes de mostrar")


# ---------------------------------------------------------------- particles
def cmd_particles(a):
    formas = [f.strip() for f in a.shapes.split(",")] if a.shapes else list(K.FORMAS)
    for f in formas:
        if f not in K.FORMAS:
            raise SystemExit(f"forma '{f}' não existe: {', '.join(K.FORMAS)}")
    rampas = [c.strip() for c in a.colors.split(",")]
    lado, vida = a.cell, a.life
    os.makedirs(a.out, exist_ok=True)
    s = np.zeros((len(formas) * len(rampas) * lado, vida * lado, 4), np.uint8)
    linhas = []
    maior = (lado - 1) / 2
    k0 = {"mais": maior, "estrela": maior + 1, "losango": maior * 0.75 + 1, "bolha": maior, "caco": maior, "faisca": lado / 2 - 0.5}
    for ri, nome in enumerate(rampas):
        T = K.Tela(lado, lado, lado / 2, lado / 2, lado / 2, {"principal": C.rampa(nome)})
        for fi, f in enumerate(formas):
            linha = ri * len(formas) + fi
            for v in range(vida):
                p = v / max(1, vida - 1)
                q = K.Quadro(lado, lado)
                tam = (1.5 + (k0.get(f, 4) - 1.5) * min(1, 0.4 + p)) if f == "bolha" else k0.get(f, 4) * (1 - p) + 1 * p
                x = lado / 2 + (lado * 0.35 if f == "faisca" else 0)
                K.carimba(T, q, {"cor": "principal"}, x, lado / 2, f, tam, 4.6 - 3.4 * p)
                s[linha * lado:(linha + 1) * lado, v * lado:(v + 1) * lado, :3] = q.rgb
                s[linha * lado:(linha + 1) * lado, v * lado:(v + 1) * lado, 3] = np.where(q.a, 255, 0)
            linhas.append({"linha": linha, "forma": f, "cor": nome})
    base = os.path.join(a.out, "particulas")
    Image.fromarray(s).save(base + ".png")
    json.dump({"quadro": [lado, lado], "colunas": vida, "linhas": linhas, "uso": "cada linha é uma partícula; as colunas são a vida dela, do nascer ao sumir"},
              open(base + ".meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    z = max(2, 480 // (vida * lado))
    bg = Image.new("RGBA", (s.shape[1], s.shape[0]), FUNDO + (255,))
    bg.alpha_composite(Image.fromarray(s))
    bg.convert("RGB").resize((bg.width * z, bg.height * z), Image.NEAREST).save(base + "_previa.png")
    print(f"{base}.png: {len(linhas)} partículas, {vida} quadros de vida, {lado}x{lado}; prévia: {base}_previa.png")
    print("PARTICULAS OK")


# ---------------------------------------------------------------- receitas, manequins e desenhos aprovados
RECEITAS = os.path.join(E.SKILL, "receitas")
MANEQUINS = os.path.join(E.SKILL, "manequins")
DESENHOS = os.path.join(E.SKILL, "desenhos")
QUADROS = os.path.join(E.SKILL, "quadros")
FUNDO_MANEQUIM = (48, 52, 72)


def receitas():
    return sorted(f[:-5] for f in os.listdir(RECEITAS) if f.endswith(".json")) if os.path.isdir(RECEITAS) else []


def halo_de(im, raio, forca, viva_de=0.35, luz=None):
    q = K.Quadro(im.shape[1], im.shape[0])
    q.rgb, q.a = im[..., :3], im[..., 3] > 0
    h, s, v = C.matiz(im[..., :3])
    q.luz = np.where(q.a, np.clip((v - 0.4) / 0.6, 0, 1), 0)
    cheia = im[..., :3].astype(float)
    # o quase branco joga no halo a cor média do que há em volta, não branco
    viva = q.a & (s > viva_de) & (v > 0.4)
    media = cheia[viva].mean(0) if viva.any() else cheia[q.a].mean(0) if q.a.any() else np.zeros(3)
    q.halo = np.where((s > viva_de)[..., None], cheia, media)
    if luz:
        q.halo = 0.25 * q.halo + 0.75 * np.array(C.rgb(luz), float)
    return K.brilho(q, raio, forca, 28 if viva_de > 0.4 else None)


def le_efeito(ref):
    p = os.path.join(ref, "efeito.json") if os.path.isdir(ref) else ref
    if not os.path.exists(p):
        raise SystemExit(f"não há efeito em {ref}: fx.py make --effect <pasta> --from <um pronto>")
    try:
        e = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as x:
        raise SystemExit(f"{p} não é um JSON válido: {x}")
    e["_path"] = os.path.abspath(p)
    return e


def grava_efeito(e, fp):
    e = {k: v for k, v in e.items() if k != "_path"}
    partes = e.pop("partes", None)
    txt = json.dumps(e, ensure_ascii=False, indent=1)
    if partes is not None:
        txt = txt[:-2] + ',\n "partes": [\n  ' + ",\n  ".join(json.dumps(c, ensure_ascii=False) for c in partes) + "\n ]\n}"
    open(fp, "w", encoding="utf-8").write(txt + "\n")


def le_imagem(ref):
    """O efeito.json de uma imagem que se anima: as partes dela e o movimento de cada uma."""
    e = le_efeito(ref)
    p = e["_path"]
    if e.get("tipo") != "imagem":
        raise SystemExit(f"{p} não é de uma imagem: use fx.py {'make' if e.get('tipo') == 'manequim' else 'draw'}")
    ruim = [f"falta '{k}'" for k in ("nome", "quadros", "duracao", "repete", "partes") if k not in e]
    if not ruim:
        if e["quadros"] not in E.QUADROS:
            ruim.append(f"quadros: {', '.join(map(str, E.QUADROS))}")
        nomes = [q.get("nome") for q in e["partes"]]
        if None in nomes or len(set(nomes)) < len(nomes):
            ruim.append("cada parte precisa de um nome só dela")
        for q in e["partes"]:
            base = set("nome papel onde vez circulo elipse nota".split())
            campo, tabela = ("move", N.MOVES) if e["repete"] else ("fim", N.FINS)
            f = q.get(campo, "parado" if e["repete"] else "abre")
            if f not in tabela:
                ruim.append(f"parte {q.get('nome')}: {campo} '{f}' não existe: {', '.join(tabela)}")
                continue
            base |= {campo} | set(tabela[f].split()) | (set() if e["repete"] else set(N.FIM_COMUM.split()))
            if q.get("frente_de") and q["frente_de"] not in nomes:
                ruim.append(f"parte {q['nome']}: frente_de '{q['frente_de']}' não é uma parte")
            extra = set(q) - base
            if extra:
                ruim.append(f"parte {q['nome']}: campo que ela não lê: {', '.join(sorted(extra))}")
    if ruim:
        raise SystemExit(f"o efeito {p} tem problemas:\n  " + "\n  ".join(ruim))
    return e


# ---------------------------------------------------------------- manequins
def manequins():
    return sorted(f[:-5] for f in os.listdir(MANEQUINS) if f.endswith(".json")) if os.path.isdir(MANEQUINS) else []


def manequim_de(d):
    """O manequim da pasta do efeito, ou None."""
    p = os.path.join(d, "manequim.json")
    return M.le(p) if os.path.exists(p) else None


def cmd_mannequins(a):
    for n in manequins():
        m = M.le(os.path.join(MANEQUINS, n + ".json"))
        print(f"  {n:<13} {m['titulo']} ({'repete' if m['repete'] else 'toca uma vez'}): {m['movimento']}")
        print(f"  {'':<13} partes, de trás para a frente: {', '.join(p['nome'] for p in m['partes'])}")
    print("FORMAS (MANEQUIM.md):")
    for f, c in M.FORMAS.items():
        print(f"  {f:<9} {c}")


def cmd_mannequin(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "manequim.json")
    if a.origem:
        if os.path.exists(fp):
            raise SystemExit(f"já existe: {fp}. Para redesenhar, rode sem --from")
        o = os.path.join(MANEQUINS, a.origem + ".json") if a.origem in manequins() else a.origem
        if not os.path.exists(o):
            raise SystemExit(f"não achei o manequim '{a.origem}'. Prontos: {', '.join(manequins())}")
        M.le(o)
        os.makedirs(d, exist_ok=True)
        open(fp, "w", encoding="utf-8").write(open(o, encoding="utf-8").read())
        print(fp)
    m = manequim_de(d)
    if not m:
        raise SystemExit(f"falta {fp}: comece com --from <pronto> (fx.py mannequins lista)")
    ns = [4, 8] if a.frames == "ambos" else [int(a.frames)]
    dur = m.get("duracao") or (800 if m["repete"] else 640)
    for n in ns:
        pasta = os.path.join(d, "manequim" if n == 8 else "manequim_4q")
        os.makedirs(pasta, exist_ok=True)
        hs = M.horas(m, n)
        qs = [M.imagem(m, t) for t in hs]
        op = np.any([q[..., 3] > 0 for q in [M.imagem(m, t) for t in M.horas(m, 8)]], 0)
        yy, xx = np.nonzero(op)
        cai = [i + 1 for i, q in enumerate(qs) if not q[..., 3].any()]
        y0, y1, x0, x1 = max(0, yy.min() - 2), yy.max() + 3, max(0, xx.min() - 2), xx.max() + 3
        ms = round(dur / n / 10) * 10
        fr = []
        for q in qs:
            b = np.empty(q.shape[:2] + (3,), np.uint8)
            b[:] = FUNDO_MANEQUIM
            b[q[..., 3] > 0] = q[q[..., 3] > 0][:, :3]
            fr.append(b[y0:y1, x0:x1])
        grava_gif(fr, os.path.join(pasta, "previa.gif"), ms, m["repete"], 4, 0 if m["repete"] else 500)
        A.folha_numerada([np.dstack([f, np.full(f.shape[:2], 255, np.uint8)]) for f in fr], os.path.join(pasta, "quadros.png"), lado=2 * max(fr[0].shape[:2]))
        print(f"{n} quadros de {ms} ms: {pasta}/previa.gif e quadros.png" + (f"; OLHE: quadro vazio {cai}" if cai else ""))
        if op[0].any() or op[-1].any() or op[:, 0].any() or op[:, -1].any():
            print("OLHE: o movimento encosta na borda da grade (192x108); confira se nada foi cortado")
    print("MANEQUIM OK: mostre a prévia; aprovado, fx.py make --effect <pasta>")


# ---------------------------------------------------------------- check: uma imagem que a pessoa já tem
def cmd_check(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if not os.path.exists(fp):
        if not a.origem or not a.image:
            raise SystemExit(f"diga a imagem e a receita: --image <arquivo> --from <{'|'.join(receitas())}>")
        if a.origem not in receitas():
            raise SystemExit(f"não achei a receita '{a.origem}': {', '.join(receitas())}")
        e = le_imagem(os.path.join(RECEITAS, a.origem + ".json"))
        e["nome"] = os.path.basename(d)
        os.makedirs(d, exist_ok=True)
        grava_efeito(e, fp)
    e = le_imagem(d)
    arq = os.path.join(d, "raw", "imagem.png")
    if a.image:
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        Image.open(a.image).convert("RGBA").save(arq)
    if not os.path.exists(arq):
        raise SystemExit("falta a imagem: --image <arquivo>")
    im = np.asarray(Image.open(arq).convert("RGBA"))
    H, W = im.shape[:2]
    nota = []
    if (im[..., 3] < 128).mean() > 0.03:                                   # recortada: o fundo já é transparente
        q, z = Z.sem_ampliar(im)
        print(f"imagem {W}x{H}, com fundo transparente; pixel do desenho: {z} px")
    else:
        img = im[..., :3].astype(float)
        k, puro = Z.fundo_de(img)
        print(f"imagem {W}x{H}; fundo {'#%02X%02X%02X' % tuple(int(v) for v in k)} em {puro:.0f}% da borda")
        if puro < 90:
            print("FUNDO: não é uma cor lisa, ou o desenho sai da imagem. Peça uma versão com fundo transparente ou de uma cor só")
            print("CHECK: NÃO SERVE (FUNDO)")
            return
        if np.ptp(k) < 110:
            nota.append("fundo sem cor viva: veja se ele não ficou preso nos vãos nem comeu o desenho")
        per, claro = (a.pixel, True) if a.pixel else Z.pixel_de(img, max(1.0, W / 160)) if min(H, W) >= 380 else (1.0, True)
        print(f"pixel do desenho: ~{per:.1f} px" if claro else f"não achei uma grade regular; li em blocos de {per:.1f} px (--pixel <px> diz o certo)")
        q = Z.tira_fundo(Z._amostra(img, per) if per > 1.2 else img, k)
    if (q[..., 3] > 0).sum() < 60:
        print("CHECK: NÃO SERVE (quase não há desenho)")
        return
    op = q[..., 3] > 0
    if max(op[0].sum(), op[-1].sum(), op[:, 0].sum(), op[:, -1].sum()) >= 4:
        nota.append("o desenho encosta na beira da imagem e pode estar cortado")
    q = Z.recorta(q, 1)
    if a.size:
        q = Z.reduz_para(q, a.size)
    q = Z.cores_de(q, a.colors or 32)
    h, w = q.shape[:2]
    r, _ = A.medir([q])
    print(f"desenho: {w}x{h} no pixel dele, {r['cor']['tons']} tons, leque de {r['cor']['leque']:.0f}° de cor")
    p = os.path.join(d, "partes")
    os.makedirs(p, exist_ok=True)
    folga = max(3, round((0.09 if e["repete"] else 0.46) * max(w, h)))
    q = np.pad(q, ((folga, folga), (folga, folga), (0, 0)))
    nuc = Z.acha_nucleo(q) if any(x.get("papel") == "nucleo" for x in e["partes"]) else None
    if nuc:
        fr = V.buracos(q, nuc[:2], nuc[2])
        px = int(sum(x.sum() for x in fr))
        if fr and a.fill:
            q = V.fecha(q, fr, nuc[:2])
            print(f"vãos vazios em volta do núcleo: {px} px fechados com fios nas cores da imagem")
        elif fr:
            nota.append(f"{px} px de vão vazio em volta do núcleo; --fill fecha com fios nas cores da imagem")
    Image.fromarray(q).save(os.path.join(p, "limpa.png"))
    print("CHECK OK" + (f", mas olhe ({'; '.join(nota)})" if nota else ""))
    if a.keep and all(x.get("onde") for x in e["partes"]):
        print("fiquei com o 'onde' que já estava em efeito.json (--keep)")
    else:
        aviso = Z.propoe(q, Z.pedacos(q), e["partes"])
        N.completa(e["partes"])
        grava_efeito(e, fp)
        for x in aviso:
            print("PARTES, OLHE:", x)
    mostra_partes(d, e)


def nomes_de(cores):
    return " e ".join(v if isinstance(v, str) else "cores à mão" for v in cores.values())


def carrega_limpa(d):
    p = os.path.join(d, "partes", "limpa.png")
    if not os.path.exists(p):
        raise SystemExit("falta a imagem conferida: rode fx.py check")
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def mostra_partes(d, e):
    q = carrega_limpa(d)
    mapa = Z.pedacos(q)
    masc, sobra = Z.separa(q, mapa, e["partes"])
    p = os.path.join(d, "partes")
    Z.mapa_figura(q, mapa, os.path.join(p, "mapa.png"))
    Z.partes_figura(q, masc, sobra, os.path.join(p, "partes.png"))
    tot = (q[..., 3] > 0).sum()
    for n, m in masc.items():
        print(f"  {n}: {int(m.sum())} px ({100 * m.sum() / tot:.0f}%)" + ("   <- VAZIA" if not m.any() else ""))
    if sobra.any():
        print(f"  SEM PARTE: {int(sobra.sum())} px   <- não vão aparecer na animação")
    print("abra", os.path.join(p, "mapa.png"), "(pedaços e coordenadas) e", os.path.join(p, "partes.png"), "(uma parte por célula)")
    print("PARTES: confira cada célula; para corrigir, mude 'onde' em efeito.json (IMAGEM.md) e rode fx.py parts")
    return q, masc


def cmd_parts(a):
    e = le_imagem(a.effect)
    mostra_partes(os.path.dirname(e["_path"]), e)


def cmd_animate(a):
    e = le_efeito(a.effect)
    if e.get("tipo") == "manequim":
        raise SystemExit("este efeito é desenhado por código: use fx.py make --effect <pasta>")
    e = le_imagem(a.effect)
    d = os.path.dirname(e["_path"])
    n = a.frames or e["quadros"]
    q = carrega_limpa(d)
    sem = [x["nome"] for x in e["partes"] if not x.get("onde")]
    if len(sem) == len(e["partes"]):
        raise SystemExit("nenhuma parte separada: rode fx.py check ou escreva 'onde' (IMAGEM.md)")
    if sem:
        print("OLHE: sem 'onde', não entram na animação: " + ", ".join(sem))
    masc = Z.separa(q, Z.pedacos(q), e["partes"])[0]
    nuc = next((x["circulo"] for x in e["partes"] if x.get("circulo")), None)
    c = tuple(e["centro"]) if e.get("centro") else tuple(nuc[:2]) if nuc else coracao(q)
    if e["repete"]:
        qs, cl = N.repete(q, e["partes"], masc, n), None
    else:
        qs, cl = N.pico(q, e["partes"], masc, n, c, e.get("clarao", True), e.get("fumaca"), e.get("semente", 3))
    termina(a, e, d, qs, c, cl, n, None, np.nonzero(q[..., 3]))


def coracao(q):
    """O centro do efeito: a média puxada para o mais claro."""
    ys, xs = np.nonzero(q[..., 3])
    pw = np.maximum(q[ys, xs, :3] @ Z.PESO, 1) ** 2
    return float((xs * pw).sum() / pw.sum()) + 0.5, float((ys * pw).sum() / pw.sum()) + 0.5


def termina(a, e, d, qs, centro, cl, n, man, meio=None):
    """Dos quadros à entrega: recorte, brilho, folha, GIF e as medidas."""
    cx, cy = centro
    if a.lock:
        qs, longe = trava(qs, ES.find_and_load(d))
        print(f"cores levadas à paleta do projeto; {longe:.0f}% dos pixels do pior quadro estavam longe dela")
    b = e.get("brilho") or {}
    neon = e.get("tipo") == "manequim"
    ys, xs = np.nonzero(qs[int(np.argmax([(x[..., 3] > 0).sum() for x in qs]))][..., 3]) if meio is None else meio
    R = min(np.ptp(ys), np.ptp(xs)) / 2
    raio, forca = max(0.8, b.get("raio", 0.14) * R), b.get("forca", 0.8)
    # um recorte só para todos os quadros, com folga de um pixel, ou do tamanho do halo nos desenhados por código
    f = 1 + (int(np.ceil(2.4 * raio)) if neon else 0)
    m = np.any([x[..., 3] > 0 for x in qs], 0)
    yy, xx = np.nonzero(m)
    y0, y1, x0, x1 = max(0, yy.min() - f), yy.max() + 1 + f, max(0, xx.min() - f), xx.max() + 1 + f
    qs = [x[y0:y1, x0:x1] for x in qs]
    h, w = qs[0].shape[:2]
    luz = C.BRILHO.get(next((v for v in e["cores"].values() if isinstance(v, str)), "")) if neon else None
    halos = [halo_de(x, raio, forca, 0.5 if neon else 0.35, luz) for x in qs]
    pasta = os.path.join(d, "out" if n == e["quadros"] else f"out_{n}q")
    extra = {"origem": "desenhado e animado por código" if neon else "imagem do usuário, animada por código"}
    if not e["repete"]:
        extra["quadro_do_pico"] = N.horas(n) if not man else int(np.argmin([abs(t - man["cheio"]) for t in M.horas(man, n)]))
    meta = grava(e, qs, halos, pasta, e["nome"], n, (cx - x0, cy - y0), cl, extra)
    r, mk = A.medir(qs, [meta["ms"]] * n)
    r["repete"] = bool(e["repete"])
    print("muda até o quadro seguinte (%): " + " ".join(f"{100 * x:.0f}" for x in r["muda"]))
    ruim = A.avisos(r, qs, mk, e["repete"], cl, tuple(e.get("aceita") or ()) + (("UMA COR SÓ",) if neon else ()))
    for k, v in ruim:
        print(f"OLHE {k}: {v}")
    print(f"folha: {os.path.join(pasta, e['nome'] + '.png')} ({n} quadros de {w}x{h}, {meta['ms']} ms); GIF e quadros.png na mesma pasta")
    print("ANIMACAO OK" + (f", mas olhe ({', '.join(k for k, _ in ruim)})" if ruim else "") + "; abra quadros.png" + ("" if neon else " e compare com partes/limpa.png") + " antes de mostrar")


# ---------------------------------------------------------------- make: o caminho inteiro por código
def longe_do_miolo(o, c=None, meio=None):
    """Onde entra a segunda cor, num desenho de uma cor só: o que está longe do ponto mais claro, com a divisa rasgada como a borda."""
    h, w = o.shape
    Y, X = np.mgrid[:h, :w] + 0.5
    rho = np.hypot(X - c[0], Y - c[1])
    meio = meio or float(np.percentile(rho[o], 58))
    lasca = K.ruido([X / 3.0, Y / 3.0], [0, 0], 7) - 0.5
    return o & (rho + 0.55 * meio * lasca > meio), meio


def pinta(T, cores, corte=None):
    """Os tons (-1 no vazio) nas cores das rampas. corte: (x, y, raio) da divisa entre a primeira cor e a segunda."""
    fam = [np.round(C.rampa(v)).astype(np.uint8) for v in cores.values()]
    q = np.zeros(T.shape + (4,), np.uint8)
    o = T >= 0
    if not o.any():
        return q
    q[o, :3] = fam[0][T[o]]
    q[o, 3] = 255
    if len(fam) > 1:
        if corte == "lado":                                                # o disco do buraco negro: uma cor de cada lado
            m = o & (np.mgrid[:T.shape[0], :T.shape[1]][1] > T.shape[1] * 0.55)
        else:
            c = corte or coracao(q) + (None,)
            m = longe_do_miolo(o, c[:2], c[2])[0]
        q[m, :3] = fam[1][T[m]]
    return q


def aprovado(m):
    """(desenho, cores dele, encaixe) do pronto com esse nome, se o manequim ainda tem a mesma forma dele; senão, None."""
    lista = json.load(open(os.path.join(DESENHOS, "desenhos.json"), encoding="utf-8"))
    p = os.path.join(MANEQUINS, m["nome"] + ".json")
    if m["nome"] not in lista or not os.path.exists(p):
        return None
    o = M.le(p)
    forma = lambda x: M.desenha(x, x["cheio"])[1:]
    if o["cheio"] != m["cheio"] or o.get("fios") != m.get("fios") or [p["nome"] for p in o["partes"]] != [p["nome"] for p in m["partes"]] or any((a != b).any() for a, b in zip(forma(o), forma(m))):
        return None
    q = np.asarray(Image.open(os.path.join(DESENHOS, m["nome"] + ".png")).convert("RGBA")).copy()
    q[q[..., 3] == 0] = 0
    return q, lista[m["nome"]]["cores"], tuple(lista[m["nome"]]["encaixe"])


def desenho_de(m, cores, size=None):
    """(desenho no quadro mais cheio, encaixe, se é o aprovado)."""
    ap = aprovado(m)
    if ap:
        q, dele, enc = ap
        if list(cores.values()) != list(dele.values()):
            v = list(cores.values())
            if len(v) > len(dele):                                         # duas cores num desenho de uma
                a, b = C.recolore(q, dele, {"principal": v[0]}), C.recolore(q, dele, {"principal": v[1]})
                q = np.where(longe_do_miolo(q[..., 3] > 0, coracao(q))[0][..., None], b, a)
            else:
                q = C.recolore(q, dele, cores)
    else:
        T = RT.retoca(m, F.guia_de(m))
        h, w = T.shape
        yy, xx = np.nonzero(T >= 0)
        lado = max(np.ptp(yy), np.ptp(xx)) + 3
        enc = (w / M.GRADE[0], w / 2 - (xx.min() - 1), h / 2 - (yy.min() - 1))
        q = Z.recorta(pinta(T, cores, "lado" if (m.get("fios") or {}).get("tipo") == "orbita" else None), 1)
        folga = max(3, round((0.24 if m["repete"] else 0.46) * lado))
        if (m.get("fios") or {}).get("tipo") is None:
            folga = max(folga, SG.folga(m, enc))
        q = np.pad(q, ((folga, folga), (folga, folga), (0, 0)))
        enc = (enc[0], enc[1] + folga, enc[2] + folga)
    if ap and (m.get("fios") or {}).get("tipo") is None:                   # poses mudadas podem pedir mais espaço em volta
        o = M.le(os.path.join(MANEQUINS, m["nome"] + ".json"))
        falta = SG.folga(m, enc) - SG.folga(o, enc)
        if falta > 0:
            q = np.pad(q, ((falta, falta), (falta, falta), (0, 0)))
            enc = (enc[0], enc[1] + falta, enc[2] + falta)
    if size:
        yy, xx = np.nonzero(q[..., 3])
        f = size / (1 + max(np.ptp(yy), np.ptp(xx)))
        q, fy, fx = Z.muda_tamanho(q, f)
        enc = (enc[0] * (fx + fy) / 2, enc[1] * fx, enc[2] * fy)
    return q, enc, bool(ap)


def prontos_de(m, cores, n, size=None):
    """(quadros, centro) do pronto, já desenhados um a um, se o manequim é igual ao dele e são 4 ou 8 quadros; senão, None."""
    p, o = os.path.join(QUADROS, "quadros.json"), os.path.join(MANEQUINS, m["nome"] + ".json")
    lista = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    if m["nome"] not in lista or not os.path.exists(o):
        return None
    igual = lambda x: {k: v for k, v in x.items() if k not in ("cores", "duracao", "brilho", "titulo", "movimento", "_path")}
    if igual(M.le(o)) != igual(m):
        return None
    if n not in (4, 8):
        raise SystemExit("os 15 prontos têm 4 ou 8 quadros. Para 12 ou 16, mude o manequim.json: o efeito é redesenhado")
    x = lista[m["nome"]]
    f = np.asarray(Image.open(os.path.join(QUADROS, m["nome"] + ".png")).convert("RGBA")).copy()
    f[f[..., 3] == 0] = 0
    w, c = f.shape[1] // 8, list(x["centro"])
    if list(cores.values()) != list(x["cores"].values()):
        dele, v = x.get("rampas") or x["cores"], list(cores.values())
        if len(v) > len(dele):                                             # duas cores num desenho de uma: a divisa é a mesma em todos os quadros
            a, b = C.recolore(f, dele, {"principal": v[0]}), C.recolore(f, dele, {"principal": v[1]})
            i = int(np.argmax([(f[:, k * w:k * w + w, 3] > 0).sum() for k in range(8)]))
            o8 = f[:, i * w:i * w + w]
            meio = longe_do_miolo(o8[..., 3] > 0, c)[1]
            m2 = np.concatenate([longe_do_miolo(f[:, k * w:k * w + w, 3] > 0, c, meio)[0] for k in range(8)], 1)
            f = np.where(m2[..., None], b, a)
        else:
            f = C.recolore(f, dele, cores)
    qs = [f[:, k * w:k * w + w] for k in range(8)]
    if size:
        g = size / max(1 + max(np.ptp(b) for b in np.nonzero(q[..., 3])) for q in qs)
        qs, fy, fx = zip(*[Z.muda_tamanho(q, g) for q in qs])
        c = [c[0] * fx[0], c[1] * fy[0]]
    if n == 4:
        qs = [qs[int(t)] for t in M.horas(m, 4)] if m["repete"] or m.get("quadros_4") else [qs[int(round(t))] for t in M.horas(m, 4)]
    f = 8 + max(qs[0].shape[:2]) // 3                                      # lugar para o brilho em volta
    return [np.pad(q, ((f, f), (f, f), (0, 0))) for q in qs], (c[0] + f, c[1] + f)


def cmd_make(a):
    """Desenho, cor e animação de um efeito, de uma vez."""
    d = pasta_de(a.effect)
    fp, fm = os.path.join(d, "efeito.json"), os.path.join(d, "manequim.json")
    if not os.path.exists(fm):
        if not a.origem:
            raise SystemExit("comece com --from <o mais parecido> (fx.py mannequins lista)")
        o = os.path.join(MANEQUINS, a.origem + ".json") if a.origem in manequins() else a.origem
        if not os.path.exists(o):
            raise SystemExit(f"não achei o manequim '{a.origem}'. Prontos: {', '.join(manequins())}")
        M.le(o)
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(o, fm)
    elif a.origem:
        print(f"OLHE: {fm} já existe; fico com ele e ignoro --from")
    m = manequim_de(d)
    novo = not os.path.exists(fp)
    if novo:
        e = {"nome": os.path.basename(d), "titulo": m["titulo"], "tipo": "manequim", "quadros": 8, "cores": m.get("cores") or {"principal": "ouro"}}
    else:
        e = le_efeito(d)
        if e.get("tipo") != "manequim":
            raise SystemExit("esta pasta é de outro tipo de efeito: use uma pasta nova")
    if a.colors:
        nomes = [c.strip() for c in a.colors.split(",") if c.strip()]
        if not 1 <= len(nomes) <= 2:
            raise SystemExit("--colors leva uma ou duas rampas (fx.py effects lista)")
        e["cores"] = dict(zip(("principal", "segunda"), nomes))
    [C.rampa(v) for v in e["cores"].values()]
    if a.size:
        if not 16 <= a.size <= 256:
            raise SystemExit("--size é o lado maior do desenho, de 16 a 256 pixels")
        e["tamanho"] = a.size
    if novo and a.frames:
        e["quadros"] = a.frames
    grava_efeito(e, fp)
    n = a.frames or e["quadros"]
    e = {"duracao": m.get("duracao") or (800 if m["repete"] else 640), "brilho": m.get("brilho") or {"raio": 0.2, "forca": 1.7}, **e, "repete": m["repete"]}
    os.makedirs(os.path.join(d, "partes"), exist_ok=True)
    tam, cl = e.get("tamanho"), None
    ja = prontos_de(m, e["cores"], n, tam)
    if ja:
        (qs, c), meio, como = ja, None, "os quadros do pronto"
        i = int(np.argmin([abs(t - m["cheio"]) for t in M.horas(m, n)]))
        cheio, cl = qs[i], None if m["repete"] else 0
    elif m.get("quadro_a_quadro"):
        k = (m.get("fios") or {}).get("grade", (112, 63))[0] / M.GRADE[0]
        if tam:
            T = TR.limites(m, 1, k, [m["cheio"]])[1][0]
            yy, xx = np.nonzero(T >= 0)
            k *= tam / (1 + max(np.ptp(yy), np.ptp(xx)))
        g, Ts = TR.limites(m, n, k)
        corte = None
        if len(e["cores"]) > 1:                                            # a divisa é a mesma em todos os quadros, medida no mais cheio
            T = TR.quadro(m, m["cheio"], g, k)
            x = coracao(pinta(T, dict(list(e["cores"].items())[:1])))
            corte = x + (longe_do_miolo(T >= 0, x)[1],)
        qs = [pinta(T, e["cores"], corte) for T in Ts]
        cheio = qs[int(np.argmin([abs(t - m["cheio"]) for t in M.horas(m, n)]))]
        c, meio, como = (g[0] / 2, g[1] / 2), None, "desenhado quadro a quadro"
    else:
        cheio, enc, ap = desenho_de(m, e["cores"], tam)
        tipo = (m.get("fios") or {}).get("tipo")
        c, meio = enc[1:] if tipo else coracao(cheio), np.nonzero(cheio[..., 3])
        if tipo == "estouro":
            qs, cl = F.anima_estouro(cheio, e["cores"], enc, n)
        elif tipo == "orbita":
            qs = F.anima_orbita(cheio, m["fios"], enc, n)
        else:
            qs = SG.anima(cheio, m, enc, SG.mascaras(cheio, m, enc), n, e["cores"])
        como = "o desenho aprovado do pronto" if ap else "desenho novo, porque a forma do manequim mudou" if m["nome"] in manequins() else "desenho novo"
    Image.fromarray(cheio).save(os.path.join(d, "partes", "limpa.png"))
    print(f"{d}: {como}, nas cores {nomes_de(e['cores'])}")
    termina(a, e, d, qs, c, cl, n, m, meio)


def cmd_status(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if not os.path.exists(fp):
        raise SystemExit(f"não há efeito em {d}: fx.py make --from <manequim>")
    tipo = json.load(open(fp, encoding="utf-8")).get("tipo")
    refs = referencias(d)
    print("análise:", ", ".join(r["nome"] for r in refs) or "nenhuma referência ainda (fx.py analyze)")
    tem = lambda *p: os.path.exists(os.path.join(d, *p))
    e = le_efeito(d)
    if tipo == "manequim":
        print(f"{e['nome']}: {e['titulo']}, {e['quadros']} quadros, cores {nomes_de(e['cores'])}")
        print("animação:", "pronta em out/" if tem("out", e["nome"] + ".png") else "a fazer (fx.py make)")
    elif tipo == "imagem":
        print(f"{e['nome']}: imagem do usuário, {'repete' if e['repete'] else 'toca uma vez'}, {e['quadros']} quadros, {len(e['partes'])} partes")
        print("partes:", "separadas" if tem("partes", "partes.png") else "a separar (fx.py check)")
        print("animação:", "pronta em out/" if tem("out", e["nome"] + ".png") else "a fazer (fx.py animate)")
    else:
        cod = [f for f in sorted(os.listdir(d)) if f.startswith("codigo")]
        print("em camadas:", ", ".join(cod) or "falta desenhar (fx.py draw)")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="confere o ambiente")
    sub.add_parser("effects", help="efeitos prontos, camadas e rampas").set_defaults(fn=cmd_effects)

    def novo(nome, fn, ajuda):
        p = sub.add_parser(nome, help=ajuda)
        p.set_defaults(fn=fn)
        p.add_argument("--effect", required=True, help="a pasta do efeito, ou o nome de um pronto")
        p.add_argument("--out", help="onde gravar, quando o efeito é um pronto")
        return p
    p = novo("analyze", cmd_analyze, "mede uma referência quadro a quadro")
    p.add_argument("--ref", required=True, help="GIF, folha, pasta de quadros ou captura")
    p.add_argument("--cols", type=int, default=0)
    p.add_argument("--rows", type=int, default=0)
    p.add_argument("--crop", help="x,y,largura,altura: só o efeito")
    p.add_argument("--frames", help="só um trecho: 3-12")
    p.add_argument("--name", help="nome da análise")
    p = novo("new", cmd_new, "cria um efeito")
    p.add_argument("--from", dest="origem", help="um pronto ou a pasta de outro efeito")
    p.add_argument("--colors", help="rampas, na ordem de 'cores': brasa,fumaca")
    p = novo("draw", cmd_draw, "desenha, mede e confere")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--size", type=int, help="o lado maior, em pixels")
    p.add_argument("--lock", action="store_true", help="leva as cores à paleta do projeto")
    p = novo("make", cmd_make, "o caminho inteiro por código: desenha, colore e anima")
    p.add_argument("--from", dest="origem", help="um manequim pronto (fx.py mannequins), ou o caminho de um manequim.json")
    p.add_argument("--colors", help="outra rampa, ou duas: neon, ou neon,eletrico (fx.py effects lista)")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--size", type=int, help="o lado maior do desenho, em pixels, de 16 a 256")
    p.add_argument("--lock", action="store_true", help="leva as cores à paleta do projeto")
    p = sub.add_parser("particles", help="partículas soltas para o sistema de partículas do motor")
    p.set_defaults(fn=cmd_particles)
    p.add_argument("--out", required=True)
    p.add_argument("--colors", required=True)
    p.add_argument("--shapes")
    p.add_argument("--cell", type=int, default=9, choices=(5, 7, 9, 11, 13, 15))
    p.add_argument("--life", type=int, default=6, choices=range(2, 13), metavar="2-12")
    ES.add_command(sub, ES.cmd_style)
    novo2 = sub.add_parser("mannequins", help="lista os manequins prontos e as formas")
    novo2.set_defaults(fn=cmd_mannequins)
    p = novo("mannequin", cmd_mannequin, "o manequim cinza animado de um efeito")
    p.add_argument("--from", dest="origem", help="um manequim pronto, ou o caminho de um manequim.json")
    p.add_argument("--frames", choices=("4", "8", "ambos"), default="8")
    p = novo("check", cmd_check, "lê uma imagem que a pessoa já tem, tira o fundo e separa em partes")
    p.add_argument("--image", help="a imagem: PNG transparente, ou com fundo de uma cor só")
    p.add_argument("--from", dest="origem", help="a receita mais parecida, na primeira vez: " + ", ".join(receitas()))
    p.add_argument("--pixel", type=float, help="o tamanho do pixel do desenho na imagem, se a medida sair errada")
    p.add_argument("--size", type=int, help="reduz o desenho para este lado maior, em pixels")
    p.add_argument("--colors", type=int, help="no máximo tantas cores (padrão 32)")
    p.add_argument("--fill", action="store_true", help="fecha os vãos vazios em volta do núcleo")
    p.add_argument("--keep", action="store_true", help="mantém o 'onde' que já está em efeito.json")
    novo("parts", cmd_parts, "mostra as partes com o 'onde' atual")
    p = novo("animate", cmd_animate, "anima as partes e monta a folha")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--lock", action="store_true", help="leva as cores à paleta do projeto")
    novo("status", cmd_status, "o que falta")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
