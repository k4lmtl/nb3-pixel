"""Ferramentas da skill nb3-particle: efeitos e partículas em pixel art, feitos por código.

Um efeito mora numa pasta (pixel_efeitos/<nome>/). Um pronto sai dos quadros dele; um efeito novo sai de desenho.py, escrito com as peças de
tools/pincel.py (DESENHO.md). Na pasta ficam também efeito.json, analise/ (o que a referência ensinou), partes/ e out/ (folha, brilho, GIF).

    python fx.py doctor                                                  (confere o ambiente; primeiro passo da sessão)
    python fx.py models                                                  (os 15 prontos, que são também os modelos para um efeito novo)
    python fx.py make      --effect pixel_efeitos/x --from veneno [--colors gelo] [--frames 4|8] [--size 48]      (um pronto)
    python fx.py start     --effect pixel_efeitos/x --from veneno        (um efeito novo: põe o desenho.py do modelo na pasta, para mudar)
    python fx.py make      --effect pixel_efeitos/x [--frames 4|8|12|16] (desenha, colore, anima e confere o desenho.py)
    python fx.py pieces    [chama fagulhas]                              (as peças do desenho.py, com os campos)
    python fx.py gray      --effect pixel_efeitos/x                      (o manequim: a prévia cinza do desenho.py, para julgar o movimento)
    python fx.py effects                                                 (as rampas de cor, e os efeitos em camadas)
    python fx.py analyze   --effect pixel_efeitos/x --ref ref.gif [--cols 8 --rows 1] [--crop x,y,w,h]
    python fx.py guarda    --effect pixel_efeitos/x                      (depois de mostrar: guarda a versão que o usuário viu)
    python fx.py volta     --effect pixel_efeitos/x --to 1               (volta a uma versão guardada)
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
import importlib.util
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
        lista = json.load(open(os.path.join(E.SKILL, "quadros", "quadros.json"), encoding="utf-8"))
        for nome in lista:
            tem = [os.path.exists(os.path.join(E.SKILL, *p)) for p in (("quadros", nome + ".png"), ("modelos", nome + ".py"))]
            if not all(tem):
                return False, f"o efeito {nome} está incompleto", "baixe a skill de novo"
        return n > 0 and pin > 0 and len(lista) > 0, f"{len(lista)} efeitos prontos com modelo, {n} em camadas, {pin} receitas para animar uma imagem", "baixe a skill de novo"

    def tools():
        import analise, anima, camadas, confere, cores, grade, palette, imagem, pincel, snap, vaos  # noqa: F401,E401
        return True, "analise, anima, camadas, confere, cores, imagem, pincel", ""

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
import confere as CF  # noqa: E402
import cores as C  # noqa: E402
import efeitos as E  # noqa: E402
import estilo as ES  # noqa: E402
import palette as PAL  # noqa: E402
import imagem as Z  # noqa: E402
import vaos as V  # noqa: E402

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
    juntos = [soma(q, b, cima=0.0 if e.get("tipo") in ("codigo", "manequim") else 0.3) for q, b in zip(quadros, halos)]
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
    if ruim and versoes(d):
        print(ja_visto(d, 'aceita, no efeito.json: ["NOME"]'))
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


# ---------------------------------------------------------------- as versões que o usuário viu
FORA_DA_VERSAO = ("versoes", "analise", "__pycache__")


def versoes(d):
    p = os.path.join(d, "versoes")
    return sorted(int(x) for x in os.listdir(p) if x.isdigit()) if os.path.isdir(p) else []


def _arquivos(d):
    """{caminho relativo: conteúdo} do que faz parte de uma versão."""
    out = {}
    for raiz, pastas, nomes in os.walk(d):
        pastas[:] = [x for x in pastas if x not in FORA_DA_VERSAO]
        for n in nomes:
            p = os.path.join(raiz, n)
            out[os.path.relpath(p, d)] = open(p, "rb").read()
    return out


def guarda_versao(d):
    """Copia o efeito de agora para versoes/<N>/, se ele ainda não está lá. Devolve (número, se é novo)."""
    agora = _arquivos(d)
    if not agora:
        raise SystemExit(f"não há efeito em {d}")
    for n in reversed(versoes(d)):
        if _arquivos(os.path.join(d, "versoes", str(n))) == agora:
            return n, False
    n = max(versoes(d), default=0) + 1
    for rel, dados in agora.items():
        p = os.path.join(d, "versoes", str(n), rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(dados)
    return n, True


def cmd_guarda(a):
    d = pasta_de(a.effect)
    n, novo = guarda_versao(d)
    print(f"GUARDADA: versão {n}" + ("" if novo else " (já estava)") + ". Daqui em diante, um erro que já estava nela se avisa e se pergunta antes de corrigir")


def cmd_volta(a):
    d = pasta_de(a.effect)
    tem = versoes(d)
    if a.to not in tem:
        print("versões guardadas: " + (", ".join(map(str, tem)) or "nenhuma"))
        if a.to is None:
            return
        raise SystemExit(f"não há versão {a.to}")
    ficou, _ = guarda_versao(d)
    for rel in _arquivos(d):
        os.remove(os.path.join(d, rel))
    for rel, dados in _arquivos(os.path.join(d, "versoes", str(a.to))).items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(dados)
    print(f"VOLTA OK: a versão {a.to} está no lugar" + (f"; a de antes ficou guardada como {ficou}" if ficou != a.to else ""))


def ja_visto(d, onde):
    """O que dizer de um erro num efeito que o usuário já viu. onde: em que arquivo o aceite fica."""
    v = versoes(d)
    return "" if not v else (f"O usuário já viu este efeito (versões guardadas: {', '.join(map(str, v))}). Um erro do que você acabou de mudar a pedido dele, acerte; um erro que já estava"
                             f" na versão que ele viu, avise e pergunte antes de mexer (não custa geração). Se ele aceitar, o nome do erro vai em {onde}")


# ---------------------------------------------------------------- receitas para uma imagem
RECEITAS = os.path.join(E.SKILL, "receitas")
MODELOS = os.path.join(E.SKILL, "modelos")
QUADROS = os.path.join(E.SKILL, "quadros")
FUNDO_CINZA = (48, 52, 72)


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
        raise SystemExit(f"{p} não é de uma imagem: use fx.py {'make' if e.get('tipo') in ('codigo', 'manequim') else 'draw'}")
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


# ---------------------------------------------------------------- os prontos, e um efeito novo (desenho.py)
PASSO = {"duracao": 800, "brilho": {"raio": 0.2, "forca": 1.7}}
CINZAS = [(30, 30, 34), (78, 78, 84), (118, 118, 124), (158, 158, 164), (202, 202, 206), (244, 244, 244)]


def prontos():
    return json.load(open(os.path.join(QUADROS, "quadros.json"), encoding="utf-8"))


def horas(repete, n, quadros_4=None):
    """A hora de cada quadro: de 0 a 8 no que repete, de 0 a 7 no que toca uma vez. Em 4 quadros, os que contam a história."""
    if repete:
        return [i * 8 / n for i in range(n)]
    if n == 4 and quadros_4:
        return [float(x) for x in quadros_4]
    return [i * 7 / (n - 1) for i in range(n)]


def desenho_em(d):
    """O desenho.py da pasta, já lido e conferido, ou None."""
    p = os.path.join(d, "desenho.py")
    if not os.path.exists(p):
        return None
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("desenho_do_efeito", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    falta = [k for k in ("TITULO", "REPETE", "MS", "CORES", "quadro") if not hasattr(m, k)]
    if falta:
        raise SystemExit(f"{p}: falta {', '.join(falta)} (DESENHO.md)")
    if not m.REPETE and not hasattr(m, "CHEIO"):
        raise SystemExit(f"{p}: um efeito que toca uma vez diz em CHEIO a hora do maior quadro, de 0 a 7")
    return m


def tons_em(m, t):
    """(tons, família de cor de cada pixel) do desenho na hora t."""
    q = m.quadro(float(t))
    T, f = q if isinstance(q, tuple) else (q, None)
    T = np.asarray(T)
    if T.ndim != 2 or T.min() < -1 or T.max() > 5:
        raise SystemExit(f"quadro({t}) tem de devolver uma grade de tons de -1 a 5")
    return T.astype(int), f


def cmd_models(a):
    for n, x in prontos().items():
        print(f"  {n:<13} {x['titulo']} ({'repete' if x['repete'] else 'toca uma vez'}): {x['movimento']}")
    print("Um deles como é: fx.py make --effect <pasta> --from <nome>. Um efeito novo a partir dele: fx.py start --effect <pasta> --from <nome>")


def cmd_pieces(a):
    """As peças de desenho, com os campos de cada uma."""
    import inspect
    import pincel as P
    for n, f in vars(P).items():
        if inspect.isfunction(f) and f.__module__ == "pincel" and not n.startswith("_") and (not a.nome or n in a.nome):
            doc = " ".join((f.__doc__ or "").split())
            print(f"{n}{inspect.signature(f)}" + (f"\n    {doc}" if doc else ""))


def cmd_start(a):
    """Um efeito novo: o desenho.py do modelo mais parecido, para mudar."""
    d = pasta_de(a.effect)
    p, fe = os.path.join(d, "desenho.py"), os.path.join(d, "efeito.json")
    if os.path.exists(p):
        raise SystemExit(f"já existe: {p}. Mude esse arquivo e rode fx.py make --effect {a.effect}")
    if a.origem not in prontos():
        raise SystemExit(f"não achei o modelo '{a.origem}'. São: {', '.join(prontos())}")
    if os.path.exists(fe) and le_efeito(d).get("tipo") not in ("codigo", "manequim"):
        raise SystemExit("esta pasta é de outro tipo de efeito: use uma pasta nova")
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(os.path.join(MODELOS, a.origem + ".py"), p)
    if os.path.exists(fe):                                                 # era um pronto: daqui em diante manda o desenho.py
        os.remove(fe)
    print(p)
    print("mude TITULO, CORES, as medidas e quadro(t) com as peças de DESENHO.md; depois, fx.py make")


def cmd_gray(a):
    """O manequim: o efeito em cinza, para julgar forma e movimento antes da cor."""
    d = pasta_de(a.effect)
    m = desenho_em(d)
    if not m:
        raise SystemExit(f"falta {os.path.join(d, 'desenho.py')}: fx.py start --effect <pasta> --from <modelo>")
    for n in [4, 8] if a.frames == "ambos" else [int(a.frames)]:
        pasta = os.path.join(d, "cinza" if n == 8 else "cinza_4q")
        os.makedirs(pasta, exist_ok=True)
        Ts = [tons_em(m, t)[0] for t in horas(m.REPETE, n, getattr(m, "QUADROS_4", None))]
        yy, xx = np.nonzero(np.any([T >= 0 for T in Ts], 0))
        y0, y1, x0, x1 = max(0, yy.min() - 2), yy.max() + 3, max(0, xx.min() - 2), xx.max() + 3
        fr = [np.where((T >= 0)[..., None], np.array(CINZAS)[np.maximum(T, 0)], FUNDO_CINZA).astype(np.uint8)[y0:y1, x0:x1] for T in Ts]
        ms = round(m.MS / n / 10) * 10
        grava_gif(fr, os.path.join(pasta, "previa.gif"), ms, m.REPETE, 4, 0 if m.REPETE else 500)
        A.folha_numerada([np.dstack([f, np.full(f.shape[:2], 255, np.uint8)]) for f in fr], os.path.join(pasta, "quadros.png"), lado=2 * max(fr[0].shape[:2]))
        print(f"{n} quadros de {ms} ms: {pasta}/previa.gif e quadros.png")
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
            print("FUNDO: não é uma cor lisa, ou o desenho sai da imagem")
            print("CHECK: ERRO ACHADO na imagem do usuário (FUNDO). Avise e pergunte: sem outra versão, com fundo transparente ou de uma cor só, não dá para animar")
            return
        if np.ptp(k) < 110:
            nota.append("FUNDO FRACO: sem cor viva, veja se ele não ficou preso nos vãos nem comeu o desenho")
        per, claro = (a.pixel, True) if a.pixel else Z.pixel_de(img, max(1.0, W / 160)) if min(H, W) >= 380 else (1.0, True)
        print(f"pixel do desenho: ~{per:.1f} px" if claro else f"não achei uma grade regular; li em blocos de {per:.1f} px (--pixel <px> diz o certo)")
        q = Z.tira_fundo(Z._amostra(img, per) if per > 1.2 else img, k)
    if (q[..., 3] > 0).sum() < 60:
        print("CHECK: ERRO ACHADO na imagem do usuário (quase não há desenho). Avise e pergunte se é essa mesma a imagem: assim não dá para animar")
        return
    op = q[..., 3] > 0
    if max(op[0].sum(), op[-1].sum(), op[:, 0].sum(), op[:, -1].sum()) >= 4:
        nota.append("IMAGEM CORTADA: o desenho encosta na beira da imagem e pode estar cortado")
    q = Z.recorta(q, 1)
    if a.size:
        q = Z.reduz_para(q, a.size)
    q = Z.cores_de(q, a.colors)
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
            nota.append(f"VÃOS: {px} px vazios em volta do núcleo; com o sim do usuário, --fill fecha com fios nas cores da imagem")
    Image.fromarray(q).save(os.path.join(p, "limpa.png"))
    nota = [x for x in nota if x.split(":")[0] not in (e.get("aceita") or ())]
    print("CHECK OK" + (f", mas olhe ({'; '.join(nota)}). A imagem é do usuário: se for erro de verdade, avise e pergunte antes de mexer; se ele"
                        ' aceitar, o nome vai em aceita, no efeito.json: ["VÃOS"]' if nota else ""))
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
    if e.get("tipo") in ("codigo", "manequim"):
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


def termina(a, e, d, qs, centro, cl, n, man, meio=None, refaz=()):
    """Dos quadros à entrega: recorte, brilho, folha, GIF e as medidas."""
    cx, cy = centro
    if a.lock:
        qs, longe = trava(qs, ES.find_and_load(d))
        print(f"cores levadas à paleta do projeto; {longe:.0f}% dos pixels do pior quadro estavam longe dela")
    b = e.get("brilho") or {}
    neon = e.get("tipo") in ("codigo", "manequim")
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
        extra["quadro_do_pico"] = N.horas(n) if not man else int(np.argmin([abs(t - man["cheio"]) for t in horas(False, n, man.get("quadros_4"))]))
    meta = grava(e, qs, halos, pasta, e["nome"], n, (cx - x0, cy - y0), cl, extra)
    r, mk = A.medir(qs, [meta["ms"]] * n)
    r["repete"] = bool(e["repete"])
    print("muda até o quadro seguinte (%): " + " ".join(f"{100 * x:.0f}" for x in r["muda"]))
    ruim = A.avisos(r, qs, mk, e["repete"], cl, tuple(e.get("aceita") or ()) + (("UMA COR SÓ",) if neon else ()))
    for k, v in ruim:
        print(f"OLHE {k}: {v}")
    print(f"folha: {os.path.join(pasta, e['nome'] + '.png')} ({n} quadros de {w}x{h}, {meta['ms']} ms); GIF e quadros.png na mesma pasta")
    if refaz:
        print("AINDA NÃO ESTÁ PRONTO: mude o desenho.py e rode make de novo (" + ", ".join(k for k, _ in refaz) + ")" if not versoes(d) else
              f"ERRO ACHADO ({', '.join(k for k, _ in refaz)}). " + ja_visto(d, "ACEITA, no desenho.py"))
        return
    if ruim and versoes(d):
        print(ja_visto(d, 'aceita, no efeito.json: ["NOME"]'))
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


def do_pronto(nome, cores, n, size=None):
    """(quadros, centro) de um dos 15, já desenhados um a um."""
    x = prontos()[nome]
    if n not in (4, 8):
        raise SystemExit("os 15 prontos têm 4 ou 8 quadros. Para 12 ou 16, comece do modelo: fx.py start --from " + nome)
    f = np.asarray(Image.open(os.path.join(QUADROS, nome + ".png")).convert("RGBA")).copy()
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
        qs, c = muda_todos(qs, c, size)
    if n == 4:
        qs = [qs[int(round(t))] for t in horas(x["repete"], 4, x.get("quadros_4"))]
    f = 8 + max(qs[0].shape[:2]) // 3                                      # lugar para o brilho em volta
    return [np.pad(q, ((f, f), (f, f), (0, 0))) for q in qs], (c[0] + f, c[1] + f)


def muda_todos(qs, c, size):
    """Todos os quadros na mesma escala, com o maior deles em 'size' pixels no lado maior."""
    g = size / max(1 + max(np.ptp(b) for b in np.nonzero(q[..., 3])) for q in qs if q[..., 3].any())
    qs, fy, fx = zip(*[Z.muda_tamanho(q, g) for q in qs])
    return list(qs), [c[0] * fx[0], c[1] * fy[0]]


def do_desenho(m, cores, n, size=None):
    """(quadros, centro) de um desenho.py."""
    hs = horas(m.REPETE, n, getattr(m, "QUADROS_4", None))
    Ts = [tons_em(m, t) for t in hs]
    c = list(getattr(m, "CENTRO", (72, 48)))
    corte = None
    if len(cores) > 1 and Ts[0][1] is None:                                # duas cores num desenho de uma: a divisa é a mesma em todos os quadros
        T = max((T for T, _ in Ts), key=lambda T: (T >= 0).sum())
        corte = tuple(c) + (longe_do_miolo(T >= 0, c)[1],)
    qs = []
    for T, f in Ts:
        if f is None or len(cores) == 1:
            qs.append(pinta(T, cores, corte))
            continue
        q = np.zeros(T.shape + (4,), np.uint8)
        for k, v in enumerate(cores.values()):
            s = (T >= 0) & (np.minimum(f, len(cores) - 1) == k)
            q[s, :3], q[s, 3] = np.round(C.rampa(v)).astype(np.uint8)[T[s]], 255
        qs.append(q)
    if size:
        qs, c = muda_todos(qs, c, size)
    f = 8 + max(qs[0].shape[:2]) // 3
    return [np.pad(q, ((f, f), (f, f), (0, 0))) for q in qs], (c[0] + f, c[1] + f)


def cmd_make(a):
    """Desenho, cor, animação e conferência de um efeito, de uma vez."""
    d = pasta_de(a.effect)
    fp, nome = os.path.join(d, "efeito.json"), os.path.basename(d)
    m, ps = desenho_em(d), prontos()
    e = le_efeito(d) if os.path.exists(fp) else {}
    if e and e.get("tipo") not in ("codigo", "manequim"):
        raise SystemExit("esta pasta é de outro tipo de efeito: use uma pasta nova")
    pronto = None if m else e.get("pronto") or a.origem
    if m and a.origem:
        print("OLHE: esta pasta tem desenho.py; fico com ele e ignoro --from")
    elif not m and e.get("pronto") and a.origem and a.origem != e["pronto"]:
        raise SystemExit(f"esta pasta já é do pronto '{e['pronto']}': use uma pasta nova")
    if not m and not pronto and os.path.exists(os.path.join(d, "manequim.json")):
        raise SystemExit("esta pasta é da versão antiga (manequim.json), que não é mais lida. Diga o pronto com --from, ou, se ela tinha mudanças, "
                         "rode fx.py start --from <modelo> e leve as medidas para o desenho.py")
    if not m and pronto not in ps:
        raise SystemExit(f"comece de um pronto (make --from) ou de um modelo (start --from): {', '.join(ps)}")
    if e.get("nome") and e["nome"] != nome:
        print(f"OLHE: a pasta mudou de nome ({e['nome']} para {nome}); os arquivos {e['nome']}.* em out/ são do efeito antigo")
    novo = not e
    x = ps.get(pronto) or {"titulo": m.TITULO, "repete": bool(m.REPETE), "duracao": m.MS, "brilho": getattr(m, "BRILHO", PASSO["brilho"]),
                           "cheio": getattr(m, "CHEIO", 0), "quadros_4": getattr(m, "QUADROS_4", None), "cores": m.CORES}
    e = {**e, "nome": nome, "titulo": x["titulo"], "tipo": "codigo", "quadros": e.get("quadros", a.frames or 8)}
    if pronto:
        e["pronto"] = pronto
    if a.colors:
        nomes = [c.strip() for c in a.colors.split(",") if c.strip()]
        if not 1 <= len(nomes) <= 2:
            raise SystemExit("--colors leva uma ou duas rampas (fx.py effects lista)")
        e["cores"] = dict(zip(("principal", "segunda"), nomes))
    elif m and "cores" in e:
        print(f"OLHE: as cores vêm de efeito.json ({nomes_de(e['cores'])}); para usar as do desenho.py, apague 'cores' de lá")
    if a.size:
        if not 16 <= a.size <= 256:
            raise SystemExit("--size é o lado maior do desenho, de 16 a 256 pixels")
        e["tamanho"] = a.size
    cores = e.get("cores") or (x["cores"] if isinstance(x["cores"], dict) else {"principal": x["cores"]})
    [C.rampa(v) for v in cores.values()]
    os.makedirs(os.path.join(d, "partes"), exist_ok=True)
    grava_efeito(e, fp)
    n = a.frames or e["quadros"]
    e = {"duracao": x["duracao"], "brilho": x["brilho"], **e, "cores": cores, "repete": x["repete"]}
    ruim = []
    if m:
        Ts = [tons_em(m, t)[0] for t in range(8)]
        ruim, olhe = CF.confere(Ts, e["repete"], tons_em(m, 8)[0] if e["repete"] else None, getattr(m, "ANDA", None), [m.NUCLEO] if hasattr(m, "NUCLEO") else (),
                                getattr(m, "PARADO", ()), getattr(m, "GIRA", None), x["cheio"], d, getattr(m, "ACEITA", ()))
        qs, c = do_desenho(m, cores, n, e.get("tamanho"))
        print(f"{d}: desenhado por desenho.py, nas cores {nomes_de(cores)}")
        for k, v in ruim:
            print(f"REFAÇA {k}: {v}")
        for k, v in olhe:
            print(f"OLHE {k}: {v}")
        if not ruim:
            print("CORREÇÕES OK: o que dá para medir passou; o resto é a lista de olhar de DESENHO.md")
    else:
        qs, c = do_pronto(pronto, cores, n, e.get("tamanho"))
        print(f"{d}: os quadros do pronto '{pronto}', nas cores {nomes_de(cores)}")
    i = int(np.argmax([(q[..., 3] > 0).sum() for q in qs])) if e["repete"] else int(np.argmin([abs(t - x["cheio"]) for t in horas(False, n, x.get("quadros_4"))]))
    Image.fromarray(qs[i]).save(os.path.join(d, "partes", "limpa.png"))
    termina(a, e, d, qs, c, None if e["repete"] else 0, n, x, None, ruim)


def cmd_status(a):
    d = pasta_de(a.effect)
    fp = os.path.join(d, "efeito.json")
    if not os.path.exists(fp) and os.path.exists(os.path.join(d, "desenho.py")):
        print("desenho.py na pasta; falta fx.py make")
        return
    if not os.path.exists(fp):
        raise SystemExit(f"não há efeito em {d}: fx.py make --from <pronto>, ou fx.py start --from <modelo>")
    tipo = json.load(open(fp, encoding="utf-8")).get("tipo")
    refs = referencias(d)
    print("análise:", ", ".join(r["nome"] for r in refs) or "nenhuma referência ainda (fx.py analyze)")
    tem = lambda *p: os.path.exists(os.path.join(d, *p))
    e = le_efeito(d)
    print("versões guardadas:", ", ".join(map(str, versoes(d))) or "nenhuma ainda (fx.py guarda, depois de mostrar ao usuário)")
    if e.get("aceita"):
        print("aceito pelo usuário:", ", ".join(e["aceita"]))
    if tipo in ("codigo", "manequim"):
        print(f"{e['nome']}: {e['titulo']}, {e['quadros']} quadros" + (f", cores {nomes_de(e['cores'])}" if e.get("cores") else ""))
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
    p.add_argument("--from", dest="origem", help="um dos 15 prontos, como é (fx.py models)")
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
    sub.add_parser("models", help="os 15 prontos, que são também os modelos").set_defaults(fn=cmd_models)
    p = sub.add_parser("pieces", help="as peças do desenho.py, com os campos")
    p.set_defaults(fn=cmd_pieces)
    p.add_argument("nome", nargs="*", help="só estas")
    p = novo("start", cmd_start, "um efeito novo: põe na pasta o desenho.py do modelo mais parecido")
    p.add_argument("--from", dest="origem", required=True, help="o modelo (fx.py models)")
    p = novo("gray", cmd_gray, "a prévia cinza do desenho.py")
    p.add_argument("--frames", choices=("4", "8", "ambos"), default="8")
    p = novo("check", cmd_check, "lê uma imagem que a pessoa já tem, tira o fundo e separa em partes")
    p.add_argument("--image", help="a imagem: PNG transparente, ou com fundo de uma cor só")
    p.add_argument("--from", dest="origem", help="a receita mais parecida, na primeira vez: " + ", ".join(receitas()))
    p.add_argument("--pixel", type=float, help="o tamanho do pixel do desenho na imagem, se a medida sair errada")
    p.add_argument("--size", type=int, help="reduz o desenho para este lado maior, em pixels")
    p.add_argument("--colors", type=int, help="no máximo tantas cores (padrão: as da imagem)")
    p.add_argument("--fill", action="store_true", help="fecha os vãos vazios em volta do núcleo")
    p.add_argument("--keep", action="store_true", help="mantém o 'onde' que já está em efeito.json")
    novo("parts", cmd_parts, "mostra as partes com o 'onde' atual")
    p = novo("animate", cmd_animate, "anima as partes e monta a folha")
    p.add_argument("--frames", type=int, choices=E.QUADROS)
    p.add_argument("--lock", action="store_true", help="leva as cores à paleta do projeto")
    novo("guarda", cmd_guarda, "depois de mostrar: guarda a versão que o usuário viu")
    novo("volta", cmd_volta, "volta a uma versão guardada").add_argument("--to", type=int, help="o número da versão; sem --to, lista")
    novo("status", cmd_status, "o que falta")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
