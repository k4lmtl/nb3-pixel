"""Ferramentas da skill nb3-particle: efeitos e partículas em pixel art.

O caminho principal: o site grátis do Gemini pinta UMA imagem do efeito, e o código separa a pintura em partes e anima.
Um efeito mora numa pasta (pixel_efeitos/<nome>/) com efeito.json, analise/ (o que a referência ensinou), raw/ (a pintura),
partes/ (a pintura limpa, o mapa e as partes) e out/ (a folha, o brilho, o .meta.json e o GIF).

    python fx.py doctor                                                  (confere o ambiente; primeiro passo da sessão)
    python fx.py effects                                                 (receitas de pintura, movimentos e efeitos por código)
    python fx.py analyze   --effect pixel_efeitos/x --ref ref.gif [--cols 8 --rows 1] [--crop x,y,w,h]
    python fx.py paint     --effect pixel_efeitos/x --from manequim|buraco_negro|explosao [--look energia|pintado] [--colors neon,eletrico]
    python fx.py prompt    --effect pixel_efeitos/x [--colors gelo]      (a guia e o prompt, com as cores pedidas ao site)
    python fx.py check     --effect pixel_efeitos/x [--size 64] [--fine] [--keep]   (confere, limpa e separa em partes)
    python fx.py parts     --effect pixel_efeitos/x                      (mostra as partes de novo, depois de mudar 'onde')
    python fx.py recolor   --effect pixel_efeitos/x --colors explosao [--to pixel_efeitos/y]   (só o que já foi pintado: troca as cores por código)
    python fx.py animate   --effect pixel_efeitos/x [--frames 4|8|12|16]
    python fx.py status    --effect pixel_efeitos/x

Só por código, sem o site:
    python fx.py new       --effect pixel_efeitos/x --from portal [--colors veneno,aqua]
    python fx.py draw      --effect pixel_efeitos/x [--frames 4|8|12|16] [--size 64]
    python fx.py particles --out pixel_efeitos/soltas --colors brasa [--shapes faisca,ponto]
    python fx.py style     --from pixel_efeitos/x                        (o estilo do projeto; --new cria)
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
        return n > 0 and pin > 0, f"{n} efeitos por código, todos desenham; {pin} receitas de pintura", "baixe a skill de novo"

    def tools():
        import analise, anima, camadas, chave, cores, energia, fios, grade, manequim, palette, pintura, prompts, segue, snap, vaos, visual  # noqa: F401,E401
        return True, "analise, anima, camadas, chave, cores, grade, palette, pintura, prompts, snap", ""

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
import chave as CH  # noqa: E402
import cores as C  # noqa: E402
import efeitos as E  # noqa: E402
import energia as EG  # noqa: E402
import estilo as ES  # noqa: E402
import fios as F  # noqa: E402
import palette as PAL  # noqa: E402
import pintura as Z  # noqa: E402
import vaos as V  # noqa: E402
import visual as VI  # noqa: E402
import manequim as M  # noqa: E402
import segue as SG  # noqa: E402
import prompts as P  # noqa: E402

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
    juntos = [soma(q, b, cima=0.0 if e.get("visual") == "energia" else 0.3) for q, b in zip(quadros, halos)]
    grava_gif(juntos, base + ".gif", ms, e["repete"], escala_de(w, h, 256 if max(w, h) <= 64 else 440), 0 if e["repete"] else 500)
    prova = [np.dstack([j, np.full(j.shape[:2], 255, np.uint8)]) for j in juntos]
    A.folha_numerada(prova, os.path.join(pasta, "quadros.png"), lado=max(168, 2 * max(w, h)))
    return meta


# ---------------------------------------------------------------- effects / new
def cmd_effects(a):
    print("RECEITAS DE PINTURA (fx.py paint --from <nome>):")
    for nome in receitas():
        e = le_pintado(os.path.join(RECEITAS, nome + ".json"))
        print(f"  {nome:<14} {e['titulo']}: {'repete' if e['repete'] else 'pintura no pico, toca uma vez'}; partes: {', '.join(p['nome'] for p in e['partes'])}")
    print("MOVIMENTOS de uma parte que se repete ('move'):")
    for t, campos in N.MOVES.items():
        print(f"  {t:<11} {campos or '-'}")
    print("DEPOIS DO PICO ('fim'):")
    for t, campos in N.FINS.items():
        print(f"  {t:<11} {campos or '-'}")
    print("EFEITOS POR CÓDIGO (fx.py new --from <nome>):")
    for nome in E.biblioteca():
        e = E.ler(os.path.join(E.SKILL, "efeitos", nome + ".json"))
        print(f"  {nome:<14} {e['titulo']}: {e['w']}x{e['h']}, {'repete' if e['repete'] else 'toca uma vez'}, "
              f"{e['duracao']} ms; camadas: {', '.join(c['tipo'] for c in e['camadas'])}")
    print("CAMADAS (EFEITOS.md diz o que cada campo faz):")
    for t, campos in E.CAMPOS.items():
        print(f"  {t:<11} {campos}")
    print("FORMAS DE PARTÍCULA:", ", ".join(K.FORMAS))
    print("RAMPAS DE COR:", ", ".join(C.RAMPAS))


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
    if a.origem and a.colors:
        print("OLHE: 'en' e as regras ainda falam do efeito de origem; confira se citam cor ou forma que mudou")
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


# ---------------------------------------------------------------- pintura única (site do Gemini)
SITE = {"16:9": (1344, 756), "4:3": (1152, 864), "1:1": (1024, 1024)}
RECEITAS = os.path.join(E.SKILL, "receitas")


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


def le_pintado(ref):
    """O efeito pintado (tipo: pintura) de uma pasta, de um arquivo ou de uma receita."""
    p = os.path.join(ref, "efeito.json") if os.path.isdir(ref) else ref if os.path.exists(ref) else os.path.join(RECEITAS, ref + ".json")
    if not os.path.exists(p):
        raise SystemExit(f"não achei '{ref}'. Receitas de pintura: {', '.join(receitas())}")
    try:
        e = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as x:
        raise SystemExit(f"{p} não é um JSON válido: {x}")
    if e.get("tipo") != "pintura":
        raise SystemExit(f"{p} é um efeito desenhado por código: use fx.py draw. Para pintar, fx.py paint cria um efeito de pintura")
    ruim = [f"falta '{k}'" for k in ("nome", "en", "cor_en", "quadros", "duracao", "repete", "cores", "formato", "grade", "ocupa", "partes") if k not in e]
    if not ruim:
        if e["quadros"] not in E.QUADROS:
            ruim.append(f"quadros: {', '.join(map(str, E.QUADROS))}")
        if e["formato"] not in SITE:
            ruim.append(f"formato: {', '.join(SITE)}")
        if any(o > g - max(4, 0.07 * g) for o, g in zip(e["ocupa"], e["grade"])):
            ruim.append("ocupa: deixe alguns blocos livres de cada lado da grade")
        for v in e["cores"].values():
            try:
                C.rampa(v)
            except SystemExit as x:
                ruim.append(str(x))
        nomes = [p.get("nome") for p in e["partes"]]
        if len(set(nomes)) < len(nomes):
            ruim.append("duas partes com o mesmo nome")
        for q in e["partes"]:
            falta = [k for k in ("nome", "nome_en", "en") if not q.get(k)]
            if falta:
                ruim.append(f"parte {q.get('nome')}: falta {', '.join(falta)}")
            base = set("nome papel nome_en en onde vez circulo elipse nota".split())
            if e["repete"]:
                if q.get("move", "parado") not in N.MOVES:
                    ruim.append(f"parte {q['nome']}: move '{q.get('move')}' não existe: {', '.join(N.MOVES)}")
                    continue
                base |= {"move"} | set(N.MOVES[q.get("move", "parado")].split())
                f = q.get("frente_de")
                if f and f not in nomes:
                    ruim.append(f"parte {q['nome']}: frente_de '{f}' não é uma parte")
            else:
                f = q.get("fim", "abre")
                if f not in N.FINS:
                    ruim.append(f"parte {q['nome']}: fim '{f}' não existe: {', '.join(N.FINS)}")
                    continue
                base |= set(N.FINS[f].split()) | set(N.FIM_COMUM.split())
            extra = set(q) - base
            if extra:
                ruim.append(f"parte {q['nome']}: campo que ela não lê: {', '.join(sorted(extra))}")
    if ruim:
        raise SystemExit(f"o efeito {p} tem problemas:\n  " + "\n  ".join(ruim))
    e["_path"] = os.path.abspath(p)
    return e


def grava_pintado(e, fp):
    e = {k: v for k, v in e.items() if k != "_path"}
    partes = e.pop("partes")
    txt = json.dumps(e, ensure_ascii=False, indent=1)[:-2] + ',\n "partes": [\n  '
    txt += ",\n  ".join(json.dumps(c, ensure_ascii=False) for c in partes) + "\n ]\n}\n"
    open(fp, "w", encoding="utf-8").write(txt)


# ---------------------------------------------------------------- manequins
MANEQUINS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manequins")
FUNDO_MANEQUIM = (48, 52, 72)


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
    dur = m.get("duracao") or (m.get("pintura") or {}).get("duracao") or (800 if m["repete"] else 640)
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
            print("OLHE: o movimento encosta na borda da grade (192x108); num quadro que não é o mais cheio isso não atrapalha a guia")
    print("MANEQUIM OK: mostre a prévia; aprovado, fx.py paint --effect <pasta> --from manequim")


def efeito_do_manequim(d, m):
    """O efeito.json de um manequim: as partes dele, com o que o catálogo já sabe da pintura."""
    lab, _, _ = M.desenha(m, m["cheio"])
    yy, xx = np.nonzero(lab >= 0)
    pt = m.get("pintura") or {}
    if m["nome"] in receitas():                                 # buraco negro e explosão têm receita e movimento próprios
        e = le_pintado(os.path.join(RECEITAS, m["nome"] + ".json"))
        e.pop("_path")
    else:
        e = {"nome": "", "titulo": m["titulo"], "tipo": "pintura", "en": pt.get("en", "ESCREVA: o efeito, em inglês"), "quadros": 8,
             "duracao": pt.get("duracao", 800), "repete": m["repete"], "cores": pt.get("cores", {"principal": "ouro"}),
             "cor_en": pt.get("cor_en") or VI.cor_pintado(pt.get("cores", {"principal": "ouro"}), (m.get("fios") or {}).get("onde_cor") or ()), "formato": "16:9",
             "grade": list(M.GRADE), "ocupa": [], "brilho": {"raio": 0.14, "forca": 0.85}, "regras": [m["movimento"]], "partes": []}
        if pt.get("energia"):
            e["energia"] = pt["energia"]
        ds = pt.get("partes", {})
        t = m["cheio"]
        nela = {i for i, *_ in M.formas_de(m, t)} | {i for i, *_ in M.pedacos_de(m, t)}
        for i, p in enumerate(m["partes"]):
            if i not in nela:                                 # não aparece no quadro mais cheio, então o site não a pinta
                print(f"OLHE: a parte '{p['nome']}' não está no quadro {t + 1}, que vai como guia; ela fica fora da pintura")
                continue
            x = {"nome": p["nome"], "nome_en": p["nome_en"], "en": ds.get(p["nome"], "ESCREVA: como o site pinta esta parte"),
                 "onde": {"manequim": True}}
            x["move" if m["repete"] else "fim"] = "segue"
            e["partes"].append(x)
    e["ocupa"] = [int(np.ptp(xx)) + 1, int(np.ptp(yy)) + 1]
    return e


def mascaras_de(e, d, q):
    """As partes da pintura. As que têm onde.manequim vêm do manequim; qualquer outro 'onde' vale mais que ele."""
    m = manequim_de(d)
    seg = [p for p in e["partes"] if (p.get("onde") or {}).get("manequim")]
    if not (m and seg):
        return Z.separa(q, Z.pedacos(q), e["partes"])
    enc = tuple(e.get("encaixe") or SG.encaixa(q, m))
    dele = SG.mascaras(q, m, enc)
    a_mao, _ = Z.separa(q, Z.pedacos(q), [p for p in e["partes"] if p not in seg])
    livre = (q[..., 3] > 0) & ~np.any([v for v in a_mao.values()] or [np.zeros(q.shape[:2], bool)], 0)
    out = {p["nome"]: (dele[p["nome"]] & livre if p in seg else a_mao[p["nome"]]) for p in e["partes"]}
    return out, (q[..., 3] > 0) & ~np.any(list(out.values()), 0)


def veste(e, visual, cores=None, grade=None):
    """Põe no efeito o visual (visual.py): a grade, as palavras de cada parte e as cores. cores: rampas, na ordem de 'cores'."""
    x = e.pop("energia", None) or {}
    if visual == "energia":
        e["brilho"] = x.get("brilho") or {"raio": 0.2, "forca": 1.7}
    antes, velha, e["visual"] = e.get("visual"), e["grade"], visual
    e["grade"] = list(grade) if grade and visual == "energia" and e["formato"] == "16:9" else VI.grade_de(visual, e["formato"])
    k = e["grade"][0] / velha[0]
    e["ocupa"] = [max(8, round(v * k)) for v in e["ocupa"]]
    if visual == "energia":
        e["en"] = x.get("en", e["en"])
        e["cores"] = x.get("cores", e["cores"])
        for p in e["partes"]:
            p["en"] = (x.get("partes") or {}).get(p["nome"], p["en"])
    if cores:
        nomes = [c.strip() for c in cores.split(",") if c.strip()]
        e["cores"] = dict(zip(("principal", "segunda"), nomes[:2]))
        [C.rampa(c) for c in nomes]
    if cores or visual == "energia" != antes:
        e["cor_en"] = VI.cor_en(e["cores"], *([x["segunda"]] if x.get("segunda") else [])) if visual == "energia" else VI.cor_pintado(e["cores"])


def cmd_paint(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if os.path.exists(fp):
        raise SystemExit(f"já existe: {fp}")
    # o nome de uma receita vale mais que uma pasta de mesmo nome aqui
    if a.origem == "manequim":
        m = manequim_de(d)
        if not m:
            raise SystemExit("esta pasta não tem manequim: fx.py mannequin --effect <pasta> --from <pronto>")
        e = efeito_do_manequim(d, m)
    else:
        e = le_pintado(os.path.join(RECEITAS, a.origem + ".json") if a.origem in receitas() else a.origem)
        m = manequim_de(d)
        if not m and a.origem in receitas() and a.origem in manequins() and (a.look or "energia") == "energia":
            os.makedirs(d, exist_ok=True)                        # a guia rasgada sai do manequim de mesmo nome
            shutil.copyfile(os.path.join(MANEQUINS, a.origem + ".json"), os.path.join(d, "manequim.json"))
            m = manequim_de(d)
    e["nome"] = os.path.basename(d)
    veste(e, a.look or e.get("visual") or "energia", a.colors, (m.get("fios") or {}).get("grade") if m else None)
    if a.frames:
        e["quadros"] = a.frames
    os.makedirs(os.path.join(d, "raw"), exist_ok=True)
    grava_pintado(e, fp)
    print(fp)
    print("reescreva en, cor_en, cores, regras e as partes para ESTE efeito (PINTURA.md); a receita é só o ponto de partida")


def chave_da(e):
    cores = np.concatenate([C.rampa(v) for v in e["cores"].values()])
    if e.get("fundo"):
        return e["fundo"], CH.distancia(cores, e["fundo"])
    return CH.escolhe(cores)


def cmd_prompt(a):
    e = le_pintado(a.effect)
    d = os.path.dirname(e["_path"])
    if d == os.path.abspath(RECEITAS):
        raise SystemExit("crie o efeito antes: fx.py paint --effect pixel_efeitos/<nome> --from " + e["nome"])
    if a.colors:                                                     # outra cor: é o pedido ao site que muda, e o fundo com ele
        nomes = [c.strip() for c in a.colors.split(",") if c.strip()]
        if not 1 <= len(nomes) <= 2:
            raise SystemExit("--colors leva uma ou duas rampas (fx.py effects lista)")
        [C.rampa(c) for c in nomes]
        e["cores"] = dict(zip(("principal", "segunda"), nomes))
        e["cor_en"] = VI.cor_en(e["cores"]) if e.get("visual") == "energia" else VI.cor_pintado(e["cores"])
        grava_pintado(e, os.path.join(d, "efeito.json"))
    ch, dist = chave_da(e)
    st = ES.find_and_load(d)
    txt = ""
    if st and st.get("palette"):
        txt = f"\n- The effect belongs in a game with this palette: {st['palette'].strip().rstrip('.')}. Keep the colors above."
    px = SITE[e["formato"]][0] / e["grade"][0]
    if not e.get("regras"):
        print("OLHE: sem 'regras'. O que a referência ensinou entra em regras, e em inglês em regras_en")
    if dist < CH.LONGE:
        print(f"OLHE: o fundo {ch} está a {dist:.0f}° de uma cor do efeito; a borda dessa cor pode sumir com ele")
    m = manequim_de(d)
    if any("ESCREVA" in str(v) for v in [e["en"]] + ([] if e.get("visual") == "energia" else [e["cor_en"]] + [p["en"] for p in e["partes"]])):
        raise SystemExit("ainda há 'ESCREVA' em efeito.json: descreva o efeito, as cores e cada parte em inglês (PINTURA.md)")
    rasga = e.get("visual") == "energia"
    if rasga and not m:
        raise SystemExit("o visual energia pinta por cima da guia rasgada, e ela sai do manequim: fx.py mannequin --effect <pasta> --from <o mais parecido>, ou fx.py paint --look pintado")
    if m:
        guia = os.path.join(d, "refs", "guia.png")
        os.makedirs(os.path.dirname(guia), exist_ok=True)
        if rasga:
            g = F.imagem(F.guia_de(m, e["grade"]), CH.CHAVES[ch])
        else:
            g = M.imagem(m, m["cheio"], CH.CHAVES[ch])
        Image.fromarray(g).resize(SITE["16:9"], Image.NEAREST).save(guia)
        print("ANEXAR: IMAGEM 1 =", guia, "(a guia rasgada, no quadro mais cheio)" if rasga else "(o manequim no quadro mais cheio)")
    else:
        print("ANEXAR: nada. A pintura sai só do texto")
    print("FORMATO:", e["formato"])
    print("SALVAR COMO:", os.path.join(d, "raw", "pintura.png"))
    print("PROMPT:")
    print(P.rasgada(e, ch, dist, px, m, txt) if rasga else P.pintura(e, ch, dist, px, txt, m))


def cmd_check(a):
    e = le_pintado(a.effect)
    d = os.path.dirname(e["_path"])
    arq = a.image or os.path.join(d, "raw", "pintura.png")
    if not os.path.exists(arq):
        raise SystemExit(f"falta a imagem do site: {arq}")
    img = np.asarray(Image.open(arq).convert("RGB")).astype(float)
    H, W = img.shape[:2]
    erro, nota = [], []
    if min(H, W) < 380:
        raise SystemExit(f"a imagem tem só {W}x{H}: é uma miniatura; baixe a original do site")
    k, puro = Z.fundo_de(img)
    print(f"imagem {W}x{H}; fundo {'#%02X%02X%02X' % tuple(int(v) for v in k)} em {puro:.0f}% da borda")
    if puro < 90:
        print("FUNDO: não é uma cor lisa, ou o desenho sai da imagem")
        print("CHECK: GERAR DE NOVO (FUNDO)")
        return
    ch, _ = chave_da(e)
    velho = chave_da({**e, "cores": e["cores_da_pintura"]})[0] if e.get("cores_da_pintura") else ch
    if min(np.abs(k - np.array(CH.CHAVES[c])).max() for c in (ch, velho)) > 60:
        nota.append(f"o fundo não é o {ch} pedido; usei a cor que veio")
    if min(np.abs(k - np.array(CH.CHAVES[c])).max() for c in (ch, velho)) > 60 and np.ptp(k) < 110:
        nota.append("fundo sem cor viva: veja se ele não ficou preso nos vãos nem comeu o desenho")
    pede = W / e["grade"][0]
    per, claro = Z.pixel_de(img, pede)
    z = max(1, round(pede / per)) if claro else 1
    print(f"pixel do desenho: ~{per:.1f} px (o pedido era {pede:.1f})" if claro else "o site não desenhou numa grade regular; li na grade pedida")
    if z > 1:
        nota.append(f"pixel {z}x mais fino que o pedido; juntei de {z} em {z}" + ("" if a.fine else " (--fine fica com o fino)"))
        z = 1 if a.fine else z
    elif claro and per > 1.3 * pede:
        nota.append("pixel mais grosso que o pedido: menos detalhe")
    q = Z.junta_blocos(Z.tira_fundo(Z._amostra(img, per), k), z)
    if (q[..., 3] > 0).sum() < 150:
        print("VAZIO: quase não há desenho")
        print("CHECK: GERAR DE NOVO (VAZIO)")
        return
    op = q[..., 3] > 0
    if manequim_de(d):
        cc = q[op][:, :3].astype(int)
        cinza = (np.ptp(cc, axis=1) < 18).mean()
        if cinza > 0.7 and "fumaca" not in e["cores"].values():
            print(f"MANEQUIM: {100 * cinza:.0f}% do desenho continua cinza; o site devolveu o manequim em vez de pintar")
            erro.append("MANEQUIM")
    if max(op[0].sum(), op[-1].sum(), op[:, 0].sum(), op[:, -1].sum()) >= 4:
        print("CORTADO: o desenho sai da imagem")
        erro.append("CORTADO")
    nd = Z.desenhos(q)
    if nd > 1:
        print(f"VÁRIOS: {nd} desenhos lado a lado; o pedido é uma pintura só")
        erro.append("VÁRIOS")
    man = manequim_de(d)
    tipo = (man.get("fios") or {}).get("tipo") if man and e.get("visual") == "energia" else None
    proprio, orbita = bool(tipo), tipo == "orbita"                   # guias com campo próprio: a animação delas não separa partes
    oy, ox = np.nonzero(q[..., 3].any(1))[0][0], np.nonzero(q[..., 3].any(0))[0][0]
    H0, W0 = q.shape[:2]
    q = Z.recorta(q, 1)
    # a guia rasgada vai pixel a pixel: a pintura volta no lugar dela, então o encaixe já se sabe
    exato = None if a.size or not man else (W0 / M.GRADE[0], W0 / 2 - max(0, ox - 1), H0 / 2 - max(0, oy - 1))
    if a.size:
        q = Z.reduz_para(q, a.size)
    q = Z.cores_de(q, a.colors or (28 if orbita else VI.CORES[e.get("visual", "pintado")]))
    if e.get("visual") == "energia" and not orbita:
        q, bate = EG.leva(q, e["cores"])
        if bate < 0.9 and e.get("cores_da_pintura"):                     # a pintura veio nas cores antigas, e o efeito foi recolorido depois
            q, bate = EG.leva(q, e["cores_da_pintura"])
            if bate >= 0.9:
                q = C.recolore(q, e["cores_da_pintura"], e["cores"])
                print("recolorida: " + nomes_de(e["cores_da_pintura"]) + " para " + nomes_de(e["cores"]))
        print(f"cores pedidas: {100 * bate:.0f}% do desenho" + ("; levei tudo às cores exatas das rampas" if bate >= 0.9 else ""))
        if bate < 0.9:
            nota.append("veio com outras cores; a luz corre por mistura, sem os degraus e as lascas do visual energia")
    h, w = q.shape[:2]
    r, _ = A.medir([q])
    print(f"desenho: {w}x{h} no pixel dele, {r['cor']['tons']} tons, leque de {r['cor']['leque']:.0f}° de cor")
    if r["cor"]["tons"] < 4:
        nota.append("poucos tons")
    if e.get("visual") == "energia":
        ct = Z.contraste(q)
        print(f"contraste entre vizinhos: {ct:.3f} (o traço de energia fica acima de 0.07)")
        if ct < 0.06:
            nota.append("pouco contraste entre os fios: veio mais pintado do que o pedido")
    if r["cor"]["contorno_claro"] > 0.6 and r["cor"]["borda_menos_miolo"] > 0.12:
        nota.append("contorno claro em volta")
    if erro:
        print("CHECK: GERAR DE NOVO (" + ", ".join(erro) + ")")
        return
    p = os.path.join(d, "partes")
    os.makedirs(p, exist_ok=True)
    folga = max(3, round((0.24 if e.get("visual") == "energia" else 0.09) * max(w, h))) if e["repete"] else max(3, round(0.46 * max(w, h)))
    seg = man if any((x.get("onde") or {}).get("manequim") for x in e["partes"]) else None
    enc = F.registra(q, man, e["grade"], exato) if exato and e.get("visual") == "energia" else None
    if proprio and not enc:
        nota.append("a pintura saiu do lugar da guia; leio as partes pela forma, e o movimento é o mais simples")
        proprio = orbita = False
    if seg:
        folga = max(folga, SG.folga(seg, enc or SG.encaixa(q, seg)))
    q = np.pad(q, ((folga, folga), (folga, folga), (0, 0)))
    if enc:
        enc = (enc[0], enc[1] + folga, enc[2] + folga)
        print(f"a pintura ficou no lugar da guia: {100 * F.cobre(q, man, e['grade'], enc):.0f}% de sobreposição")
    if proprio:
        Image.fromarray(q).save(os.path.join(p, "limpa.png"))
        e["encaixe"] = [round(float(x), 4) for x in enc]
        grava_pintado(e, os.path.join(d, "efeito.json"))
        print("CHECK OK" + (f", mas olhe ({'; '.join(nota)})" if nota else "") + "; o movimento vem da própria guia, não há partes a separar: rode fx.py animate")
        return
    e.pop("encaixe", None)
    nuc = Z.acha_nucleo(q) if any(x.get("papel") == "nucleo" for x in e["partes"]) else None
    if nuc:
        fr = V.buracos(q, nuc[:2], nuc[2])
        px = int(sum(x.sum() for x in fr))
        if fr and a.fill:
            q = V.fecha(q, fr, nuc[:2])
            print(f"vãos vazios em volta do núcleo: {px} px fechados com fios nas cores da pintura")
        elif fr:
            nota.append(f"{px} px de vão vazio em volta do núcleo; --fill fecha com fios nas cores da pintura")
    Image.fromarray(q).save(os.path.join(p, "limpa.png"))
    print("CHECK OK" + (f", mas olhe ({'; '.join(nota)})" if nota else ""))
    if seg:
        e["encaixe"] = [round(float(x), 4) for x in enc or SG.encaixa(q, seg)]
        grava_pintado(e, os.path.join(d, "efeito.json"))
        a1 = SG.M.desenha(seg, seg["cheio"])[0] >= 0
        lab = SG.rotula(q, seg, e["encaixe"]) >= 0
        s0, x0, y0 = e["encaixe"]
        yy, xx = np.nonzero(a1)
        gy, gx = np.floor((yy + 0.5 - M.GRADE[1] / 2) * s0 + y0).astype(int).clip(0, q.shape[0] - 1), np.floor((xx + 0.5 - M.GRADE[0] / 2) * s0 + x0).astype(int).clip(0, q.shape[1] - 1)
        bate = 100 * lab[gy, gx].mean()
        print(f"a pintura cobre {bate:.0f}% do manequim" + ("" if bate >= 80 else "   <- OLHE: a pose ou a proporção mudou; confira as partes, ou gere de novo"))
    elif a.keep and all(x.get("onde") for x in e["partes"]):
        print("fiquei com o 'onde' que já estava em efeito.json (--keep)")
    else:
        aviso = Z.propoe(q, Z.pedacos(q), e["partes"])
        N.completa(e["partes"])
        grava_pintado(e, os.path.join(d, "efeito.json"))
        for x in aviso:
            print("PARTES, OLHE:", x)
    mostra_partes(d, e)


def nomes_de(cores):
    return " e ".join(v if isinstance(v, str) else "cores à mão" for v in cores.values())


def cmd_recolor(a):
    """Troca as cores de uma pintura conferida, sem gerar de novo: cada tom vai para o mesmo degrau da rampa nova."""
    e = le_pintado(a.effect)
    d = os.path.dirname(e["_path"])
    carrega_limpa(d)
    nomes = [c.strip() for c in a.colors.split(",") if c.strip()]
    if not 1 <= len(nomes) <= 2:
        raise SystemExit("--colors leva uma ou duas rampas (fx.py effects lista)")
    [C.rampa(c) for c in nomes]
    if a.to:
        novo = pasta_de(a.to)
        if os.path.exists(novo):
            raise SystemExit(f"já existe: {novo}")
        shutil.copytree(d, novo, ignore=shutil.ignore_patterns("out", "out_*"))
        d, e["nome"] = novo, os.path.basename(novo)
    velhas = e["cores"]
    e["cores"] = dict(zip(("principal", "segunda"), nomes))
    if len(e["cores"]) > len(velhas):
        print("OLHE: a pintura tem uma família de cor só; a segunda rampa não entra")
    q = C.recolore(carrega_limpa(d), velhas, e["cores"])
    Image.fromarray(q).save(os.path.join(d, "partes", "limpa.png"))
    e.setdefault("cores_da_pintura", velhas)
    e["cor_en"] = VI.cor_en(e["cores"]) if e.get("visual") == "energia" else VI.cor_pintado(e["cores"])
    grava_pintado(e, os.path.join(d, "efeito.json"))
    print(f"{d}: {nomes_de(velhas)} para {nomes_de(e['cores'])}; o brilho acompanha")
    print("RECOLOR OK; rode fx.py animate")


def carrega_limpa(d):
    p = os.path.join(d, "partes", "limpa.png")
    if not os.path.exists(p):
        raise SystemExit("falta a pintura conferida: rode fx.py check")
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def mostra_partes(d, e):
    q = carrega_limpa(d)
    mapa = Z.pedacos(q)
    masc, sobra = mascaras_de(e, d, q)
    p = os.path.join(d, "partes")
    Z.mapa_figura(q, mapa, os.path.join(p, "mapa.png"))
    Z.partes_figura(q, masc, sobra, os.path.join(p, "partes.png"))
    tot = (q[..., 3] > 0).sum()
    for n, m in masc.items():
        print(f"  {n}: {int(m.sum())} px ({100 * m.sum() / tot:.0f}%)" + ("   <- VAZIA" if not m.any() else ""))
    if sobra.any():
        print(f"  SEM PARTE: {int(sobra.sum())} px   <- não vão aparecer na animação")
    print("abra", os.path.join(p, "mapa.png"), "(pedaços e coordenadas) e", os.path.join(p, "partes.png"), "(uma parte por célula)")
    print("PARTES: confira cada célula; para corrigir, mude 'onde' em efeito.json (PINTURA.md) e rode fx.py parts")
    return q, masc


def cmd_parts(a):
    e = le_pintado(a.effect)
    mostra_partes(os.path.dirname(e["_path"]), e)


def cmd_animate(a):
    e = le_pintado(a.effect)
    d = os.path.dirname(e["_path"])
    n = a.frames or e["quadros"]
    q = carrega_limpa(d)
    man = manequim_de(d)
    orbita = (man.get("fios") or {}).get("tipo") if man and e.get("visual") == "energia" and e.get("encaixe") else None
    if not orbita and not all(x.get("onde") for x in e["partes"]):
        sem = [x["nome"] for x in e["partes"] if not x.get("onde")]
        print("OLHE: sem 'onde', não entram na animação: " + ", ".join(sem))
    if not orbita and not any(x.get("onde") for x in e["partes"]):
        raise SystemExit("nenhuma parte separada: rode fx.py check ou escreva 'onde' (PINTURA.md)")
    masc = None if orbita else mascaras_de(e, d, q)[0]
    ys, xs = np.nonzero(q[..., 3])
    nuc = next((x["circulo"] for x in e["partes"] if x.get("circulo")), None)
    if e.get("centro"):
        cx, cy = e["centro"]
    elif orbita:
        cx, cy = e["encaixe"][1:]
    elif nuc:
        cx, cy = nuc[:2]
    else:
        L = q[ys, xs, :3] @ Z.PESO                           # o coração: a média puxada para o mais claro
        pw = np.maximum(L, 1) ** 2
        cx, cy = float((xs * pw).sum() / pw.sum()) + 0.5, float((ys * pw).sum() / pw.sum()) + 0.5
    if orbita:
        qs, cl = F.anima_estouro(q, e["cores"], e["encaixe"], n) if orbita == "estouro" else (F.anima_orbita(q, man["fios"], e["encaixe"], n), None)
    elif man and any(p.get("move") == "segue" or p.get("fim") == "segue" for p in e["partes"]):
        qs, cl = SG.anima(q, man, tuple(e["encaixe"]), masc, n, e["cores"] if e.get("visual") == "energia" else None), None
    elif e["repete"]:
        qs, cl = N.repete(q, e["partes"], masc, n), None
    else:
        qs, cl = N.pico(q, e["partes"], masc, n, (cx, cy), e.get("clarao", True), e.get("fumaca"), e.get("semente", 3))
    if a.lock:
        qs, longe = trava(qs, ES.find_and_load(d))
        print(f"cores levadas à paleta do projeto; {longe:.0f}% dos pixels do pior quadro estavam longe dela")
    b = e.get("brilho") or {}
    neon = e.get("visual") == "energia"
    R = min(np.ptp(ys), np.ptp(xs)) / 2
    raio, forca = max(0.8, b.get("raio", 0.14) * R), b.get("forca", 0.8)
    # um recorte só para todos os quadros, com folga de um pixel, ou do tamanho do halo no visual energia
    f = 1 + (int(np.ceil(2.4 * raio)) if neon else 0)
    m = np.any([x[..., 3] > 0 for x in qs], 0)
    yy, xx = np.nonzero(m)
    y0, y1, x0, x1 = max(0, yy.min() - f), yy.max() + 1 + f, max(0, xx.min() - f), xx.max() + 1 + f
    qs = [x[y0:y1, x0:x1] for x in qs]
    h, w = qs[0].shape[:2]
    luz = C.BRILHO.get(next((v for v in e["cores"].values() if isinstance(v, str)), "")) if neon else None
    halos = [halo_de(x, raio, forca, 0.5 if neon else 0.35, luz) for x in qs]
    pasta = os.path.join(d, "out" if n == e["quadros"] else f"out_{n}q")
    extra = {"origem": "pintura única do Gemini, animada por código"}
    if not e["repete"]:
        extra["quadro_do_pico"] = N.horas(n) if not man else int(np.argmin([abs(t - man["cheio"]) for t in M.horas(man, n)]))
    meta = grava(e, qs, halos, pasta, e["nome"], n, (cx - x0, cy - y0), cl, extra)
    r, mk = A.medir(qs, [meta["ms"]] * n)
    r["repete"] = bool(e["repete"])
    print("muda até o quadro seguinte (%): " + " ".join(f"{100 * x:.0f}" for x in r["muda"]))
    ruim = A.avisos(r, qs, mk, e["repete"], cl, e.get("aceita") or ())
    for k, v in ruim:
        print(f"OLHE {k}: {v}")
    print(f"folha: {os.path.join(pasta, e['nome'] + '.png')} ({n} quadros de {w}x{h}, {meta['ms']} ms); GIF e quadros.png na mesma pasta")
    print("ANIMACAO OK" + (f", mas olhe ({', '.join(k for k, _ in ruim)})" if ruim else "") + "; abra quadros.png e compare com partes/limpa.png antes de mostrar")


def cmd_status(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if not os.path.exists(fp):
        raise SystemExit(f"não há efeito em {d}: fx.py paint (pintado) ou fx.py new (por código)")
    tipo = json.load(open(fp, encoding="utf-8")).get("tipo")
    refs = referencias(d)
    print("análise:", ", ".join(r["nome"] for r in refs) or "nenhuma referência ainda (fx.py analyze)")
    if tipo != "pintura":
        cod = [f for f in sorted(os.listdir(d)) if f.startswith("codigo")]
        print("por código:", ", ".join(cod) or "falta desenhar (fx.py draw)")
        return
    e = le_pintado(d)
    tem = lambda *p: os.path.exists(os.path.join(d, *p))
    print(f"{e['nome']}: pintado, {'repete' if e['repete'] else 'pintura no pico'}, {e['quadros']} quadros, {len(e['partes'])} partes")
    print("pintura:", "recebida" if tem("raw", "pintura.png") else "a gerar (fx.py prompt)")
    print("partes:", "separadas" if tem("partes", "partes.png") else "a separar (fx.py check)")
    print("animação:", "pronta em out/" if tem("out", e["nome"] + ".png") else "a fazer (fx.py animate)")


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
    p = novo("paint", cmd_paint, "cria um efeito pintado, a partir de uma receita")
    p.add_argument("--from", dest="origem", required=True, help="uma receita, ou a pasta de outro efeito pintado")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--look", choices=VI.VISUAIS, help="o visual: energia (padrão: pixel grosso, fitas rasgadas, poucas cores) ou pintado")
    p.add_argument("--colors", help="uma ou duas rampas: neon, ou neon,eletrico (fx.py effects lista)")
    p = novo("prompt", cmd_prompt, "a guia e o prompt da pintura única")
    p.add_argument("--colors", help="pede ao site outras cores: uma rampa, ou duas (fx.py effects lista)")
    p = novo("check", cmd_check, "confere a pintura, tira o fundo e separa em partes")
    p.add_argument("--image")
    p.add_argument("--size", type=int, help="reduz o desenho para este lado maior, em pixels")
    p.add_argument("--colors", type=int, help="no máximo tantas cores (padrão 14 no visual energia, 32 no pintado)")
    p.add_argument("--fine", action="store_true", help="fica com o pixel fino que o site desenhou")
    p.add_argument("--fill", action="store_true", help="fecha os vãos vazios em volta do núcleo")
    p.add_argument("--keep", action="store_true", help="mantém o 'onde' que já está em efeito.json")
    p = novo("recolor", cmd_recolor, "troca por código as cores de uma pintura pronta; para o site pintar com outras, prompt --colors")
    p.add_argument("--colors", required=True, help="a rampa nova, ou duas (fx.py effects lista)")
    p.add_argument("--to", help="grava numa pasta nova e deixa esta como está")
    novo("parts", cmd_parts, "mostra as partes com o 'onde' atual")
    p = novo("animate", cmd_animate, "anima as partes e monta a folha")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--lock", action="store_true", help="leva as cores à paleta do projeto")
    novo("status", cmd_status, "o que falta")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
